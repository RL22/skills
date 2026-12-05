# LinkedIn Reference Recipes (`scout linkedin`)

Deterministic execution recipes for LinkedIn network discovery, profile inspection, job postings, and outreach drafting.

Integrates with `linkedin-scout` (`~/.agents/skills/scout/scripts/linkedin/cli.py`) and uses the persistent Chrome profile `~/.config/chrome-agent/profiles/linkedin`.

---

## 1. Quick Command Reference

| Action | Router Invocation | CLI Command |
|---|---|---|
| **Inspect Profile** | `/scout linkedin inspect <handle>` | `python3 ~/.agents/skills/scout/scripts/linkedin/cli.py inspect <handle> --all` |
| **Search People** | `/scout linkedin search <query>` | `python3 ~/.agents/skills/scout/scripts/linkedin/cli.py discover --keywords "<query>" --limit 10` |
| **Search Jobs** | `/scout linkedin jobs <query>` | `python3 ~/.agents/skills/scout/scripts/linkedin/cli.py discover-jobs --keywords "<query>" --limit 10` |
| **Draft Note** | `/scout linkedin draft-note <handle> "note"` | `python3 ~/.agents/skills/scout/scripts/linkedin/cli.py queue-engagement --target-type contact --target-id <handle> --action-type note --draft-content "<note>"` |

---

## 2. Safety & Guardrails (Mandatory)

1. **Strictly Draft-Only**: Automated connection requests, messages, endorsements, likes, or comments are strictly prohibited. All outreach actions are staged with `status="drafted"` in DuckDB. Execution remains 100% manual by the human in their visible browser session.
2. **Bounded Ingestion**: All search and feed scans are hard-capped at $\le 10$ records to preserve token budgets and avoid aggressive browsing patterns.
3. **Passive Extraction**: Intercepts in-flight Voyager GraphQL responses via Chrome DevTools Protocol (`Network.getResponseBody`). Makes zero synthetic outbound requests.

---

## 3. Recipes

### Recipe 1: Inspect Profile (`inspect`)

Extract full professional history, role match score, warmth tier (1–7), and mutual bridges.

```bash
# 1. Live extraction via active Chrome session
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py inspect "<handle>" --all

# 2. Extract with target role fit scoring
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py inspect "<handle>" \
  --roles "Forward Deployed Engineer,Solutions Architect" \
  --experience

# 3. Read cached profile from DuckDB (instant, zero browser overhead)
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py inspect "<handle>" --cached --all --json
```

**Completion Criteria**: Contact record persisted to DuckDB `contacts` table with populated work history, location, degree (`1st`, `2nd`, `3rd+`), and warmth score.

---

### Recipe 2: Search People (`search`)

Discover targeted 1st and 2nd degree connections matching keywords or roles. Bounded to $\le 10$ results.

```bash
# Search by keyword cluster
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py discover \
  --keywords "<query>" \
  --network F,S \
  --limit 10

# Search by company and target titles
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py discover \
  --company "<company>" \
  --roles "Engineering Manager,Head of Engineering" \
  --network F,S \
  --limit 10
```

**Completion Criteria**: Extracted profiles scored via RapidFuzz C++ matcher and upserted into `contacts`.

---

### Recipe 3: Search & Inspect Jobs (`jobs`)

Discover relevant open positions and inspect hiring team details.

```bash
# 1. Discover open roles (bounded <= 10)
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py discover-jobs \
  --keywords "<query>" \
  --location "Remote" \
  --limit 10

# 2. Inspect a specific job posting in detail
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py inspect-job <job_id> --json

# 3. Query saved jobs above match threshold
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py list-jobs \
  --min-score 60.0 \
  --limit 10
```

**Completion Criteria**: Job records stored in `jobs` table with description, seniority, applicant count, and company metadata.

---

### Recipe 4: Draft Outreach Note (`draft-note`)

Stage a personalized connection request note or follow-up message for human review.

```bash
# Stage draft connection note (limit 300 chars for LinkedIn connection invitations)
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py queue-engagement \
  --target-type contact \
  --target-id "<handle>" \
  --action-type note \
  --draft-content "<note>" \
  --rubric-score 85.0 \
  --rationale "Target role alignment and mutual connection bridge"

# Inspect current draft queue
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py list-engagement \
  --status drafted

# Human decision recording (approved / rejected)
python3 ~/.agents/skills/scout/scripts/linkedin/cli.py review-engagement <action_id> \
  --status approved
```

**Completion Criteria**: Action recorded in `engagement_actions` table with `status="drafted"`. No message or request sent.

---

## 4. Substrate & Data Storage

- **Database Path**: `~/.config/chrome-agent/job_search_network.duckdb`
- **Primary Tables**:
  - `contacts`: Individual profiles (`urn_id`, `handle`, `name`, `current_company`, `headline`, `location`, `degree`, `role_match_score`).
  - `jobs`: Job postings (`job_id`, `title`, `company_name`, `location`, `description`, `role_match_score`).
  - `companies`: Company profiles (`company_id`, `name`, `industry`, `size_range`, `hq_location`).
  - `engagement_actions`: Draft queue (`action_id`, `target_type`, `target_id`, `action_type`, `draft_content`, `status`, `created_at`).
- **Profile Directory**: `~/.config/chrome-agent/profiles/linkedin`
- **Re-authentication**:
  ```bash
  python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup linkedin \
    --url "https://www.linkedin.com/login" \
    --check "feed"
  ```
