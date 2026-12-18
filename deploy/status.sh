#!/usr/bin/env bash
# Short status: is the loop alive, when did the bot last run, what did it say.
export TZ=Asia/Jerusalem
now=$(date +%s)
if [ -f "$HOME/loop.alive" ]; then a=$((now-$(cat "$HOME/loop.alive"))); echo "loop heartbeat: ${a}s ago"; else echo "loop heartbeat: NONE (loop never ran with this version)"; fi
echo "now: $(date '+%a %d/%m %H:%M')"
L="$HOME/homework-bot.log"
[ -f "$L" ] && echo "last log write: $(date -r "$L" '+%a %d/%m %H:%M')"
grep -E "fetched|keepalive ok|refreshed|unchanged by|nothing due|ERROR|failed" "$L" 2>/dev/null | tail -n 6 | cut -c1-140
