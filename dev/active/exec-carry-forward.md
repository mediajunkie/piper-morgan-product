# Exec carry-forward

**Rewritten 2026-12-08 22:02 PST at STOP**. Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/08/2026-12-08-0602-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time. Send with `--require-read` (it refuses while any mail is unread; a refused send inside an `&&` chain stops the chain, so recheck). Roles as separate args.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only. Never `git add` a mailbox file on a branch.

## Wed 12-09 START
1. Bump the rollup to Wednesday (source `dev/active/exec-attention-rollup-current.html`, v1408 at close). Use the GENERAL regex `v(\d+), rebuilt [0-9:]+ PST Tue 12-08` with int+1. The v13(\d\d) form rolled over to "v13100" on 12-08. Move "Today" to yesterday, drop Mon's feed, keep the queue.
2. Check the 12-08 closes. Docs and CIO were open at 22:01; the other 8 seats closed.
3. `gh issue list --label owner:exec` against the rollup.
4. At close, beta was healthy on 1af8c6f3a3 (promotion 25, the narrow upgrade). Main CI was 13 of 13 green (the coverage workflow is new).
5. CIO 22:07 (01M9CPNW9D, read 22:16 after STOP): 77%; today's pace projects 94.7% at the reset; hold the word, no more loosening; Wednesday can afford a day like today, not busier. Read the Wed 10:07 line. If a read projects over 95%, Lead finishes the unit in hand and stops (01M9C26YM4).

## Thursday 12-10 (xian 12-09)
- The second security fix (details private, in mail) promotes from 07:00 (Lead 01M9F4MKKQ); then HOST's served read and a decisions.log line. xian's optional row count is in chat history, not on the rollup.
- Assess sprint 4 goals against sprint 3 close: PPM one-page read ON MAIN already: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/planning/sprint-4-goals-read-2026-12-10.md (01M9ES8AXK; PPM re-reads Thu AM; Lead/Arch correct capacity by 09:30); walk xian through it.
- With it: PPM's ten lapses (01M9ES4ZJ3; biggest is epic R "Ready for outside users", the public-beta gate rows dropped after the 12-05 re-plan) and the board question (add an Iteration field for two-week sprints? xian's hand in the GitHub UI). Mobile epic 2591; admin pages desktop-only, degrade gracefully (decided). 2590 viewport tag ships in sprint 4 (xian concurs with CXO). Outside review non-Major items 5-17: PPM's table in the read (01M9ETQTHT); Q4 still xian's ruling. Company name: HOST passed; 8 detector files keep the name in public code until moved to a private list (xian's call, 01M9ETSGTX). CXO's hide-unready-nav list 01M9ETXWA2.
- Company name: both; labels "a legal-tech project" and "a government digital-services firm" (Lead 01M9ERMY5D, HOST checks).

## xian's queue for Wednesday (rollup "Your hand" and "To discuss")
1. **Signed-in check after the narrow upgrade** (served 18:47): he loads https://beta.pipermorgan.ai/settings. If he's bounced to sign-in, Lead reverts the pin (01M9CB7AMN). Optional: a PDF summary in chat.
2. **JWT six-character compare** on piper-morgan and piper-morgan-staging against `ea31f4`. He reports match or no match only. On a match, HOST rotates first (01M9C361ST).
3. **To discuss:**
   - Spec's four open items (mailboxes and data/postgres out of the public repo, which is also the review's S2; cancelled CI runs; archiving skunkworks; directory listing). He said "asap".
   - Alpha retirement: Arch 01M9BVAFF4. The issuer move is his call. Arch and PPM recommend a never-retiring name. HOST's custody lines are 01M9BVS8FY. Arch 01M9BWF8Z7: tokens survive an issuer move, so the move needs a revoke step or a window.
   - Q4: CIO measured 2.0% red hours. CIO and Arch jointly recommend A plus migrations from a green branch.
   - Sat 12-19 insight pick: Comms recommends "A Plan Sent With the Action Is Not a Plan".
   - Hide-chat.
4. **For him, with steps on the rollup:**
   - uninstall the plugin (Claude Desktop, My Uploads);
   - delete issue revisions;
   - security log and key rename (optional);
   - Search Console export;
   - re-clone Kindbook;
   - 2136, adding repos to the App.
5. **2533 VPN self-host run:** get a time and tell Docs. Card: `dev/active/self-host-2533-run-card-DRAFT-2026-12-05.md`.

