# Agent rename record (Piper Morgan cohort)

Owner: HOST. Started 2026-12-04 at xian's ask (via Exec 01M911FV5A…): "enough agent name changes have happened that we probably want to have a way of tracking that, which also rolls up to Janus and the agent registry across the whole Design in Product fleet."

**Purpose:** a newcomer, human or agent, finds any slug or old name here and gets the current name, the date, the reason and where to read more. One lookup.

**Columns:** current name, slug (the internal ID), earlier names, date, why, who approved, source. "Unverified" means HOST found two sources that disagree, or none.

## Agents of this repo

| Current name | Slug (internal ID) | Earlier names | Date | Why | Approved by | Source |
|---|---|---|---|---|---|---|
| Piper Zero (PZ) | `pa` | Piper Alpha (PA) | 2026-11-27 | PA suggested the new name. The slug stays `pa`: it is the key for mail routing, the log name (`pa-code`), the worktree, the branch and the LaunchAgent, and changing it risks lost messages. Phase 2 (renaming the slug) was left undone on PZ's own recommendation; xian said on 2026-12-04 it is fine to leave, as long as the reason is written down here. | xian, in conversation 2026-11-27 and 2026-12-04 | `docs/internal/architecture/decisions/decisions.log` entries of 2026-11-27 22:15, 22:18 and 2026-12-01 10:49; Exec mails 01M8GCNTA5… and 01M911FV5A… |
| Head of Sapient Trust (HOST) | `host` | Head of Sapient Resources (HOSR) | **date unverified**: three sources disagree. 2026-03-30 in `docs/NAVIGATION.md` and a note in `BRIEFING-ESSENTIAL-CXO.md`; 2026-04-22 in a comment in `BRIEFING-ESSENTIAL-HOST.md`; the naming conversation itself is recorded as 2026-05-25 in HOST's memory note | "Resources" read as an HR frame, and xian was uneasy calling people "resources". The role's through-line is trust between agents and humans, and HOST fell out as the acronym. Slug `host` unchanged. | xian | `BRIEFING-ESSENTIAL-HOST.md` header comment; HOST's memory note on the naming |
| Coding Agent | `prog-code` (log slug; ROSTER lists it in the slug column) | "the Programmer agent" (xian still uses this name in conversation, Exec mail 01M910GWS0…) | **date unverified**: no dated source found (`git log -S Programmer` on the ROSTER finds nothing; CIO 01M9124V82…) | the slug keeps the older name `prog`, so a newcomer reading `prog-code` or "Programmer" should land on Coding Agent | not recorded | `docs/briefing/ROSTER.md` line 74; `BRIEFING-ESSENTIAL-AGENT.md` |

**Name and slug mismatches to resolve (no rename recorded):** Web's full title "Unicorn Web Designer" is its current name, not an earlier one (ROSTER line 61, `BRIEFING-ESSENTIAL-WEB.md`); the ROSTER lists ETA (Exploratory Testing Agent, dormant since March 2026) with slug `test` while `CLAUDE.md`'s role table gives its log slug as `test-code`, and `mailboxes/DIRECTORY.md` has no row for it, so which slug is the mailbox is unverified; the Chief of Staff's short name is "Exec" (a standing directive of 2026-05-15), with `cos` kept as a mailbox alias. Still to fill, with sources: Lead's earlier title, any role whose briefing filename differs from its current name, and the dated change from Programmer to Coding Agent (Docs holds the longer history in the omnibus logs).

## Mailboxes and aliases that changed (from the retired table in `mailboxes/DIRECTORY.md`)

| Slug or alias | Became | Date | Note |
|---|---|---|---|
| `cos`, `chief of staff` | `exec` | before 2026 | alias; use `exec` |
| `pm`, `ceo`, `xian` | `xian (ceo)` | 2026-04-29 | `ceo` was created in error the same day |
| `xian (ceo)` | retired; mail for xian goes to `exec` | 2026-10-03 | the box is retired |
| `janus`, `dispatch-dinp`, `pard` | inboxes live in their own repos | gravestoned 2026-09-12; directories removed 2026-10-08 | Janus: `designinproduct/docs/mail/`; Dispatch-DinP: `dispatch/mail/`; Pard: `mediajunkie/docs/mail/` |
| `dinp`, `design in product` (alias) | none; alias removed | 2026-10-08 | it routed into a dead box |
| `incoming` | none | 2026-06-19 | a manual staging area, replaced by push-to-ref mail |

## How to use and keep it

- **Adding a rename:** whoever makes it adds a row the same day, with the date from the clock, the reason in a sentence, the approver (with the mail id of the relay if it came through Exec) and the source. A rename with no row here is incomplete.
- **Where the rest of the fleet reads it (answered by Janus, 2026-12-04):** each repo keeps its own record with these columns; the agent registry (`designinproduct:docs/agents/registry.md`, private) is canonical for an agent's *current* name and slug and points to each repo's record for earlier names. The agent who makes a rename adds the row here the same day, then updates the registry row. Other places that hold rename history: Pard's `mediajunkie/docs/seat-naming-and-session-names.md` (seat and session renames), and the registry's own table for the few renames from repos too small for a file. Not yet searched by Janus: Klatch, the weather repo, globe, One Job.
- **People's names stay out.** Roles and agent names only; this repo is public.
