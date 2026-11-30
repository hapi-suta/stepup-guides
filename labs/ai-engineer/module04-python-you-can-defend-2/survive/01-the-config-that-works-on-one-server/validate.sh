#!/usr/bin/env bash
# validate.sh - AI Engineer Module 04, Scenario 01: The Config That Works on One Server
# Runs ON the ai-lab server as ec2-user. Checks side effects only: the rolled-out config
# is still there and unchanged, pgoncall reads it (and a ~ from the environment too),
# real failures still fail clearly, and your tests (including a new one) pass.
# On success the config file is put back the way it was before the scenario.
set -uo pipefail

DIR="$HOME/agentic-ai"
CONFIG="$DIR/pgoncall.json"
STATE="$HOME/.chaos-aieng-m04-01"
PY="$DIR/.venv/bin/python"
PG="$DIR/.venv/bin/pgoncall"
OUT="$(mktemp)"; ERR="$(mktemp)"; BAD="$(mktemp --suffix=.json)"; OTHER="$(mktemp --suffix=.json)"
ALT="$HOME/.chaos-aieng-m04-01.d"
trap 'rm -f "$OUT" "$ERR" "$BAD" "$OTHER"; rm -rf "$ALT"' EXIT
mkdir -p "$ALT"
head -3 "$DIR/data/postgresql.log" > "$ALT/pg.log"
echo '{"log_file": "~/.chaos-aieng-m04-01.d/pg.log"}' > "$OTHER"
PASSED=0; FAILED=0
check() { if eval "$2" >/dev/null 2>&1; then echo "  PASS  $1"; PASSED=$((PASSED+1)); else echo "  FAIL  $1"; FAILED=$((FAILED+1)); fi; }
clean() { env -u PGONCALL_LOG -u PGONCALL_CONFIG "$@"; }

echo "== Validating: The Config That Works on One Server =="
check "the rolled-out config is still in place, unchanged" \
  "$PY -c \"import json,sys; sys.exit(json.load(open('$CONFIG')) != {'log_file': '~/agentic-ai/data/postgresql.log', 'top': 5})\""
check "pgoncall summary works with it, from any folder" \
  "cd /tmp && clean '$PG' summary > '$OUT' && grep -qx 'records: 15' '$OUT'"
check "the top setting from the config is used (4 distinct errors shown)" \
  "cd /tmp && clean '$PG' summary --format json | $PY -c \"import json,sys; sys.exit(len(json.load(sys.stdin)['top_errors']) != 4)\""
check "a ~ path in a config file is really read (a different 3-line log)" \
  "cd /tmp && PGONCALL_CONFIG='$OTHER' env -u PGONCALL_LOG '$PG' summary --format json | $PY -c \"import json,sys; sys.exit(json.load(sys.stdin)['records'] != 3)\""
check "a ~ in PGONCALL_LOG works too (the fix is not only in the file layer)" \
  "cd /tmp && PGONCALL_LOG='~/agentic-ai/data/postgresql.log' env -u PGONCALL_CONFIG '$PG' summary --format json | $PY -c \"import json,sys; sys.exit(json.load(sys.stdin)['records'] != 15)\""
check "a log that really is missing still fails: exit 1, one line on stderr naming it" \
  "cd /tmp && PGONCALL_LOG=/no/such/dir/pg.log env -u PGONCALL_CONFIG '$PG' summary > '$OUT' 2> '$ERR'; [ \$? -eq 1 ] && [ ! -s '$OUT' ] && grep -q '/no/such/dir/pg.log' '$ERR'"
check "an unknown setting is still rejected (validation was not removed)" \
  "echo '{\"tpo\": 1}' > '$BAD' && cd /tmp && PGONCALL_CONFIG='$BAD' env -u PGONCALL_LOG '$PG' summary > /dev/null 2> '$ERR'; [ \$? -eq 1 ] && grep -q tpo '$ERR'"
check "all your tests pass" "cd '$DIR' && clean $PY -m pytest -q"
check "you added a test for this incident" \
  "[ -f '$STATE.tests' ] && [ \"\$(grep -c '^def test_' '$DIR'/tests/test_*.py | awk -F: '{s+=\$2} END {print s}')\" -gt \"\$(cat '$STATE.tests')\" ]"

if (( FAILED == 0 )); then
  if [[ -f "$STATE.pgoncall.json" ]]; then
    mv "$STATE.pgoncall.json" "$CONFIG"
    echo "  (your earlier pgoncall.json has been put back)"
  else
    rm -f "$CONFIG"
    echo "  (the rolled-out pgoncall.json has been removed; the defaults apply again)"
  fi
  rm -f "$STATE.tests" "$STATE.injected"
  echo "== RESOLVED: $PASSED passed =="
  exit 0
fi
echo "== NOT RESOLVED: $PASSED passed, $FAILED failed =="
exit 1
