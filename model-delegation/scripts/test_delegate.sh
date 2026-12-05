#!/usr/bin/env bash
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROUTER="$SCRIPT_DIR/delegate.sh"
FIXTURES="$SCRIPT_DIR/tests/fixtures"
TEST_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/delegate-tests.XXXXXX")"
RUNTIME_ROOT="$TEST_ROOT/runtime"
SOURCE_HOME="$TEST_ROOT/codex-home"
WORKDIR="$TEST_ROOT/work"
mkdir -p "$RUNTIME_ROOT" "$SOURCE_HOME/skills" "$SOURCE_HOME/rules" "$WORKDIR"
printf 'original-auth\n' > "$SOURCE_HOME/auth.json"
printf 'model = "test"\n' > "$SOURCE_HOME/config.toml"

cleanup() { rm -rf -- "$TEST_ROOT"; }
trap cleanup EXIT

PASS=0
fail() { printf 'FAIL: %s\n' "$1" >&2; exit 1; }
pass() { PASS=$((PASS + 1)); printf 'ok %s - %s\n' "$PASS" "$1"; }
run_router() {
  PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" CODEX_HOME="$SOURCE_HOME" \
    DELEGATE_DRIVER=claude "$ROUTER" "$@"
}
assert_no_runtime() {
  local leaked
  leaked="$(find "$RUNTIME_ROOT" -mindepth 1 -maxdepth 1 -type d -name 'delegate.*' -print -quit)"
  [ -z "$leaked" ] || fail "temporary runtime leaked: $leaked"
}

# 1. Mutable Codex inputs are private mode-0600 copies; static inputs are links.
OUT="$(MOCK_CODEX_CHECK_RUNTIME=1 run_router --task reason --no-auto-escalate --dir "$WORKDIR" runtime-check)" \
  || fail "isolated Codex runtime"
[ "$(cat "$SOURCE_HOME/auth.json")" = original-auth ] || fail "source auth was mutated"
[[ "$OUT" == *READ_ONLY* ]] || fail "runtime test did not reach executor"
assert_no_runtime
pass "isolated Codex runtime"

# 1b. An unusable inherited TMPDIR falls back and the private runtime is cleaned up.
BAD_TMPDIR="$TEST_ROOT/not-a-directory"
printf 'not a directory\n' > "$BAD_TMPDIR"
OUT="$(PATH="$FIXTURES:$PATH" TMPDIR="$BAD_TMPDIR" CODEX_HOME="$SOURCE_HOME" \
  DELEGATE_DRIVER=claude "$ROUTER" --task summarize unusable-tmpdir)" \
  || fail "unusable TMPDIR did not fall back"
[[ "$OUT" == *"CLAUDE_OK"* ]] || fail "fallback execution did not reach executor"
assert_no_runtime
pass "unusable inherited TMPDIR falls back and cleans up"

# 2. A sub-second image run selects the new non-empty artifact, not an older PNG.
printf 'old\n' > "$WORKDIR/old.png"
OUT="$(cd "$WORKDIR" && PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=codex "$ROUTER" --task image --dir "$WORKDIR" fast-image)" \
  || fail "image marker selection"
[[ "$OUT" == *"IMAGE: $WORKDIR/fast.png"* ]] || fail "new image was not selected"
assert_no_runtime
pass "image marker selection"

# 3. TERM cleanup exits 143 and removes the private runtime.
READY="$TEST_ROOT/signal-ready"
RELEASE="$TEST_ROOT/signal-release"
mkfifo "$READY" "$RELEASE"
set +e
PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" CODEX_HOME="$SOURCE_HOME" \
  DELEGATE_DRIVER=claude MOCK_CLAUDE_READY="$READY" MOCK_CLAUDE_RELEASE="$RELEASE" \
  "$ROUTER" --task summarize --timeout 5 signal-test >/dev/null 2>&1 &
ROUTER_PID=$!
IFS= read -r _ < "$READY"
kill -TERM "$ROUTER_PID"
printf 'release\n' > "$RELEASE"
wait "$ROUTER_PID"
RC=$?
set -e
[ "$RC" -eq 143 ] || fail "TERM returned $RC instead of 143"
assert_no_runtime
pass "signal cleanup terminates"

# 4. Empty executor failures retain their original status.
set +e
MOCK_CODEX_FAIL_RC=7 run_router --task reason --no-auto-escalate failure-test >/dev/null 2>&1
RC=$?
set -e
[ "$RC" -eq 7 ] || fail "executor failure returned $RC instead of 7"
assert_no_runtime
pass "executor failure status"

