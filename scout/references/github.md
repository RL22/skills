# GitHub Reference Recipes (`scout github`)

Deterministic execution recipes for developer profiling, repository intelligence, public commit/PR activity scans, and engagement drafting.

Uses GitHub CLI (`gh api`, `gh search`) with automatic authentication and `curl`/`jq` fallback. Persists records to DuckDB.

---

## 1. Quick Command Reference

| Action | Router Invocation | CLI Command / Method |
|---|---|---|
| **Inspect Profile** | `/scout github inspect <username>` | `gh api users/<username> --jq '{login, name, bio, public_repos, followers, following, location, company, blog, created_at}'` |
| **List Repos** | `/scout github repos <username>` | `gh api 'users/<username>/repos?per_page=10&sort=updated' --jq '.[] \| {name, stargazers_count, language, updated_at, description}'` |
| **Recent Activity** | `/scout github activity <username>` | `gh api 'users/<username>/events/public?per_page=10' --jq '.[] \| {type, repo: .repo.name, created_at}'` |
| **Search Repos** | `/scout github search <query>` | `gh search repos "<query>" --limit 10 --json fullName,description,stargazersCount,updatedAt` |
| **Search Users** | `/scout github search-users <query>` | `gh api 'search/users?q=<query>&per_page=10' --jq '.items[] \| {login, html_url}'` |
| **Draft Engagement** | `/scout github draft <type> <target> "text"` | Queue draft into `engagement_actions` table in DuckDB (`status="drafted"`) |

---

## 2. Safety & Guardrails (Mandatory)

1. **Strictly Draft-Only**: Automated star-bombing, following, pull request creation, issue opening, or comment posting is prohibited. All outreach and interactions must be saved with `status="drafted"` for human review.
2. **Bounded Ingestion**: All user repos, public activity events, and search queries are strictly capped at $\le 10$ records to preserve agent context and avoid rate limits.
3. **Field Projections**: Always project necessary fields (`login`, `name`, `bio`, `public_repos`, `followers`) at the CLI/API boundary. Never ingest unparsed whole-object JSON payloads.
4. **Rate Limit Hygiene**: Authenticated `gh api` calls have a 5,000 req/hr quota. Unauthenticated `curl` falls back to 60 req/hr. Always prefer `gh api` when available.

---

## 3. Recipes

### Recipe 1: Inspect User Profile (`inspect`)

Extract core developer identity, follower metrics, bio, company, and location.

```bash
# 1. Project primary profile fields via gh CLI
gh api users/<username> --jq '{
  login: .login,
  name: .name,
  bio: (.bio // "N/A"),
  public_repos: .public_repos,
  followers: .followers,
  following: .following,
  company: (.company // "N/A"),
  location: (.location // "N/A"),
  blog: (.blog // "N/A"),
  created_at: .created_at
}'

# 2. Render as clean terminal summary table
gh api users/<username> --jq '
  to_entries | 
  map(select(.key | IN("login","name","bio","public_repos","followers","location","company"))) |
  ["FIELD", "VALUE"], (.[] | [.key, (.value // "N/A" | tostring)]) | 
  @tsv' | column -t -s $'\t'

# 3. Fallback via curl (pass GH_TOKEN if available)
curl -s ${GH_TOKEN:+-H "Authorization: Bearer $GH_TOKEN"} \
  "https://api.github.com/users/<username>" | \
  jq '{login, name, bio, public_repos, followers, location, company}'
```

**Completion Criteria**: Developer identity extracted with verified non-null `login`, repo count, follower count, and mapped location/bio.

---

### Recipe 2: Scan Repositories (`repos`)

Ingest top repositories sorted by recency or stars, projected to $\le 10$ items.

```bash
# 1. Top 10 recently updated repositories (JSON projection)
gh api 'users/<username>/repos?per_page=10&sort=updated' --jq '
  .[] | {
    name: .name,
    stars: .stargazers_count,
    language: (.language // "N/A"),
    updated_at: .updated_at[:10],
    description: (.description // "N/A")
  }'

# 2. Formatted terminal table
gh api 'users/<username>/repos?per_page=10&sort=updated' --jq '
  ["REPO", "STARS", "LANG", "UPDATED", "DESCRIPTION"],
  (.[] | [
    .name,
    (.stargazers_count | tostring),
    (.language // "N/A"),
    .updated_at[:10],
    ((.description // "N/A")[:40])
  ]) | @tsv' | column -t -s $'\t'

# 3. Top starred repositories (sorted by stars)
gh api 'users/<username>/repos?per_page=10&sort=stars' --jq '
  .[] | {name, stargazers_count, language, description}'
```

