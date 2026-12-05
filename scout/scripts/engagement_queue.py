#!/usr/bin/env python3
"""
engagement_queue.py - Multi-Platform Draft-Only Social Engagement Queue.

Unified CLI for managing drafted replies, comments, connection notes, and messages
across LinkedIn, X/Twitter, YouTube, Instagram, GitHub, and Reddit.

Strict Safety Policy:
Automated posting, commenting, liking, and DM sending is strictly forbidden.
All actions are persisted with status='drafted' for human review and manual execution.
"""

import argparse
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import duckdb
except ImportError:
    print("Error: duckdb is required. Install via pip install duckdb", file=sys.stderr)
    sys.exit(1)

DEFAULT_DB_PATH = Path.home() / ".config" / "chrome-agent" / "job_search_network.duckdb"
ALT_DB_PATH = Path.home() / ".config" / "chrome-agent" / "social_intel.duckdb"
VALID_PLATFORMS = {"linkedin", "twitter", "x", "youtube", "instagram", "github", "reddit"}


def get_db_path(custom_path: Optional[str] = None) -> Path:
    """Resolve the DuckDB database path."""
    if custom_path:
        return Path(custom_path).expanduser().resolve()
    env_path = os.environ.get("SCOUT_DB_PATH")
    if env_path:
        return Path(env_path).expanduser().resolve()
    if DEFAULT_DB_PATH.exists():
        return DEFAULT_DB_PATH
    if ALT_DB_PATH.exists():
        return ALT_DB_PATH
    # Default to standard location
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return DEFAULT_DB_PATH


def init_database(con: duckdb.DuckDBPyConnection) -> None:
    """Ensure the unified engagement_actions schema exists and is migration-ready."""
    con.execute("""
        CREATE TABLE IF NOT EXISTS engagement_actions (
            action_id VARCHAR PRIMARY KEY,
            platform VARCHAR DEFAULT 'linkedin',
            target_type VARCHAR NOT NULL,
            target_id VARCHAR NOT NULL,
            target_url VARCHAR,
            action_type VARCHAR NOT NULL,
            reaction_type VARCHAR,
            draft_content VARCHAR,
            rubric_score DOUBLE DEFAULT 0.0,
            rationale VARCHAR,
            status VARCHAR DEFAULT 'drafted',
            created_at TIMESTAMP,
            updated_at TIMESTAMP
        )
    """)
    # Add platform column if table predates multi-platform support
    con.execute("ALTER TABLE engagement_actions ADD COLUMN IF NOT EXISTS platform VARCHAR DEFAULT 'linkedin'")
    con.execute("UPDATE engagement_actions SET platform = 'linkedin' WHERE platform IS NULL")
    con.execute("CREATE INDEX IF NOT EXISTS idx_engagement_status ON engagement_actions(status)")
    con.execute("CREATE INDEX IF NOT EXISTS idx_engagement_platform ON engagement_actions(platform)")


def normalize_platform(name: str) -> str:
    """Standardize platform identifiers (e.g. x -> twitter)."""
    p = name.strip().lower()
    if p == "x":
        return "twitter"
    return p


