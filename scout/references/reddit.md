# Reddit Reference Recipes (`scout reddit`)

Deterministic execution recipes for subreddit monitoring, discussion search, thread sentiment analysis, user history inspection, and draft-only comment queueing.

Uses public Reddit `.json` endpoints with `curl`/`jq`, with automated fallback to Chrome DevTools Protocol (`capt-chrome-agent`/`cpa.py`) when anti-bot WAF challenges or HTTP 403 blocks occur.

---

## 1. Quick Command Reference

| Action | Router Invocation | CLI Command / Method |
|---|---|---|
| **Subreddit Feed** | `/scout reddit subreddit <name>` | `curl -s -A "Mozilla/5.0..." "https://www.reddit.com/r/<name>/hot.json?limit=10" \| jq ...` |
| **Search Discussions** | `/scout reddit search <query> [sub]` | `curl -s -A "Mozilla/5.0..." "https://www.reddit.com/search.json?q=<query>&limit=10" \| jq ...` |
| **Inspect Thread** | `/scout reddit thread <url>` | `curl -s -A "Mozilla/5.0..." "<thread_url>.json?limit=10" \| jq ...` |
| **User Activity** | `/scout reddit user <username>` | `curl -s -A "Mozilla/5.0..." "https://www.reddit.com/user/<username>/submitted.json?limit=10" \| jq ...` |
| **CDP Fallback** | `/scout reddit cpa <url>` | `python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py eval "..." --url "<url>"` |
| **Draft Comment** | `/scout reddit draft-comment <id> "text"` | Stage engagement action in DuckDB queue (`status="drafted"`) |

---

## 2. Safety & Guardrails (Mandatory)

1. **Strictly Draft-Only**: Automated posting, commenting, upvoting, downvoting, or private messaging is strictly prohibited. All responses are staged with `status="drafted"` in DuckDB for human review and manual execution in the user's browser.
2. **Bounded Ingestion**: All feeds, search results, and thread comment trees are strictly capped at $\le 10$ records to prevent token bloat.
3. **WAF & 403 Resilience**: Reddit enforces aggressive anti-scraping rules on datacenter IPs (returning HTTP 403 or HTML block pages). If curl receives non-JSON or a 403 response, immediately trigger Recipe 5 (Chrome CDP fallback).
4. **Sentiment & Signal Extraction**: Every thread inspection must extract actionable community signals: user sentiment (-1.0 to +1.0), core friction points, existing workarounds, and buying intent signals.

---

## 3. Recipes

### Recipe 1: Subreddit Feed Scan (`subreddit`)

Ingest top or hot posts from a target subreddit, bounded to $\le 10$ items.

```bash
# 1. Fetch hot posts with jq projection
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "https://www.reddit.com/r/<subreddit>/hot.json?limit=10" | jq '
  .data.children[] | {
    id: .data.id,
    title: .data.title,
    score: .data.score,
    comments: .data.num_comments,
    author: .data.author,
    created_utc: (.data.created_utc | todate[:10]),
    url: ("https://reddit.com" + .data.permalink)
  }'

# 2. Render as clean terminal summary table
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "https://www.reddit.com/r/<subreddit>/hot.json?limit=10" | jq '
  ["SCORE", "COMMENTS", "DATE", "AUTHOR", "TITLE"],
  (.data.children[] | [
    (.data.score | tostring),
    (.data.num_comments | tostring),
    (.data.created_utc | todate[:10]),
    .data.author,
    (.data.title[:50])
  ]) | @tsv' | column -t -s $'\t'
```

**Completion Criteria**: Up to 10 posts parsed with post ID, author, score, comment count, and title.

---

### Recipe 2: Search Discussions & Problems (`search`)

Discover targeted discussions, pain points, or tool recommendations across Reddit or within a specific community.

```bash
# 1. Subreddit-scoped keyword search (bounded <= 10)
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "https://www.reddit.com/r/<subreddit>/search.json?q=<query>&restrict_sr=1&sort=relevance&limit=10" | jq '
  .data.children[] | {
    title: .data.title,
    score: .data.score,
    num_comments: .data.num_comments,
    permalink: ("https://reddit.com" + .data.permalink)
  }'

# 2. Global Reddit search for market pain points
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "https://www.reddit.com/search.json?q=<query>&sort=relevance&t=year&limit=10" | jq '
  ["SCORE", "SUBREDDIT", "TITLE", "URL"],
  (.data.children[] | [
    (.data.score | tostring),
    .data.subreddit,
    (.data.title[:45]),
    ("https://reddit.com" + .data.permalink)
  ]) | @tsv' | column -t -s $'\t'
```

**Completion Criteria**: $\le 10$ relevant discussion threads retrieved with community name, engagement score, and permalink.

---

### Recipe 3: Thread Deep-Dive & Sentiment Analysis (`thread`)

Inspect the original post text and top parent comments ($\le 10$) to extract sentiment and market intelligence.