# 5-6. Escalation emits one truthful JSON envelope and preserves explicit choices.
rm -f "$WORKDIR/notes.md"
OUT="$(MOCK_CODEX_DELAY=1 run_router --task reason --to codex --model custom-model \
  --effort low --digest --json --timeout 10 --dir "$WORKDIR" \
  'Analyze and save the result to notes.md')" || fail "structured escalation"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is True
assert d["task"] == "implement"
assert d["executor"] == "codex"
assert d["model"] == "custom-model"
assert d["escalated_from"] == "reason"
assert d["fallback_used"] is False
assert d["duration_seconds"] >= 1
r=d["text"]
assert "IMPLEMENT" in r and "model_reasoning_effort=low" in r
assert "model=custom-model" in r and "OUTPUT CONTRACT" in r
assert "\"success\"" not in r
' || fail "escalation JSON or override preservation"
[ -s "$WORKDIR/notes.md" ] || fail "escalated write was not persisted"
assert_no_runtime
pass "structured escalation and overrides"

# 8. Evaluated fallback: a bulk task's primary (agy) failure retries once on the
#    declared fallback (claude), and the JSON envelope reports who actually served it.
OUT="$(MOCK_AGY_FAIL_RC=5 PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=codex "$ROUTER" --task bulk --json --dir "$WORKDIR" fallback-test \
  2>"$TEST_ROOT/fallback.err")" || fail "fallback did not recover"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is True
assert d["executor"] == "claude"
assert d["model"] == "claude-haiku-4-5"
assert d["fallback_used"] is True
assert "CLAUDE_OK" in d["text"]
' || fail "fallback JSON envelope"
grep -q "falling back once to claude/claude-haiku-4-5" "$TEST_ROOT/fallback.err" \
  || fail "fallback was not logged"
assert_no_runtime
pass "evaluated fallback recovers a failed bulk task"

# 9. A stop-only task (review) never retries on a different executor - same failure
#    shape as before, now also expressed as a JSON failure envelope under --json.
set +e
OUT="$(MOCK_CODEX_FAIL_RC=9 PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  CODEX_HOME="$SOURCE_HOME" DELEGATE_DRIVER=claude "$ROUTER" --task review \
  --no-auto-escalate --json --dir "$WORKDIR" stop-only-test 2>"$TEST_ROOT/stop.err")"
RC=$?
set -e
[ "$RC" -eq 9 ] || fail "stop-only task returned $RC instead of 9"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is False
assert d["executor"] == "codex"
assert d["fallback_used"] is False
assert d["text"] is None
assert d["error"]
' || fail "failure JSON envelope"
grep -q "falling back" "$TEST_ROOT/stop.err" && fail "stop-only task must never fall back"
assert_no_runtime
pass "stop-only task fails without a fallback attempt, JSON failure envelope"

# 10. The self-delegation guard also applies to the fallback target: when the
#     declared fallback executor equals the driver, no fallback attempt is made.
set +e
OUT="$(MOCK_AGY_FAIL_RC=5 PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task cheap --to agy --json --dir "$WORKDIR" \
  self-fallback-test 2>"$TEST_ROOT/self.err")"
RC=$?
set -e
[ "$RC" -eq 5 ] || fail "blocked self-fallback returned $RC instead of 5 (agy's own exit code, unfallen-back)"
grep -q "falling back" "$TEST_ROOT/self.err" && fail "fallback should have been blocked by the self-delegation guard"
assert_no_runtime
pass "fallback respects the self-delegation guard"

# 12. Success on the primary attempt never touches the fallback executor.
OUT="$(PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" DELEGATE_DRIVER=codex \
  "$ROUTER" --task bulk --json --dir "$WORKDIR" no-fallback-needed)" || fail "bulk primary success"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is True
assert d["executor"] == "agy"
assert d["fallback_used"] is False
' || fail "primary success must not report fallback_used"
assert_no_runtime
pass "successful primary never invokes fallback"

# 13. Rule 1's self-delegation reroute is gated to judgment tasks (review/reason/
#     audit) - bulk/cheap/etc. are normal fan-out, not self-delegation, so a bulk
#     task run by its own matching driver (DRIVER=agy, bulk's own default
#     executor) must NOT be rerouted even though EXEC == DRIVER. When that
#     un-rerouted primary fails, the ordinary fallback (declared claude/haiku)
#     still applies normally - this is a plain fallback, not a dedup case.
set +e
OUT="$(MOCK_AGY_FAIL_RC=6 PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=agy "$ROUTER" --task bulk --no-auto-escalate --json --dir "$WORKDIR" \
  same-executor-test 2>"$TEST_ROOT/samex.err")"
