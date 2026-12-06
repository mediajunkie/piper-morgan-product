# Waitlist invitation plan (one page for xian; HOST's sections drafted 17:24 PT 12-05; PPM and CXO fill theirs)

**Status:** DRAFT. Exec asked PPM and HOST for one page xian can act from (his 12-05 words: "All the waitlistees need invite codes, right? what is the plan for that?"). HOST wrote sections 1, 5, 6, 7 and the custody half of 8. PPM owns 2 and 3, CXO the words in 4. No name or address is in this file; nothing is minted or sent.

## 1. Who is on the waitlist (count and roles only)
- The source is Buttondown (the `/try/` form's waiting-list sign-ups). **Only xian can read it:** HOST has no Buttondown access and sees no addresses. The count and the mix by role are therefore **unknown to HOST**; xian (or PPM from his export) states them here before anything is minted: *[count]*, *[by role: practitioners, expert friends, others]*.
- Two waitlist people already named in conversation (a candidate evaluating for a team; one who asked in a LinkedIn thread) are in HOST's private roster, not here.

## 2. When (PPM's readiness bar)
*[PPM: what "ready" means, what is met today (the invite hold lifted 12-05; 2457, 2282, 2261 served; promotions 9 to 13 on beta) and what is not.]*

## 3. Batch size
*[PPM.]* HOST's custody view: start small. The mint script mints up to 20 codes a run (dry run first); a first batch of about five is enough to see a first-turn error before twenty people meet it. Hand-sent is fine for the first batch; 2164 (batch admission) is a build only if the hand path hurts.

## 4. The letter
*[CXO words; reuses the 10-30 letter's "Getting in", "Who sees it", "Your key", "What you're agreeing to" and today's cohort note's known-issues list.]* One email per person, because a code is per person.

## 5. Codes: the steps xian runs (his terminal; his hand)
1. In a terminal on Amber: `cd ~/Development/piper-morgan-product`
2. A dry run that mints nothing: `scripts/mint_prod_invite.sh`
3. The batch, with the count equal to the number of people in this batch (no spares): `scripts/mint_prod_invite.sh --apply 5` (change 5 to the count; the script refuses over 20)
4. The codes print in that terminal. Each goes into one email to one person and nowhere else: not into mail to the team, chat, a repo file or a log.
5. He tells HOST the date, the count and the batch by role (waitlist); I record it without names and with the masked form of each code (first four and last four) if he gives them.
6. A code works once and never expires until used. A person who loses theirs asks him; he mints one more, and tells HOST.

## 6. Where the addresses come from, and where they are kept
- From Buttondown's export, in xian's own hands. The file stays on his machine or in his mailbox; **not in this repo, not in the mail repo, not in a seat's workspace.** The first-wave list HOST holds (names, few addresses) is in a gitignored file beside the roster in the shared checkout, for the cohort note only.
- HOST keeps a private count per batch (date, number, role mix) in the roster, no names.

## 7. What we watch after each batch (who)
- **Codes used** (a count of rows with a used time): a read of the `invite_tokens` table, which is a Fly read, xian's hand; HOST asks for the count the next morning. *[Lead may add a counts-only operator read so this needs no terminal; not built.]*
- **First-turn errors and "I couldn't"** lines in real accounts' chats: Web's served reads on a fresh seat account, and any tester report to support@; CXO reads them.
- **Spend:** each person uses their own Anthropic key, so there is no server spend to meter; the binder's ledger counts only our test runs.
- **HOST's standing check after the lift:** the PDR-008 P2 re-hold (a newly labelled tenancy P0 holds unsent invitations the same hour; HOST tells Exec); I run it each fire.
- Beta's GitHub refresh counters (`id_shared_now` 0) at each fire.

## 8. Decisions that are xian's
1. When "ready" is reached (PPM's bar) and the first batch's size.
2. The letter's words (CXO proposes; his edit).
3. Whether the cohort note and the self-host notes go first (HOST's view: yes, one thing at a time).
4. **Custody, HOST's asks:** he mints himself; one code per person; no spare codes; the raw codes only in his emails; the count back to HOST after each batch; stop the batches if a P2 re-hold fires.
