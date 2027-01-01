# Router corpus recordings: 2797 (b) stage 2, 2027-01-01

- **Script:** `scripts/inversion_phase1_shadow_score.py --provider anthropic --max-usd 2.85`, the full corpus once per arm (662 rows, 663 calls an arm).
- **Commits:** the main arm ran on `2721cda966` (origin/main that morning); the candidate arm on `dee459d986` (`lead/2797b-date-first-example`).
- **Model:** `anthropic:claude-haiku-4-5`, 662 of 662 rows on each arm; 0 errors, 0 refused.
- **Date:** Fri 2027-01-01, main arm from 06:53 PST, candidate arm from 07:05 PST.

Each arm has its report (`.md`, as the script wrote it) and its output (`.stdout.txt`). The output keeps every per-row line, every `llm_usage` line and the closing `served`, `router` and `COST` lines. Three kinds of start-up and timing log lines are left out (`default_workflows_registered`, `workflow_registered`, `llm_provider_phases`: about 3 MB an arm, no row data).

Result: 16 of 662 rows route to a different action on the candidate; CXO's verdict was NO-GO as counted (`docs/internal/architecture/current/date-first-2797b-stage2-verdict-cxo-2027-01-01.md`).

Kept under Arch's ruling of 2027-01-01 (mail 01MB8XZG9WZYWWFKM7W8QB4HRJ): every paid full-corpus arm's per-row output is committed here, in the same push as its ACTUAL mail.
