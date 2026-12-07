# Waitlist invitation plan (one page for xian; HOST's sections drafted 17:24 PT 12-05; PPM and CXO fill theirs)

**Status:** DRAFT. Exec asked PPM and HOST for one page xian can act from (his 12-05 words: "All the waitlistees need invite codes, right? what is the plan for that?"). HOST wrote sections 1, 5, 6, 7 and the custody half of 8. PPM owns 2 and 3, CXO the words in 4. No name or address is in this file; nothing is minted or sent.

## Outcome, 12-07 (recorded by PPM `11:26`, from Exec 01M98ZBKM6)

- **xian invited the whole waitlist on 12-07**, five people, one code each, rather than in batches ("The waiting list is small … The wait list is now empty."). So sections 2 and 3 (the readiness bar and the batch sizes) are **superseded**: there are no more batches from this list.
- **What still applies:** section 7's watch, now over these five. Web and CXO watch for a first-turn failure or a critical report. 2572's Usage page shows who has signed up and used it, once it's on beta.
- **Section 1's tag claim, audited (Web 01M98ZKG4C):** the site's one form (`/try/beta/`) does POST `email` and `tag=beta-waitlist` to Buttondown's embed-subscribe endpoint, verified in source and on the live page. Whether the tag lands is a Buttondown setting: Tags must be switched on (Settings → General → Features), and the docs say the embed should be a plain form post, not a `fetch`. Both are unverified, and only xian can see them. Until one sign-up is seen carrying the tag, the waitlist can't be told apart from the rest of the list by tag. **xian, 12-07 11:53 (Exec 01M9913XDF):** tags need Buttondown's paid Basic plan, so no plan change and no website change for now. Every sign-up is assumed to be for the beta waitlist, and any future newsletter goes to everyone until people ask not to. **HOST's consent view (01M991JKMM):** news to people who signed up through `/try/beta/` is within what its consent box says. Anyone else on the list (added by hand, or from an older form) isn't covered: the first newsletter goes only to addresses xian knows came through the form, and everyone else is asked first. Unsubscribes are honoured the same day.
- **Future sign-ups** go to Buttondown as before, and xian tracks them on the people list (2573) when it exists.

## 1. Who is on the waitlist (count and roles only)
- The source is Buttondown (the `/try/` form's waiting-list sign-ups). **Only xian can read it:** HOST has no Buttondown access and sees no addresses. The count and the mix by role are therefore **unknown to HOST**; xian (or PPM from his export) states them here before anything is minted: *[count]*, *[by role: practitioners, expert friends, others]*.
- **How the list is filled (Web, from the website repo, 01M94FN5S4W2):** the beta page posts the address to Buttondown's embed-subscribe endpoint with a tag `beta-waitlist`; the same list holds other newsletter subscribers under other tags, so the waitlist count is **the count of subscribers with that tag**. Buttondown sends a **double opt-in** confirmation, so only **confirmed** subscribers can be mailed an invitation; the count should say confirmed only. The form requires a privacy-policy checkbox first.
- **Consent (HOST's read of the privacy page text):** it names Buttondown as the processor and lists "if you joined the beta waiting list, your invitation to the private beta" among the purposes, so an invitation to a confirmed waitlist address is within what the person agreed to. The invitation is a reply to their sign-up, not a marketing blast. CXO may still want one line in the letter saying why they are receiving it.
- Two waitlist people already named in conversation (a candidate evaluating for a team; one who asked in a LinkedIn thread) are in HOST's private roster, not here.

- **How the list fills (Web 01M94FN5S4, website source read 12-05; added by PPM `17:39`):** `/try/beta` posts to Buttondown with the source `beta-waitlist`. Buttondown sends a confirmation email (double opt-in), so **count only confirmed subscribers carrying that tag**. Someone who never clicked the confirm isn't on the list. A privacy-policy checkbox is required, and the privacy page names Buttondown as the processor. **Who holds the Buttondown login:** xian, as far as any seat knows. Web offers a small "invitations going out" line on `/try/beta` once batch 1 is sent (Comms' words, xian's go).

## 2. When (PPM's readiness bar)
*(PPM, `17:27`.)* "Ready" has two levels, because a small first batch and the whole list ask different things of the product.

**Ready for a first small batch.** Met today, except the last row:
- The invite hold is lifted, and every lift condition was served (the three P0s, 2513, 2457's refusal on xian's second account).
- What a new person meets is honest: the known-issues list is current (CXO's final lines), and "What Piper is for" says what works today and what doesn't.
- No tenancy P0 is open (HOST's P2 re-hold check, run each fire).
- **Not yet:** the first wave's note has gone out and **two days have passed with no first-turn failure and no P0 from a tester.** That's the signal that a stranger's first hour holds. This is the one trigger, and it's the only reason not to send batch 1 tonight.

**Ready for the whole list.** PPM's bar from the value-proposition v2:
- **V1 served** (trust as visible grants, ADR-086, sprint 4's first build). Not yet: ruled 12-05, words drafted, build next.
- **V3 served** (a standup that saves a check). Not yet: designed in sprint 4.
- The reason: a newcomer from the waitlist should meet an assistant that shows what it may do and earns more, not only an honest tool. The first wave and early batches are how we learn what that needs, so they don't wait on it.

## 3. Batch size
*(PPM, `17:27`.)* **Batch 1: about five people, hand-sent,** chosen by xian (he may move anyone to the front, per his 11-02 model). **Batch 2: about ten,** after batch 1's first week shows no new class of failure. **Then the rest** in batches up to 20 a day once the whole-list bar is met (20 is the mint's own cap per run and per day). **2164 (batch admission in the product) isn't needed first.** Hand-sending is fine while batches are small and xian picks the people. It becomes worth building if the list passes about 40, or when the public beta nears (xian's model: the waiting list meters onboarding then). The size of each batch is xian's call; these are PPM's proposal.

**Another way to mint, with no terminal:** the beta's admin page, Settings → Invites (2081, closed), mints, lists masked and revokes codes from xian's signed-in admin account. It shows the raw codes once and is capped at 20 a day. HOST's section 5 uses the script; either is his hand.

HOST's custody view: start small. The mint script mints up to 20 codes a run (dry run first); a first batch of about five is enough to see a first-turn error before twenty people meet it. Hand-sent is fine for the first batch; 2164 (batch admission) is a build only if the hand path hurts.

## 4. The letter
*[CXO words; reuses the 10-30 letter's "Getting in", "Who sees it", "Your key", "What you're agreeing to" and today's cohort note's known-issues list.]* One email per person, because a code is per person.

## 5. Codes: the steps xian runs (his terminal; his hand)
1. In a terminal on Amber: `cd ~/Development/piper-morgan-product`
2. A dry run that mints nothing: `scripts/mint_prod_invite.sh`
3. The batch, with the count equal to the number of people in this batch (no spares): `scripts/mint_prod_invite.sh --apply 5` (change 5 to the count; the script refuses over 20)
4. The codes print in that terminal. Each goes into one email to one person and nowhere else: not into mail to the team, chat, a repo file or a log.
5. He tells HOST the date, the count and the batch by role (waitlist); I record it without names and with the masked form of each code (first four and last four) if he gives them.
6. **Or from the admin page (Settings, Invites)**, which PPM says mints the same codes. The same rules hold: one code per person, none spare, the raw code only in the email to that person, the count and date to HOST afterwards. HOST has not read how that page shows or logs a minted code; if it keeps the raw code visible after the first view, that is a question for Lead before the first batch.
7. A code works once and never expires until used. A person who loses theirs asks him; he mints one more, and tells HOST.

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