RC=$?
set -e
[ "$RC" -eq 0 ] || fail "same-executor bulk case returned $RC instead of 0 (recovered via fallback)"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["executor"] == "claude"
assert d["model"] == "claude-haiku-4-5"
assert d["fallback_used"] is True
assert "CLAUDE_OK" in d["text"]
' || fail "un-rerouted bulk primary must recover via the ordinary fallback"
grep -q "rerouted" "$TEST_ROOT/samex.err" && fail "bulk is not a judgment task - rule 1 must not reroute it"
grep -q "falling back once to claude/claude-haiku-4-5" "$TEST_ROOT/samex.err" \
  || fail "ordinary fallback must still fire when the primary was never rerouted"
assert_no_runtime
pass "rule 1's self-delegation reroute does not apply to non-judgment tasks like bulk"

# 14. Malformed options and clearly foreign model ids fail before execution.
assert_usage_error() {
  local label="$1"; shift
  set +e
  run_router "$@" >/dev/null 2>&1
  local rc=$?
  set -e
  [ "$rc" -eq 2 ] || fail "$label returned $rc instead of 2"
}
assert_usage_error "invalid executor" --task reason --to llama validation
assert_usage_error "invalid effort" --task reason --effort extreme validation
assert_usage_error "invalid timeout" --task reason --timeout 0 validation
assert_usage_error "invalid directory" --task reason --dir "$TEST_ROOT/missing" validation
assert_usage_error "foreign model" --task reason --to codex --model claude-opus validation
assert_usage_error "Codex image model" --task image-text --model gpt-image validation
assert_no_runtime
pass "argument and model validation"

# 15. route_lookup.py validates routes.json structurally at load time: a
#     missing required field fails loudly with the specific row, not a
#     downstream field-count mismatch three call-frames away.
LOOKUP="$SCRIPT_DIR/route_lookup.py"
BROKEN_ROUTES="$TEST_ROOT/routes-missing-field.json"
python3 -c '
import json
with open("'"$SCRIPT_DIR"'/routes.json") as f:
    doc = json.load(f)
del doc["routes"][0]["fallback"]
with open("'"$BROKEN_ROUTES"'", "w") as f:
    json.dump(doc, f)
'
set +e
ERR="$(python3 -c "
import sys
sys.path.insert(0, '$SCRIPT_DIR')
import route_lookup
route_lookup.ROUTES_PATH = __import__('pathlib').Path('$BROKEN_ROUTES')
route_lookup.main()
" --list 2>&1)"
RC=$?
set -e
[ "$RC" -ne 0 ] || fail "malformed routes.json (missing field) did not fail"
[[ "$ERR" == *"missing required key"* ]] || fail "malformed routes.json error did not name the missing key: $ERR"
[[ "$ERR" == *"fallback"* ]] || fail "malformed routes.json error did not name the specific field: $ERR"
pass "route_lookup.py rejects a structurally malformed routes.json"

# 16. The real, shipped routes.json actually validates and round-trips through
#     both output contracts route_lookup.py promises (--list and --task).
python3 "$LOOKUP" --list >/dev/null || fail "shipped routes.json failed --list"
OUT="$(python3 "$LOOKUP" --task bulk)" || fail "shipped routes.json failed --task bulk"
[ "$(printf '%s\n' "$OUT" | wc -l | tr -d ' ')" -eq 6 ] || fail "route_lookup.py --task must emit exactly 6 lines"
pass "shipped routes.json validates and both output contracts hold"

# 17. A read-only reply that only narrates progress exits 0 but is not a result:
#     classified EX_EMPTY (3) with the note as evidence, not passed off as success.
STUB="I have started the workspace-wide scan for any remaining references. I will review the results as soon as the search completes."
set +e
OUT="$(MOCK_AGY_REPLY="$STUB" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --json --dir "$WORKDIR" \
  stub-test 2>"$TEST_ROOT/stub.err")"
RC=$?
set -e
[ "$RC" -eq 3 ] || fail "progress-note reply returned $RC instead of 3"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is False
assert d["text"] is None
assert "non-answer" in d["error"]
' || fail "non-answer JSON failure envelope"
grep -q "progress note, not a result" "$TEST_ROOT/stub.err" || fail "non-answer was not reported"
# Other phrasings of the same non-answer, incl. curly apostrophes and a timestamp.
for stub in "I’ll now review the results once the scan finishes." \
            "The scan is running; results will follow at 10:30." \
            "We have kicked off the audit and will share the findings when the audit is done."; do
  set +e
  MOCK_AGY_REPLY="$stub" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
    DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --dir "$WORKDIR" \
    stub-variant >/dev/null 2>&1
  RC=$?
  set -e
  [ "$RC" -eq 3 ] || fail "progress-note variant returned $RC instead of 3: $stub"
