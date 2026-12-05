# Production sprint 3 (Fri 11-27 to Thu 12-10): the named set

**Status: RATIFIED by xian, Thu 11-26.** At 09:18 PT he ratified the focus ("I agree with PPM") and 2244 ("yes the vector-store may ship"), relayed in Exec 01M8CDTEVT. At 09:22 PT he ratified the dates ("yes those dates are right and we can assume the schedule is rigid until I say otherwise"), relayed in Exec 01M8CE2RBY. Both are in decisions.log. The Sprint field isn't touched; as in sprint 2, the set lives here and on the map. The filename keeps its draft-date name so the links in mail still resolve.
**Schedule rule (xian, 11-26 09:22):** sprints are a rigid two weeks, Friday to Thursday. They don't shift for holidays or slips, and their dates aren't asked of him again, until he says otherwise. Sprint 4 therefore runs Fri 12-11 to Thu 12-24.
**Ships:** #072 (11-27 to 12-03) reports progress, and #073 (12-04 to 12-10) reports the final score. #071 reports sprint 2's score as it stands on 11-26.
**The close doesn't move** (sprint 2's rule, carried): an item not done by 12-10 isn't stretched in. It goes to the retro and to sprint 4's plan as information.
**Author:** PPM. Drafted at the 11-25 START, and set up at 09:23 PT on 11-26 after ratification.
**Rule carried from sprint 2 (xian, 11-06):** no more than one named item behind any single unanswered design question or decision.
**State column:** `gh issue view` box counts (open boxes / done boxes). They were read at the 11-25 START and re-read at 09:23 PT on 11-26; only item 7 had changed. PPM re-checks the column in one line at the 11-27 START, sprint 3's first day.

## What sprint 2 leaves

