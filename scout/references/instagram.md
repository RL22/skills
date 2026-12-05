# Instagram Reference Recipes (`scout instagram`)

Deterministic execution recipes for Instagram creator intelligence, post extraction, reels metrics, and comment drafting.

Uses the authenticated Chrome profile `~/.config/chrome-agent/profiles/instagram` via `capt-chrome-agent` with mobile emulation to bypass desktop challenge barriers and extract clean post structures.

---

## 1. Quick Command Reference

| Action | Router Invocation | Extraction Recipe |
|---|---|---|
| **Inspect Creator** | `/scout instagram inspect <handle>` | Launch `instagram` profile via CDP, navigate to `https://www.instagram.com/<handle>/`, snapshot profile headers |
| **Creator Posts** | `/scout instagram posts <handle>` | Bounded scan ($\le 10$) of recent post cards (`/p/<shortcode>/`), extracting captions and engagement |
| **Creator Reels** | `/scout instagram reels <handle>` | Bounded scan ($\le 10$) of `/reels/` tab, extracting play counts and audio tags |
| **Draft Comment** | `/scout instagram draft-comment <post_url> "comment"` | Stage draft in DuckDB `engagement_actions` (`target_type="instagram_post"`, `status="drafted"`) |

---

## 2. Safety & Guardrails (Mandatory)

1. **Strictly Draft-Only**: Automated commenting, liking, following, or DM sending is forbidden. Instagram aggressively detects and penalizes bot-driven interactions. All generated comments are staged with `status="drafted"` for human review and manual execution.
2. **Bounded Scans**: Scans of posts, reels, or followers are strictly capped at $\le 10$ items to prevent triggering rate-limit checkpoints.
3. **Mobile User-Agent Emulation**: Always use mobile viewport emulation (`390x844`) and an iOS Safari User-Agent. Instagram desktop web exhibits heavy anti-scraping redirects, while mobile emulation loads clean semantic cards.
4. **Pacing**: Maintain 2–4 second delays between page scrolls or navigations.

---

## 3. Recipes

### Recipe 1: Inspect Creator Dossier (`inspect`)

Extract bio, external links, follower count, following count, post count, and verified status.

```bash
# 1. Launch Chrome with authenticated instagram profile
python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py launch instagram \
  --url "https://www.instagram.com/<handle>/"

# 2. Extract profile header metrics via CDP snapshot or DOM eval
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py --url "instagram.com" eval \
  --expr '(() => {
    const meta = document.querySelector("meta[name=\"description\"]");
    const desc = meta ? meta.getAttribute("content") : "";
    const title = document.title;
    const bioEl = document.querySelector("header section");
    return {
      title: title,
      meta_description: desc,
      raw_header_text: bioEl ? bioEl.innerText : ""
    };
  })()'
```

**Completion Criteria**: Profile record parsed with verified handle, follower count, and bio, and stored in DuckDB `ig_profiles`.

---

### Recipe 2: Scan Recent Posts (`posts`)

Extract up to 10 recent posts from the creator's grid. Strictly bounded to $\le 10$ posts.

```bash
# Navigate to creator profile and extract post links
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py --url "instagram.com/<handle>" eval \
  --expr '(() => {
    const links = Array.from(document.querySelectorAll("a[href*=\"/p/\"]"));
    const seen = new Set();
    const posts = [];
    for (const a of links) {
      const href = a.getAttribute("href");
      if (href && !seen.has(href) && posts.length < 10) {
        seen.add(href);
        const img = a.querySelector("img");
        posts.push({
          url: "https://www.instagram.com" + href,
          shortcode: href.split("/")[2] || "",
          alt_caption: img ? img.getAttribute("alt") : ""
        });
      }
    }
    return posts;
  })()' > /tmp/ig_posts.json

# View extracted posts
cat /tmp/ig_posts.json
```

**Completion Criteria**: Up to 10 post objects extracted with URLs, shortcodes, and captions, and saved to `ig_posts`.

---

### Recipe 3: Scan Recent Reels (`reels`)

Extract top 10 reels from the creator's reels tab with play counts and captions.

```bash
# 1. Navigate to creator Reels tab
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py --url "instagram.com" eval \
  --expr 'window.location.href = "https://www.instagram.com/<handle>/reels/"'

# 2. Wait 3 seconds, then extract reel cards
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py --url "instagram.com" eval \
  --expr '(() => {
    const links = Array.from(document.querySelectorAll("a[href*=\"/reel/\"]"));
    const seen = new Set();
    const reels = [];
    for (const a of links) {
      const href = a.getAttribute("href");
      if (href && !seen.has(href) && reels.length < 10) {
        seen.add(href);
        reels.push({
          url: "https://www.instagram.com" + href,
          shortcode: href.split("/")[2] || "",
          card_text: a.innerText.replace(/\n+/g, " ").trim()
        });
      }
    }
    return reels;
  })()' > /tmp/ig_reels.json

# View extracted reels
cat /tmp/ig_reels.json
```

**Completion Criteria**: Up to 10 reel items extracted with permalinks and view count text.

---

### Recipe 4: Draft Post Comment (`draft-comment`)

Stage a relevant, engaging comment for human approval.

```bash
# Stage draft comment in DuckDB engagement_actions
python3 - <<'EOF'
import duckdb, uuid, os

db_path = os.path.expanduser("~/.config/chrome-agent/job_search_network.duckdb")
conn = duckdb.connect(db_path)

conn.execute("""
CREATE TABLE IF NOT EXISTS engagement_actions (
    action_id VARCHAR PRIMARY KEY,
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
);
""")

action_id = str(uuid.uuid4())
post_url = "<post_url>"
comment_text = "Clean execution on this design breakdown! How did you approach the responsive typography scaling?"

conn.execute("""
INSERT INTO engagement_actions (action_id, target_type, target_id, target_url, action_type, draft_content, rubric_score, rationale, status, created_at, updated_at)
VALUES (?, 'instagram_post', ?, ?, 'comment', ?, 82.0, 'Design creator engagement draft', 'drafted', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
""", (action_id, post_url, post_url, comment_text))

print(f"Staged draft comment {action_id} for {post_url} (status: drafted)")
EOF
```

**Completion Criteria**: Action stored in `engagement_actions` with `status="drafted"`. No automated interaction executed on Instagram.

---

## 4. Substrate & Data Storage

- **Database Path**: `~/.config/chrome-agent/job_search_network.duckdb`
- **Additive DDL**:
  ```sql
  CREATE TABLE IF NOT EXISTS ig_profiles (
      handle          VARCHAR PRIMARY KEY,
      full_name       VARCHAR,
      follower_count  INTEGER,
      following_count INTEGER,
      post_count      INTEGER,
      bio             VARCHAR,
      profile_url     VARCHAR,
      verified        BOOLEAN DEFAULT false,
      discovered_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS ig_posts (
      shortcode       VARCHAR PRIMARY KEY,
      handle          VARCHAR,
      post_url        VARCHAR,
      caption         VARCHAR,
      like_count      INTEGER,
      comment_count   INTEGER,
      posted_at       VARCHAR,
      discovered_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  );
  ```
- **Profile Directory**: `~/.config/chrome-agent/profiles/instagram`
- **Re-authentication**:
  ```bash
  python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup instagram \
    --url "https://www.instagram.com/accounts/login/" \
    --check "instagram"
  ```
