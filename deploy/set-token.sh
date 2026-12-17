#!/usr/bin/env bash
# Saves today's Webtop token into ~/.homework-bot.env.
# Opens a scratch file in nano: paste the token, save (Ctrl+O, Enter), exit (Ctrl+X).
ENV="$HOME/.homework-bot.env"
TMP="$HOME/token.txt"
: > "$TMP"; chmod 600 "$TMP"
echo "nano opens now. Paste the token, press Ctrl+O then Enter, then Ctrl+X."
sleep 2
nano "$TMP"
T="$(tr -d '[:space:]' < "$TMP")"
: > "$TMP"; rm -f "$TMP"
T="${T#WT:}"
if [ "${#T}" -lt 100 ]; then echo "token too short (${#T} chars) - not saved"; exit 1; fi
grep -v '^#\?[[:space:]]*WEBTOP_TOKEN=' "$ENV" > "$ENV.tmp" 2>/dev/null || true
printf 'WEBTOP_TOKEN=%s\n' "$T" >> "$ENV.tmp"
mv "$ENV.tmp" "$ENV"; chmod 600 "$ENV"
echo "saved (${#T} chars). Now run:  bash deploy/run.sh --force --dry-run; bash deploy/show-log.sh"
