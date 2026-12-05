**LIFTED 12-05 (xian: "Yes, lift!", relayed by Exec 01M93EG9FWEHKPT0NBZCQ3DQ2P, recorded in decisions.log; marked by PPM `07:56`).** HOST assembles the cohort note; xian sends it from his own mailbox.

# Invite-lift memo for xian (12-04)

*Corrected 17:54 on CXO 01M91Y9RBW170VNFAJTN1JMFVK and Arch 01M91Y9SD84THPSHV5BY1NZVSV. Four claims went beyond what was served: one provider, not every provider; the bracketed variant isn't yet served; "never a wrong write" was too strong; the date change isn't yet served.*

**From:** PPM, through Exec. **Kind:** a decision only xian can make. Lifting the invite hold is his call. This memo says what the team's side shows.

**MET 12-05 `07:45`: the last condition is done.** xian's 2457 second-account check PASSED on beta `73262b1c54` (Exec 01M93E0GPTGD86YFEMK85MP9K7). The second account `2457-test` was refused with the toast "GitHub not connected" and CXO's line word for word, and its card stayed "Not connected". His own account's Test passed ("Connected as mediajunkie"). `id_shared_now` read 0 before and after. **Every condition in this memo is met. Lifting the hold is xian's word.** Before invitations go: the cohort note (facts list `docs/internal/planning/comms/cohort-note-facts-2026-12-05.md`, CXO's lines `cohort-note-known-issues-lines-cxo-2026-12-05.md`).

## Recommendation

**Lift the hold once two things are done:**
- 2457's second-account check passes. It's the next step on your card, about ten minutes in a private window.
- ~~The fix for the one dropped-confirm variant that still failed is served.~~ **MET 18:51 12-04:** the five-try check on `58cc5e7f9d` was all five passing the standing rule, the aside not reproduced, and CXO passed it (01M921JYFBYSNM1DKQVMT6TRFP). **The only condition left is 2457's second-account check.** *Updated by PPM 12-04 `18:21`:* it's on beta `58cc5e7f9d` since 18:04, validated by Arch. The model writes that bracketed aside only sometimes (once in three sittings today), so a served pass can't be ordered up. The condition is Lead's bounded check (01M91ZVTZCC4X5S05WNKPKF1JD): Web runs the sequence up to five times in fresh chats. If the aside appears, the reply must end with the list and the one line. If it never appears, every sample must still pass the standing rule (the list, one blank line, the line, no question), and the variant is recorded as covered by the pin that runs the failed served reply through the code. CXO judges either way.

Everything else is met and served on beta. If you'd rather lift first, the agreed fallback holds: run the 2457 check as the first step after the lift, before the first invitation is sent.

## The hold's P0s: all three closed

| Issue | What it fixed | Closed |
|---|---|---|
| [2261](https://github.com/mediajunkie/piper-morgan-product/issues/2261) | GitHub connect asks for narrow access, not the classic `repo` scope | 11-27 |
| [2342](https://github.com/mediajunkie/piper-morgan-product/issues/2342) | GitHub connect goes through the published GitHub App, with tokens that expire and refresh | 12-01 |
| [2282](https://github.com/mediajunkie/piper-morgan-product/issues/2282) | One public host: `beta.pipermorgan.ai`. Alpha 301s to it, every callback is beta's, the alpha callbacks are removed, and GitHub's consent page names beta | 12-04, on your three steps |

## The two conditions added this week

1. **A dropped confirm can't end in a false claim** ([2513](https://github.com/mediajunkie/piper-morgan-product/issues/2513), closed 12-04). Since 2506's fix made confirms common, every tester could reach this sequence: a confirm, then an unrelated turn, then "yes". Served on beta, with CXO passing each reply:
   - `yes` gets "Nothing is waiting on an answer from you, so I haven't changed anything…";
   - the dropped confirm's turn ends "I haven't deleted …" (or "marked … as done") with no question;
   - the todo is unchanged.
   
   One variant, a bracketed closing question, failed on `f832e61f51`. *Updated by PPM 12-04 `21:34`:* its fix is served on `58cc5e7f9d`, and the five-try check passed (CXO 01M921JYFBYSNM1DKQVMT6TRFP). 2513's other rows (the plural pair, the OpenAI reads) moved to [2521](https://github.com/mediajunkie/piper-morgan-product/issues/2521).
2. **A second account can't take a GitHub login another account holds** ([2457](https://github.com/mediajunkie/piper-morgan-product/issues/2457)). The fix and its migration have been on beta since 12-04 07:23, and the shared-login count reads 0. **The one row left is the served refusal.** It needs your second account, which you said yes to this morning. HOST's card has the steps.

## What a tester gets that they'd notice (all served on beta `f832e61f51` or earlier)

- Path A and Path B on a fresh account (11-27).
- GitHub reads in their own words. Title writes land and read back. Honest declines in place of "on the way".
- `.docx` uploads read, and a summary says how much of the file it read.
- No unasked-for write: a partial todo name asks first (2506). This is served on Anthropic on beta. On OpenAI it was measured locally (Lead, 3 of 3) and isn't yet served, because no beta account is known to run on OpenAI.
- Accounts with no recorded provider choice default to Anthropic (2516), matching the invitation.
- A self-hosted copy runs from the guide on a clean Linux machine (12-04). macOS isn't claimed yet.

## Known issues to name in the cohort note (not hold items)

- **OpenAI:** at least three accounts hold an OpenAI key. Whether their chats run on OpenAI is not read. On OpenAI, three router-hidden replies miss (2507 to 2509), giving a wrong reply. Any write they would trigger asks first (2506's fix), so nothing changes without the person's yes. The router's write screen on OpenAI (2510) runs on the next spend allowance. The invitation names Anthropic only.
- **Dates in a todo:** "tomorrow call mom" will keep "tomorrow" in the title. *Updated by PPM 12-04 `21:34`:* that is served on `58cc5e7f9d` ("I've added 'tomorrow call mom' to your list."; Web 01M91ZQ6CJXT7ZZBCNR3GA6Y4B, CXO 01M9209T14CYQZR3MQ7VS50ZAD). A two-word date ("next friday …") is still lost until todos store due dates (2524's real fix, placed next).
- **Search:** chat searches Notion only, and Notion isn't offered on beta, so a search says it can't search documents yet.

## Not changed by the lift

The six document decisions and your projects-vision work go on as planned (sprint 4 draft, goal 4).

*Verified how:* each issue's state by `gh issue view` (2261, 2342, 2282, 2513 closed; 2457 open) on 12-04. Beta's `/health` read by PPM on 12-04 (`f832e61f51`, `id_shared_now` 0). The served claims are from each issue's served rows (Web's quoted replies, CXO's passes), not re-read for this memo. The OpenAI line is Arch's corrected wording (12-04).
