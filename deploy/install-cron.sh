#!/usr/bin/env bash
# Every 10 minutes between 12:00 and 14:10 Israel time, Sunday-Friday.
# The bot itself decides what is due (12:00 / 13:30 checks, 14:00 "no homework").
set -euo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"
chmod +x "$DIR/deploy/run.sh"
LINE="*/10 12-14 * * 0-5 $DIR/deploy/run.sh"
( crontab -l 2>/dev/null | grep -v 'deploy/run.sh' ; echo "CRON_TZ=Asia/Jerusalem" ; echo "$LINE" ) | awk '!seen[$0]++' | crontab -
crontab -l
sudo systemctl enable --now cron
