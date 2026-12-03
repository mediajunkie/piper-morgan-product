# Lead's reading of the branches CIO's sweep assigned to Lead

Written by Lead, 2026-12-03 08:06 PST, for CIO's one-time sweep (`dev/2026/12/03/branch-sweep/remote-branches-2026-12-03.md`, groups D and E; mail 01M8YA8ZHR). Tip SHAs are in CIO's file. Nothing is deleted by this file.

**Method and its limit.** For each branch: `git cherry -v origin/main` for the commits not on main, a match of each subject against main's commit subjects (none matched for these 19), the state of the issue in the name (`gh`), and a search of main for the work by file, symbol or commit subject. "Landed another way" means the work is on main in some form; no branch was compared with main line by line.

**UPDATE, same morning (Arch, mail 01M8YAMB66):** `claude/lead-catalog-order` moves from keep to delete. Arch's 10-29 18:57 ruling was superseded at 19:39 the same evening (the sort scored 477 of 550 against main's 495); the order now comes from an append-only ledger, which is on main (`services/intent_service/router_catalog_order.py`), and that ruling says the sort lane does not land. **So: keep 7, delete 12.** The tables below are as first written; read the catalog-order row with this note.

**SECOND UPDATE, 09:46 fire: the four open issues re-read (the step this file said was not done). Two more move from keep to delete. Keep 5, delete 14.**
- `claude/lead-1984-status-description` → delete. It is one of the STATUS description wordings; CXO's ruling on issue 1984 (2026-10-12) records that every wording failed its screen or full run and that Arch ruled no more wordings. The evidence is on the issue; the branch is a failed candidate.
- `claude/lead-2184c` → delete. Arch's last word on issue 2184 (2026-11-01) is that it proceeds by resolution inside the operation, outside the router, so the description-wording lane this branch holds is no longer the route.
- **Still keep (5):** `claude/lead-1970-framing-prompt-held` (1970 open; the router-prompt step is the part still held), `claude/lead-2195a` and `claude/lead-2195c` (2195 open: the remainder of the phase 3 deletions, each step under the gate), `claude/lead-2195b` (now established: the literal it deletes, `\bnext milestone\b`, is still on main, so this stopped step did not land another way), `claude/lead-2132s4` (2133 open; Arch's routing line there is a READ decline entry, which is what this candidate is).

## Keep (8): work that is not on main, on an open issue or with a ruling behind it

Each wants a line in the keep file with this reason.

| branch | reason |
|---|---|
| `claude/lead-1970-framing-prompt-held` | Issue 1970 OPEN. The held router framing prompt with its full-corpus run; it regressed a live `complete_todo` sentence (6 of 6). The only copy of that candidate and its evidence. |
| `claude/lead-1984-status-description` | Issue 1984 OPEN. A held catalog-description candidate; its full run is still owed. |
| `claude/lead-2184c` | Issue 2184 OPEN. Description wording 3 and two ruled corpus rows. Main has the revert of wording 1 (`c97d65b969`), not this. |
| `claude/lead-2195a` | Issue 2195 OPEN. A rule-7 candidate (the `get_project_status` example), not screened. |
| `claude/lead-2195c` | Issue 2195 OPEN. A stopped step (the router prompt was not byte-identical); the record of why it stopped. |
| `claude/lead-2132s4` | Issue 2133 OPEN. The screen candidate for `decline_batch_issues_from_meeting`; that operation is not on main. |
| `claude/lead-catalog-order` | **Flagged to Arch.** "Catalog sorted by canonical name" (2195, Arch's ruling of 10-29 18:57). The sort is NOT on main (`inversion_router.py` has no such sort today). Either it was superseded by a later ruling or it is ruled work that never landed; I do not know which. |
| `claude/lead-2195b` | Issue 2195 OPEN. A held deletion of a STATUS literal (ceiling 89 to 88). Main's ceiling is lower now, so this step probably landed later by another commit; NOT ESTABLISHED which literal. Keep until 2195 is next read. |

## Delete (11): landed another way, superseded, or marked throwaway or parked by their own commit

| branch | reading |
|---|---|
| `claude/lead-1943-clear-todos-resolver` | Landed another way: `services/intent_service/clear_todos.py` is on main. Issue 1943 is open on other rows. |
| `claude/lead-2132L` | Issue 2132 CLOSED. Its corpus ruling ("analyze the file I uploaded" is `analyze_document`) is in the corpus on main. |
| `claude/lead-2132r` | Issue 2132 CLOSED. `compare_documents` is on main (`workflow_entries.py`). |
| `claude/lead-2225b` | Issue 2225 CLOSED. The `set_default_repo` rail entry is on main. |
| `claude/lead-order-ledger-plus-entry` | Its own commit says "WIP THROWAWAY (do not land)". |
| `claude/lead-restarter` | Superseded by `ops/restarter` (the same commits, fewer). |
| `claude/lead-restarter-1b` | Superseded by `ops/restarter` (the same commits, fewer). |
| `ops/restarter` | Landed another way: `.github/workflows/restart-alpha-postgres.yml` is on main with the 24-hour stop (`554d566953`). Issues 2085 and 2146 CLOSED. |
| `claude/lead-spp-portfolio-wip` | Its own commit says "WIP (not for merge)". Issue 1595 CLOSED. |
| `wip/1595-complete-todo-entry` | Its own commit says "PARKED, do not merge". The `complete_todo` rail entry is on main. Issue 1595 CLOSED. |
| `wip/rail-owns-rail-keys` | Its own commit says "PARKED, do not merge". Main has `33e1bf874f` ("the rail owns every rail key on the main path; split predicate for multi-intent"). Issue 1763 CLOSED. |

Verified how: `git cherry -v origin/main origin/<branch>` for all 19; `gh issue view` for 1943, 1970, 1984, 2132, 2133, 2184, 2195, 2225, 1595, 1763, 2085, 2146; `git ls-tree`, `git grep` and `git log --grep` on origin/main for the files, symbols and subjects named; `git show` of the catalog-order commit and a search of `inversion_router.py` on main for the sort. Layer: git history and the tree on main. Not done: a line-by-line comparison; a read of issues 1970, 1984, 2184 and 2195 to confirm each held candidate is still wanted.
