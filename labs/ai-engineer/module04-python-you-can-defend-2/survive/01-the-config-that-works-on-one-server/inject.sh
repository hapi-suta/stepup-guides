#!/usr/bin/env bash
# DESC: Rolls out a pgoncall.json whose log path starts with ~, so pgoncall summary fails although the log is there
# =============================================================================
# SCENARIO 01 - The Config That Works on One Server (AI Engineer, Module 04)
# Runs ON the ai-lab server as ec2-user. Saves any existing pgoncall.json and the
# current test count, then writes the config file "the ops team rolled out".
# Your code is not touched. Only the configuration changes.
# =============================================================================
set -euo pipefail

DIR="$HOME/agentic-ai"
CONFIG="$DIR/pgoncall.json"
LOG="$DIR/data/postgresql.log"
STATE="$HOME/.chaos-aieng-m04-01"

if [[ ! -x "$DIR/.venv/bin/pgoncall" ]]; then
  echo "ERROR: the pgoncall command is not installed. Finish Module 04 Build 03 first." >&2
  exit 1
fi
if ! grep -q 'def main(argv' "$DIR/pgoncall/cli.py" 2>/dev/null; then
  echo "ERROR: pgoncall/cli.py has no main(argv). Finish Module 04 Build 04 first." >&2
  exit 1
fi
if [[ ! -f "$LOG" || "$(wc -l < "$LOG")" -ne 15 ]]; then
  echo "ERROR: $LOG is not the original 15-line sample log; restore it before injecting." >&2
  exit 1
fi
if [[ -e "$STATE.injected" ]]; then
  echo "ERROR: this scenario is already injected. Run validate.sh, or remove $STATE.* to start over." >&2
  exit 1
fi

if [[ -f "$CONFIG" ]]; then
  cp -p "$CONFIG" "$STATE.pgoncall.json"
fi
grep -c '^def test_' "$DIR"/tests/test_*.py | awk -F: '{s+=$2} END {print s}' > "$STATE.tests"
printf '%s\n' '{"log_file": "~/agentic-ai/data/postgresql.log", "top": 5}' > "$CONFIG"
touch "$STATE.injected"

echo ""
echo "============================================================"
echo "  ALERT: pgoncall summary fails on the on-call server"
echo "  It works on Prof. Happy's server. Same code, same"
echo "  version. The only change: the ops team rolled out a"
echo "  config file so every server shows the top 5 errors."
echo "============================================================"
echo ""
