# YouTube Reference Recipes (`scout youtube`)

Deterministic execution recipes for YouTube channel intelligence, video metadata discovery, transcript parsing, and engagement drafting.

Employs a high-efficiency dual substrate:
1. **Fast Headless CLI**: `/opt/homebrew/bin/yt-dlp` for sub-second transcript and metadata extraction without browser overhead.
2. **Authenticated Chrome CDP**: Persistent profile `~/.config/chrome-agent/profiles/youtube` via `capt-chrome-agent` for authenticated channel inspection and live DOM actions.

---

## 1. Quick Command Reference

| Action | Router Invocation | CLI / Tool Recipe |
|---|---|---|
| **Channel Intel** | `/scout youtube channel <handle/URL>` | `yt-dlp --dump-single-json --playlist-end 1 "https://www.youtube.com/@<handle>"` |
| **Recent Videos** | `/scout youtube recent <channel>` | `yt-dlp --flat-playlist --playlist-end 5 -J "https://www.youtube.com/@<handle>/videos"` |
| **Search Videos** | `/scout youtube search <query>` | `yt-dlp "ytsearch5:<query>" --dump-json --flat-playlist` |
| **Transcript** | `/scout youtube transcript <video_id/URL>` | `yt-dlp --write-auto-subs --sub-langs "en.*" --skip-download --convert-subs vtt -o "/tmp/yt_%(id)s" "<url>"` |
| **Draft Comment** | `/scout youtube draft-comment <video_id> "comment"` | Save draft to DuckDB `engagement_actions` (`target_type="youtube_video"`, `status="drafted"`) |

---

## 2. Safety & Guardrails (Mandatory)

1. **Strictly Draft-Only**: Automated comments, likes, playlist additions, or channel subscriptions are forbidden. All drafted comments are staged with `status="drafted"` in DuckDB for human review.
2. **Bounded Ingestion**: All recent video and search fetches are strictly capped at $\le 5$ items.
3. **Bandwidth Optimization**: Always use `--skip-download` when fetching metadata, subtitles, or transcripts. Zero audio or video payloads are downloaded.

---

## 3. Recipes

### Recipe 1: Inspect Channel Dossier (`channel`)

Extract channel identity, subscriber scale, verified badges, handle, and description.

```bash
# Extract full channel metadata JSON
yt-dlp --dump-single-json --playlist-end 1 "https://www.youtube.com/@<handle>" > /tmp/yt_channel.json

# Parse core channel facts with python
python3 - <<'EOF'
import json, sys

with open("/tmp/yt_channel.json") as f:
    data = json.load(f)

channel = {
    "channel_id": data.get("channel_id") or data.get("id"),
    "channel_name": data.get("channel") or data.get("uploader"),
    "handle": data.get("uploader_id"),
    "subscribers": data.get("channel_follower_count"),
    "description": (data.get("description") or "")[:300],
    "url": data.get("channel_url")
}
print(json.dumps(channel, indent=2))
EOF
```

**Alternative CDP Browser Inspection**:
```bash
python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py launch youtube \
  --url "https://www.youtube.com/@<handle>/about"
python3 ~/.agents/skills/capt-chrome-agent/scripts/cpa.py --url "youtube.com" snapshot
```

**Completion Criteria**: Channel record with valid `channel_id`, `handle`, and `subscribers` upserted into DuckDB `yt_channels`.

---

### Recipe 2: Recent Videos Scan (`recent`)

Scan the latest published videos from a channel. Strictly bounded to $\le 5$ videos.

```bash
# Fetch top 5 recent videos from the /videos tab
yt-dlp --flat-playlist --playlist-end 5 -J "https://www.youtube.com/@<handle>/videos" > /tmp/yt_recent.json

# Parse list of recent video items
python3 - <<'EOF'
import json

with open("/tmp/yt_recent.json") as f:
    data = json.load(f)

entries = data.get("entries", [])[:5]
for idx, v in enumerate(entries, 1):
    print(f"[{idx}] {v.get('title')} ({v.get('id')}) | Views: {v.get('view_count', 'N/A')} | URL: {v.get('url')}")
EOF
```

**Completion Criteria**: Up to 5 video items extracted with video IDs, titles, upload dates, and URLs, and persisted to `yt_videos`.

---

### Recipe 3: Video Search (`search`)

Discover videos and creators covering specific technical keywords or tooling. Bounded to $\le 5$ videos.