```bash
# 1. Inspect OP selftext and top comments
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "<thread_url>.json?limit=10" | jq '
  {
    op: {
      title: .[0].data.children[0].data.title,
      author: .[0].data.children[0].data.author,
      score: .[0].data.children[0].data.score,
      upvote_ratio: .[0].data.children[0].data.upvote_ratio,
      selftext: (.[0].data.children[0].data.selftext[:500] // "N/A")
    },
    top_comments: [
      .[1].data.children[:10][] | 
      select(.kind == "t1") | {
        author: .data.author,
        score: .data.score,
        body: (.data.body[:250])
      }
    ]
  }'
```

#### Sentiment & Signal Analysis Rubric

When processing thread content, extract the following structured rubric:

| Dimension | Range / Category | Description |
|---|---|---|
| **Sentiment Score** | `-1.0` (critical) to `+1.0` (delighted) | Overall thread attitude toward the discussed tool, pattern, or problem |
| **Pain Point Category** | `cost`, `reliability`, `complexity`, `performance` | Core frustration stated by commenters |
| **Buying Intent** | `high`, `medium`, `low`, `none` | Signs of actively seeking alternatives, hiring, or evaluating solutions |
| **Mentioned Tools** | List of products/frameworks | Competitive landscape and workarounds surfaced in comments |

**Completion Criteria**: Thread and comments parsed into structured schema with extracted sentiment classification.

---

### Recipe 4: User Profile & Community Footprint (`user`)

Examine a user's recent submissions and comments to understand domain expertise and community reputation.

```bash
# 1. User profile metadata
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "https://www.reddit.com/user/<username>/about.json" | jq '{
    name: .data.name,
    total_karma: .data.total_karma,
    link_karma: .data.link_karma,
    comment_karma: .data.comment_karma,
    created_utc: (.data.created_utc | todate[:10])
  }'

# 2. Recent submitted threads (bounded to 10)
curl -s -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36" \
  "https://www.reddit.com/user/<username>/submitted.json?limit=10" | jq '
  ["SUBREDDIT", "SCORE", "COMMENTS", "TITLE"],
  (.data.children[] | [
    .data.subreddit,
    (.data.score | tostring),
    (.data.num_comments | tostring),
    (.data.title[:45])
  ]) | @tsv' | column -t -s $'\t'
```

**Completion Criteria**: Verified user karma, account age, and list of up to 10 recent submissions across subreddits.

---

### Recipe 5: CDP Fallback via Chrome Protocol Actions (`cpa`)

When curl is blocked by Reddit's network security (HTTP 403 or HTML challenge page), use Chrome via CDP to extract live DOM data.

```bash
# 1. Verify active Chrome profile or launch session
python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py status linkedin

# 2. Extract thread text directly from the active tab via cpa.py
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py text \
  --url "reddit.com" \
  --selector "shreddit-post, [data-testid='post-container']"

# 3. Extract top comments via JavaScript evaluation in Chrome
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py eval \
  --url "reddit.com" \
  "Array.from(document.querySelectorAll('shreddit-comment')).slice(0, 10).map(c => ({
    author: c.getAttribute('author'),
    score: c.getAttribute('score'),
    content: c.querySelector('[slot=\"comment\"]')?.innerText?.slice(0, 200)
  }))"
```

**Completion Criteria**: Successfully bypasses network security blocks and retrieves clean, structured thread/comment text from the browser DOM.

---

### Recipe 6: Stage Draft Engagement (`draft-comment`)

Queue a value-add, non-promotional draft response for human approval in DuckDB.

```bash
python3 -c '
import duckdb, os, sys
from datetime import datetime

db_path = os.path.expanduser("~/.config/chrome-agent/job_search_network.duckdb")
con = duckdb.connect(db_path)

con.execute("""
CREATE TABLE IF NOT EXISTS engagement_actions (
    action_id VARCHAR PRIMARY KEY,
    platform VARCHAR,
    target_type VARCHAR,
    target_id VARCHAR,
    action_type VARCHAR,
    draft_content TEXT,
    rubric_score DOUBLE,
    status VARCHAR,
    created_at TIMESTAMP
)
""")

action_id = f"reddit_draft_{int(datetime.now().timestamp())}"
target_thread = sys.argv[1]
draft_comment = sys.argv[2]
score = float(sys.argv[3]) if len(sys.argv) > 3 else 80.0

con.execute("""
INSERT INTO engagement_actions VALUES (?, "reddit", "thread", ?, "comment", ?, ?, "drafted", CURRENT_TIMESTAMP)
""", [action_id, target_thread, draft_comment, score])

print(f"[+] Staged Reddit comment draft {action_id} for {target_thread} (score={score}, status=drafted)")
con.close()
' "<thread_id_or_url>" "Here is how we approached that architecture..." 88.0
```

**Completion Criteria**: Comment draft recorded in `engagement_actions` with `status="drafted"`. No automated posting occurs.

---

## 4. Multi-Platform Identity Linking & Storage

When a Reddit user shares a company or personal name, sync their handle to the unified `contacts` database:

```sql
-- Sync Reddit identity into contacts
INSERT INTO contacts (urn_id, name, company, warmth_score, updated_at)
VALUES (
    'reddit_<username>',
    '<Reddit_Username>',
    'Reddit /r/<Subreddit>',
    45.0,
    CURRENT_TIMESTAMP
)
ON CONFLICT (urn_id) DO UPDATE SET
    updated_at = CURRENT_TIMESTAMP;
```
