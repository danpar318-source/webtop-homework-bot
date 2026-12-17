#!/usr/bin/env bash
# Cron entry point: loads secrets, runs the bot. Extra args are passed to the bot.
# The env file is parsed line by line (not sourced) and every value is trimmed:
# phone keyboards often add a trailing space, which breaks logins and API calls.
set -uo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
while IFS='=' read -r k v || [ -n "$k" ]; do
  k="${k//[[:space:]]/}"
  [[ "$k" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
  v="${v%$'\r'}"
  v="${v#"${v%%[![:space:]]*}"}"   # trim leading whitespace
  v="${v%"${v##*[![:space:]]}"}"   # trim trailing whitespace
  export "$k=$v"
done < "$HOME/.homework-bot.env"
export TZ=Asia/Jerusalem STATE_FILE="$HOME/homework-state.json" DEBUG_DIR="$HOME/homework-debug"
cd "$DIR"
echo "=== $(date '+%F %T') ===" >> "$HOME/homework-bot.log"
.venv/bin/python -m bot.main "$@" >> "$HOME/homework-bot.log" 2>&1