```bash
# Execute bounded ytsearch query
yt-dlp "ytsearch5:<query>" --dump-json --flat-playlist > /tmp/yt_search.jsonl

# Parse search results
python3 - <<'EOF'
import json

with open("/tmp/yt_search.jsonl") as f:
    for line in f:
        if not line.strip(): continue
        v = json.loads(line)
        print(f"• {v.get('title')} | Channel: {v.get('uploader')} | ID: {v.get('id')} | Views: {v.get('view_count', 'N/A')}")
EOF
```

**Completion Criteria**: Top 5 video results parsed with channel attributions and view metrics.

---

### Recipe 4: Transcript Extraction (`transcript`)

Extract automated or manual subtitles, strip WebVTT cue tags, and format clean timestamped segments.

```bash
# 1. Download auto/manual English captions in VTT format without media
yt-dlp --write-auto-subs --write-subs --sub-langs "en.*" --skip-download \
  --convert-subs vtt -o "/tmp/yt_transcript_%(id)s" "https://www.youtube.com/watch?v=<video_id>"

# 2. Clean VTT into concise timestamped transcript blocks
python3 - <<'EOF'
import re, glob, os

files = glob.glob("/tmp/yt_transcript_<video_id>*.vtt")
if not files:
    print("No subtitles found for video")
    exit(0)

vtt_file = files[0]
with open(vtt_file, "r", encoding="utf-8") as f:
    lines = f.readlines()

clean_lines = []
last_text = ""
for line in lines:
    line = line.strip()
    # Skip headers, cue timings, empty lines
    if not line or "WEBVTT" in line or "-->" in line or line.isdigit():
        continue
    # Strip HTML-like tags (<c>, </c>, <00:00:00.000>)
    stripped = re.sub(r"<[^>]+>", "", line).strip()
    if stripped and stripped != last_text:
        clean_lines.append(stripped)
        last_text = stripped

transcript = " ".join(clean_lines)
# Output summary sample (first 1000 characters)
print(f"Transcript length: {len(transcript)} characters")
print("Preview:\n" + transcript[:1000] + ("..." if len(transcript) > 1000 else ""))

# Clean up temporary VTT files
for f in files: os.remove(f)
EOF
```

**Completion Criteria**: Plain text transcript extracted, deduplicated, and optionally persisted into `yt_transcripts`.

---

### Recipe 5: Draft Comment (`draft-comment`)

Stage an analytical, timestamp-referenced comment for human review.

```bash
# Stage draft comment in DuckDB engagement_actions
python3 - <<'EOF'
import duckdb, uuid, os
from datetime import datetime, timezone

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
video_id = "<video_id>"
comment_text = "Great breakdown at 04:15 on state machines vs DAG runners. Curious how you handle crash recovery."

conn.execute("""
INSERT INTO engagement_actions (action_id, target_type, target_id, target_url, action_type, draft_content, rubric_score, rationale, status, created_at, updated_at)
VALUES (?, 'youtube_video', ?, ?, 'comment', ?, 85.0, 'Technical creator engaged on architecture', 'drafted', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
""", (action_id, video_id, f"https://www.youtube.com/watch?v={video_id}", comment_text))

print(f"Staged draft comment {action_id} for video {video_id} (status: drafted)")
EOF
```

**Completion Criteria**: Comment persisted in `engagement_actions` with `status="drafted"`. No automated comment published to YouTube.

---

## 4. Substrate & Data Storage

- **Database Path**: `~/.config/chrome-agent/job_search_network.duckdb`
- **Additive DDL**:
  ```sql
  CREATE TABLE IF NOT EXISTS yt_channels (
      channel_id      VARCHAR PRIMARY KEY,
      handle          VARCHAR,
      channel_name    VARCHAR,
      subscribers     INTEGER,
      description     VARCHAR,
      url             VARCHAR,
      discovered_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  );

  CREATE TABLE IF NOT EXISTS yt_videos (
      video_id        VARCHAR PRIMARY KEY,
      channel_id      VARCHAR,
      title           VARCHAR,
      view_count      BIGINT,
      published_at    VARCHAR,
      video_url       VARCHAR,
      discovered_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  );
  ```
- **Profile Directory**: `~/.config/chrome-agent/profiles/youtube`
- **Re-authentication**:
  ```bash
  python3 ~/.agents/skills/capt-chrome-agent/scripts/profile_manager.py setup youtube \
    --url "https://www.youtube.com" \
    --check "youtube"
  ```
