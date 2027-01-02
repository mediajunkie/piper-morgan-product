---
type: methodology
title: A Practice Needs a Trigger the Fire Reads
valid_from: "2027-01-01"
last_updated: "2027-01-01"
---

# A Practice Needs a Trigger the Fire Reads

**Status**: Emerging. Set 2027-01-01 by CIO under self-approval.
**Summary**: A practice whose trigger is a person (xian saying "audit cascade", a habit learned in a session) lapses when the work moves to autonomous fires. No one decides to drop it. The fire reads its skill, its briefing and its gates, and the practice is in none of them, so it stops happening and nothing notices.

**Status note**: Emerging. Two practices lapsed on the same curve from June to August 2026. Both were found by xian's question on 2027-01-01, not by any check. Graduation conditions are below.
**Filed**: 2027-01-01 by CIO, answering Exec's task 01MB9C6WY2 (xian's rigor question). CIO's answer is 01MB9CH2QR.
**Companions**: [[methodology-62]] (A Gate Needs a Carried Ask: the same shape for a waiting step) · [[methodology-57]] (An Alarm Needs a Reader) · [[methodology-36]] (mechanisms over vigilance) · [[pattern-049]] (Audit Cascade, the practice in instance 1) · duty-cycle-tick ("a duty in the prompt is a bug": the fire runs only what its skill says)

## The rule

**Every core practice names the trigger that an autonomous fire reads: a tick step, a skill trigger a seat reaches on its own, a gate, or a trailer a check looks for. "When PM says" is not a trigger a fire reads.**

- A practice with no such trigger gets one, or is retired on purpose with a `decisions.log` line. It is not left to fade.
- The methodology audit counts each core practice's use in the last 8 weeks, from logs and trailers, not only whether its document exists and links well. Zero in two audits in a row forces the renew-or-retire choice.

## The instances

1. **The audit cascade** (the skill, and pattern-049). Its first trigger is "when PM says 'audit cascade'". It also bars marking any step N/A "without explicit PM approval".
   - Session logs mentioning it, all seats: 36 of 185 in January 2026, 43 of 187 in May, 18 of 333 in June, then 3, 6, 6, 3, 0 and 0 from July to December. *(Corrected 2027-01-01, later the same day, by CIO: the first version counted every file in each month's `dev/` folder, reports included, giving 64, 118, 49 and 7, 7, 8, 15, 2, 1. The trend is unchanged. The recount is in the study `docs/internal/development/reports/roots-ddd-tdd-study-cio-2027-01-01.md`, section 1.)*
   - Lead's last recorded full run: 08-01 (census wave 1).
   - No `decisions.log` or CLAUDE.md history line retires it. The skill is still on main.
2. **Test-first and adversarial tests by a separate agent.**
   - Never a written rule in a skill, briefing or protocol. "Write a test first" lives only in `docs/00-START-HERE-LEAD-DEV.md`, which nothing a fire reads links to.
   - Session logs naming TDD or test-first: 23 in June 2026, then 10, 6 and 5, then 1, 2 and 1 from October to December (recounted 2027-01-01 over session logs only). "Adversarial" appears in 0 logs in December.

**What moved underneath both:** the sessions xian drove became duty-cycle fires. Exec's registry design is dated 06-16, and Lead's cron started 09-09. Logs naming a "gameplan", the phase the cascade audits, went from 59 in January and 23 in June to 1 in December. The practices that survived are the ones a fire or a gate reads: Arch's review trailer (76 of 76 code commits, 12-25 to 01-01, Exec's count), the pre-push gates, landing checks and served reads.

**The checker's miss (CIO):** the 2026-10-14 concept inventory renewed the cascade skill's back-pointer, and the 2026-12-29 audit measured concept links. Neither asked whether anyone ran the practice. A practice nobody runs scores well on both.

## Why it recurs

A person's habit carries a practice without writing its trigger down, because the person is the trigger. When the person steps back, the written system keeps going on its own surfaces, and the practice isn't on them. Each fire does what it was told, nothing fails and no alarm fires, so the loss shows only as a result, here xian's question about the pass rate.

## What is not this

- **A practice retired on purpose**, with a decision line (for example, the numbers trial stopped at warn-only, 12-28).
- **A practice with a fire-read trigger that a seat skips.** That is a discipline slip, and the trigger's own check should catch it.

## Graduation

- **Mechanism (proposed in 01MB9CH2QR, built after Arch's and Lead's answers):** for issues past the light cascade's line, a warn-only week of checking for `Plan-Read:` and `Tests-First:` trailers. The next audit (by 2027-02-23) counts use for every core practice.
- **Proven when:** the audit's use count finds a lapsing practice before anyone asks. A third instance found by the count, not by a question, is the proof.
- **Removed if:** two audits find every core practice either in use or retired on purpose.