done
assert_no_runtime
pass "progress-note reply is a failure, not a silent success"

# 18. A non-answer is a fallback trigger like empty output: with a non-claude
#     driver, bulk retries once on claude and succeeds.
OUT="$(MOCK_AGY_REPLY="$STUB" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=codex "$ROUTER" --task bulk --no-auto-escalate --json --dir "$WORKDIR" \
  stub-fallback-test 2>/dev/null)" || fail "non-answer did not fall back"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is True and d["fallback_used"] is True and d["executor"] == "claude"
' || fail "non-answer fallback envelope"
assert_no_runtime
pass "non-answer triggers the evaluated fallback"

# 19. Short real answers are not mistaken for progress notes.
for reply in "NONE FOUND" "I will flag one hit: src/app.ts:42 still points at the old path." \
             "Found 2 references in README.md; both already updated." \
             "I will report two bugs: the parser drops the last line, and the retry never resets." \
             "The lock is released once the request completes." \
             "Found two bugs. The scan is still running."; do
  OUT="$(MOCK_AGY_REPLY="$reply" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
    DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --dir "$WORKDIR" \
    short-answer 2>/dev/null)" || fail "short real answer rejected: $reply"
  [ "$OUT" = "$reply" ] || fail "short real answer altered: $OUT"
done
assert_no_runtime
pass "short real answers pass the non-answer check"

# 20. codex ignores an inherited OPENAI_API_KEY when auth.json is a ChatGPT
#     login (a stale key 401s every call), keeps it for API-key logins, and
#     DELEGATE_KEEP_OPENAI_API_KEY=1 overrides.
CHATGPT_HOME="$TEST_ROOT/codex-chatgpt"; APIKEY_HOME="$TEST_ROOT/codex-apikey"
mkdir -p "$CHATGPT_HOME" "$APIKEY_HOME"
printf '{"auth_mode":"chatgpt","OPENAI_API_KEY":null,"tokens":{}}\n' > "$CHATGPT_HOME/auth.json"
printf '{"auth_mode":"apikey","OPENAI_API_KEY":"sk-test"}\n' > "$APIKEY_HOME/auth.json"
codex_key_seen() {  # $1 = CODEX_HOME, rest = extra env
  local home="$1"; shift
  env "$@" OPENAI_API_KEY=sk-stale PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
    CODEX_HOME="$home" DELEGATE_DRIVER=claude "$ROUTER" --task reason \
    --no-auto-escalate --dir "$WORKDIR" key-test 2>"$TEST_ROOT/key.err"
}
OUT="$(codex_key_seen "$CHATGPT_HOME")" || fail "chatgpt-login codex call"
[[ "$OUT" == *"openai_key="* && "$OUT" != *"openai_key=set"* ]] || fail "stale key reached codex on a ChatGPT login: $OUT"
grep -q "ignoring OPENAI_API_KEY" "$TEST_ROOT/key.err" || fail "dropped key was not announced"
OUT="$(codex_key_seen "$APIKEY_HOME")" || fail "api-key codex call"
[[ "$OUT" == *"openai_key=set"* ]] || fail "API-key login lost its key"
OUT="$(codex_key_seen "$CHATGPT_HOME" DELEGATE_KEEP_OPENAI_API_KEY=1)" || fail "keep-key override call"
[[ "$OUT" == *"openai_key=set"* ]] || fail "DELEGATE_KEEP_OPENAI_API_KEY=1 did not keep the key"
assert_no_runtime
pass "codex drops a stale OPENAI_API_KEY only on ChatGPT logins"

# 21. agy stream-json: the reply comes from the result event, and a refused
#     command is named on stderr and in the JSON error, with the allow-list path.
DENIED_STEP='{"event":"step_update","step_update":{"state":"ERROR","step_type":"tool","tool_name":"run_command","tool_info":{"name":"run_command","parameters":{"CommandLine":"du -sh ."},"error":{"type":"TOOL_ERROR","message":"permission check failed for command \"du -sh .\": user denied permission to run command"}}}}'
STREAM_EMPTY="$DENIED_STEP"$'\n''{"event":"result","result":{"status":"SUCCESS","response":""}}'
set +e
OUT="$(MOCK_AGY_STREAM="$STREAM_EMPTY" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --json --dir "$WORKDIR" \
  denied-test 2>"$TEST_ROOT/denied.err")"