def list_drafts(
    con: duckdb.DuckDBPyConnection,
    platform: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    """Query engagement queue actions matching filter criteria."""
    clauses = []
    params: List[Any] = []

    if platform:
        norm = normalize_platform(platform)
        clauses.append("platform = ?")
        params.append(norm)

    if status and status.lower() != "all":
        clauses.append("status = ?")
        params.append(status.lower())

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"""
        SELECT action_id, platform, target_type, target_id, target_url, action_type,
               reaction_type, draft_content, rubric_score, rationale, status,
               created_at, updated_at
        FROM engagement_actions
        {where_sql}
        ORDER BY rubric_score DESC, created_at DESC
        LIMIT ?
    """
    params.append(limit)

    rows = con.execute(query, params).fetchall()
    results = []
    for r in rows:
        results.append({
            "action_id": r[0],
            "platform": r[1] or "linkedin",
            "target_type": r[2],
            "target_id": r[3],
            "target_url": r[4],
            "action_type": r[5],
            "reaction_type": r[6],
            "draft_content": r[7],
            "rubric_score": float(r[8] or 0.0),
            "rationale": r[9],
            "status": r[10] or "drafted",
            "created_at": r[11].isoformat() if r[11] else None,
            "updated_at": r[12].isoformat() if r[12] else None,
        })
    return results


def show_draft(con: duckdb.DuckDBPyConnection, action_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve full details for a single draft action."""
    row = con.execute(
        """
        SELECT action_id, platform, target_type, target_id, target_url, action_type,
               reaction_type, draft_content, rubric_score, rationale, status,
               created_at, updated_at
        FROM engagement_actions
        WHERE action_id = ?
        """,
        [action_id],
    ).fetchone()

    if not row:
        return None

    return {
        "action_id": row[0],
        "platform": row[1] or "linkedin",
        "target_type": row[2],
        "target_id": row[3],
        "target_url": row[4],
        "action_type": row[5],
        "reaction_type": row[6],
        "draft_content": row[7],
        "rubric_score": float(row[8] or 0.0),
        "rationale": row[9],
        "status": row[10] or "drafted",
        "created_at": row[11].isoformat() if row[11] else None,
        "updated_at": row[12].isoformat() if row[12] else None,
    }


def add_draft(
    con: duckdb.DuckDBPyConnection,
    platform: str,
    target_type: str,
    target_id: str,
    action_type: str,
    draft_content: str,
    target_url: Optional[str] = None,
    reaction_type: Optional[str] = None,
    rubric_score: float = 0.0,
    rationale: Optional[str] = None,
) -> str:
    """Insert a new draft action into the queue. Strictly enforces status='drafted'."""
    action_id = uuid.uuid4().hex[:16]
    now = datetime.now(timezone.utc)
    norm_platform = normalize_platform(platform)

    con.execute(
        """
        INSERT INTO engagement_actions (
            action_id, platform, target_type, target_id, target_url, action_type,
            reaction_type, draft_content, rubric_score, rationale, status,
            created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'drafted', ?, ?)
        """,
        [
            action_id,
            norm_platform,
            target_type,
            target_id,
            target_url,
            action_type,
            reaction_type,
            draft_content,
            rubric_score,
            rationale,
            now,
            now,
        ],
    )
    return action_id


def update_status(
    con: duckdb.DuckDBPyConnection,
    action_id: str,
    new_status: str,
) -> bool:
    """Update status of an action (e.g. approved, rejected, archived)."""
    now = datetime.now(timezone.utc)
    res = con.execute(
        """
        UPDATE engagement_actions
        SET status = ?, updated_at = ?
        WHERE action_id = ?
        """,
        [new_status.lower(), now, action_id],
    )
    return con.execute(
        "SELECT COUNT(*) FROM engagement_actions WHERE action_id = ? AND status = ?",
        [action_id, new_status.lower()],
    ).fetchone()[0] > 0


def get_queue_stats(con: duckdb.DuckDBPyConnection) -> List[Dict[str, Any]]:
    """Compute summary metrics of queue items by platform and status."""
    rows = con.execute("""
        SELECT platform, status, COUNT(*) as count, AVG(rubric_score) as avg_score
        FROM engagement_actions
        GROUP BY platform, status
        ORDER BY platform, status
    """).fetchall()

    return [
        {
            "platform": r[0] or "linkedin",
            "status": r[1] or "drafted",
            "count": r[2],
            "avg_score": round(float(r[3] or 0.0), 1),
        }
        for r in rows
    ]


def format_table(drafts: List[Dict[str, Any]]) -> str:
    """Format list of drafts as an ANSI terminal table."""
    if not drafts:
        return "No engagement items found matching criteria."

    lines = []
    header = f"{'Action ID':<18} {'Platform':<10} {'Type':<8} {'Action':<10} {'Score':<6} {'Status':<10} {'Draft Snippet'}"
    lines.append(header)
    lines.append("-" * 88)
    for d in drafts:
        snippet = (d["draft_content"] or "").replace("\n", " ").strip()
        if len(snippet) > 32:
            snippet = snippet[:29] + "..."
        lines.append(
            f"{d['action_id']:<18} {d['platform']:<10} {d['target_type']:<8} "
            f"{d['action_type']:<10} {d['rubric_score']:>5.1f}  {d['status']:<10} {snippet}"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Unified Draft-Only Social Engagement Queue for scout."
    )
    parser.add_argument("--db", type=str, help="Path to DuckDB database file")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # list
    p_list = subparsers.add_parser("list", help="List staged engagement items")
    p_list.add_argument("-p", "--platform", choices=list(VALID_PLATFORMS), help="Filter by platform")
    p_list.add_argument("-s", "--status", default="all", help="Filter by status (drafted, approved, rejected, all)")
    p_list.add_argument("-n", "--limit", type=int, default=20, help="Max items to return (default: 20)")
    p_list.add_argument("--json", action="store_true", help="Output raw JSON")

    # show
    p_show = subparsers.add_parser("show", help="Display full details and content of a draft")
    p_show.add_argument("action_id", help="Action ID to inspect")
    p_show.add_argument("--json", action="store_true", help="Output raw JSON")

    # add
    p_add = subparsers.add_parser("add", help="Queue a new draft-only engagement item")
    p_add.add_argument("-p", "--platform", required=True, choices=list(VALID_PLATFORMS), help="Target platform")
    p_add.add_argument("-t", "--target-type", required=True, help="Target entity type (post, tweet, video, repo, comment, dm)")
    p_add.add_argument("-i", "--target-id", required=True, help="Target ID (entity ID, post ID, username, or URL)")
    p_add.add_argument("-u", "--target-url", help="Direct URL to target")
    p_add.add_argument("-a", "--action-type", required=True, help="Action type (reply, comment, message, reaction, note)")
    p_add.add_argument("-r", "--reaction-type", help="Reaction type if applicable (LIKE, CELEBRATE, LOVE)")
    p_add.add_argument("-d", "--draft", "--draft-content", dest="draft", required=True, help="Staged draft content")
    p_add.add_argument("--score", "--rubric-score", dest="score", type=float, default=0.0, help="Evaluation or relevance score (0-100)")
    p_add.add_argument("--rationale", help="Strategic context or rationale for drafting")
    p_add.add_argument("--json", action="store_true", help="Output raw JSON with created action_id")

    # status-update
    p_stat = subparsers.add_parser("status-update", help="Update draft status (approved, rejected, archived)")
    p_stat.add_argument("action_id", help="Action ID to update")
    p_stat.add_argument("-s", "--status", required=True, help="New status value")

    # stats
    p_stats = subparsers.add_parser("stats", help="Show queue distribution statistics")
    p_stats.add_argument("--json", action="store_true", help="Output raw JSON")

    args = parser.parse_args()

    db_path = get_db_path(args.db)
    con = duckdb.connect(str(db_path))
    init_database(con)

    try:
        if args.command == "list":
            drafts = list_drafts(con, platform=args.platform, status=args.status, limit=args.limit)
            if args.json:
                print(json.dumps(drafts, indent=2))
            else:
                print(f"\n[ Scout Engagement Queue ({len(drafts)} items) | Database: {db_path} ]")
                print(format_table(drafts))
                print()

        elif args.command == "show":
            draft = show_draft(con, args.action_id)
            if not draft:
                print(f"Error: Action '{args.action_id}' not found.", file=sys.stderr)
                sys.exit(1)
            if args.json:
                print(json.dumps(draft, indent=2))
            else:
                print("\n" + "=" * 70)
                print(f"  SCOUT ENGAGEMENT DRAFT: {draft['action_id']}")
                print("=" * 70)
                print(f"  Platform     : {draft['platform'].upper()}")
                print(f"  Target Type  : {draft['target_type']}")
                print(f"  Target ID    : {draft['target_id']}")
                if draft['target_url']:
                    print(f"  Target URL   : {draft['target_url']}")
                print(f"  Action Type  : {draft['action_type']}")
                if draft['reaction_type']:
                    print(f"  Reaction     : {draft['reaction_type']}")
                print(f"  Score        : {draft['rubric_score']:.1f}")
                print(f"  Status       : {draft['status']}")
                print(f"  Created At   : {draft['created_at']}")
                if draft['rationale']:
                    print(f"  Rationale    : {draft['rationale']}")
                print("-" * 70)
                print("  [ DRAFT CONTENT FOR HUMAN REVIEW (NEVER POSTS LIVE) ]")
                print("-" * 70)
                print(draft['draft_content'])
                print("=" * 70 + "\n")

        elif args.command == "add":
            action_id = add_draft(
                con=con,
                platform=args.platform,
                target_type=args.target_type,
                target_id=args.target_id,
                action_type=args.action_type,
                draft_content=args.draft,
                target_url=args.target_url,
                reaction_type=args.reaction_type,
                rubric_score=args.score,
                rationale=args.rationale,
            )
            if args.json:
                print(json.dumps({"success": True, "action_id": action_id, "status": "drafted"}))
            else:
                print(f"✓ Staged engagement draft '{action_id}' ({args.platform.lower()}:{args.action_type}). Status: 'drafted'.")

        elif args.command == "status-update":
            ok = update_status(con, args.action_id, args.status)
            if ok:
                print(f"✓ Action '{args.action_id}' status updated to '{args.status.lower()}'.")
            else:
                print(f"Error: Could not update action '{args.action_id}'.", file=sys.stderr)
                sys.exit(1)

        elif args.command == "stats":
            stats = get_queue_stats(con)
            if args.json:
                print(json.dumps(stats, indent=2))
            else:
                print("\n[ Scout Queue Breakdown ]")
                print(f"{'Platform':<12} {'Status':<12} {'Count':<8} {'Avg Score'}")
                print("-" * 44)
                for s in stats:
                    print(f"{s['platform']:<12} {s['status']:<12} {s['count']:<8} {s['avg_score']:>5.1f}")
                print()

    finally:
        con.close()


if __name__ == "__main__":
    main()
