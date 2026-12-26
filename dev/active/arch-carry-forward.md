---
last_updated: 2026-12-26 06:29
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## State at 12-26 START (re-verified: 2845 branch dc4814149a still unlanded, no promotion yet, 2846/2841/2807/2808/2819 open with no build branch)

## State at 12-25 STOP

- **Send block cleared** by xian in session (12-25 evening). All held replies were sent; ids are in the 12-25 log and Exec fyi 01MAR9VCECRWQSNY5JC1M0VNYZ. If `mail4.py send` is refused again: do not retry or route around it; message Exec in-session at once and put it at the top of the Drain line.
- **Landed 12-25, not served:** 2842, floor guard (2835/2841), 2844, 2837, 2839+2840, 2816, 2843, 2812 (Lead); 2834, 2848 (CIO). Validated by me (method corrected in 01MARD4ESB; matches HOST 01MARCGP4Y). Lead promotes in the 12-26 window; Web's served reads follow.

## Next reads (each has a trigger)

- **2845** (`lead/2845-docs-out-of-image`, `dc4814149a`): Arch PASS 01MARC56189C, HOST custody PASS 01MARCGP4Y. Waits on xian's yes via Exec. On landing: validate the squash against `dc4814149a`; after it ships, read Web's beta read (revert-not-patch).
- **2848 follow-up**: landed 2366e7cc55, validated 12-26 START (0-line diff from 92031464c0). Done.
- **2846** (delete SemanticIndexingService): ruled on the issue; Lead builds per PPM order (after 2807/2808/2819 and the 2841 router fix). Review on build; PatternRecognitionService is a separate rule-0 question if the build's sweep confirms.
- **2841 router fix** PLANNED: needs the full-corpus x1 table and the sentinel rows; `accounts` nit rides its tip; 2847 may share the PLANNED.
- **2807, 2808, 2819:** builds from rulings; review on arrival.
- **2849, 2850** (PIPER.defaults folders; dead /docs links): PPM placed Q; measure first.

## Lesson from 12-25

- In zsh, never `for f in $F` over a newline list: use `${(f)"$(...)"}`. My landing loop printed "none" from unsplit paths (memory: zsh_no_word_split_use_arrays_for_file_lists).
