#!/usr/bin/env bash
# Prints the important lines of the last run (short, no quoting needed).
LOG="$HOME/homework-bot.log"
[ -f "$LOG" ] || { echo "no log yet: $LOG"; ls -a "$HOME" | head -30; exit 1; }
grep -nE "downloaded|file |submitting|probe|token|clicking|logged in|parsed|fetched|NEW task|Error|reversed" "$LOG" | tail -12
echo "--- last lines ---"
tail -6 "$LOG" | cut -c1-220