## Outside review (private: designinproduct docs/mail, plan memo 12-08 and decisions memo b3f673e602)
- S1 standup identity: served 15:13 (promotion 24). HOST and Arch passed it; it's in decisions.log as "no known use". Done.
- Majors:
  - 2576 (secret scan plus Dependabot alerts), 2579 (coverage, 82%) and 2581: landed and closed.
  - 2580: landed, open for Arch's extraction plan.
  - Narrow dependency upgrade: served 18:47.
  - Held to Thu 12-10 21:00 reset: 2577 rollback, 2578 requirements split (chromadb goes with it), 2582 and the A1 plans (Arch), and the company-name abstraction (about 299 files, Lead, 01M9C7RFEP).
- HOST's S2 sensitive list now includes two history items: the 2025-11-04 db dump with one user row, and a Citrix launch file. Rewriting history is xian's call.
- 2585: ten tests error under coverage only.

## Coming dates
- **No daily promotion cap.** xian 12-08: "a hallucinated rule". It was mine and is retracted (01M9BTYM96).
- Pace word LIFTED 12-09 16:11 (CIO 01M9EMF1KP, 80%): only 2578 waits for Thu 21:00; 2577 can go Thu morning if the 10:07 read holds; the company-name sweep may go now as one scripted commit.
- `~/.claude-pm` sign-in ends 12-31 15:46 PT; Pard warns 7 days ahead.
- Thu 12-10: "Stop the Presses!" post; sprint 3 ends; the meter resets at 21:00, and the held items start.

## Settled 12-08 (don't re-ask)
- Ship 072 is published and on LinkedIn (distributed). 2573 is closed, xian's check passed. Alpha gate password: not reused, closed. Client company name: abstract it. Uninstall the old plugin: yes. "There should be no alpha anymore" (direction; details to discuss). Prioritize the review's Majors we agree with.

## Settled 12-07 (decisions.log; don't re-ask)
- 2547 spending-limit plan approved (10:20). llms.txt v2 yes. Sprint 4 approved. Buttondown free plan: every sign-up counts as waitlist; newsletter goes to everyone until people ask not to. Writing place: workflow first, WYSIWYG after a round-trip test. Migrations: "I'm fine with database approvals" (my reading logged: 2573, the documents pass, D4 once built and reviewed; Lead tells Exec before each). CIO's two mail4 suggestions: go (13:47).
- 2572 on beta, grouped (xian's read: 6 counted, 2 seat, 17 test; no Admin group). 2547 on beta with its escaped-refusal fix; CXO passed.
- Fleet deny: 24 of 24 present; CIO verified four refusals. Snapshots: daily, 5-day retention, both apps.
- Beta sends done 12-07: waitlist empty; names are in HOST's private memos (designinproduct), never here.

## Standing word
- Promote gate: "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." I tell him the same hour.
- Tell-one-agent (11-23): he tells the agent he's working with; it propagates.
- xian is working with Janus and relays answers from there; keep the rollup current.

## Rules I keep
- Timestamps only from `TZ=America/Los_Angeles date`. No seat runs `fly`; a live read of beta's database or Fly is xian's hand. A refusal is final. Keychain off-limits without his permission. Never direct a seat to read its `.env`.
- Outside people's names and addresses: never in this repo, logs, mail v4 or the rollup; private designinproduct memo plus a name-free pointer. In conversation with xian, name the person.
- Pages and steps for xian link every file; check a source holds what a step needs before naming it.
- Before re-asking xian anything, grep decisions.log.
- At STOP: rewrite this file, list the other seats' closes, end the log with `<!-- DAY-CLOSED: YYYY-MM-DD -->` as its last line.

## Still-open context
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI" (Lead 01M90NZTYS).
- 2468 served line needs a never-connected seat connector: xian, not urgent.
- 2303 archive/restore/delete_project flip word: card when Lead reports Arch's conditions met.
- PZ wants one fresh beta account (01M93N66FE, HOST yes): xian mints one extra code at his next mint sitting.
- Buttondown newsletter consent (HOST 01M991JKMM): people added by hand need a one-line opt-in before any newsletter. Raise when a newsletter is planned.
- HOST's beta memory read before D3a (01M9929QE6), xian's hand: `fly ssh console -a piper-morgan -C "grep -E 'MemTotal|MemAvailable' /proc/meminfo"`; bar 300 MB. Card it when D3a nears.
- CIO asked on claims-ahead-of-count (01M993T01R); answer goes to xian when it lands.
- Owed row key 1715-review (Filed: 2026-10-31): issue closed; walk only if xian wants it.
