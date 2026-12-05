"""
entity_matcher.py — RapidFuzz scoring for twitter-scout.
Tuned for X/Twitter's data shape: free-form bios, hashtags, and engagement velocity.
Does NOT use role/company composite scoring — that is a LinkedIn concept.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

try:
    from rapidfuzz import fuzz, process as rfuzz_process
    _HAS_RAPIDFUZZ = True
except ImportError:
    _HAS_RAPIDFUZZ = False

_CURRENT_DIR = Path(__file__).resolve().parent
if str(_CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(_CURRENT_DIR))

try:
    from schemas import XProfile, Tweet
except ImportError:
    from .schemas import XProfile, Tweet  # type: ignore[no-redef]

# ---------------------------------------------------------------------------
# Keyword expansion — common tech/startup shorthand on X
# ---------------------------------------------------------------------------

_KEYWORD_EXPANSIONS: dict[str, list[str]] = {
    "AI": ["artificial intelligence", "machine learning", "LLM"],
    "ML": ["machine learning", "model training"],
    "DX": ["developer experience", "devex"],
    "FDE": ["forward deployed engineer", "forward deployed engineering"],
    "SWE": ["software engineer", "software engineering"],
    "PM": ["product manager", "product management"],
    "EM": ["engineering manager"],
    "GTM": ["go to market", "growth"],
    "ICP": ["ideal customer profile"],
    "PLG": ["product led growth"],
    "OSS": ["open source", "open-source"],
}

_NOISE_WORDS = frozenset({
    "the", "and", "for", "with", "from", "this", "that", "have",
    "they", "your", "will", "are", "was", "but", "not", "been",
    "just", "more", "also", "our", "all", "can", "its", "into",
})


def _expand_keywords(keywords: List[str]) -> List[str]:
    """Expand shorthand keywords and deduplicate."""
    expanded = list(keywords)
    for kw in keywords:
        kw_upper = kw.upper().strip()
        if kw_upper in _KEYWORD_EXPANSIONS:
            expanded.extend(_KEYWORD_EXPANSIONS[kw_upper])
    return list(dict.fromkeys(expanded))  # deduplicate, preserve order


def _tokenize(text: str) -> str:
    """Lowercase, strip noise, collapse whitespace."""
    words = re.sub(r"[^\w\s]", " ", text.lower()).split()
    return " ".join(w for w in words if w not in _NOISE_WORDS)


def _fuzz_score(query: str, target: str) -> float:
    """Best-of: token_set_ratio + partial_ratio, normalized to 0–100."""
    if not _HAS_RAPIDFUZZ:
        # Fallback: naive substring presence
        q_lower = query.lower()
        t_lower = target.lower()
        if q_lower in t_lower:
            return 80.0
        words_matched = sum(1 for w in q_lower.split() if w in t_lower)
        total = len(q_lower.split())
        return (words_matched / total) * 60.0 if total else 0.0

    ts = fuzz.token_set_ratio(query, target)
    pr = fuzz.partial_ratio(query, target)
    return max(ts, pr)


# ---------------------------------------------------------------------------
# Profile scoring
# ---------------------------------------------------------------------------

def score_profile(profile: XProfile, keywords: List[str]) -> float:
    """
    Score an XProfile against target keywords.
    Searches bio, handle, and display_name.
    Returns 0–100.

    Weighting:
      - Bio match:         0.6
      - Handle match:      0.2
      - Display name match: 0.2
    """
    if not keywords:
        return 0.0

    expanded = _expand_keywords(keywords)
    query = _tokenize(" ".join(expanded))

    bio_text = _tokenize(profile.bio or "")
    handle_text = profile.handle.lower()
    name_text = _tokenize(profile.display_name or "")

    bio_score = max(_fuzz_score(query, bio_text), 0.0) if bio_text else 0.0
    handle_score = max(_fuzz_score(query, handle_text), 0.0)
    name_score = max(_fuzz_score(query, name_text), 0.0)

    composite = (bio_score * 0.6) + (handle_score * 0.2) + (name_score * 0.2)
    return round(min(composite, 100.0), 2)


def score_profiles(profiles: List[XProfile], keywords: List[str]) -> List[XProfile]:
    """Score and sort a list of XProfile objects in-place. Returns same list."""
    for p in profiles:
        p.keyword_match_score = score_profile(p, keywords)
    profiles.sort(key=lambda p: p.keyword_match_score, reverse=True)
    return profiles


# ---------------------------------------------------------------------------
# Tweet scoring
# ---------------------------------------------------------------------------

def score_tweet_topic(tweet: Tweet, topics: List[str]) -> float:
    """
    Score a tweet against target topic keywords.
    Searches tweet text and hashtags.
    Returns 0–100.
    """
    if not topics:
        return 0.0

    expanded = _expand_keywords(topics)
    query = _tokenize(" ".join(expanded))

    tweet_text = _tokenize(tweet.text or "")
    hashtag_text = _tokenize(" ".join(tweet.hashtags))

    text_score = _fuzz_score(query, tweet_text) if tweet_text else 0.0
    tag_score = _fuzz_score(query, hashtag_text) if hashtag_text else 0.0

    return round(min(max(text_score * 0.7 + tag_score * 0.3, 0.0), 100.0), 2)


def engagement_velocity(tweet: Tweet) -> float:
    """
    Approximate engagement velocity score (0–100) based on total interactions.
    Used as a tiebreaker when topic scores are equal.
    Capped at 10K interactions = 100 score.
    """
    likes = tweet.like_count or 0
    retweets = tweet.retweet_count or 0
    replies = tweet.reply_count or 0
    quotes = tweet.quote_count or 0
    total = likes + retweets * 2 + replies + quotes
    return round(min(total / 100.0, 100.0), 2)


def score_tweets(
    tweets: List[Tweet],
    topics: List[str],
    target_handles: Optional[List[str]] = None,
) -> List[Tweet]:
    """
    Score and sort tweets by topic match and author handle proximity.
    Updates tweet.topic_match_score and tweet.author_match_score in-place.
    """
    handle_set = frozenset(h.lower().lstrip("@") for h in (target_handles or []))

    for t in tweets:
        t.topic_match_score = score_tweet_topic(t, topics)
        if handle_set:
            t.author_match_score = 100.0 if t.author_handle in handle_set else 0.0
        else:
            t.author_match_score = 0.0

    tweets.sort(
        key=lambda t: (t.topic_match_score, t.author_match_score, engagement_velocity(t)),
        reverse=True,
    )
    return tweets


# ---------------------------------------------------------------------------
# Author filter
# ---------------------------------------------------------------------------

def filter_by_handles(
    tweets: List[Tweet], target_handles: List[str]
) -> List[Tweet]:
    """Return only tweets authored by one of the target handles."""
    handle_set = frozenset(h.lower().lstrip("@") for h in target_handles)
    return [t for t in tweets if t.author_handle in handle_set]
