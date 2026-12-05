"""
cli.py — Unified Click CLI for twitter-scout.
Alias: python3 ~/.agents/skills/twitter-scout/scripts/cli.py
       or: alias scout-twitter="python3 ~/.agents/skills/twitter-scout/scripts/cli.py"

Engagement is discovery-and-drafting only — never execution. queue-engagement
only ever writes status="drafted". No command here posts, likes, replies,
reposts, or sends a message. Mirrors linkedin-scout's engagement policy exactly.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional

import click

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from schemas import (
    XProfile, Tweet, XDMThread, XEngagementAction,
    canonicalize_x_profile_url, extract_handle_from_x_url, extract_tweet_id,
)
from pipeline_db import TwitterDB
from entity_matcher import score_profiles, score_tweets, filter_by_handles
from dom_parser import parse_profile_page, parse_search_page, parse_timeline_page
from cdp_interceptor import (
    capture_x_traffic, capture_search_results, capture_user_tweets,
    get_cdp_ws_url,
)

PROFILE_MANAGER = str(Path.home() / ".agents/skills/capt-chrome-agent/scripts/profile_manager.py")


def _launch_profile(headless: bool = True) -> subprocess.Popen:
    """Launch the twitter Chrome profile and return the process handle."""
    args = [sys.executable, PROFILE_MANAGER, "launch", "twitter"]
    if headless:
        args.append("--headless")
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)  # Allow Chrome to settle
    return proc


def _get_ws_url() -> str:
    return get_cdp_ws_url()


def _navigate(url: str) -> None:
    """Navigate active Chrome tab to url via cpa eval."""
    subprocess.run(["cpa", "eval", f"window.location.href = {json.dumps(url)}"],
                   capture_output=True)
    time.sleep(0.5)


def _wait_for(selector: str, timeout: int = 10) -> bool:
    result = subprocess.run(
        ["cpa", "wait", selector, "--timeout", str(timeout)],
        capture_output=True,
    )
    return result.returncode == 0


def _get_page_html() -> str:
    result = subprocess.run(
        ["cpa", "eval", "document.documentElement.outerHTML"],
        capture_output=True, text=True,
    )
    return result.stdout.strip()


def _action_id(target_id: str, action_type: str) -> str:
    return hashlib.sha256(f"{target_id}:{action_type}".encode()).hexdigest()[:16]


@click.group()
@click.version_option("1.0.0", prog_name="scout-twitter")
def cli():
    """twitter-scout — X/Twitter social intelligence. Draft-only, never execute."""
    pass


# ---------------------------------------------------------------------------
# search
# ---------------------------------------------------------------------------

@cli.command("search")
@click.option("--query", "-q", required=True, help="Search query (keywords, handles, hashtags)")
@click.option("--keywords", "-k", default="", help="RapidFuzz scoring keywords (comma-separated)")
@click.option("--limit", "-l", default=50, show_default=True, help="Max profiles to capture")
@click.option("--min-score", default=0.0, show_default=True, help="Minimum keyword match score to save")
@click.option("--headless/--no-headless", default=True, show_default=True)
@click.option("--timeout", default=15.0, show_default=True, help="Interception timeout (seconds)")
@click.option("--json", "output_json", is_flag=True, help="Output JSON instead of table")
def search(query, keywords, limit, min_score, headless, timeout, output_json):
    """Navigate X People search and capture profiles via CDP GraphQL interception."""
    _launch_profile(headless=headless)

    search_url = f"https://x.com/search?q={query.replace(' ', '%20')}&f=user"
    click.echo(f"Navigating to: {search_url}", err=True)
    _navigate(search_url)
    _wait_for("[data-testid='UserCell']", timeout=12)

    ws_url = _get_ws_url()
    profiles = asyncio.run(
        capture_search_results(ws_url, timeout=timeout, max_profiles=limit)
    )

    # DOM fallback
    if not profiles:
        click.echo("CDP yielded no results — falling back to DOM parser", err=True)
        html = _get_page_html()
        profiles = parse_search_page(html)

    kw_list = [k.strip() for k in keywords.split(",") if k.strip()] if keywords else []
    if kw_list:
        profiles = score_profiles(profiles, kw_list)

    filtered = [p for p in profiles if p.keyword_match_score >= min_score]

    db = TwitterDB()
    db.init_schema()
    saved = db.upsert_profiles(filtered)
    db.close()

    if output_json:
        click.echo(json.dumps([p.model_dump(mode="json") for p in filtered], indent=2))
    else:
        click.echo(f"\n{'Handle':<25} {'Display Name':<30} {'Followers':>10} {'Score':>6}")
        click.echo("-" * 75)
        for p in filtered[:limit]:
            followers = f"{p.follower_count:,}" if p.follower_count is not None else "—"
            click.echo(f"@{p.handle:<24} {p.display_name:<30} {followers:>10} {p.keyword_match_score:>6.1f}")
        click.echo(f"\n✓ Saved {saved} profiles to DuckDB", err=True)


# ---------------------------------------------------------------------------
# inspect
# ---------------------------------------------------------------------------

@cli.command("inspect")
@click.argument("handle_or_url")
@click.option("--keywords", "-k", default="", help="RapidFuzz scoring keywords")
@click.option("--tweets", is_flag=True, help="Also capture recent tweets from profile")
@click.option("--cached", is_flag=True, help="Read from DuckDB without browser launch")
@click.option("--headless/--no-headless", default=True)
@click.option("--timeout", default=15.0)
@click.option("--json", "output_json", is_flag=True)
def inspect(handle_or_url, keywords, tweets, cached, headless, timeout, output_json):
    """Inspect a single X profile (and optionally their recent tweets)."""
    handle = extract_handle_from_x_url(handle_or_url) or handle_or_url.lstrip("@").lower()

    db = TwitterDB()
    db.init_schema()

    if cached:
        row = db.get_profile(handle)
        if not row:
            click.echo(f"No cached profile for @{handle}", err=True)
            sys.exit(1)
        click.echo(json.dumps(row, indent=2, default=str))
        db.close()
        return

    _launch_profile(headless=headless)
    _navigate(f"https://x.com/{handle}")
    _wait_for("[data-testid='UserName']", timeout=12)

    # Try CDP first for profile
    ws_url = _get_ws_url()
    profiles, tweet_list, _ = asyncio.run(
        capture_x_traffic(
            ws_url,
            operations={"UserByScreenName", "UserByRestId", "UserTweets"} if tweets
            else {"UserByScreenName", "UserByRestId"},
            timeout=timeout,
        )
    )

    profile = next((p for p in profiles if p.handle == handle), None)

    # DOM fallback
    if not profile:
        html = _get_page_html()
        profile = parse_profile_page(html, assumed_handle=handle)

    if not profile:
        click.echo(f"Could not extract profile for @{handle}", err=True)
        sys.exit(1)

    kw_list = [k.strip() for k in keywords.split(",") if k.strip()] if keywords else []
    if kw_list:
        score_profiles([profile], kw_list)

    db.upsert_profile(profile)

    if tweets:
        scored = score_tweets(tweet_list, kw_list) if kw_list else tweet_list
        db.upsert_tweets(scored)

    db.close()

    if output_json:
        out = profile.model_dump(mode="json")
        if tweets:
            out["tweets"] = [t.model_dump(mode="json") for t in tweet_list[:20]]
        click.echo(json.dumps(out, indent=2))
    else:
        p = profile
        click.echo(f"\n@{p.handle} — {p.display_name}")
        click.echo(f"{'✓ Verified' if p.verified else ''}")
        click.echo(f"Bio:       {p.bio or '—'}")
        click.echo(f"Followers: {p.follower_count:,}" if p.follower_count else "Followers: —")
        click.echo(f"Following: {p.following_count:,}" if p.following_count else "Following: —")
        click.echo(f"Tweets:    {p.tweet_count:,}" if p.tweet_count else "Tweets:    —")
        click.echo(f"Location:  {p.location or '—'}")
        click.echo(f"Website:   {p.website or '—'}")
        click.echo(f"Score:     {p.keyword_match_score:.1f}")
        if tweets and tweet_list:
            click.echo(f"\nRecent tweets ({len(tweet_list)}):")
            for t in tweet_list[:5]:
                snippet = (t.text or "")[:120].replace("\n", " ")
                click.echo(f"  [{t.tweet_id}] {snippet}")


# ---------------------------------------------------------------------------
# list
# ---------------------------------------------------------------------------

@cli.command("list")
@click.option("--keyword", default="", help="Filter by keyword in handle/bio/display_name")
@click.option("--min-score", default=0.0, show_default=True)
@click.option("--limit", default=20, show_default=True)
@click.option("--json", "output_json", is_flag=True)
def list_profiles(keyword, min_score, limit, output_json):
    """Query stored X profiles from DuckDB."""
    db = TwitterDB()
    db.init_schema()
    rows = db.list_profiles(keyword=keyword or None, min_score=min_score, limit=limit)
    db.close()

    if output_json:
        click.echo(json.dumps(rows, indent=2, default=str))
        return

    click.echo(f"\n{'Handle':<25} {'Display Name':<30} {'Followers':>10} {'Score':>6}")
    click.echo("-" * 75)
    for r in rows:
        followers = f"{r['follower_count']:,}" if r.get("follower_count") else "—"
        click.echo(f"@{r['handle']:<24} {r.get('display_name',''):<30} {followers:>10} {r.get('keyword_match_score',0):>6.1f}")
    click.echo(f"\n{len(rows)} profile(s) found")


# ---------------------------------------------------------------------------
# discover-feed
# ---------------------------------------------------------------------------

@cli.command("discover-feed")
@click.option("--person", default="", help="Capture a person's tweet activity tab (handle or URL)")
@click.option("--topics", default="", help="RapidFuzz scoring topics (comma-separated)")
@click.option("--limit", default=50, show_default=True)
@click.option("--headless/--no-headless", default=True)
@click.option("--timeout", default=20.0)
@click.option("--json", "output_json", is_flag=True)
def discover_feed(person, topics, limit, headless, timeout, output_json):
    """
    Passive feed capture — person's tweet timeline only.
    Always scope with --person. Home feed without a scope has no reliable extraction path.
    Does not like, reply, or repost anything.
    """
    if not person:
        click.echo("Error: --person is required. Home feed without scope is unsupported.", err=True)
        sys.exit(1)

    handle = extract_handle_from_x_url(person) or person.lstrip("@").lower()
    _launch_profile(headless=headless)
    _navigate(f"https://x.com/{handle}")
    _wait_for("[data-testid='tweet']", timeout=12)

    ws_url = _get_ws_url()
    _, tweets, _ = asyncio.run(
        capture_x_traffic(
            ws_url,
            operations={"UserTweets", "UserTweetsAndReplies"},
            timeout=timeout,
            max_tweets=limit,
        )
    )

    if not tweets:
        html = _get_page_html()
        tweets = parse_timeline_page(html, author_handle=handle)

    topic_list = [t.strip() for t in topics.split(",") if t.strip()] if topics else []
    if topic_list:
        tweets = score_tweets(tweets, topic_list, target_handles=[handle])

    db = TwitterDB()
    db.init_schema()
    saved = db.upsert_tweets(tweets[:limit])
    db.close()

    if output_json:
        click.echo(json.dumps([t.model_dump(mode="json") for t in tweets[:limit]], indent=2))
    else:
        click.echo(f"\n{'Tweet ID':<22} {'Author':<20} {'Likes':>8} {'Score':>6}")
        click.echo("-" * 60)
        for t in tweets[:limit]:
            likes = f"{t.like_count:,}" if t.like_count is not None else "—"
            click.echo(f"{t.tweet_id:<22} @{t.author_handle:<19} {likes:>8} {t.topic_match_score:>6.1f}")
        click.echo(f"\n✓ Saved {saved} tweets to DuckDB", err=True)


# ---------------------------------------------------------------------------
# list-tweets
# ---------------------------------------------------------------------------

@cli.command("list-tweets")
@click.option("--author", default="", help="Filter by author @handle")
@click.option("--min-score", default=0.0, show_default=True)
@click.option("--limit", default=20, show_default=True)
@click.option("--json", "output_json", is_flag=True)
def list_tweets(author, min_score, limit, output_json):
    """Query stored tweets from DuckDB."""
    db = TwitterDB()
    db.init_schema()
    rows = db.list_tweets(author=author or None, min_score=min_score, limit=limit)
    db.close()

    if output_json:
        click.echo(json.dumps(rows, indent=2, default=str))
        return

    click.echo(f"\n{'Tweet ID':<22} {'Author':<20} {'Likes':>8} {'Score':>6}")
    click.echo("-" * 60)
    for r in rows:
        likes = f"{r['like_count']:,}" if r.get("like_count") else "—"
        click.echo(f"{r['tweet_id']:<22} @{r.get('author_handle',''):<19} {likes:>8} {r.get('topic_match_score',0):>6.1f}")
    click.echo(f"\n{len(rows)} tweet(s) found")


# ---------------------------------------------------------------------------
# inspect-thread
# ---------------------------------------------------------------------------

@cli.command("inspect-thread")
@click.argument("conversation_id")
@click.option("--cached", is_flag=True)
@click.option("--headless/--no-headless", default=True)
@click.option("--timeout", default=15.0)
@click.option("--json", "output_json", is_flag=True)
def inspect_thread(conversation_id, cached, headless, timeout, output_json):
    """
    Read-only: reads an already-open DM conversation.
    Does not send anything.
    """
    db = TwitterDB()
    db.init_schema()

    if cached:
        rows = db.list_threads(limit=1)
        matched = next((r for r in rows if r.get("conversation_id") == conversation_id), None)
        if not matched:
            click.echo(f"No cached thread for {conversation_id}", err=True)
            sys.exit(1)
        click.echo(json.dumps(matched, indent=2, default=str))
        db.close()
        return

    _launch_profile(headless=headless)
    dm_url = f"https://x.com/messages/{conversation_id}"
    _navigate(dm_url)
    _wait_for("[data-testid='DmActivityCell']", timeout=12)

    ws_url = _get_ws_url()
    _, _, threads = asyncio.run(
        capture_x_traffic(
            ws_url,
            operations={"DMConversationById", "DMInboxTimeline"},
            timeout=timeout,
        )
    )

    thread = next((t for t in threads if t.conversation_id == conversation_id), None)
    if not thread:
        click.echo(f"Could not capture thread {conversation_id}", err=True)
        db.close()
        sys.exit(1)

    db.upsert_thread(thread)
    db.close()

    if output_json:
        click.echo(json.dumps(thread.model_dump(mode="json"), indent=2))
    else:
        click.echo(f"\nThread: {conversation_id}")
        click.echo(f"Participant: @{thread.participant_handle}")
        click.echo(f"Messages: {len(thread.messages)}")
        for msg in thread.messages[-5:]:
            click.echo(f"  [{msg.sent_at}] @{msg.sender_handle}: {msg.text[:100]}")


# ---------------------------------------------------------------------------
# list-threads
# ---------------------------------------------------------------------------

@cli.command("list-threads")
@click.option("--participant", default="", help="Filter by participant @handle")
@click.option("--limit", default=20, show_default=True)
@click.option("--json", "output_json", is_flag=True)
def list_threads(participant, limit, output_json):
    """Query stored DM threads from DuckDB."""
    db = TwitterDB()
    db.init_schema()
    rows = db.list_threads(participant=participant or None, limit=limit)
    db.close()

    if output_json:
        click.echo(json.dumps(rows, indent=2, default=str))
        return

    click.echo(f"\n{'Conv ID':<20} {'Participant':<25} {'Last Message':<30}")
    click.echo("-" * 75)
    for r in rows:
        click.echo(f"{r['conversation_id']:<20} @{r.get('participant_handle',''):<24} {r.get('last_message_at','—'):<30}")
    click.echo(f"\n{len(rows)} thread(s) found")


# ---------------------------------------------------------------------------
# queue-engagement
# ---------------------------------------------------------------------------

@cli.command("queue-engagement")
@click.option("--target-type", type=click.Choice(["tweet", "dm"]), required=True)
@click.option("--target-id", required=True, help="Tweet ID or conversation ID")
@click.option("--action-type", type=click.Choice(["like", "reply", "repost", "quote", "message"]), required=True)
@click.option("--draft-content", default="", help="Draft reply/quote/message text")
@click.option("--rubric-score", default=0.0, type=float, help="Composite rubric score (0–100)")
@click.option("--rationale", default="", help="Human-readable reason for this suggestion")
@click.option("--target-url", default="", help="Canonical URL for human execution reference")
def queue_engagement(target_type, target_id, action_type, draft_content, rubric_score, rationale, target_url):
    """
    Record a rubric-scored draft for human review.
    Always writes status='drafted'. Cannot post, like, reply, repost, or send.
    """
    action = XEngagementAction(
        action_id=_action_id(target_id, action_type),
        target_type=target_type,
        target_id=target_id,
        target_url=target_url or None,
        action_type=action_type,
        draft_content=draft_content or None,
        rubric_score=rubric_score,
        rationale=rationale or None,
        status="drafted",
    )
    db = TwitterDB()
    db.init_schema()
    db.upsert_engagement(action)
    db.close()
    click.echo(f"✓ Queued [{action.action_id}] {action_type} on {target_type} {target_id} (score={rubric_score:.1f})")


# ---------------------------------------------------------------------------
# list-engagement
# ---------------------------------------------------------------------------

@cli.command("list-engagement")
@click.option("--status", default="", help="Filter by status (drafted, approved, rejected)")
@click.option("--min-score", default=0.0, show_default=True)
@click.option("--limit", default=20, show_default=True)
@click.option("--json", "output_json", is_flag=True)
def list_engagement(status, min_score, limit, output_json):
    """Review the X engagement draft queue."""
    db = TwitterDB()
    db.init_schema()
    rows = db.list_engagement(status=status or None, min_score=min_score, limit=limit)
    db.close()

    if output_json:
        click.echo(json.dumps(rows, indent=2, default=str))
        return

    click.echo(f"\n{'Action ID':<18} {'Type':<8} {'Target':<22} {'Score':>6} {'Status':<12}")
    click.echo("-" * 70)
    for r in rows:
        click.echo(
            f"{r['action_id']:<18} {r.get('action_type',''):<8} "
            f"{r.get('target_id',''):<22} {r.get('rubric_score',0):>6.1f} {r.get('status',''):<12}"
        )
    click.echo(f"\n{len(rows)} action(s) found")


# ---------------------------------------------------------------------------
# review-engagement
# ---------------------------------------------------------------------------

@cli.command("review-engagement")
@click.argument("action_id")
@click.option("--status", type=click.Choice(["approved", "rejected"]), required=True)
def review_engagement(action_id, status):
    """
    Approve or reject a drafted action.
    Approving does NOT post/send — that step stays manual in your browser.
    """
    db = TwitterDB()
    db.init_schema()
    updated = db.update_engagement_status(action_id, status)
    db.close()
    if updated:
        click.echo(f"✓ Action [{action_id}] → {status}")
    else:
        click.echo(f"Action [{action_id}] not found", err=True)
        sys.exit(1)


# ---------------------------------------------------------------------------
# eval (benchmark)
# ---------------------------------------------------------------------------

@cli.command("eval")
def eval_cmd():
    """Run matcher speed and accuracy benchmarks."""
    from entity_matcher import score_profile, score_tweet_topic, engagement_velocity

    t0 = time.perf_counter()

    test_profile = XProfile(
        user_id="123",
        handle="forwarddeployed",
        display_name="Forward Deployed",
        bio="Forward Deployed Engineer at Acme. AI infra, agent tooling, LLM deployment.",
        profile_url="https://x.com/forwarddeployed",
    )
    score = score_profile(test_profile, ["FDE", "AI", "agent"])
    t1 = time.perf_counter()

    test_tweet = Tweet(
        tweet_id="9999",
        tweet_url="https://x.com/forwarddeployed/status/9999",
        author_handle="forwarddeployed",
        text="Deploying LLMs at scale: lessons from 6 months of forward-deployed AI infra work.",
        hashtags=["AI", "LLM"],
    )
    topic_score = score_tweet_topic(test_tweet, ["FDE", "AI agent", "LLM"])
    vel = engagement_velocity(test_tweet)
    t2 = time.perf_counter()

    click.echo(f"Profile score: {score:.1f} in {(t1-t0)*1000:.2f}ms")
    click.echo(f"Tweet topic score: {topic_score:.1f} in {(t2-t1)*1000:.2f}ms")
    click.echo(f"Engagement velocity: {vel:.1f}")
    click.echo("✓ eval complete")


if __name__ == "__main__":
    cli()