**Completion Criteria**: Up to 10 repos retrieved with name, primary language, star count, and last active timestamp.

---

### Recipe 3: Public Activity & Contribution Audit (`activity`)

Inspect public events (commits pushed, pull requests opened, issues raised) to evaluate active tech stack and velocity.

```bash
# 1. Capture 10 recent public events with event type and target repository
gh api 'users/<username>/events/public?per_page=10' --jq '
  .[] | {
    type: .type,
    repo: .repo.name,
    created_at: .created_at,
    summary: (
      if .type == "PushEvent" then (.payload.commits | map(.message) | join("; ") | .[:60])
      elif .type == "PullRequestEvent" then (.payload.action + " PR #" + (.payload.number | tostring))
      elif .type == "IssuesEvent" then (.payload.action + " issue #" + (.payload.issue.number | tostring))
      elif .type == "WatchEvent" then "starred repo"
      else .type
      end
    )
  }'

# 2. Activity summary table
gh api 'users/<username>/events/public?per_page=10' --jq '
  ["EVENT_TYPE", "REPOSITORY", "DATE", "DETAILS"],
  (.[] | [
    .type,
    .repo.name,
    .created_at[:10],
    (if .type == "PushEvent" then (.payload.commits[0].message // "" | .[:35])
     elif .type == "PullRequestEvent" then (.payload.action + " PR #" + (.payload.number|tostring))
     else .type end)
  ]) | @tsv' | column -t -s $'\t'
```

**Completion Criteria**: Public activity timeline verified, classifying contribution type and active project domains.

---

### Recipe 4: Search Developers & Repositories (`search`)

Discover technical talent or open-source projects using targeted search filters.

```bash
# 1. Search repositories by topic, stars, or language (bounded to 10)
gh search repos "<query>" \
  --limit 10 \
  --json fullName,description,stargazersCount,primaryLanguage,updatedAt

# 2. Search users by keyword, location, or tech stack
gh api 'search/users?q=<query>+location:<city>+language:<lang>&per_page=10' --jq '
  ["LOGIN", "TYPE", "URL"],
  (.items[] | [.login, .type, .html_url]) | @tsv' | column -t -s $'\t'
```

**Completion Criteria**: Search returns $\le 10$ relevant profiles or repositories with metadata.

---

### Recipe 5: Stage GitHub Engagement Draft (`draft`)

Queue a non-automated, contextual draft (issue reply, PR comment, or collaboration invitation) into DuckDB.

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

action_id = f"gh_draft_{int(datetime.now().timestamp())}"
target_user = sys.argv[1]
action_type = sys.argv[2]   # e.g. "issue_comment", "pr_review", "outreach_email"
content = sys.argv[3]

con.execute("""
INSERT INTO engagement_actions VALUES (?, "github", "user", ?, ?, ?, 85.0, "drafted", CURRENT_TIMESTAMP)
""", [action_id, target_user, action_type, content])

print(f"[+] Staged GitHub draft {action_id} for user {target_user} (status=drafted)")
con.close()
' "<username>" "outreach_email" "Hi <Name>, loved your work on <repo>..."
```

**Completion Criteria**: Draft recorded with `status="drafted"`. No automated outbound network calls made.

---

## 4. Multi-Platform Identity Linking

When inspecting a GitHub user, sync their profile to the central DuckDB `contacts` identity table:

```sql
-- Sync or enrich GitHub identity in unified network database
CREATE TABLE IF NOT EXISTS contacts (
    urn_id VARCHAR PRIMARY KEY,
    name VARCHAR,
    linkedin_url VARCHAR,
    x_handle VARCHAR,
    github_username VARCHAR,
    company VARCHAR,
    location VARCHAR,
    warmth_score DOUBLE,
    updated_at TIMESTAMP
);

-- Upsert GitHub profile linkage
INSERT INTO contacts (urn_id, name, github_username, company, location, warmth_score, updated_at)
VALUES (
    'gh_<username>',
    '<Name>',
    '<username>',
    '<Company>',
    '<Location>',
    60.0,
    CURRENT_TIMESTAMP
)
ON CONFLICT (urn_id) DO UPDATE SET
    github_username = EXCLUDED.github_username,
    company = COALESCE(EXCLUDED.company, contacts.company),
    location = COALESCE(EXCLUDED.location, contacts.location),
    updated_at = CURRENT_TIMESTAMP;
```
