#!/usr/bin/env bash
# Saves today's Webtop token into ~/.homework-bot.env WITHOUT showing it on screen.
# Usage: bash deploy/set-token.sh   (then paste the token, press Enter)
ENV="$HOME/.homework-bot.env"
read -r -s -p "Paste the webToken (nothing is shown), then Enter: " T; echo
T="$(printf '%s' "$T" | tr -d '[:space:]')"
T="${T#WT:}"
if [ "${#T}" -lt 100 ]; then echo "too short (${#T} chars) - not saved"; exit 1; fi
grep -v '^#\?[[:space:]]*WEBTOP_TOKEN=' "$ENV" > "$ENV.tmp" 2>/dev/null || true
printf 'WEBTOP_TOKEN=%s\n' "$T" >> "$ENV.tmp"
mv "$ENV.tmp" "$ENV"; chmod 600 "$ENV"
echo "saved (${#T} chars)"
