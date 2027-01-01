# Router corpus recording: main against itself, 2027-01-01

- **Script:** `scripts/inversion_phase1_shadow_score.py --provider anthropic --max-usd 2.85`, the full corpus once (662 rows).
- **Commit:** main at `2205827ca2`. The first pass it is compared with ran that morning on `2721cda966` and is kept in `../2027-01-01-2797b-stage2/main-2721cda966.stdout.txt`. The rendered corpus request is byte-identical on both commits (`router_batch.py render --samples 1 --corpus`, 662 requests, SHA-256 beginning `cfa881a051a172a3`, rendered before and after this pass).
- **Model:** `anthropic:claude-haiku-4-5`, 661 of 662 rows answered; row 515 got no answer (one request timed out).
- **Date:** Fri 2027-01-01, 08:05:57 to 08:18:03 PST.

The report (`.md`) is as the script wrote it. The output (`.stdout.txt`) keeps every per-row line, every `llm_usage` line, the three log lines of the one failed request, and the closing `served`, `router` and `COST` lines; three kinds of start-up and timing log lines are left out, as in the other recordings.

Result: of the 661 rows answered in both passes, 7 route to a different action (rows 59, 100, 166, 374, 407, 586, 657). Five of those seven are among the sixteen rows that moved on the 2797 (b) candidate that morning. This is a measurement with no pass or fail: the floor for the two-stage bar in `docs/internal/architecture/current/router-prompt-change-bar-two-stage-cxo-2027-01-01.md`. It does not change the NO-GO on 2797 (b).
