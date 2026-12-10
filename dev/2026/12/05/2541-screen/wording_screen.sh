#!/bin/zsh
# Issue 2541, rule 7: screen one catalog wording x6 on the eleven rows (Arch, mail 01M94C7K9E).
# usage: wording_screen.sh LABEL PROVIDER OUTFILE   (the wording must already be in workflow_entries.py)
LABEL=$1; P=$2; OUT=$3; TMP=$4
: > $OUT
if [ $P = openai ]; then K="OPENAI_API_KEY=$PIPER_SEAT_OPENAI_KEY"; else K="ANTHROPIC_API_KEY=$PIPER_SEAT_ANTHROPIC_KEY"; fi
for PH in "based on what?" "what shipped recently" "I need a progress report" "What does this document say?" "schedule check for today" "can you run an impact analysis on this change" "when was the last time I worked on this" "how many bags did section 2 collect in harbor-report.pdf?" "what does harbor-report.pdf say about section 3?" "summarize the document" "analyze the file I uploaded"; do
  for n in 1 2 3 4 5 6; do
    R=$(env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_CUSTOM_HEADERS -u OPENAI_API_KEY PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 "$K" ../lead/venv/bin/python scripts/inversion_phase1_shadow_score.py --phrase "$PH" --provider $P --max-usd 0.03 --out $TMP 2>&1 | grep -E "^COST|Traceback")
    V=$(grep -i -F "| $(echo "$PH" | cut -c1-30)" $TMP | tail -1 | awk -F'|' '{print $5 "|" $6}')
    echo "$LABEL | $P | $PH | $n | $V | $(echo "$R" | grep -o '\$[0-9.]*' | head -1)" >> $OUT
  done
done
