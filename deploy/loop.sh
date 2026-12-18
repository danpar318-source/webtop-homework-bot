#!/usr/bin/env bash
# For machines without cron (e.g. Termux + proot Ubuntu on an old Android phone).
# Wakes every minute. Sun-Fri 12:00-14:20 Israel time: runs the bot every ~9 minutes.
# At all other times: a "keepalive" touch of the Webtop session every 30 minutes, so that the
# token (if Webtop refreshes it on use) never expires and no manual refresh is needed.
DIR="$(cd "$(dirname "$0")/.." && pwd)"
export TZ=Asia/Jerusalem
last=0; lastka=0
while true; do
  date +%s > "$HOME/loop.alive"
  dow=$(date +%w); hm=$((10#$(date +%H%M))); now=$(date +%s)
  if [ "$dow" -le 5 ] && [ "$hm" -ge 1200 ] && [ "$hm" -le 1420 ]; then
    if [ $((now-last)) -ge 540 ]; then bash "$DIR/deploy/run.sh"; last=$(date +%s); lastka=$last; fi
  elif [ $((now-lastka)) -ge 1800 ]; then
    bash "$DIR/deploy/run.sh" --keepalive; lastka=$(date +%s)
  fi
  sleep 60
done
