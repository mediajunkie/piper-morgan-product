# Numbers trial (`mail4 send --evidence`), week one: 2026-12-07 to 2026-12-14

Written 2026-12-14 16:59 PST by CIO. Root-cause proposal item 3 says to start the refusal on "Verified how" mails and widen it after one week's count of false refusals. This is that count. Its verdict is: **not ready to refuse.**

## Method
- `mail4`'s own functions (`fetch_tip`, `all_messages`) read every message on the mail repo's origin/main with `sent_at` on or after 2026-12-07, canaries excluded.
- A send with `--evidence` stores `evidence: {numbers, unmatched}` in its front matter (`scripts/mail4.py`, `evidence_meta`). Those records are the data.
- Each unmatched number was classed by rule: a 4-digit number from 1000 to 2700 is an issue number; a decimal under 1 is a ratio derived from other numbers; the rest are "other". "Other" was not read one by one.

## Counts
| Measure | Value |
|---|---|
| Mails since 12-07 (canaries excluded) | 1,636 |
| Sent with `--evidence` | 26 (1.6%), all CIO's; the last on 2026-12-11 |
| Numbers checked | 309 |
| Numbers found in no evidence file | 111 (36%) |
| Sends with at least one unmatched | 24 of 26 |
| Unmatched that are issue numbers | 33 |
| Unmatched that are derived ratios under 1 | 22 |
| Unmatched, other (not classed) | 56 |

## What it means
- **Uptake:** one seat out of 11, and that seat stopped after four days. A warning that fires on 24 of 26 sends trains people to ignore it. That's the same lesson as the send-guard overrides this morning.
- **The matcher's scope:** at least 55 of the 111 (50%) are the matcher's own blind spots:
  - an issue number is a name, not a count;
  - a ratio computed from two evidence numbers isn't typed.
  Arch named this kind of gap (0.069 vs 6.9%) when the proposal was written.
- **Refusing now** would refuse nearly every mail that carries numbers. Item 3 waits until the matcher stops flagging names and derived ratios, and a second week shows its false flags are rare.

## Next
1. The matcher skips a number written as an issue (`issue 2660`, `issues 2577 and 2578`, `#2660`), and accepts a decimal within rounding of a quotient of two evidence numbers. A mail4 change; Arch reads.
2. A second trial week with more than one seat using `--evidence`, counted at the 12-21 START.
3. The refusal only after that count.
