"""
schemas.py — Single source of truth for twitter-scout data contracts.
Fully independent of linkedin-scout/schemas.py.
Complies with mps-writing-for-agents (exhaustive, typed, canonical).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List, Literal, Optional
from urllib.parse import urlparse, urlunparse

from pydantic import BaseModel, Field, field_validator, model_validator

# ---------------------------------------------------------------------------
# Literal type aliases
# ---------------------------------------------------------------------------

XExtractionSource = Literal["cdp_graphql", "dom_selectolax"]
XActionStatus = Literal["drafted", "approved", "rejected"]
XEngagementActionType = Literal["like", "reply", "repost", "quote", "message"]
XAuthorType = Literal["person", "organization"]

# ---------------------------------------------------------------------------
# URL helpers
# ---------------------------------------------------------------------------

_TWEET_ID_FROM_PATH = re.compile(r"/status/(\d+)")
_HANDLE_FROM_PATH = re.compile(r"^/([A-Za-z0-9_]{1,50})(?:/|$)")
_HANDLE_INVALID_SEGMENTS = frozenset(
    {
        "i", "home", "explore", "notifications", "messages", "settings",
        "search", "following", "followers", "lists", "bookmarks",
        "communities", "premium", "spaces",
    }
)


def canonicalize_x_profile_url(url: str) -> str:
    """Normalize an X/Twitter profile URL to https://x.com/{handle}."""
    if not url:
        return ""
    raw = url.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw.lstrip("/")
    parsed = urlparse(raw)
    host = (parsed.netloc or "").lower().lstrip("www.")
    if host not in ("x.com", "twitter.com"):
        raise ValueError(f"Not an X/Twitter profile URL: {url!r}")
    path = parsed.path.rstrip("/")
    # Remove /intent/... redirect wrappers
    if path.startswith("/intent/"):
        return ""
    return urlunparse(("https", "x.com", path, "", "", ""))


def extract_handle_from_x_url(url: str) -> Optional[str]:
    """Return the lowercased @handle from a canonical X profile URL."""
    try:
        canonical = canonicalize_x_profile_url(url)
    except ValueError:
        return None
    m = _HANDLE_FROM_PATH.search(urlparse(canonical).path)
    if m:
        handle = m.group(1).lower()
        if handle not in _HANDLE_INVALID_SEGMENTS:
            return handle
    return None


def canonicalize_tweet_url(url: str) -> str:
    """Normalize a tweet URL to https://x.com/{handle}/status/{tweet_id}."""
    if not url:
        return ""
    raw = url.strip()
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw.lstrip("/")
    parsed = urlparse(raw)
    host = (parsed.netloc or "").lower().lstrip("www.")
    if host not in ("x.com", "twitter.com"):
        raise ValueError(f"Not an X/Twitter URL: {url!r}")
    # Normalise twitter.com → x.com
    return urlunparse(("https", "x.com", parsed.path.rstrip("/"), "", "", ""))


def extract_tweet_id(url: str) -> Optional[str]:
    """Extract the numeric tweet/status ID from a tweet URL."""
    try:
        canonical = canonicalize_tweet_url(url)
    except ValueError:
        return None
    m = _TWEET_ID_FROM_PATH.search(urlparse(canonical).path)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------


class XProfile(BaseModel):
    """Normalized X/Twitter profile record."""

    user_id: str = Field(min_length=1, description="Numeric Twitter user ID string")
    handle: str = Field(min_length=1, description="@handle without the @ symbol")
    display_name: str = Field(default="", description="Profile display name")
    bio: Optional[str] = Field(default=None, description="Profile bio / description text")
    profile_url: str = Field(description="Canonical https://x.com/{handle} URL")
    follower_count: Optional[int] = Field(default=None, ge=0, description="Follower count at time of discovery")
    following_count: Optional[int] = Field(default=None, ge=0, description="Following count at time of discovery")
    tweet_count: Optional[int] = Field(default=None, ge=0, description="Total tweet count")
    verified: bool = Field(default=False, description="Blue checkmark / verified status")
    profile_image_url: Optional[str] = Field(default=None, description="Profile picture URL")
    location: Optional[str] = Field(default=None, description="Self-reported location")
    website: Optional[str] = Field(default=None, description="Profile website link")
    joined_at: Optional[str] = Field(default=None, description="Account creation date string")
    keyword_match_score: float = Field(default=0.0, ge=0.0, le=100.0, description="RapidFuzz score vs target keywords")
    source: XExtractionSource = Field(default="dom_selectolax", description="Extraction channel")
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("handle", mode="before")
    @classmethod
    def normalize_handle(cls, v: str) -> str:
        return (v or "").lstrip("@").strip().lower()

    @field_validator("profile_url", mode="before")
    @classmethod
    def clean_profile_url(cls, v: str) -> str:
        try:
            return canonicalize_x_profile_url(v)
        except ValueError:
            return v.strip()

    @model_validator(mode="after")
    def sync_handle_from_url(self) -> "XProfile":
        """Derive handle from profile_url when user_id is a placeholder."""
        derived = extract_handle_from_x_url(self.profile_url)
        if derived and not self.handle:
            self.handle = derived
        return self


