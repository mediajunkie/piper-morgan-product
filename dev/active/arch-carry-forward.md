---
last_updated: 2026-12-31 06:35
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## Lessons from 12-26 and 12-27

- **Open the function a claim names, not just its call site.** Grep a string before calling it generated.
- **A served read can pass for the wrong reason.** For a number, use an account where it's in range.
- **A handler-level probe isn't evidence that a turn a person can say reaches the handler** (2872 and 2874).
- **Log a send only from its output, in the same command** after the `sent` line. Twice today, a send held by unread mail was logged as sent.

## Open on a trigger (gh state re-read 12-29 06:27)
- **2872** (open, tied to 2750, PPM): bare-`clear` log ask only if that floor reply comes with a write or a done-claim, or 2750 reopens (01MAX1TYJB).
- **2876** (open): teach the reader dates, widened by PPM to relative amounts; no trigger yet.
- **2841** (open): needs a PLANNED with both tables.
- **2810** (open, on standing items): review the seams on build, HOST's custody read first.
- **Small-model research:** "cache, never the store" needs one line in the 12-10 ruling; held until xian answers (01MB1S80DS).

## 12-29 state (as of 21:30, STOP)
- **Beta serves 58e3237d8f** at alembic c2813docrec (carries the list-item slice 8b58bf9318 and 2894-f 78d3c10b6e; both landing checks on 2894).
- **2891 step two LANDED** (77c48b07b5 via merge 48b57818f0; record fa8b19535d); Amber's three databases migrated, 0 rows. My landing check: issue 2891 comment 8209082884. **Beta promotion 12-30 morning** after xian's snapshot (Exec 01MB2F212W); nothing else in it.
- **Held until the migration is served (Exec 01MB2H27CT), each with my Arch-Review:**
  - **2819** at d990eeb7cb (review carries, 01MB2JV5SH; whole tree rc 0 on merged tree; ceilings down, mypy_arg_type 311). Landing check on 2819 against the squash; if main moved over its 23 files, whole tree again.
  - **2902** at 48fc68a9f8 (Arch-Review PASS 01MB2MTFM6; CXO-Review PASS). Landing check on 2902.
- **2909** (filed by me; ruling in decisions.log 12-29): the preference auto-apply write goes; card held, no percentage. Lead builds 1-2 units after 2819 and 2902, before 2905. Keys live under upm (exported); HOST counts under upm in the 1735 batch. Lead traces whether auto-applied is recorded apart from accepted. I review the branch.
- **1735:** xian chose option 2; slices 2902-2906; confidence exploration 2907 (post-1.0). My store ruling in decisions.log. 2905 waits on 2909.
- **2901:** handed to Lead (01MB255FTE); I review its branch when sent.
- **2883:** CLOSED (PPM) with my PIPER.md wording.

## Lesson 12-29
- **A trace for one question can find a bigger one:** CXO asked whether a card was reachable; the same trace showed a code write on a substring (2909). Follow the data to its write before answering the narrow question.

## 12-30 state (as of 21:30, STOP)
- **2810 (choice 4):** the run is Thu 12-31 on HOST's GO. Next for me: CXO's verdict, then the landing check.
- **2809:** parked under owner:ppm (trigger: 2810's result).
- **2906 and 2905:** both landed and my landing checks are clean (b6957d57cc, 039846c25b). Promotion is tomorrow on Exec's word, then Web reads the Personality page. Nothing owed by me unless the served read fails.
- **2925:** Arch-Review PASS at e3b972042c (01MB52NRNA). The landing waits on HOST's names-only count of github.command.create_issue rows (xian's sitting). 0: lands as built. More than 0: a render-only record comes to me. OWED 2925-amendment-check on landing.
- **2683:** fix ruled (comment 8242004989). The bar covers both turn shapes, x6 each (01MB50W5FC). Lead's plan goes to HOST for a price; behind goal work.
- **2904:** NO-GO on Anthropic (CXO). Warmth is not wired. The next tone bar counts reach first (CXO's rule: under half the sample stops the run).
- **2926:** landed 69d5be332d; landing checks clean (mine, HOST's). Done.
- **Branch sweep (CIO):** I review change (2) as a guard change when it's built; HOST's forged-line test is the condition.
- **Mobile:** OWED mobile-template-rulings when CXO's outline lands (due 01-04).
- Lessons 12-30: read the whole batch before ruling; grep each draft for gendered pronouns; keep a guard's weak points out of public files; check my own claims (export/erase) by grep before a send; when a send is held, re-read my draft against the held mail before resending.

## 12-31 START (06:27)
- Branch sweep change (2): landing check CLEAN at a721d8fb34 (01MB681D9E). Closed.
- Waiting: 2925 count (HOST/xian); 2810 run + CXO verdict, then my landing check; 2683 build + HOST price; 2905/2906 served reads after promotion.
- 2928: Arch-Review PASS 13f3fea810 (01MB6BECPR). OWED key: 2928-landing-check (Filed 2026-12-31): landing check after Lead's squash.
- 2683: PASS carries to 46ce42e198; HOST GO 01MB6B7BDK; read the ACTUAL against my pass marks.
- 2928 landed 109ffc81a7, landing check CLEAN (OWED closed). Served read by Web after promotion, CXO judges.
- 2683 NO-GO; diagnosis order ruled (01MB6CEREZ); project-namer approved in shape, build waits on the 12-17 screen re-run.
- 2931: the enhance route goes with the button (01MB6C8BT4); review when built.
- 2810 candidate 2: Arch-Review PASS 42c1ca23fc (01MB6DVBSZ); run on HOST's GO; read the result against CXO's bar.
- 2934: namer ruled at the hidden entry (01MB6E00MZ); build behind goal 1; review when built.
- 2810 c3: PASS at 32cbaaf954 plus the fix at a485c7a2ce; run on HOST's GO (today or Sat 01-02); read against CXO's c3 bar (4-J, sealed rows).
- 2930/2931: Arch-Review PASS cfa87834c4 (01MB6J0QN4). OWED key: 2931-landing-check (Filed 2026-12-31).
- 12-31 OWED key: 2934-landing-check (Filed 2026-12-31): after the 2934 squash, files vs fb795d6dce, trailers Arch 01MB6K8F8N, HOST 01MB6KBCAT, CXO verdict.
- 12-31 OWED key: 2810-gate-review (Filed 2026-12-31): review the provider gate plus SERVED on, per 01MB700ZAQ; R-2026-12-31-b.
- 12-31 OWED key: 2937-landing-check (Filed 2026-12-31): squash vs 086686fd82 (services = 3df5786185), Arch 01MB71S6JN, CXO 01MB72PW31.
- 12-31 OWED key: 2939-landing-check (Filed 2026-12-31): squash vs ddbee85cf5, Arch 01MB79BAJS.
- 12-31 OWED key: 2938-landing-check (Filed 2026-12-31): squash vs 25029948ae, subject names the removed assertion.
