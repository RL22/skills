"""
dom_parser.py — Selectolax DOM fallback parser for X/Twitter pages.
Used when CDP GraphQL interception yields nothing (rate-limited session,
page load before interception started, or unsupported page type).
Sub-10ms per-page on typical profile and search result pages.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

try:
    from selectolax.parser import HTMLParser
except ImportError:
    HTMLParser = None  # type: ignore[assignment, misc]

_CURRENT_DIR = Path(__file__).resolve().parent
if str(_CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(_CURRENT_DIR))

try:
    from schemas import XProfile, Tweet
except ImportError:
    from .schemas import XProfile, Tweet  # type: ignore[no-redef]

_FOLLOWER_RE = re.compile(r"([\d,.]+)\s*(K|M|B)?\s*Follower", re.IGNORECASE)
_FOLLOWING_RE = re.compile(r"([\d,.]+)\s*(K|M|B)?\s*Following", re.IGNORECASE)
_TWEET_COUNT_RE = re.compile(r"([\d,.]+)\s*(K|M|B)?\s*post", re.IGNORECASE)
_LIKE_RE = re.compile(r"([\d,.]+)\s*(K|M|B)?$", re.IGNORECASE)
_HANDLE_RE = re.compile(r"@([A-Za-z0-9_]{1,50})")


def _parse_count(raw: str) -> Optional[int]:
    """Convert '12.3K', '1M', '456' strings to int."""
    if not raw:
        return None
    raw = raw.strip().replace(",", "")
    m = re.match(r"([\d.]+)\s*([KMBkmb]?)", raw)
    if not m:
        return None
    val = float(m.group(1))
    suffix = m.group(2).upper()
    if suffix == "K":
        val *= 1_000
    elif suffix == "M":
        val *= 1_000_000
    elif suffix == "B":
        val *= 1_000_000_000
    return int(val)


def _require_parser(html: str) -> "HTMLParser":
    if HTMLParser is None:
        raise ImportError("selectolax is required for DOM parsing: pip install selectolax")
    return HTMLParser(html)


# ---------------------------------------------------------------------------
# Profile page parser
# ---------------------------------------------------------------------------

def parse_profile_page(html: str, assumed_handle: str = "") -> Optional[XProfile]:
    """
    Extract XProfile from a saved or live X profile page HTML.
    Returns None when the page does not look like a valid profile.
    """
    tree = _require_parser(html)

    # Handle: from <title> "@handle / X" or meta property
    handle = assumed_handle
    title_node = tree.css_first("title")
    if title_node and not handle:
        m = _HANDLE_RE.search(title_node.text(strip=True))
        if m:
            handle = m.group(1).lower()

    # Display name: first <div data-testid="UserName"> or og:title meta
    display_name = ""
    name_node = tree.css_first("[data-testid='UserName']")
    if name_node:
        spans = name_node.css("span")
        if spans:
            display_name = spans[0].text(strip=True)

    # Bio
    bio: Optional[str] = None
    bio_node = tree.css_first("[data-testid='UserDescription']")
    if bio_node:
        bio = bio_node.text(strip=True) or None

    # Follower / Following / Tweet counts from stat links
    follower_count: Optional[int] = None
    following_count: Optional[int] = None
    tweet_count: Optional[int] = None

    for a in tree.css("a[href]"):
        href = a.attrs.get("href", "")
        text = a.text(strip=True)
        if "/followers" in href or "/verified_followers" in href:
            follower_count = _parse_count(text.split()[0] if text else "")
        elif "/following" in href:
            following_count = _parse_count(text.split()[0] if text else "")

    # Tweet count from profile header stats area
    stats_area = tree.css_first("[data-testid='UserProfileHeader_Items']")
    if not stats_area:
        stats_area = tree

    for node in stats_area.css("span"):
        text = node.text(strip=True)
        m = _TWEET_COUNT_RE.search(text)
        if m:
            tweet_count = _parse_count(m.group(1))
            break

    # Verified badge: blue check svg or aria-label
    verified = bool(tree.css_first("[data-testid='icon-verified']") or
                    tree.css_first("svg[data-testid='verifiedIcon']"))

    # Location / website from profile metadata items
    location: Optional[str] = None
    website: Optional[str] = None
    for item in tree.css("[data-testid='UserProfileHeader_Items'] a"):
        href = item.attrs.get("href", "")
        if href and not href.startswith("/") and "x.com" not in href:
            website = href
    for span in tree.css("[data-testid='UserLocation'] span"):
        t = span.text(strip=True)
        if t:
            location = t
            break

    # Profile image
    profile_image_url: Optional[str] = None
    img = tree.css_first("[data-testid='UserAvatar-Container-unknown'] img, "
                         "a[href$='/photo'] img")
    if img:
        profile_image_url = img.attrs.get("src")

    if not handle:
        return None

    return XProfile(
        user_id=f"dom:{handle}",  # placeholder until CDP resolves numeric ID
        handle=handle,
        display_name=display_name,
        bio=bio,
        profile_url=f"https://x.com/{handle}",
        follower_count=follower_count,
        following_count=following_count,
        tweet_count=tweet_count,
        verified=verified,
        profile_image_url=profile_image_url,
        location=location,
        website=website,
        source="dom_selectolax",
    )


# ---------------------------------------------------------------------------
# Search results page parser
# ---------------------------------------------------------------------------

def parse_search_page(html: str) -> List[XProfile]:
    """
    Extract XProfile list from an X People search results page HTML.
    Parses [data-testid='UserCell'] containers.
    """
    tree = _require_parser(html)
    profiles: List[XProfile] = []
    seen: set[str] = set()

    for cell in tree.css("[data-testid='UserCell']"):
        # Handle from link
        handle: Optional[str] = None
        for a in cell.css("a[href^='/']"):
            href = a.attrs.get("href", "")
            # Filter out /followers, /following, etc.
            parts = [p for p in href.strip("/").split("/") if p]
            if len(parts) == 1 and parts[0].isidentifier():
                handle = parts[0].lower()
                break

        if not handle or handle in seen:
            continue
        seen.add(handle)

        # Display name from first non-handle span
        display_name = ""
        name_node = cell.css_first("[data-testid='UserName']")
        if name_node:
            spans = name_node.css("span")
            display_name = spans[0].text(strip=True) if spans else ""

        # Bio
        bio: Optional[str] = None
        bio_node = cell.css_first("[data-testid='UserDescription']")
        if bio_node:
            bio = bio_node.text(strip=True) or None

        # Verified
        verified = bool(cell.css_first("[data-testid='icon-verified']") or
                        cell.css_first("svg[data-testid='verifiedIcon']"))

        profiles.append(XProfile(
            user_id=f"dom:{handle}",
            handle=handle,
            display_name=display_name,
            bio=bio,
            profile_url=f"https://x.com/{handle}",
            verified=verified,
            source="dom_selectolax",
        ))

    return profiles


# ---------------------------------------------------------------------------
# Timeline / tweet feed parser
# ---------------------------------------------------------------------------

def parse_timeline_page(html: str, author_handle: str = "") -> List[Tweet]:
    """
    Extract Tweet list from an X timeline or profile tweets page.
    Parses [data-testid='tweet'] article containers.
    """
    tree = _require_parser(html)
    tweets: List[Tweet] = []
    seen: set[str] = set()

    for article in tree.css("article[data-testid='tweet']"):
        # Tweet permalink → tweet_id + author_handle
        tweet_id: Optional[str] = None
        handle = author_handle
        for a in article.css("a[href*='/status/']"):
            href = a.attrs.get("href", "")
            m = re.search(r"/([A-Za-z0-9_]+)/status/(\d+)", href)
            if m:
                handle = m.group(1).lower()
                tweet_id = m.group(2)
                break

        if not tweet_id or tweet_id in seen:
            continue
        seen.add(tweet_id)

        # Text
        text_node = article.css_first("[data-testid='tweetText']")
        text = text_node.text(strip=True) if text_node else None

        # Hashtags
        hashtags = [
            a.text(strip=True).lstrip("#")
            for a in article.css("a[href*='/hashtag/']")
        ]

        # Engagement counts from aria-label on stat groups
        like_count = retweet_count = reply_count = None
        for group in article.css("[data-testid='like'], [data-testid='retweet'], [data-testid='reply']"):
            testid = group.attrs.get("data-testid", "")
            count_span = group.css_first("span[data-testid='app-text-transition-container']")
            count_text = count_span.text(strip=True) if count_span else ""
            count_val = _parse_count(count_text)
            if testid == "like":
                like_count = count_val
            elif testid == "retweet":
                retweet_count = count_val
            elif testid == "reply":
                reply_count = count_val

        # Timestamp
        time_node = article.css_first("time")
        posted_at = time_node.attrs.get("datetime") if time_node else None

        is_retweet = bool(text and text.startswith("RT @"))
        reply_to_handle: Optional[str] = None
        reply_node = article.css_first("[data-testid='reply']")
        if reply_node:
            m = _HANDLE_RE.search(article.text(strip=True)[:100])
            if m and m.group(1).lower() != handle:
                reply_to_handle = m.group(1).lower()

        tweets.append(Tweet(
            tweet_id=tweet_id,
            tweet_url=f"https://x.com/{handle}/status/{tweet_id}",
            author_handle=handle,
            text=text,
            hashtags=hashtags,
            posted_at=posted_at,
            like_count=like_count,
            retweet_count=retweet_count,
            reply_count=reply_count,
            is_retweet=is_retweet,
            is_reply=bool(reply_to_handle),
            reply_to_handle=reply_to_handle,
            source="dom_selectolax",
        ))

    return tweets
