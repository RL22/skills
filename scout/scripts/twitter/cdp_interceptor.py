"""
cdp_interceptor.py — Option B passive CDP interceptor for X/Twitter GraphQL.

Strategy:
  1. Subscribe to Network.requestWillBeSent to capture live queryId→operationName
     mappings per-session (resilient to X deploy rotations).
  2. Subscribe to Network.responseReceived, match against captured queryId set.
  3. Fetch response body via Network.getResponseBody — zero outbound requests.
  4. Parse and yield typed XProfile / Tweet objects.

Known operation names (stable across queryId rotations):
  SearchTimeline, UserByScreenName, UserByRestId, UserTweets,
  UserTweetsAndReplies, HomeTimeline, DMInboxTimeline, DMConversationById.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional, Set, Tuple

import websockets

_CURRENT_DIR = Path(__file__).resolve().parent
if str(_CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(_CURRENT_DIR))

try:
    from schemas import (
        XProfile, Tweet, XDMThread, XDMMessage,
        canonicalize_x_profile_url, canonicalize_tweet_url,
        extract_handle_from_x_url, extract_tweet_id,
    )
except ImportError:
    from .schemas import (  # type: ignore[no-redef]
        XProfile, Tweet, XDMThread, XDMMessage,
        canonicalize_x_profile_url, canonicalize_tweet_url,
        extract_handle_from_x_url, extract_tweet_id,
    )

logger = logging.getLogger("twitter_scout.cdp_interceptor")

_MAX_WS_SIZE = 50 * 1024 * 1024  # 50 MB

# Operations of interest — matched by name regardless of queryId
_KNOWN_OPERATIONS: frozenset[str] = frozenset({
    "SearchTimeline",
    "UserByScreenName",
    "UserByRestId",
    "UserTweets",
    "UserTweetsAndReplies",
    "TweetDetail",
    "HomeTimeline",
    "HomeLatestTimeline",
    "DMInboxTimeline",
    "DMConversationById",
})

_X_GRAPHQL_PATH_RE = re.compile(r"/i/api/graphql/[^/?#]+/([A-Za-z]+)")


def _get_cdp_ws_url(port: int = 9222) -> str:
    """Resolve CDP WebSocket URL from chrome-agent registry or direct endpoint."""
    try:
        resp = urllib.request.urlopen(f"http://localhost:{port}/json/version", timeout=3)
        data = json.loads(resp.read())
        return data["webSocketDebuggerUrl"]
    except Exception:
        # Fallback: try default chrome-agent registry
        try:
            registry_path = Path.home() / ".config" / "chrome-agent" / "registry.json"
            registry = json.loads(registry_path.read_text())
            for inst in registry.values():
                if inst.get("status") == "running":
                    p = inst.get("port", 9222)
                    resp = urllib.request.urlopen(f"http://localhost:{p}/json/version", timeout=3)
                    data = json.loads(resp.read())
                    return data["webSocketDebuggerUrl"]
        except Exception:
            pass
    raise RuntimeError("No running Chrome DevTools instance found. Launch via profile_manager.py first.")


def _extract_operation_name(url: str) -> Optional[str]:
    """Extract GraphQL operation name from X API request URL."""
    m = _X_GRAPHQL_PATH_RE.search(url)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------
# Core response parsers
# ---------------------------------------------------------------------------

def _parse_user_result(user_result: dict) -> Optional[XProfile]:
    """Parse a single user_result GraphQL object into XProfile."""
    try:
        legacy = user_result.get("legacy", {})
        handle = legacy.get("screen_name", "")
        display_name = legacy.get("name", "")
        bio = legacy.get("description")
        user_id = user_result.get("rest_id") or str(legacy.get("id_str", ""))
        follower_count = legacy.get("followers_count")
        following_count = legacy.get("friends_count")
        tweet_count = legacy.get("statuses_count")
        verified = (
            user_result.get("is_blue_verified", False)
            or legacy.get("verified", False)
        )
        location = legacy.get("location") or None
        website = (
            (legacy.get("entities") or {})
            .get("url", {})
            .get("urls", [{}])[0]
            .get("expanded_url")
        )
        profile_image_url = legacy.get("profile_image_url_https")
        joined_at = legacy.get("created_at")

        if not handle or not user_id:
            return None

        return XProfile(
            user_id=user_id,
            handle=handle,
            display_name=display_name,
            bio=bio,
            profile_url=f"https://x.com/{handle}",
            follower_count=follower_count,
            following_count=following_count,
            tweet_count=tweet_count,
            verified=verified,
            profile_image_url=profile_image_url,
            location=location or None,
            website=website,
            joined_at=joined_at,
            source="cdp_graphql",
        )
    except Exception as exc:
        logger.debug("_parse_user_result failed: %s", exc)
        return None


def _parse_tweet_result(tweet_result: dict) -> Optional[Tweet]:
    """Parse a tweet_result GraphQL object into Tweet."""
    try:
        core = tweet_result.get("core", {})
        user_results = core.get("user_results", {}).get("result", {})
        legacy_user = user_results.get("legacy", {})
        author_handle = legacy_user.get("screen_name", "")
        author_id = user_results.get("rest_id") or str(legacy_user.get("id_str", ""))

        legacy = tweet_result.get("legacy", {})
        tweet_id = tweet_result.get("rest_id") or str(legacy.get("id_str", ""))
        full_text = legacy.get("full_text", "")
        hashtags = [
            h["text"] for h in
            (legacy.get("entities") or {}).get("hashtags", [])
            if "text" in h
        ]
        posted_at = legacy.get("created_at")
        like_count = legacy.get("favorite_count")
        retweet_count = legacy.get("retweet_count")
        reply_count = legacy.get("reply_count")
        quote_count = legacy.get("quote_count")
        bookmark_count = legacy.get("bookmark_count")
        is_retweet = full_text.startswith("RT @")
        is_reply = bool(legacy.get("in_reply_to_screen_name"))
        reply_to_handle = legacy.get("in_reply_to_screen_name") or None

        if not tweet_id or not author_handle:
            return None

        return Tweet(
            tweet_id=tweet_id,
            tweet_url=f"https://x.com/{author_handle}/status/{tweet_id}",
            author_handle=author_handle,
            author_id=author_id or None,
            text=full_text or None,
            hashtags=hashtags,
            posted_at=posted_at,
            like_count=like_count,
            retweet_count=retweet_count,
            reply_count=reply_count,
            quote_count=quote_count,
            bookmark_count=bookmark_count,
            is_retweet=is_retweet,
            is_reply=is_reply,
            reply_to_handle=reply_to_handle,
            source="cdp_graphql",
        )
    except Exception as exc:
        logger.debug("_parse_tweet_result failed: %s", exc)
        return None


def _parse_dm_message(msg: dict) -> Optional[XDMMessage]:
    try:
        msg_data = msg.get("message_data", {})
        sender_id = msg_data.get("sender_id", "")
        text = msg_data.get("text", "")
        time_str = msg_data.get("time", "")
        return XDMMessage(sender_handle=sender_id, text=text, sent_at=time_str)
    except Exception:
        return None


def _walk_timeline_instructions(instructions: list) -> Tuple[List[XProfile], List[Tweet]]:
    """Recursively walk timeline instruction entries and extract profiles + tweets."""
    profiles: List[XProfile] = []
    tweets: List[Tweet] = []

    for inst in instructions:
        entries = inst.get("entries", [])
        for entry in entries:
            content = entry.get("content", {})
            item_content = content.get("itemContent", {})
            items = content.get("items", [])

            # Single tweet item
            tweet_result = (item_content.get("tweet_results") or {}).get("result")
            if tweet_result:
                t = _parse_tweet_result(tweet_result)
                if t:
                    tweets.append(t)
                # Also capture author profile
                user_res = (
                    tweet_result.get("core", {})
                    .get("user_results", {})
                    .get("result", {})
                )
                if user_res:
                    p = _parse_user_result(user_res)
                    if p:
                        profiles.append(p)

            # User item (search results)
            user_result = (item_content.get("user_results") or {}).get("result")
            if user_result:
                p = _parse_user_result(user_result)
                if p:
                    profiles.append(p)

            # Module items (grouped tweet clusters)
            for sub in items:
                sub_content = sub.get("item", {}).get("itemContent", {})
                sub_tweet = (sub_content.get("tweet_results") or {}).get("result")
                if sub_tweet:
                    t = _parse_tweet_result(sub_tweet)
                    if t:
                        tweets.append(t)

    return profiles, tweets


def _parse_graphql_response(operation: str, body: dict) -> Tuple[List[XProfile], List[Tweet], List[XDMThread]]:
    """Dispatch parsed body to the correct extractor based on operation name."""
    profiles: List[XProfile] = []
    tweets: List[Tweet] = []
    threads: List[XDMThread] = []

    data = body.get("data", {})

    if operation == "SearchTimeline":
        instructions = (
            data.get("search_by_raw_query", {})
            .get("search_timeline", {})
            .get("timeline", {})
            .get("instructions", [])
        )
        p, t = _walk_timeline_instructions(instructions)
        profiles.extend(p); tweets.extend(t)

    elif operation in ("UserByScreenName", "UserByRestId"):
        user_result = data.get("user", {}).get("result", {})
        if user_result:
            p = _parse_user_result(user_result)
            if p:
                profiles.append(p)

    elif operation in ("UserTweets", "UserTweetsAndReplies"):
        instructions = (
            data.get("user", {})
            .get("result", {})
            .get("timeline_v2", {})
            .get("timeline", {})
            .get("instructions", [])
        )
        _, t = _walk_timeline_instructions(instructions)
        tweets.extend(t)

    elif operation in ("HomeTimeline", "HomeLatestTimeline"):
        instructions = (
            data.get("home", {})
            .get("home_timeline_urt", {})
            .get("instructions", [])
        )
        p, t = _walk_timeline_instructions(instructions)
        profiles.extend(p); tweets.extend(t)

    elif operation == "TweetDetail":
        instructions = (
            data.get("threaded_conversation_with_injections_v2", {})
            .get("instructions", [])
        )
        _, t = _walk_timeline_instructions(instructions)
        tweets.extend(t)

    elif operation in ("DMInboxTimeline", "DMConversationById"):
        # DM interception: minimal — just record thread metadata
        inbox = data.get("inbox_initial_state") or data.get("conversation_timeline") or {}
        for conv_id, conv in (inbox.get("conversations") or {}).items():
            participants = conv.get("participants", [])
            handle = "unknown"
            for p in participants:
                uid = str(p.get("user_id", ""))
                if uid:
                    handle = uid  # resolved to handle in dom_parser fallback if needed
                    break
            msgs_raw = (inbox.get("entries") or {})
            messages = []
            for entry in msgs_raw.values():
                msg = entry.get("message", {})
                dm = _parse_dm_message(msg)
                if dm:
                    messages.append(dm)
            thread = XDMThread(
                conversation_id=conv_id,
                participant_handle=handle,
                messages=messages,
                source="cdp_graphql",
            )
            threads.append(thread)

    return profiles, tweets, threads


# ---------------------------------------------------------------------------
# Main interception coroutine
# ---------------------------------------------------------------------------

async def capture_x_traffic(
    ws_url: str,
    *,
    operations: Optional[Set[str]] = None,
    timeout: float = 15.0,
    max_profiles: int = 200,
    max_tweets: int = 200,
) -> Tuple[List[XProfile], List[Tweet], List[XDMThread]]:
    """
    Passive CDP interception for X/Twitter GraphQL (Option B).

    Subscribes to requestWillBeSent to build a live queryId→operationName map,
    then matches responseReceived against those queryIds to fetch and parse bodies.

    Args:
        ws_url:       CDP WebSocket URL (from chrome-agent or getcdpurl helper).
        operations:   Set of operation names to capture. Defaults to _KNOWN_OPERATIONS.
        timeout:      Seconds to listen for responses before returning.
        max_profiles: Stop after this many unique profiles.
        max_tweets:   Stop after this many unique tweets.
    """
    if operations is None:
        operations = _KNOWN_OPERATIONS

    profiles: List[XProfile] = []
    tweets: List[Tweet] = []
    threads: List[XDMThread] = []
    seen_profiles: Set[str] = set()
    seen_tweets: Set[str] = set()

    # Option B: live queryId → operationName registry built per-session
    query_id_map: Dict[str, str] = {}
    # requestId → operationName for in-flight requests
    request_op_map: Dict[str, str] = {}
    msg_id = 0

    async def send(ws, method: str, params: dict = None) -> None:
        nonlocal msg_id
        msg_id += 1
        await ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))

    async with websockets.connect(
        ws_url,
        max_size=_MAX_WS_SIZE,
        open_timeout=10,
        ping_interval=20,
    ) as ws:
        await send(ws, "Network.enable")

        deadline = time.monotonic() + timeout

        async def fetch_body(request_id: str) -> Optional[dict]:
            nonlocal msg_id
            msg_id += 1
            fetch_id = msg_id
            await ws.send(json.dumps({
                "id": fetch_id,
                "method": "Network.getResponseBody",
                "params": {"requestId": request_id},
            }))
            # Wait for the matching response with a short inner timeout
            inner_deadline = time.monotonic() + 5.0
            while time.monotonic() < inner_deadline:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
                except asyncio.TimeoutError:
                    break
                msg = json.loads(raw)
                if msg.get("id") == fetch_id:
                    result = msg.get("result", {})
                    body_str = result.get("body", "")
                    if result.get("base64Encoded"):
                        import base64
                        body_str = base64.b64decode(body_str).decode("utf-8", errors="replace")
                    try:
                        return json.loads(body_str)
                    except json.JSONDecodeError:
                        return None
            return None

        while time.monotonic() < deadline:
            if (len(profiles) >= max_profiles and len(tweets) >= max_tweets):
                break
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=1.0)
            except asyncio.TimeoutError:
                continue

            msg = json.loads(raw)
            method = msg.get("method", "")
            params = msg.get("params", {})

            # Option B: intercept requests to build queryId→op map
            if method == "Network.requestWillBeSent":
                req = params.get("request", {})
                req_url = req.get("url", "")
                if "/i/api/graphql/" in req_url:
                    op_name = _extract_operation_name(req_url)
                    if op_name and op_name in operations:
                        # Extract queryId from URL segment before op name
                        m = re.search(r"/i/api/graphql/([^/]+)/", req_url)
                        if m:
                            q_id = m.group(1)
                            query_id_map[q_id] = op_name
                        request_op_map[params.get("requestId", "")] = op_name

            # Match responses
            elif method == "Network.responseReceived":
                resp = params.get("response", {})
                resp_url = resp.get("url", "")
                request_id = params.get("requestId", "")

                if "/i/api/graphql/" not in resp_url:
                    continue

                # Resolve operation: prefer live request map, fall back to URL parse
                operation = request_op_map.get(request_id)
                if not operation:
                    operation = _extract_operation_name(resp_url)
                if not operation or operation not in operations:
                    continue

                body = await fetch_body(request_id)
                if not body:
                    continue

                try:
                    new_profiles, new_tweets, new_threads = _parse_graphql_response(operation, body)
                except Exception as exc:
                    logger.debug("Parse error for %s: %s", operation, exc)
                    continue

                for p in new_profiles:
                    if p.handle not in seen_profiles:
                        seen_profiles.add(p.handle)
                        profiles.append(p)
                for t in new_tweets:
                    if t.tweet_id not in seen_tweets:
                        seen_tweets.add(t.tweet_id)
                        tweets.append(t)
                threads.extend(new_threads)

        return profiles, tweets, threads


# ---------------------------------------------------------------------------
# Convenience wrappers
# ---------------------------------------------------------------------------

async def capture_search_results(
    ws_url: str, *, timeout: float = 15.0, max_profiles: int = 100
) -> List[XProfile]:
    profiles, _, _ = await capture_x_traffic(
        ws_url,
        operations={"SearchTimeline"},
        timeout=timeout,
        max_profiles=max_profiles,
    )
    return profiles


async def capture_user_tweets(
    ws_url: str, *, timeout: float = 15.0, max_tweets: int = 50
) -> List[Tweet]:
    _, tweets, _ = await capture_x_traffic(
        ws_url,
        operations={"UserTweets", "UserTweetsAndReplies", "TweetDetail"},
        timeout=timeout,
        max_tweets=max_tweets,
    )
    return tweets


async def capture_home_timeline(
    ws_url: str, *, timeout: float = 20.0, max_tweets: int = 100
) -> List[Tweet]:
    _, tweets, _ = await capture_x_traffic(
        ws_url,
        operations={"HomeTimeline", "HomeLatestTimeline"},
        timeout=timeout,
        max_tweets=max_tweets,
    )
    return tweets


def get_cdp_ws_url(port: int = 9222) -> str:
    return _get_cdp_ws_url(port)
