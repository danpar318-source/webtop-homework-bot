#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
set -a; while IFS= read -r l; do [[ "$l" == \#* || "$l" != *=* ]] && continue; k="${l%%=*}"; v="${l#*=}"; export "$k=$(echo "$v" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//;s/\r$//')"; done < "$HOME/.homework-bot.env"; set +a
.venv/bin/python deploy/wa-debug.py