class Tweet(BaseModel):
    """Normalized X/Twitter tweet record. Discovery/scoring object only — no post/like/reply execution."""

    tweet_id: str = Field(min_length=1, description="Numeric tweet/status ID string")
    tweet_url: str = Field(description="Canonical https://x.com/{handle}/status/{id} URL")
    author_handle: str = Field(min_length=1, description="@handle of the author")
    author_id: Optional[str] = Field(default=None, description="Linked XProfile.user_id when resolvable")
    author_type: XAuthorType = Field(default="person")
    text: Optional[str] = Field(default=None, description="Full tweet text")
    hashtags: List[str] = Field(default_factory=list, description="Hashtags parsed from tweet text")
    posted_at: Optional[str] = Field(default=None, description="Post timestamp or relative string (e.g. '3h')")
    like_count: Optional[int] = Field(default=None, ge=0)
    retweet_count: Optional[int] = Field(default=None, ge=0)
    reply_count: Optional[int] = Field(default=None, ge=0)
    quote_count: Optional[int] = Field(default=None, ge=0)
    bookmark_count: Optional[int] = Field(default=None, ge=0)
    is_retweet: bool = Field(default=False, description="True if this is a retweet rather than original content")
    is_reply: bool = Field(default=False, description="True if this is a reply to another tweet")
    reply_to_handle: Optional[str] = Field(default=None, description="Handle of account this replies to")
    topic_match_score: float = Field(default=0.0, ge=0.0, le=100.0, description="RapidFuzz match vs target topics")
    author_match_score: float = Field(default=0.0, ge=0.0, le=100.0, description="RapidFuzz match vs target profiles")
    source: XExtractionSource = Field(default="dom_selectolax")
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("author_handle", mode="before")
    @classmethod
    def normalize_author_handle(cls, v: str) -> str:
        return (v or "").lstrip("@").strip().lower()

    @field_validator("tweet_url", mode="before")
    @classmethod
    def clean_tweet_url(cls, v: str) -> str:
        try:
            return canonicalize_tweet_url(v)
        except ValueError:
            return v.strip()

    @model_validator(mode="after")
    def sync_tweet_id_from_url(self) -> "Tweet":
        extracted = extract_tweet_id(self.tweet_url)
        if extracted:
            self.tweet_id = extracted
        return self


class XDMMessage(BaseModel):
    """Single message within an X DM conversation."""

    sender_handle: str = Field(min_length=1, description="@handle of the sender")
    text: str = Field(default="", description="Message body text")
    sent_at: Optional[str] = Field(default=None, description="Send timestamp or relative string")


class XDMThread(BaseModel):
    """Normalized X DM conversation thread. Read-only discovery — no send execution."""

    conversation_id: str = Field(min_length=1, description="X conversation ID")
    participant_handle: str = Field(min_length=1, description="@handle of the other participant")
    participant_id: Optional[str] = Field(default=None, description="Linked XProfile.user_id when resolvable")
    participant_url: Optional[str] = Field(default=None, description="Participant's profile URL")
    messages: List[XDMMessage] = Field(default_factory=list, description="Messages loaded in this thread")
    unread_count: int = Field(default=0, ge=0)
    last_message_at: Optional[str] = Field(default=None)
    source: XExtractionSource = Field(default="dom_selectolax")
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("participant_handle", mode="before")
    @classmethod
    def normalize_participant_handle(cls, v: str) -> str:
        return (v or "").lstrip("@").strip().lower()

    @field_validator("participant_url", mode="before")
    @classmethod
    def clean_participant_url(cls, v: Optional[str]) -> Optional[str]:
        if not v:
            return v
        try:
            return canonicalize_x_profile_url(v)
        except ValueError:
            return v.strip()


class XSearchCluster(BaseModel):
    """Encapsulates one search execution and its returned profiles."""

    query: str
    total_results_count: int = 0
    profiles: List[XProfile] = Field(default_factory=list)


class XEngagementAction(BaseModel):
    """
    A rubric-scored, drafted X engagement action awaiting human review.
    status never reaches 'executed' via this codebase — publish/reply/like/repost/message
    stays 100% human-gated, performed by the user in their own browser session.
    Mirrors linkedin-scout's engagement policy exactly.
    """

    action_id: str = Field(min_length=1, description="Stable ID for this draft (e.g. hash of target + action_type)")
    target_type: Literal["tweet", "dm"] = Field(description="Object type this action targets")
    target_id: str = Field(min_length=1, description="Tweet.tweet_id or XDMThread.conversation_id")
    target_url: Optional[str] = Field(default=None, description="Canonical URL for human execution reference")
    action_type: XEngagementActionType = Field(description="like, reply, repost, quote, or message")
    draft_content: Optional[str] = Field(default=None, description="Drafted reply/quote/message text for human review")
    rubric_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Composite rubric score driving prioritization")
    rationale: Optional[str] = Field(default=None, description="Human-readable reason this action was suggested")
    status: XActionStatus = Field(default="drafted", description="drafted → approved/rejected; never auto-executed")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: Optional[datetime] = Field(default=None)
