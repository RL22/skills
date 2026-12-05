---
name: scout
description: Universal social intelligence and network discovery router for LinkedIn, X/Twitter, YouTube, Instagram, GitHub, and Reddit. Use when the user runs /scout or scout, researches profiles/channels, inspects social feeds, or queues draft-only engagement.
argument-hint: "<platform> <action> [target/query/flags]"
metadata:
  author: "Rodney L. Lewis"
  version: "2.0.0"
  standard: "agents-v1"
---

# `/scout` — Universal Social Intelligence Router

Routes social network discovery, profile inspection, feed analysis, and draft-only engagement across 6 platforms.

## Router Syntax

```bash
/scout <platform> <action> [target/query/flags]
```

- **`$0` Platform**: `linkedin`, `twitter` (or `x`), `youtube`, `instagram`, `github`, `reddit`
- **`$1` Action**: `inspect`, `search`, `feed`, `draft`, `setup`, `list`
- **`$2...` Inputs**: Handle, URL, keyword query, or flags

When `$0` is omitted, `help`, or `status`, inspect environment and profile readiness:
```bash
python3 ~/.agents/skills/scout/scripts/scout_profile_status.py
```

## Platform References

Read the corresponding reference before executing platform-specific tasks:
- **LinkedIn**: [linkedin.md](references/linkedin.md) — Voyager GraphQL & DOM profile/job intel
- **X/Twitter**: [twitter.md](references/twitter.md) — QueryId interception, tweet threads, RapidFuzz
- **YouTube**: [youtube.md](references/youtube.md) — Innertube metadata, transcripts & channel metrics
- **Instagram**: [instagram.md](references/instagram.md) — Mobile CDP emulation, creator posts & reels
- **GitHub**: [github.md](references/github.md) — `gh api` repos, contributor commit graphs, stargazers
- **Reddit**: [reddit.md](references/reddit.md) — JSON endpoints, subreddit sentiment, thread search

## Shared Tooling & Safety Policy

1. **Strictly Draft-Only**: Automated posting, liking, following, or DM sending is forbidden.
2. **Draft Queue**: All staged interactions must be routed through `scripts/engagement_queue.py`:
   ```bash
   python3 ~/.agents/skills/scout/scripts/engagement_queue.py list
   python3 ~/.agents/skills/scout/scripts/engagement_queue.py add --platform <p> --target-type <type> --target-id <id> --action-type <action> --draft "<text>"
   ```
3. **Session Management**: Authenticate Chrome sessions via:
   ```bash
   python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup <platform>
   ```
4. **Bounded Ingestion**: Feeds and search lists must default to <= 10 items to prevent context overflow.
