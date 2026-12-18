# Lead carry-forward

Rewritten 2026-12-18 08:36 PST. Log: `dev/2026/12/18/2026-12-18-0509-lead-code-log.md`. Standing items hold the durable rows; this is the state a resumed session needs.

## Served
- Beta serves `3b300a8928` (promotion run 50336519023): 2698 landing, 2159 step 1, 2524, the 2703 route half. No migration since `b2651split`.

## Open, mine
- **2524: landed and promoted, but row 1 FAILED served** (Web: 5 of 5 asks stored no due date; nothing false). Cause measured: the router returns `due` only for a leading date and only on Anthropic (72 samples, results in `../lead-kept-2568/router-2524/`). Arch is asked for the mechanism (read the date from the title with the strict reader, a catalog change, or leave it): 01MA4ZYWBZB9N5XAJK5VHBKCB0. Web is asked for the leading-date ask. Issue 2704 holds the forms not read. Lesson: measure the router before landing a handler that acts on its argument.
- **2703 (rule 9, neutral in public):** route half served. Migration branch `lead/2703-stored-rows` (main merged, local `52bca5df7d` in `../lead-spend` history) waits for xian's counts read and his word; then a draft PR; then the upgrade on Amber's shared database needs xian via Exec. HOST will ask for a served refusal read after the scrub.
- **2159 export:** steps 1 and 2 on main (`0bacf98496`). Step 3 = writer reads of the 44 held JSON columns, then measurement. Reads sent: `todo_items` (01MA501QAXY3K4NAH685RG1SMW), `conversation_turns` (01MA503JS0VN7J1KH0SG5F8392), `insights` (01MA504TFQEWEXXTN2HJ7BD6TQ); copies in `../lead-kept-2568/export-2159/`. Waiting on Arch's ruling for "declared, nothing writes it". Next reads: the insight extractor, the standup store, `conversations`, `feedback`. README text goes to CXO in a diff (held parts named, no claim of completeness). A fourth grants-pin line goes to HOST first.
- **2698:** Anthropic half passed by CXO on Web's read; stays open as the OpenAI residual, owner Lead, no fourth wording.
- **2683:** open until xian's turn is read (on his card; Exec relays his reply word for word).
- **2426:** row 1 waits for xian's D6 word (Arch escalated; on his card since 12-17). On "yes to 2426" I build the widened project check.
- **2580 step 3:** Arch's sorting note is issue comment 7841696996. Order A, B, C, the D liveness read, then D. One family a commit, each with `check_chat_move.py`, READ lines answered, ceiling lowered, corpus run and full suite. Not started.
- **2106:** closed 12-18.

## Spend ledger (after the 2524 router reads)
Anthropic day $0.4323 (month $42.8997); OpenAI day $0.7194 (month $15.8086). A PLANNED mail to HOST precedes every keyed run.

## Side trees
- `../lead-spend`: on `lead/2159-disposition-census` (landed). `../lead-2696`: on `lead/2524-due-date` (landed). Both clean; reuse for the next branches.

## Blocked on others
- 2614 close (xian's MCP app deploy, via Exec); 2692 (site page 404); closes of 2653, 2640, 2643, 2661, 2647, 2610 item 1 on HOST's served reads; 2267 (owner:web, blocked on xian).
