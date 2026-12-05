---
name: scout
description: Unified /scout dispatcher — routes social intelligence work to the appropriate platform skill. Use /scout linkedin for LinkedIn network discovery and /scout twitter for X/Twitter profile and tweet intelligence. Both platforms use the capt-chrome-agent substrate and named persistent Chrome profiles.
---

# `/scout` — Social Intelligence Dispatcher

Routes `/scout {platform} {command}` to the correct platform-specific skill. No shared code between platforms — each skill uses its own CDP interceptor, schemas, and DuckDB tables.

---

## Platform Routing

| Invocation | Skill | CLI entrypoint |
|---|---|---|
| `scout linkedin <command>` | `linkedin-scout` | `python3 ~/.agents/skills/linkedin-scout/scripts/cli.py <command>` |
| `scout twitter <command>` | `twitter-scout` | `python3 ~/.agents/skills/twitter-scout/scripts/cli.py <command>` |

### Aliases (add to shell profile)

```bash
alias scout-linkedin="python3 ~/.agents/skills/linkedin-scout/scripts/cli.py"
alias scout-twitter="python3 ~/.agents/skills/twitter-scout/scripts/cli.py"
```

---

## Auth Setup (One Time Per Platform)

```bash
# LinkedIn
python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup linkedin \
  --url "https://www.linkedin.com/login" \
  --check "feed"

# X / Twitter
python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup twitter \
  --url "https://x.com/login" \
  --check "home"

# Verify both profiles are active
python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py list
```

---

## Cross-Platform Workflow Pattern

Find a target contact on LinkedIn, then check their X activity:

```bash
# 1. Discover on LinkedIn
scout-linkedin inspect gary-tyr --all

# 2. Find their X handle (usually in profile bio or website field)
# 3. Check their X feed
scout-twitter inspect --handle garytyr --tweets

# 4. Draft a relevant reply for human review
scout-twitter queue-engagement \
  --target-type tweet \
  --target-id <tweet_id> \
  --action-type reply \
  --draft-content "Interesting take on FDE staffing..." \
  --rubric-score 82.0
```

---

## Substrate

Both platforms share:
- **Chrome profiles**: `~/.config/chrome-agent/profiles/{linkedin,twitter}/`
- **DuckDB**: `~/.config/chrome-agent/job_search_network.duckdb`
  - LinkedIn tables: `contacts`, `jobs`, `companies`, `posts`, `dm_threads`, `engagement_actions`, `outreach_records`
  - X tables: `x_profiles`, `x_tweets`, `x_dm_threads`, `x_engagement_actions`
- **CDP substrate**: `capt-chrome-agent` (`profile_manager.py`)

---

## Engagement Policy

Both platforms are **draft-only, never execute**. No command in either skill posts, likes, comments, reposts, or sends a message. All engagement actions are saved as `status="drafted"` for human review and manual execution in the user's own browser.

---

## Platform-Specific Docs

- **LinkedIn**: [`linkedin-scout`](../linkedin-scout/SKILL.md)
- **X/Twitter**: [`twitter-scout`](../twitter-scout/SKILL.md)