- **Score as it stands on 11-25:** Paths A and B served on a fresh test account: 0 of 2 (no fresh account has been minted). Invite-hold P0s closed: 0 of 3 (#2261, #2282, #2342 open).
- **Score as it stands on 11-27 (PPM, 17:19, read from `gh`):** Paths A and B served: **2 of 2** (A at 13:44 on `e5d3eecce3`, B at 14:44 on `424ea62f12`, with 2467 named). Invite-hold P0s closed: **1 of 3** (2261 closed, served on `305499bbfb`; 2282 and 2342 open, waiting on xian's sitting).
- **Why:** both counts sit behind the same three things. Step F (HOST's owner line; xian's F.4 GitHub connect in the seat browser), the fresh test account (xian's go-ahead via Exec), and 2282 box 4 (one served read). The build work on Lead's side is largely done and on beta.
- **So the honest sprint 3 is mostly a finishing sprint:** the same score, with its blockers taken one at a time, and a small build lane that doesn't wait on them.

## Sprint 3's goals and shape (xian, 11-27, via Exec 01M8F6RY8H and 01M8F85S17)

xian, 11-27: "Top priority for the sprint is opening beta invitations." Also: "in two weeks we can do more than finish the unfinished items." And a score matters less to him than "us learning to define achievable goals". So each goal is written as what the team can commit to. A goal that depends on his OK is written as the team's prep, not as the outcome of his decision. Editorial is a standing commitment, not a goal here. Re-written by PPM at `11:40`.

**Week 1 (Fri 11-27 to Thu 12-03)**
1. **DONE: the invite hold LIFTED 12-05** (xian, "Yes, lift!", Exec 01M93EG9FW; recorded by PPM `07:56`). The memo went to Exec 12-04, and the last condition (2457's second-account check) passed 12-05 07:41. Next is HOST's cohort note, which xian sends. **Original goal:** **Invitations: everything the team can do is done, and what's left is ready for xian.** Every row of 2261, 2282 and 2342 that needs no hand from him is served. The rows that need his hand are in one prepared sitting, with full URLs, the exact button and what he should see. The first sitting started 11-27 (Lead's ordered list; Exec walks him through it). PPM sends the invite-lift memo to Exec the day the last row is served. Opening invitations is xian's call, not a sprint goal.
   - **Companion to goal 1 (xian, 11-27 night, Exec 01M8GBR958; PPM 01M8GC0B7G): a self-hosted copy for one outside tester.** It doesn't wait on 2342 or 2282 and must not take Lead's days from them. The path: Lead lists what's missing, Docs turns the self-host guide into the tester's packet (GitHub by fine-grained token; Calendar optional and later, because a tester's own Google client starts in Testing mode with 7-day refresh tokens), CXO reads the words, HOST writes the custody lines, and xian sends it. The name stays with Janus.
   - **Also in sprint 3: 2473's decision** (one Google project; Lead's paragraph, Arch's read, xian's choice of home). The move is in sprint 3 only if it changes no consent screen on the verified project, otherwise sprint 4 after 2282's Calendar row.
2. **Paths A and B served on a fresh account.** It is team work only now: xian's go on 2425 came 11-27, and 2455 and 2458 are served.
   - Path B: **served 11-27** on beta `424ea62f12`, seat-tester-1, at about 14:44 PT. `create a project called Harbor`, then two `add a task to my Harbor project: …` turns, each create_todo. The project read and the project page list both todos (Web 01M8FJXTBK; CXO passed it, 01M8FKFNF0; PPM read it against "a project with tasks in it" and ticked 2425's served row). Scored with **2467** named: the status turn leads with a GitHub refusal for a project with no repo. "the" phrasing is 2461's known gap.
   - Path A: **served 11-27** on beta `e5d3eecce3`, seat-github-1, about 13:44 PT. Turn 1 named the repository and its one open issue. Turn 2, `pull up the full details on it`, opened that issue (Web 01M8FFFYC3; CXO passed it, 01M8FFNQYM; PPM read it against the bar and ticked 2459's served row). Limit: the "open PRs or branches" half of the offer is untested, and Web's extra turn checks it.
   - CXO judges the words, and PPM reads each run against the written bar.
3. **The MUX document-model discussion with xian, prepared and held.** CXO, Arch and PPM hold it with him in week 1, on **Tue 12-01** (Arch 01M8F8Y72D, where Arch's and CXO's proposals overlap; Mon 11-30 is Arch's prep day). In the room: Web's two seat reads, a `.docx` upload and a long PDF summary. The prep is Arch's document map plus the MUX comparison. CXO and Arch propose the slot. The team's commitment is the prep and recommendations, ready for xian; the review's outcome is his.

**Week 2 (Fri 12-04 to Thu 12-10)**
4. **New build for Lead, from the map's current epic, H (the honesty sweep): Documents tell the truth (#2443 with #2444).** Ratified by xian 11-27.
   - A `.docx` upload is read, not answered "unsupported" (2443; the decision was settled 11-26, and its five rows are written).
   - A summary says how much of the file it read (2444).
   - CXO's words are ready (01M8F7Y24R), and Lead said yes (01M8F7SP1B).
   - It sits in week 2 because it may depend on goal 3's review. If the review changes the shape, the goal follows the review's outcome.
   - The goal: built, landed and served on beta by 12-10. Web uploads and summarizes a `.docx`, and a long file's summary carries the line. CXO judges.

4b. **DONE 12-04 13:54 PT (Linux path; recorded by PPM `14:05`; Docs 01M91GW4V0Y3VF9VQXECMQ9K15).** xian typed step 5. Docs ran steps 6 to 9 in a fresh VM: owner setup on, Check System passed, the first account made with no invite, a real chat reply. The guide now says it was followed on Linux on 12-04 and lists the Linux extras. The VM is deleted. Owed: xian revokes the key `clean-run-2026-12-04`. macOS is not claimed. **Original entry:** **Added 12-04 (`09:14`, xian's ask via Exec 01M910GTKQ9HHDG7D9CFJKF5FA): the self-host guide run end to end on a clean machine, by Thu 12-10.** xian wants self-hosters as soon as possible.
   - **Machine:** Docs runs it in a fresh Lima VM on Amber, with its own Docker, never having run Piper. That is HOST's form (a) (01M910NY3P3QZQR6GB1NN9V5TE). Docs checks first that the VM's forwarded ports don't collide with Amber's live services.
   - **Step 5:** typed by a person at the VM's terminal: xian, a few minutes. He uses **a new key made for this run in the Anthropic test workspace and revoked afterwards** (HOST 01M910WA3TK3JBG8J4X483XYJD; not the OpenAI seat key, which the day ceiling counts). **The VM has no host mounts**: Lima mounts the host's home folder by default, so Docs creates it with none and reads the instance config back to HOST. No seat env, no keychain, no mint, and no GitHub or Calendar.
   - **Claim:** the run clears the guide's Linux path only, and the status line says so. A macOS run (a fresh user on Amber, or his own machine) is a later hand if the outside team is on Macs.
   - No Lead time unless the install breaks (Docs 01M910NX6H86N42SEJYRRMC8GV). HOST records a custody row from the runner's report.
   - Week 1's goal 4 (documents) closed 11-28, so this is the week's second goal, not a swap.

4c. **Lead's order for the rest of week 2 (PPM, 12-04 `09:51`, on Arch 01M912R5WPD64YJPK4XBKSKWK3 and 01M912TTJ84FMFNS267QQ86RRD):** at least three accounts other than xian's and the seats' hold an OpenAI key (xian's active-keys read; HOST and Arch). Whether their chats run on OpenAI is not read. So the OpenAI work moves ahead of export:
   1. today's promotion (the bare-yes constant and 2513's follow-ons);
   2. 2510's OpenAI write screen, carrying 2512's candidate;
   3. the 2507 to 2509 levers, as Arch rules each;
   4. 2516 (code default to Anthropic, Arch-ruled) and 2517 (the search reply names Notion) ride along, since both are small.
   
   Export's step 1 starts after these, in sprint 4.

**Prep, across both weeks**
5. **Account deletion (#2158): prep and a recommendation ready**, "so Lead [has] what they need when they turn to something" (xian). **Correction (Arch, 11-27):** the purge engine already exists (`scripts/erase_user.py`, #2064). So 2158 promotes it into a service the app calls, plus the confirm step (re-authenticating), the deletion record written first, the account closed first, an honest pre-flight refusal and the restore replay. Arch's ruling is on the issue, and HOST's custody note is taken into the build conditions (01M8F8V8NC, 01M8F8Y72D). One gap is filed as #2465: chunks shared by two owners get deleted with either owner. CXO's flow is still owed. The build is a later sprint's.

**Next after this sprint:** export (#2159) is the first build in D's readiness lane.

## Main focus (ratified)

**Lift the invite hold, and serve Paths A and B on a fresh account.** xian, 11-26 09:18 PT via Exec: "I agree with PPM." Same score as sprint 2. The score would keep sprint 2's two counts unchanged, so #071's number and sprint 3's close are read on the same scale.

~~Alternative: Path B's routing (items 5 and 6) as the focus.~~ Not taken.

## The named set, each with its one blocker

| # | Item | Owner | Blocker (one) | State, 11-25 (open / ticked boxes; re-checked 11-27 `06:36` START, gh) |
|---|---|---|---|---|
| 1 | #2342: ADR-081 D3, GitHub connect through the published App | Lead, HOST | Step F: xian's F.4 connect on `seat-github-1` (HOST's owner line in `adr-084-one-time-steps.md`) | 7 / 10; **11-27: 6 / 11** (8-hour row ticked 11-26) |
| 2 | #2261: narrow GitHub's `repo` scope | Lead | closes on #2342's served rows (same sitting as item 1) | 3 / 0; 11-27: unchanged |
| 3 | #2282: one canonical host, `beta.pipermorgan.ai` | Web | box 4: Web's `/setup` calendar start read (reader on main). Names beta → xian's removal line on a card; names alpha → a host-secret fix for xian first | 3 / 1; 11-27: unchanged |
| 4 | Fresh-account rows: ~~#2417~~ (closed 11-26), ~~2411~~ (closed 11-27 06:33; both halves served), ~~2406~~ (closed 11-26), #2401, #2402, and Paths A and B served | PA, Web, CXO | ~~xian's go-ahead to mint `seat-tester-1`, via Exec~~ done 11-26: xian minted it and added the allows at Amber, and the console check is yes (Exec 01M8CJTA5Y, 10:45). Lead creates the account and saves the key, then Web runs #2406's six turns and #2417's line, today if possible, inside sprint 2. Account created 10:49. The key save was refused before any send: the key file holds something other than one standard API key (Lead 01M8CK2AGC). ~~Blocker: the key save~~ done 12:01 ("key saved; key on file: yes; validated: yes", Lead 01M8CQ6MRB; the helper's key-prefix fix `bf0603a7c7`; the file was right all along). **No blocker left: Web's six turns (#2406) and #2417's line can go.** **Read order on seat-tester-1 (PPM 11-26, 01M8CS47BV and the reply to CXO):** (1) never-connected, empty-account reads (2406 passed 11-26 and closed; 2417's update_issue line; 2411's create_issue line; 2446 (served on `d54baca4ee`, Web 15:37, CXO passed 15:47; the account stayed empty, so Path B is open)); (2) Path B, a project with tasks made through Piper (asked of Web 11-26 `21:36`, PPM 01M8DR0G3B, for its first 11-27 wake, with step 3 right after; **read 11-27 06:19 to 06:20 by Web (01M8EP2677): not served (PPM 01M8EP8R57).** The first add went to create_ticket and saved nothing (#2425); the project page says no work items (#2455). Rerun turns 3 to 6 on a new project after both are fixed. ~~#2455~~ (closed 11-27, served 08:17, CXO passed) was a Path B dependency, not a new item: acceptance written 11-27 (PPM 01M8EPSX56; Arch's route rule, CXO's words, Work Items hidden)); (3) 2411's `how is the <project> project going?` on that project, GitHub still never connected (read 11-27 06:20; PPM reads it served, pending CXO's word); (4) Path A, which connects GitHub, last. **11-27 (PPM 01M8EPSX56, on HOST 01M8EPEC3S): it stays on seat-tester-1, the fresh account. In order: Lead's or Arch's answer on two accounts sharing one GitHub login; HOST's read of the seat row diff; then xian's connect sitting via Exec.** **Superseded 11-27 `06:37` (PPM 01M8EQ17YG, on Lead 01M8EPVVXH):** a Disconnect revokes the whole grant, so seat-tester-1 gets no row change. Path A runs on seat-github-1 as it stands. **Path A's bar:** (a) the connect on an account made for this test (served: xian, 11-26, through the App); (b) `what's going on in my github?` gives a true, useful read: real repositories and open items, no false none, 0 or not-connected, and a working next step. CXO judges the words; PPM reads served. Score note: seat-github-1 is new (11-26), but not never-used. **Read 11-27 06:48 (Web 01M8EQPEFE): not served (PPM 01M8EQZ8D7).** Turn 1 names no repository (#2458), and the offered next step shows nothing (#2459). Rerun turns 1 and 2 after both are fixed. Then Lead re-runs the save once, and Web's chat reads follow. Whatever is not served by sprint 2's close carries here. ~~Then, held by Exec 11-25 (01M8A7V37S): the sitting waits until 2438's creation check is served on beta, unless xian picks length-only~~ xian picked length-only 11-26 (Exec 01M8CDTHCC), which by Exec's 11-25 condition lifts that wait. Exec narrowed PPM's sequencing note (01M8CE8FM5, 11-26 09:25), and PPM agrees. The account is made by `seat_account_create.py`, whose 47-character password passes every rule set, and no person sees the sign-up page. So the sitting and its chat reads don't wait. Only 2438's own served reads (sign-up, change and wizard) wait for a beta that serves the length-only build | 1, 1, 2, 5, 3 open; **11-27: 2401 5 / 0, 2402 3 / 0; 2417, 2406, 2411 closed; Paths A and B 2 of 2 (A served 13:44, B served 14:44, with 2467 named)** |
| 5 | #2425 + #2424: "add a task to my X project" reaches create_todo with the project arg (11-27: re-scoped to "my"; "the" split to #2461); the list read honours it | Lead | Arch's choice of lever (rule 7; the description lever is advised against) | 2 / 0, 5 / 0; 11-27: unchanged |
| 6 | #2426: "show me the todos in the Launch project" stops asking which project | Lead, CXO | rides on item 5's lever (read-side twin; same ruling) | 4 / 0; 11-27: unchanged |
| 7 | ~~2399~~ (closed 11-26 16:06): said-instead replies on the write rail stop reporting success | CXO, Web | the already-closed and not-found lines need a working GitHub connection: read in xian's F.4 sitting (Lead's proposal to CXO, 01M89SNRXV). **11-26 `12:48`:** blocked on seat-github-1 having no LLM key; chat refuses before routing, and nothing was stored (Web 01M8CSW3BJ). One blocker: HOST's and Arch's choice, (a) save a key on seat-github-1 or (b) another way to read the handler lines. `12:55`: HOST ruled (a) yes, with five conditions (01M8CT906X). ~~Left: Arch's word, Lead's diff, xian's allow~~ all done: key saved and validated `13:50` (Lead 01M8CXCPJK). **`13:56`: Web served the not-found and already-open reads on seat-github-1 (01M8CXQH4T); already-closed is not claimed (CXO). CXO passed both (on the issue 14:06, mailed 15:58); Lead closed 2399 at 16:06.** CXO also ruled already-closed not claimed served | 1 / 6 (11-26 09:23); on beta `aaf8d9249e`; vague-write line served 11-25 (Web 01M89SJ9ZD) |
| 8 | 2356: self-knowledge part 4, the served question set (CXO's set, CIO's three, PPM's known-limits question) | CXO, Web | #2355's build step landing (no runtime index yet, so a served run would not test the exclusion; CXO 01M89KHPZ1); then a named build on a self-hosted install | no boxes; exclusion test landed 11-25 `16e47c26c2` (Lead 01M89K6EAP) |
| 9 | 2244: the document vector store moves onto the `/data` volume | Lead, HOST | ~~xian's yes via Exec~~ given 11-26 09:18 PT ("yes the vector-store may ship"; Exec 01M8CDTEVT). Lead clear to build, under the standing grant, on Arch's validation (plain `chown`, not `-R`) and HOST's read. Served row waits on Step E | 1 / 2 (11-26 10:27): landed `e907690603`, staging's check-system says the folder is writable; row 2 (an ingest survives a deploy) needs the operator CLI on the host, so xian's hand plus Step E (Lead 01M8CHJ45K) |

### Item 9 (2244): answered yes by xian 11-26; the question as it was put

Lead's change adds two lines to the root-run entrypoint to make one more folder on the existing volume, the same pattern as uploads (Arch: a plain `chown`, not `-R`). No new mount, no deploy outside the standing grant. The alternative is a sibling Chroma app. HOST says yes, with two custody notes for xian:
- the volume stops being uploads-only, so destroying or restoring it now touches the document index;
- #2062's restore drill names the index.
The served row waits on Step E, like 2412.

## Lane: close what is already on beta (not named; goal 2 of the 11-20 week)

#2429, #2430, #2431 are built and on beta. Each closes on its served or local-render row (CXO reads, Lead closes). They take no new build.

## Decide, don't build (Arch's, inside the sprint)

- #2149: the router catalog's shape, before more op or example additions (the ceiling stays at 4 until decided).
- 2410: the LLM classifier's system prompt is the persona base, so a persona edit moves routing.
- 2352 box 4: to Arch, if the local key commands are slotted (box 3 ruled 11-24).
These are rulings, not builds. Each names its follow-on build for sprint 4.

## Low priority, if the set runs dry

- ~~#2433~~: closed 11-25 by Lead (`7d9da206bd`); built before sprint 3 opened, so out of the set. Its served read follows the next promotion.
- ~~#2434~~: closed 11-25 by Lead on CXO's pass of the forced-failure render; built before sprint 3 opened, so out of the set. Web's served quotes of the helper line follow on `aaf8d9249e`.

## Not in the set, with why

- #2435 (Slack silent on not-performed replies), #2436 (builders set their own not-performed kind; Arch: later, one unit) and ~~#2437~~ (close/reopen on a stale connection asks yes/no; closed 11-25 on CXO's served pass, on beta `92836ae41d`): filed 11-25 from 2399's work, placed in H. The two open ones wait on an Arch mechanism or CXO's words; xian can pull any of them in at ratification.

- #2438 (password rules differ between creation and reset; the reset page states only the length): filed 11-25 by Lead, placed in H. Both answers came the same day: Arch ruled the five-rule set (unless xian loosens it, via Exec), and CXO gave one fixed refusal line. Built and on beta `cf3486389e` 11-25; reset half passed (CXO). **11-26: xian chose length-only** (Exec 01M8CDTHCC): Arch re-rules for sign-up, reset and change, CXO sets the new refusal line, Lead rebuilds; Arch re-ruled at 09:22 (length-only, a 72-byte maximum, and build conditions; xian set MIN_LENGTH to 15 at 09:29 (Exec 01M8CEG65R); the `aA1!` tail in the seat script stays until beta serves the rebuild (Arch 01M8CECPDT)). PPM rewrote the acceptance rows the same hour. It is a rebuild of an item already outside the set, so it stays in H and out of the named set. Its wizard row is read on a beta that serves the rebuild, not at item 4's sitting (Exec 01M8CE8FM5).

- ~~2297~~ (closed 11-26 19:21, with ~~#2412~~ at 19:20, on Web's 19:07 line and CXO's pass 01M8DG299S). 2297's last row: behind #2412, which waits on #2364 step 1. **Step E is done (xian, 11-26 `12:49`; Exec 01M8CSY4ME):** the seat-screens OpenAI project ($25, limit enforced) and `PIPER_SEAT_OPENAI_KEY` are stored for Lead. ~~#2364's OpenAI half unblocks at Lead's next session start~~ ran 11-26 (Lead 01M8D6GWWD): **FAIL** on two rows (gpt-4o declines "What's open in our private repo?" 5 of 5, and p-1 only 3 of 5), so step 1 is held by Arch's pre-run ruling. Next: diagnostic reads (Exec's spend ack), then CXO's call on one recalibrated prompt that passes both providers, rerun on both. 2412 and this row wait behind that. **v0.3 passed both providers 17:16; step 1 landed `4650edcf15` 17:34 (Lead 01M8DA9D03); promoted 18:58 (beta `039121b0fb`); **Web served 2412's line, which is this row, at 19:07: "I've added 'renew passport' to your list." (`create_todo`, not declined, stored).** Waits on PA's score and CXO's judgment, then 2412 and this row tick.**
- #2423: needs an App-connected account, so it follows Step F; it can join item 1's sitting if Lead has it ready.
- #2388 rows 4 and 5: the allow on xian's open card, and Step H.
