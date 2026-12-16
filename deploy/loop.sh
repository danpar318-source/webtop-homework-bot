#!/usr/bin/env bash
# For machines without cron (e.g. Termux + proot Ubuntu on an old Android phone).
# Wakes every 5 minutes; between 12:00 and 14:20 Israel time, Sun-Fri, runs the bot every 10 minutes.
DIR="$(cd "$(dirname "$0")/.." && pwd)"
export TZ=Asia/Jerusalem
last=0
while true; do
  dow=$(date +%w); hm=$((10#$(date +%H%M))); now=$(date +%s)
  if [ "$dow" -le 5 ] && [ "$hm" -ge 1200 ] && [ "$hm" -le 1420 ] && [ $((now-last)) -ge 540 ]; then
    bash "$DIR/deploy/run.sh"; last=$(date +%s)
  fi
  sleep 60
done
