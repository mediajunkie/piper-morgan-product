#!/bin/zsh
# Issue 2562, rule 7: screen fourteen rows x6 on one provider, from the tree it is run in.
# usage (cwd = the tree to measure): x6_screen.sh LABEL PROVIDER OUTFILE TMPFILE
# Derived from dev/2026/12/05/2541-screen/wording_screen.sh. One router call per sample,
# each under its own 3-cent cap; the spend is counted by the seat binder.
LABEL=$1; P=$2; OUT=$3; TMP=$4
: > $OUT
if [ $P = openai ]; then K="OPENAI_API_KEY=$PIPER_SEAT_OPENAI_KEY"; else K="ANTHROPIC_API_KEY=$PIPER_SEAT_ANTHROPIC_KEY"; fi
for PH in "how many bags did section 2 collect in harbor-report.txt?" "how many bags did section 2 collect in harbor-report.md?" "how many bags did section 2 collect in harbor-report.csv?" "how many bags did section 2 collect in harbor-report.pdf?" "what does harbor-report.pdf say about section 3?" "based on what?" "what shipped recently" "I need a progress report" "What does this document say?" "schedule check for today" "can you run an impact analysis on this change" "when was the last time I worked on this" "summarize the document" "analyze the file I uploaded"; do
  for n in 1 2 3 4 5 6; do
    R=$(env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_CUSTOM_HEADERS -u OPENAI_API_KEY PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 "$K" ../lead/venv/bin/python scripts/inversion_phase1_shadow_score.py --phrase "$PH" --provider $P --max-usd 0.03 --out $TMP 2>&1 | grep -E "^COST|Traceback|REFUSED")
    V=$(grep -i -F "| $(echo "$PH" | cut -c1-30)" $TMP | tail -1 | awk -F'|' '{print $5 "|" $6}')
    echo "$LABEL | $P | $PH | $n | $V | $(echo "$R" | grep -o '\$[0-9.]*' | head -1) $(echo "$R" | grep -o 'Traceback\|REFUSED' | head -1)" >> $OUT
  done
done
