#!/usr/bin/env bash
# Cron entry point: loads secrets, runs the bot. Extra args are passed to the bot.
set -uo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
set -a; . "$HOME/.homework-bot.env"; set +a
export TZ=Asia/Jerusalem STATE_FILE="$HOME/homework-state.json" DEBUG_DIR="$HOME/homework-debug"
cd "$DIR"
echo "=== $(date '+%F %T') ===" >> "$HOME/homework-bot.log"
.venv/bin/python -m bot.main "$@" >> "$HOME/homework-bot.log" 2>&1
