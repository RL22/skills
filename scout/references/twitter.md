# Twitter / X Reference Recipes (`scout twitter`)

Deterministic execution recipes for X/Twitter profile intelligence, tweet activity monitoring, keyword search, and engagement reply drafting.

Integrates with `twitter-scout` (`~/.agents/skills/scout/scripts/twitter/cli.py`) and uses the persistent Chrome profile `~/.config/chrome-agent/profiles/twitter`.

---

## 1. Quick Command Reference

| Action | Router Invocation | CLI Command |
|---|---|---|
| **Inspect Profile** | `/scout twitter inspect <handle>` | `python3 ~/.agents/skills/scout/scripts/twitter/cli.py inspect <handle> --tweets` |
| **User Tweets** | `/scout twitter tweets <handle>` | `python3 ~/.agents/skills/scout/scripts/twitter/cli.py discover-feed --person "<handle>" --limit 10` |
| **Search People** | `/scout twitter search <query>` | `python3 ~/.agents/skills/scout/scripts/twitter/cli.py search --query "<query>" --limit 10` |
| **Draft Reply** | `/scout twitter draft-reply <tweet_id> "reply"` | `python3 ~/.agents/skills/scout/scripts/twitter/cli.py queue-engagement --target-type tweet --target-id <tweet_id> --action-type reply --draft-content "<reply>"` |

---

## 2. Safety & Guardrails (Mandatory)

1. **Strictly Draft-Only**: Automated posting, replying, retweeting, liking, following, or DM sending is prohibited. All replies are staged with `status="drafted"` for manual review and human execution in the browser.
2. **Bounded Ingestion**: All tweet and profile scans are hard-capped at $\le 10$ records to avoid rate limits and token bloat.
3. **Passive CDP Interception (Option B)**: Sniffs dynamic `queryId → operationName` mappings in Chrome memory. Never emits automated external API requests.

---

## 3. Recipes

### Recipe 1: Inspect Profile (`inspect`)

Extract bio, metrics (followers, following, tweets), verification badge, location, website, and score bio relevance.

```bash
# 1. Live profile inspection with recent tweets
python3 ~/.agents/skills/scout/scripts/twitter/cli.py inspect "<handle>" --tweets

# 2. Inspect with topic and keyword scoring
python3 ~/.agents/skills/scout/scripts/twitter/cli.py inspect "<handle>" \
  --keywords "AI,distributed systems,compiler"

# 3. Read cached profile from DuckDB (instant, zero browser launch)
python3 ~/.agents/skills/scout/scripts/twitter/cli.py inspect "<handle>" --cached --json
```

**Completion Criteria**: Profile data saved to `x_profiles` with non-null `follower_count`, `bio`, and `keyword_match_score`.

---

### Recipe 2: Recent Tweets Scan (`tweets`)

Capture recent posts and replies from a specific creator or operator. Strictly bounded to $\le 10$ items.

```bash
# 1. Live capture from profile Activity tab
python3 ~/.agents/skills/scout/scripts/twitter/cli.py discover-feed \
  --person "<handle>" \
  --topics "infrastructure,agents,benchmarks" \
  --limit 10

# 2. Query stored tweets for a handle from DuckDB
python3 ~/.agents/skills/scout/scripts/twitter/cli.py list-tweets \
  --author "<handle>" \
  --limit 10 \
  --min-score 40.0
```

**Completion Criteria**: Up to 10 tweets parsed into `x_tweets` table with text, timestamps, permalinks, and engagement metrics (likes, retweets, replies).

---

### Recipe 3: Search Accounts (`search`)

Discover thought leaders, founders, and engineers matching technical topics or role titles.

```bash
# Search people with keyword scoring
python3 ~/.agents/skills/scout/scripts/twitter/cli.py search \
  --query "<query>" \
  --keywords "founder,lead,architect" \
  --limit 10 \
  --min-score 35.0
```

**Completion Criteria**: Search results intercepted from `SearchTimeline` response and persisted to `x_profiles`.

---

### Recipe 4: Draft Tweet Reply (`draft-reply`)

Queue a contextual, high-signal reply for human approval.

```bash
# Stage draft reply in local queue
python3 ~/.agents/skills/scout/scripts/twitter/cli.py queue-engagement \
  --target-type tweet \
  --target-id "<tweet_id>" \
  --action-type reply \
  --draft-content "<reply>" \
  --rubric-score 88.0 \
  --rationale "High engagement thread discussing agentic workflow architecture"

# List pending drafts awaiting review
python3 ~/.agents/skills/scout/scripts/twitter/cli.py list-engagement \
  --status drafted \
  --limit 10

# Approve draft for manual posting
python3 ~/.agents/skills/scout/scripts/twitter/cli.py review-engagement <action_id> \
  --status approved
```

**Completion Criteria**: Entry staged in `x_engagement_actions` with `status="drafted"`. No automated reply published.

---

## 4. Substrate & Data Storage

- **Database Path**: `~/.config/chrome-agent/job_search_network.duckdb`
- **Primary Tables**:
  - `x_profiles`: Handle dossiers (`user_id`, `handle`, `display_name`, `bio`, `follower_count`, `following_count`, `tweet_count`, `verified`, `website`).
  - `x_tweets`: Tweet records (`tweet_id`, `tweet_url`, `author_handle`, `text`, `like_count`, `retweet_count`, `reply_count`, `topic_match_score`).
  - `x_dm_threads`: Direct message conversations (`conversation_id`, `participant_handle`, `messages`, `unread_count`).
  - `x_engagement_actions`: Draft staging queue (`action_id`, `target_type`, `target_id`, `action_type`, `draft_content`, `status`, `created_at`).
- **Profile Directory**: `~/.config/chrome-agent/profiles/twitter`
- **Re-authentication**:
  ```bash
  python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup twitter \
    --url "https://x.com/login" \
    --check "home"
  ```
