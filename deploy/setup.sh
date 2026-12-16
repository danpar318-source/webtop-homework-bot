#!/usr/bin/env bash
# One-time setup on an Ubuntu 22.04/24.04 VM (Oracle Cloud Always Free, Jerusalem).
# Run as the default user (ubuntu):  bash deploy/setup.sh
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/danpar318-source/webtop-homework-bot}"
DIR="$HOME/webtop-homework-bot"

SUDO=""; command -v sudo >/dev/null && SUDO="sudo"
$SUDO timedatectl set-timezone Asia/Jerusalem 2>/dev/null || true
$SUDO apt-get update -y
DEBIAN_FRONTEND=noninteractive TZ=Asia/Jerusalem $SUDO apt-get install -y git python3-venv python3-pip python3-dev build-essential cron tzdata

[ -d "$DIR/.git" ] && git -C "$DIR" pull --ff-only || git clone "$REPO_URL" "$DIR"
cd "$DIR"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m playwright install --with-deps chromium

# secrets file (only you can read it)
if [ ! -f "$HOME/.homework-bot.env" ]; then
  cat > "$HOME/.homework-bot.env" <<'ENV'
MOE_USERNAME=
MOE_PASSWORD=
GREEN_API_INSTANCE=
GREEN_API_TOKEN=
GREEN_API_URL=
GREEN_API_MEDIA_URL=
WA_GROUP_ID=120363430554037804@g.us
ENV
  chmod 600 "$HOME/.homework-bot.env"
  echo ">>> Fill in $HOME/.homework-bot.env (nano $HOME/.homework-bot.env), then run: bash deploy/install-cron.sh"
fi
