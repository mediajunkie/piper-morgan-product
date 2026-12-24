# Exec's card page

xian's Piper asks as cards, built from `dev/active/exec-attention-cards.json` (the feed Janus's rollup also reads). Copied 2026-12-24 from Janus's kit (designinproduct `docs/conventions/attention-cards-kit/`), then changed for Piper. Prototype: `dev/active/exec-attention-rollup-current.html` stays the board of record until xian says otherwise.

Build to a scratch folder. **Don't commit the built page.**

    python3 scripts/exec-cards-page/build.py --cards dev/active/exec-attention-cards.json --out OUT/index.html --agent Exec --title "Piper: what needs you" --sprint 5 --below dev/active/exec-cards-page-below.html --banner "One line."

Then update the artifact, slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`, with `publish_files` (`base_version` from `get_artifact`; leave `shared_live` out).

**Every fire and every wake:** `db_list` on `answers` and `notes`. Act on or relay each one in full, check that a "done" is true, tell Janus the same hour, then set a note's `relayed` text. An answered card comes off the feed; its id is never reused.

**What differs from the kit:** a `sprint` field and tile; `steps` (`text`, `url`, `copy`) with Copy buttons and an optional `brief` shown in place of `briefing` when a card has steps (Janus's page ignores all three, so `briefing` must stand alone); `--below` for the sprint state; the open card, the filter and typed text survive a page update.
