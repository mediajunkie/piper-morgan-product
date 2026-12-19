---
last_updated: 2026-12-10
currency_claim: rewritten when an item changes state; audited whole at least monthly
max_age_days: 31
---

# CXO Standing Items

**Owner**: CXO (cxo-code) | **Worktree**: `~/Development/piper-morgan-worktrees/cxo` on `claude/cxo-cycle`

**Audited whole 2026-12-09** (CIO's refresh-promises finding, 68 days stale). Every issue number in the old file's open sections (63 of them) was checked with `gh issue view`: all 63 are closed. The old file (2026-10-02, 150 lines) is archived whole at `docs/internal/operations/dev-active-archived-2026-12/cxo-standing-items-2026-10-02-archived.md`. This file now holds only what is owed today; the day-by-day state is in `dev/active/cxo-carry-forward.md`.

Edit by hand with `Edit`, not a script. After any edit run both: `bash scripts/aging-standing-items.sh | grep '· cxo:'` and `awk -F'|' '/^\|/ {print NR": cols="NF-2}' dev/active/cxo-standing-items.md` (every row reads cols=4).

## Owed, each with its blocker

| Filed | Item | What's actually owed | Blocked on |
|---|---|---|---|
| **2026-12-06** | **2547 spend cap, served** | After-handler form (a served occurrence), Slack sender-only lines, the "raise my cap" decline on both providers with 2567's screen, xian's default cap and period and $10 card | Lead's builds; xian via Exec |
| **2026-12-06** | **2567 and 2563 served reads** | `when's the milestone deadline` (2567); the chat answer to "what can you do without asking?" (2563) | Lead's builds |
| **2026-12-09** | **Hide set: Advanced, Insights, Work Items; Learning keeps** | Read the served rail and Settings index (as a non-admin if possible); read the served Learning page for an account that has chatted | Lead's promotion of 6711419d40; a chatted account (Web or xian) |
| **2026-12-09** | **Epic 2591 mobile and tablet** | Read the served sign-in at 390 px after the viewport tag lands (2590); the per-group inventory (2592, 2593) and the render check | Lead's tag; Web's device emulation; PPM's sprint placement |
| **2026-12-09** | **Compose wayfinding second read (website issue 54)** | Judge the served compose page text; word the retitle heading change if issue 55 is built | xian's first look (admin only); Web's served text |
| **2026-12-09** | **Docs words: user-guide pointer, Feature Guide title, Learning System section** | Read each before it ships | Docs' drafts; Lead's answer already in |
| **2026-12-08** | **People page counts line, served** | Read the new line when relayed | A quote or screenshot from xian or Exec |
| **2026-12-06** | **"Reading the docs" v2 section; "Serving it to a team" re-read** | Place the section; re-read against the real commands | xian's yes via Exec; Docs' 2533 run |
| **2026-12-06** | **"Waiting for your yes" MCP page words** | Words to Lead and Arch | 1701 placed in sprint 5 and four owed answers |
| **2026-12-07** | **Buttondown privacy sentence** | Check before any newsletter is sent | A newsletter being drafted |
| **2026-12-04** | **Export (2159) and deletion (2158) flow words** | Update on log-retention N, no-password re-auth, Terms and privacy match | Lead's measurement; xian's answers |
| **2026-12-04** | **Beta watch of the tester first turns** | Judge any whole quoted first turn or critical report | Web, Lead or a tester report sending it |
| **2026-12-05** | **The "I think" hedge rule; 2562 OpenAI file questions** | Rule when PPM places it; read once OpenAI runs | Arch and PPM; an OpenAI turn |
| **2026-12-01** | **Older, unverified this audit: 2517 staging, 2495, 2489 row (d), 2494, 2497, 2303, due-date word, 2506 OpenAI, MCP deploy, 2451 p-2 ruling, waitlist plan read** | Each reread against its issue at the next START; close what has closed | Each named owner; first recheck 2026-12-10 |
| **2026-12-12** | **2549 epic V1 (trust as visible grants); child 2135, 2563** | Word the grants and the proposal when Arch rules the mechanism; read 2563 served | Arch's mechanism ruling; Lead's build. **Filed**: 2026-12-12 (label owner:cxo found by owner-label-check) |
| **2026-12-12** | **2551 epic V3 (standup that saves a check); child 1591** | Design the standup order and the "couldn't read" line; read served | Lead's build; PPM placement. **Filed**: 2026-12-12 |
| **2026-12-12** | **2531 served read ("change the status of issue N to Done")** | Judge Web's two whole quoted replies and that the issue stays open | web-seed-1386 GitHub reconnect, or another live-GitHub seat account (xian via Exec, carded no-rush). **Filed**: 2026-12-12 |
| **2026-12-12** | **2638 served read (Slack channel-load failure sentences)** key: served-slack-load-2638 | Judge the two sentences on a quoted page when a Slack load can be made to fail | Slack is "Not in this beta" on seat accounts (Web, 12-12); clears when Slack is offered on beta (served row now lives on 2247, PPM 12-12) or Lead names a seat route. Passed on source and jsdom only. **Filed**: 2026-12-12 |
| **2026-12-12** | **2641 served read of the real consent page (2642's destination sentence)** key: served-consent-2641 | Judge Web's quoted heading and sentence for the https app and the localhost app: one line, host whole; HOST reads the same quote | A seat account on the MCP connect list (xian's hand through Exec; HOST passed four conditions 01M9NTFHX0). Two test apps already registered. **Filed**: 2026-12-12 |
| **2026-12-12** | **2646 sign-in limit and 2647 older sign-in answers: served read** key: served-signin-2646 | Judge Lead's quoted eleventh reply (429 sentence, status, Retry-After), the 503 if it can be shown, the two older cases answering the wrong-credentials line, and the reset link in plain view on the failed sign-in page | Lead's reserve-first rework (with 2647) landing and serving on staging; HOST's custody read. Asked: 01M9P1B3M9, 01M9P1CZC7. Update 12-13: wrong-credentials line and reset link passed on beta; older cases and the limit wait on HOST's staging read. **Filed**: 2026-12-12 |
| **2026-12-12** | **2651 spending page split by provider and model (words sent 01M9P9KRXN); served read** key: served-spend-split-2651 | Judge the page quote with an OpenAI-keyed and an Anthropic-keyed account; rows add to the total | Lead's build (needs a provider and model column); an OpenAI-keyed seat account (xian's key via Exec). Update 12-14: Anthropic rows PASS on beta 9c4d0da3ac ($0.04 + $0.01 = $0.05, Web 01M9TK7FTA); left-over case and OpenAI row still unseen, issue stays open. Earlier, 12-13: rows $0.07 vs total $0.08, not met; Lead rounds (01M9SBC9AS); OpenAI row waits on promotion two and an OpenAI-keyed account. **Filed**: 2026-12-12 |
| **2026-12-13** | **2663 strings as built** key: strings-2663 | Pass the built search-reply strings on source, then Web's served read | Lead builds (sprint 5 stretch 9). **Filed**: 2026-12-13 |
| **2026-12-14** | **2682 what shipped this week on a stale GitHub grant; served read** key: served-2682 | Judge a served reply: the reconnect line, not the generic read sentence | Lead builds with 2580 step 3; Web reads served. Asked: 01M9W06VDV. 2681 itself closes on Web served quotes of three asks after the next promotion. **Filed**: 2026-12-14 |
| **2026-12-15** | **2683 floor reply when the classifier names an unregistered action; served read** key: served-2683 | Judge one quoted floor reply to "show me the todos in the Launch project" on the piper_md base: no claim of having read todos, and a next step | Arch and Lead pick the lever; the read needs a local call on the piper_md base or xian's account via Exec. Comment: issue 2683 comment 7738418354. **Filed**: 2026-12-15 |
| **2026-12-15** | **2691 "is github connected?" on a stale connection; served read** key: served-2691 | Judge a served reply to "is github connected?": the reconnect line, not a capabilities list | Lead and Arch find the routing; Web reads served. Asked: 01M9XACRQY. **Filed**: 2026-12-15 |
| **2026-12-15** | **2439 reach path served read** key: served-2439-reach | Find the in-app "What changed" link from Settings unaided and read the site page on the served build | Web builds the page and link; Comms fact-checks the nine lines; xian decides the first-entry audience via Exec. Words: 01M9XD71J3. **Filed**: 2026-12-15 |
| **2026-12-16** | **2691 served read, three account states** key: served-2691-states | Web reads "is github connected?" plus calendar, Notion and Slack phrases on a connected, a stale-grant and a no-GitHub account; I judge the quoted replies; close 2691 on that | Lead builds the status entry and screens it; the reworded description W1/W2 screens beside the corpus 12-17 (01MA03B9GQYFGGC5W02WAB4KG6). The GitHub connect form moved to its own issue 2694 (owner:lead). **Filed**: 2026-12-16 |
| **2026-12-16** | **2683 floor reply served read** key: served-2683-floor | Web reads "show me the todos in the Launch project" on the flooring account and one other floored data ask; I judge the quoted replies against my line (01M9ZRBWAVRCHZNSJ7V222701A) | Lead scopes the mechanism to Arch, then builds. **Filed**: 2026-12-16 |

| served-2683-xian-turn | Filed 2026-12-16 | OWED[key: served-2683-xian-turn; to: exec; by: 2026-12-30]: one turn of the Launch phrase on xian's own account, reply whole to cxo; else close the floor half on the render-test caveat 12-30 (mail 01MA04RGN3SE5MW7KP1F8W9V7K) | **12-18: released to Exec (01MA4WH1HPWA8S0JD4JJSZ4Z7H); expect the which-project question (2413 path) as the likely outcome.** **12-18: build served 25ae018d59; turn released again with the new expectation (Launch list), mail 01MA590M68N4RG4JP3D1E26C5J.**

| served-2691-one-row | Filed 2026-12-17 | 2691 narrowed to "is github connected?" (capabilities list, state at the end; honest, wrong shape, accepted per Arch 01MA2CXJHW); other three pass served; unread: GitHub connected state. 2696 (owner:lead) holds the tail-sentence words fix; read served on Web's account when built (01MA2DANXE) |

| served-2424-rendered | Filed 2026-12-17 | 2424 on main as fd5c36a92b; after promotion Web reads three replies on its neutral-base account: "show me the todos in my Launch project" (that project's to-dos, header names it), a Zebra form (2413's question, never another project's list), plain "show me my todos" (unchanged); I judge them (01MA29BS7F) |
| served-2696 | Filed 2026-12-17 | 2696 words passed (01MA2FN28J); after landing and promotion, Web: "is notion connected?" on the account where GitHub needs reconnecting must read "You can reconnect GitHub or connect Google Calendar…" |

| served-2698-count | Filed 2026-12-17 | 2698 landed and served on beta 97efacc68168; Web's Zebra read 12-18 gave the capped line, 5 of your 17, five listed (one sample, provider not read); Anthropic half passes on that path; 2698 stays OPEN as the OpenAI residual (3 of 12 failing closings; Lead; no fourth wording, code-side only). Pending ask '5 of 17' NOT served yet (Web's account answers all 17). 2426 row 2 amended and met; row 1 open (Arch's router lever); 2426 stays open (comments 2698 7845047945, 2426 7845051270; mail 01MA4WH1HPWA8S0JD4JJSZ4Z7H) |

| served-2682 | Filed 2026-12-17 | UPDATE 2026-12-17 (after Web's 16:00 read): served 75929f4e8d; Web's read shows the gate path gives the stale line, list asks the cutover line; I ruled the cutover line on every gated read ask (01MA37XJ60); waits on Lead's build, Arch's review, then Web's same-account read of two asks. Original: 2682 on main (44d5a5f3f4, c75c3e6823), not served; after the next promotion Web asks "what shipped this week?" on an account whose GitHub needs reconnecting; I judge and close (01MA2XW6CV) |

| served-heading-shift | Filed 2026-12-17 | Web's `web/blog-heading-shift` (a829cac) passed on numbers; after xian's go and the merge I read the new post at 390 px light and a desktop width over 756 px (h2 size and spacing quoted); Web reports (01MA36G501) |

| served-2701 | Filed 2026-12-17 | 2701 (write asks on a cutover connection say the stale line; owner:lead): after its build and a promotion Web reads five write asks on the same account; I judge; create must check the connection before it drafts |

| served-2701-confirm | Filed 2026-12-17 | 2682 closed 12-17 (served d04d5a9b40). 2701 built half (058ce6acc1) passes; second half: create/update confirm builders ask yes/no before the reconnect line; Arch rules shape; served read of six asks plus a fully specified create and update, all cutover line with no yes/no question |

| served-2702 | Filed 2026-12-17 | 2702 (create/update confirm builders ask yes/no before the reconnect line; owner:lead); after its build and promotion Web reads a fully specified create and update; both must give the cutover line and no yes/no |

| served-2701-closed | Filed 2026-12-17 | 2701 CLOSED 12-17 on Web's six served replies (five pass; update ask is the 2702 case). served-2702: after promotion Web re-reads "update issue 1 with a new title" and a fully specified create; both must give the cutover line and no yes/no |

| served-2702-closed | Filed 2026-12-17 | 2702 CLOSED 12-17 on Web's three served replies; served-2702 row done. GitHub reconnect family (2682, 2701, 2702) closed |

| served-2524-due | Filed 2026-12-18 | Read 12-18 on 25ae018d59: 5 of 5 trailing asks keep every typed word, no false date; leading form stores 'due Saturday, December 19'; 2524 closes at (c) per PPM with the words 'met at (c): leading date only'; trailing forms on 2704 (sprint 5 set 12-24; scoped due consult, gated, measured, my bar: median added time on a plain add under about a second). Lead writes the close; no release or Ship line may say 'to-dos know when they are due' without 'when you put the date first' |
| served-2426-row1 | Filed 2026-12-18 | CLOSED 12-18: 2426 closed on Web's served read (25ae018d59; Launch ask lists 2 of 2, no question); comments 2426 7850661003 and the close; xian's own-account turn stays on 2683 || served-2717-read | Filed 2026-12-18 | OWED[key: served-2717-read; to: web; by: trigger: Web served read of the four asks]: judge on the bar in 01MA66R4AX once Arch rules the shape |
| served-2720-read | Filed 2026-12-19 | OWED[key: served-2720-read; to: web; by: trigger: Lead's serve of the 2720 overdue-label fix]: Web reads three asks on web-seed-1386 (status report, A B C prioritize, what's on my plate); no 'overdue' on the two due-today call mom items on 12-19; again on 12-20 where a count of overdue must be 2 or fewer; standup offer read on the same account too (added after Arch's 01MA7F4V6N). Bar in 01MA7F4X3M10FV19GP3P1BZH5F. |
OWED-CLOSED[key: served-2717-read]: 2026-12-19 passed Web's six replies on fa286ccd87 in 01MA7F4X3M10FV19GP3P1BZH5F; the overdue claim moved to 2720 (key served-2720-read).