RC=$?
set -e
[ "$RC" -eq 3 ] || fail "denied-and-empty agy run returned $RC instead of 3"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is False and "du -sh ." in d["error"]
' || fail "denied command missing from JSON error"
grep -q -- "  - du -sh \." "$TEST_ROOT/denied.err" || fail "denied command not listed on stderr"
grep -q "antigravity-cli/settings.json" "$TEST_ROOT/denied.err" || fail "allow-list path not given"
STREAM_OK="$DENIED_STEP"$'\n''{"event":"result","result":{"status":"SUCCESS","response":"NONE FOUND"}}'
OUT="$(MOCK_AGY_STREAM="$STREAM_OK" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --dir "$WORKDIR" \
  partial-test 2>"$TEST_ROOT/partial.err")" || fail "stream-json success rejected"
[ "$OUT" = "NONE FOUND" ] || fail "stream-json reply not extracted: $OUT"
grep -q -- "  - du -sh \." "$TEST_ROOT/partial.err" || fail "partial result did not warn about the refused command"
OUT="$(MOCK_AGY_STREAM="$STREAM_OK" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --json --dir "$WORKDIR" \
  partial-json 2>/dev/null)" || fail "stream-json partial JSON run"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is True and d["text"] == "NONE FOUND"
assert d["error"] and "du -sh ." in d["error"]
' || fail "partial success JSON must carry the refused command in error"
# An image run whose tool was refused: no artifact, but the refusal is named
# and --json still gets an envelope.
set +e
OUT="$(MOCK_AGY_STREAM="$STREAM_EMPTY" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task image --json --dir "$WORKDIR" \
  denied-image 2>"$TEST_ROOT/img.err")"
RC=$?
set -e
[ "$RC" -eq 3 ] || fail "refused image run returned $RC instead of 3"
printf '%s' "$OUT" | python3 -c 'import json,sys
d=json.load(sys.stdin)
assert d["success"] is False and "du -sh ." in d["error"]
' || fail "refused image run JSON envelope"
grep -q -- "  - du -sh \." "$TEST_ROOT/img.err" || fail "refused image run did not name the command"
assert_no_runtime
pass "agy stream-json reply extraction and refused-command reporting"

# 22. An agy build without --output-format is not passed the flag (it would
#     reject it) and its plain-text reply still comes through.
OUT="$(MOCK_AGY_OLD=1 MOCK_AGY_REPLY="NONE FOUND" PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" \
  DELEGATE_DRIVER=claude "$ROUTER" --task bulk --no-auto-escalate --dir "$WORKDIR" \
  old-agy 2>/dev/null)" || fail "older agy build broke"
[ "$OUT" = "NONE FOUND" ] || fail "older agy reply altered: $OUT"
DRY="$(MOCK_AGY_OLD=1 PATH="$FIXTURES:$PATH" DELEGATE_DRIVER=claude "$ROUTER" --task bulk --dry-run x)"
[[ "$DRY" != *"--output-format"* ]] || fail "older agy was passed --output-format"
DRY="$(MOCK_AGY_TEXTJSON=1 PATH="$FIXTURES:$PATH" DELEGATE_DRIVER=claude "$ROUTER" --task bulk --dry-run x)"
[[ "$DRY" != *"--output-format"* ]] || fail "text/json-only agy was passed stream-json"
DRY="$(PATH="$FIXTURES:$PATH" DELEGATE_DRIVER=claude "$ROUTER" --task bulk --dry-run x)"
[[ "$DRY" == *"--output-format stream-json"* ]] || fail "current agy was not passed --output-format"
assert_no_runtime
pass "stream-json flag only when the agy build supports it"

# 23. A promoted write run that creates its named file but replies with nothing
#     succeeds - the file is the result - instead of failing as empty output.
rm -f "$WORKDIR/silent.md"
OUT="$(MOCK_AGY_WRITE=silent.md MOCK_AGY_STREAM='{"event":"result","result":{"status":"SUCCESS","response":""}}' \
  PATH="$FIXTURES:$PATH" TMPDIR="$RUNTIME_ROOT" DELEGATE_DRIVER=claude "$ROUTER" --task bulk \
  --dir "$WORKDIR" 'Map the tree and save the result to silent.md' 2>/dev/null)" \
  || fail "silent write run with its file written was failed"
[[ "$OUT" == *"wrote: silent.md"* ]] || fail "silent write run did not report the file: $OUT"
assert_no_runtime
pass "silent write run counts its written file as the result"

printf 'PASS: %s regression groups\n' "$PASS"
