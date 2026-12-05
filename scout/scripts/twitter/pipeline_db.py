"""
pipeline_db.py — Additive DuckDB storage for twitter-scout.
Opens the shared ~/.config/chrome-agent/job_search_network.duckdb and
runs CREATE TABLE IF NOT EXISTS for four new X-namespaced tables.
Existing linkedin-scout tables (contacts, jobs, companies, posts,
dm_threads, engagement_actions, outreach_records) are never touched.
Complies with mps-writing-for-agents (tight, typed, single source of truth).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import List, Optional

import duckdb

import sys
_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if _CURRENT_DIR not in sys.path:
    sys.path.insert(0, _CURRENT_DIR)

try:
    from schemas import (
        XProfile, Tweet, XDMThread, XDMMessage, XEngagementAction,
        XActionStatus, XExtractionSource,
    )
except ImportError:
    from .schemas import (  # type: ignore[no-redef]
        XProfile, Tweet, XDMThread, XDMMessage, XEngagementAction,
        XActionStatus, XExtractionSource,
    )

DEFAULT_DB_PATH = os.path.expanduser("~/.config/chrome-agent/job_search_network.duckdb")

# ---------------------------------------------------------------------------
# DDL — additive, never modifies existing tables
# ---------------------------------------------------------------------------

_SCHEMA_X_PROFILES = """
CREATE TABLE IF NOT EXISTS x_profiles (
    user_id         VARCHAR PRIMARY KEY,
    handle          VARCHAR NOT NULL,
    display_name    VARCHAR,
    bio             VARCHAR,
    profile_url     VARCHAR,
    follower_count  INTEGER,
    following_count INTEGER,
    tweet_count     INTEGER,
    verified        BOOLEAN DEFAULT false,
    profile_image_url VARCHAR,
    location        VARCHAR,
    website         VARCHAR,
    joined_at       VARCHAR,
    keyword_match_score DOUBLE DEFAULT 0.0,
    source          VARCHAR,
    discovered_at   TIMESTAMP,
    updated_at      TIMESTAMP
);
"""

_SCHEMA_X_TWEETS = """
CREATE TABLE IF NOT EXISTS x_tweets (
    tweet_id         VARCHAR PRIMARY KEY,
    tweet_url        VARCHAR,
    author_handle    VARCHAR NOT NULL,
    author_id        VARCHAR,
    author_type      VARCHAR DEFAULT 'person',
    text             VARCHAR,
    hashtags         VARCHAR,
    posted_at        VARCHAR,
    like_count       INTEGER,
    retweet_count    INTEGER,
    reply_count      INTEGER,
    quote_count      INTEGER,
    bookmark_count   INTEGER,
    is_retweet       BOOLEAN DEFAULT false,
    is_reply         BOOLEAN DEFAULT false,
    reply_to_handle  VARCHAR,
    topic_match_score  DOUBLE DEFAULT 0.0,
    author_match_score DOUBLE DEFAULT 0.0,
    source           VARCHAR,
    discovered_at    TIMESTAMP,
    updated_at       TIMESTAMP
);
"""

_SCHEMA_X_DM_THREADS = """
CREATE TABLE IF NOT EXISTS x_dm_threads (
    conversation_id   VARCHAR PRIMARY KEY,
    participant_handle VARCHAR NOT NULL,
    participant_id    VARCHAR,
    participant_url   VARCHAR,
    messages          VARCHAR,
    unread_count      INTEGER DEFAULT 0,
    last_message_at   VARCHAR,
    source            VARCHAR,
    discovered_at     TIMESTAMP,
    updated_at        TIMESTAMP
);
"""

_SCHEMA_X_ENGAGEMENT_ACTIONS = """
CREATE TABLE IF NOT EXISTS x_engagement_actions (
    action_id      VARCHAR PRIMARY KEY,
    target_type    VARCHAR NOT NULL,
    target_id      VARCHAR NOT NULL,
    target_url     VARCHAR,
    action_type    VARCHAR NOT NULL,
    draft_content  VARCHAR,
    rubric_score   DOUBLE DEFAULT 0.0,
    rationale      VARCHAR,
    status         VARCHAR DEFAULT 'drafted',
    created_at     TIMESTAMP,
    updated_at     TIMESTAMP
);
"""

_INDICES = """
CREATE INDEX IF NOT EXISTS idx_x_profiles_handle        ON x_profiles(handle);
CREATE INDEX IF NOT EXISTS idx_x_profiles_keyword_score ON x_profiles(keyword_match_score);
CREATE INDEX IF NOT EXISTS idx_x_tweets_author_handle   ON x_tweets(author_handle);
CREATE INDEX IF NOT EXISTS idx_x_tweets_topic_score     ON x_tweets(topic_match_score);
CREATE INDEX IF NOT EXISTS idx_x_dm_threads_participant ON x_dm_threads(participant_handle);
CREATE INDEX IF NOT EXISTS idx_x_engagement_status      ON x_engagement_actions(status);
"""


class TwitterDB:
    """Thin DuckDB wrapper for twitter-scout persistence."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)

    def init_schema(self) -> None:
        """Run all CREATE TABLE IF NOT EXISTS and index DDL. Idempotent."""
        for ddl in (
            _SCHEMA_X_PROFILES,
            _SCHEMA_X_TWEETS,
            _SCHEMA_X_DM_THREADS,
            _SCHEMA_X_ENGAGEMENT_ACTIONS,
            _INDICES,
        ):
            self.conn.execute(ddl)

    # ------------------------------------------------------------------
    # x_profiles
    # ------------------------------------------------------------------

    def upsert_profile(self, profile: XProfile) -> None:
        now = datetime.now(timezone.utc)
        self.conn.execute(
            """
            INSERT INTO x_profiles (
                user_id, handle, display_name, bio, profile_url,
                follower_count, following_count, tweet_count, verified,
                profile_image_url, location, website, joined_at,
                keyword_match_score, source, discovered_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (user_id) DO UPDATE SET
                handle              = excluded.handle,
                display_name        = excluded.display_name,
                bio                 = excluded.bio,
                profile_url         = excluded.profile_url,
                follower_count      = excluded.follower_count,
                following_count     = excluded.following_count,
                tweet_count         = excluded.tweet_count,
                verified            = excluded.verified,
                profile_image_url   = excluded.profile_image_url,
                location            = excluded.location,
                website             = excluded.website,
                joined_at           = excluded.joined_at,
                keyword_match_score = excluded.keyword_match_score,
                source              = excluded.source,
                updated_at          = excluded.updated_at
            """,
            [
                profile.user_id, profile.handle, profile.display_name,
                profile.bio, profile.profile_url, profile.follower_count,
                profile.following_count, profile.tweet_count, profile.verified,
                profile.profile_image_url, profile.location, profile.website,
                profile.joined_at, profile.keyword_match_score,
                profile.source, profile.discovered_at, now,
            ],
        )

    def upsert_profiles(self, profiles: List[XProfile]) -> int:
        for p in profiles:
            self.upsert_profile(p)
        return len(profiles)

    def get_profile(self, handle: str) -> Optional[dict]:
        row = self.conn.execute(
            "SELECT * FROM x_profiles WHERE handle = ? LIMIT 1",
            [handle.lower().lstrip("@")],
        ).fetchone()
        if not row:
            return None
        cols = [d[0] for d in self.conn.description]
        return dict(zip(cols, row))

    def list_profiles(
        self,
        keyword: Optional[str] = None,
        min_score: float = 0.0,
        limit: int = 20,
    ) -> List[dict]:
        where_clauses = ["keyword_match_score >= ?"]
        params: list = [min_score]
        if keyword:
            where_clauses.append("(handle LIKE ? OR display_name LIKE ? OR bio LIKE ?)")
            kw = f"%{keyword}%"
            params.extend([kw, kw, kw])
        where = " AND ".join(where_clauses)
        rows = self.conn.execute(
            f"SELECT * FROM x_profiles WHERE {where} ORDER BY keyword_match_score DESC LIMIT ?",
            params + [limit],
        ).fetchall()
        cols = [d[0] for d in self.conn.description]
        return [dict(zip(cols, r)) for r in rows]

    # ------------------------------------------------------------------
    # x_tweets
    # ------------------------------------------------------------------

    def upsert_tweet(self, tweet: Tweet) -> None:
        now = datetime.now(timezone.utc)
        self.conn.execute(
            """
            INSERT INTO x_tweets (
                tweet_id, tweet_url, author_handle, author_id, author_type,
                text, hashtags, posted_at,
                like_count, retweet_count, reply_count, quote_count, bookmark_count,
                is_retweet, is_reply, reply_to_handle,
                topic_match_score, author_match_score,
                source, discovered_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (tweet_id) DO UPDATE SET
                like_count          = excluded.like_count,
                retweet_count       = excluded.retweet_count,
                reply_count         = excluded.reply_count,
                quote_count         = excluded.quote_count,
                bookmark_count      = excluded.bookmark_count,
                topic_match_score   = excluded.topic_match_score,
                author_match_score  = excluded.author_match_score,
                updated_at          = excluded.updated_at
            """,
            [
                tweet.tweet_id, tweet.tweet_url, tweet.author_handle,
                tweet.author_id, tweet.author_type, tweet.text,
                json.dumps(tweet.hashtags), tweet.posted_at,
                tweet.like_count, tweet.retweet_count, tweet.reply_count,
                tweet.quote_count, tweet.bookmark_count,
                tweet.is_retweet, tweet.is_reply, tweet.reply_to_handle,
                tweet.topic_match_score, tweet.author_match_score,
                tweet.source, tweet.discovered_at, now,
            ],
        )

    def upsert_tweets(self, tweets: List[Tweet]) -> int:
        for t in tweets:
            self.upsert_tweet(t)
        return len(tweets)

    def list_tweets(
        self,
        author: Optional[str] = None,
        min_score: float = 0.0,
        limit: int = 20,
    ) -> List[dict]:
        where_clauses = ["topic_match_score >= ?"]
        params: list = [min_score]
        if author:
            where_clauses.append("author_handle = ?")
            params.append(author.lower().lstrip("@"))
        where = " AND ".join(where_clauses)
        rows = self.conn.execute(
            f"SELECT * FROM x_tweets WHERE {where} ORDER BY topic_match_score DESC, like_count DESC LIMIT ?",
            params + [limit],
        ).fetchall()
        cols = [d[0] for d in self.conn.description]
        return [dict(zip(cols, r)) for r in rows]

    # ------------------------------------------------------------------
    # x_dm_threads
    # ------------------------------------------------------------------

    def upsert_thread(self, thread: XDMThread) -> None:
        now = datetime.now(timezone.utc)
        self.conn.execute(
            """
            INSERT INTO x_dm_threads (
                conversation_id, participant_handle, participant_id,
                participant_url, messages, unread_count, last_message_at,
                source, discovered_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (conversation_id) DO UPDATE SET
                messages        = excluded.messages,
                unread_count    = excluded.unread_count,
                last_message_at = excluded.last_message_at,
                updated_at      = excluded.updated_at
            """,
            [
                thread.conversation_id, thread.participant_handle,
                thread.participant_id, thread.participant_url,
                json.dumps([m.model_dump() for m in thread.messages]),
                thread.unread_count, thread.last_message_at,
                thread.source, thread.discovered_at, now,
            ],
        )

    def list_threads(
        self, participant: Optional[str] = None, limit: int = 20
    ) -> List[dict]:
        where_clauses: list[str] = []
        params: list = []
        if participant:
            where_clauses.append("participant_handle LIKE ?")
            params.append(f"%{participant.lower().lstrip('@')}%")
        where = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        rows = self.conn.execute(
            f"SELECT * FROM x_dm_threads {where} ORDER BY last_message_at DESC LIMIT ?",
            params + [limit],
        ).fetchall()
        cols = [d[0] for d in self.conn.description]
        return [dict(zip(cols, r)) for r in rows]

    # ------------------------------------------------------------------
    # x_engagement_actions
    # ------------------------------------------------------------------

    def upsert_engagement(self, action: XEngagementAction) -> None:
        now = datetime.now(timezone.utc)
        self.conn.execute(
            """
            INSERT INTO x_engagement_actions (
                action_id, target_type, target_id, target_url,
                action_type, draft_content, rubric_score, rationale,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (action_id) DO UPDATE SET
                status       = excluded.status,
                draft_content = excluded.draft_content,
                rubric_score = excluded.rubric_score,
                rationale    = excluded.rationale,
                updated_at   = excluded.updated_at
            """,
            [
                action.action_id, action.target_type, action.target_id,
                action.target_url, action.action_type, action.draft_content,
                action.rubric_score, action.rationale, action.status,
                action.created_at, now,
            ],
        )

    def list_engagement(
        self,
        status: Optional[str] = None,
        min_score: float = 0.0,
        limit: int = 20,
    ) -> List[dict]:
        where_clauses = ["rubric_score >= ?"]
        params: list = [min_score]
        if status:
            where_clauses.append("status = ?")
            params.append(status)
        where = " AND ".join(where_clauses)
        rows = self.conn.execute(
            f"SELECT * FROM x_engagement_actions WHERE {where} ORDER BY rubric_score DESC LIMIT ?",
            params + [limit],
        ).fetchall()
        cols = [d[0] for d in self.conn.description]
        return [dict(zip(cols, r)) for r in rows]

    def update_engagement_status(self, action_id: str, status: XActionStatus) -> bool:
        assert status != "executed", "twitter-scout never auto-executes engagement actions"
        result = self.conn.execute(
            "UPDATE x_engagement_actions SET status = ?, updated_at = ? WHERE action_id = ?",
            [status, datetime.now(timezone.utc), action_id],
        )
        return result.rowcount > 0

    def close(self) -> None:
        self.conn.close()
