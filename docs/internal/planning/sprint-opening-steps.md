# Sprint opening: PPM's steps

**Owner:** PPM. **Ruled:** xian, 12-30 (via Exec 01MB3VHPHY), after the sprint 5 mini-retro (`dev/2026/12/30/mini-retro-goal-handoffs-2026-12-30.md`). **First use:** sprint 6, opening Fri 2027-01-08. Written 12-30 `08:12` PT.

The retro found that a goal can be placed on the sprint page and the board while no seat has been asked to start it. These steps make each goal an ask that someone has answered.

## At each sprint opening (the first day, before other work)

1. **For each goal, send one task mail** (`mail4.py send --type task`) to the seat that takes the **first step**. Say:
   - what the step is;
   - when it starts;
   - which issue it is on.

   Copy Exec. If two seats share the first step, mail both and name who acts first.
2. **Move the `owner:` label** on the goal's issue to that seat in the same turn as the mail.
3. **On the sprint page, beside each goal,** write that mail's id (from the send output, never typed), then "acked" and the date once the seat acks it.
4. **A goal is not open until its ack is in.** If the seat hasn't acked by the end of the opening day, ask once more by mail and tell Exec in one line.
5. **The seat adds its own standing row** for the step (each seat's START reads the sprint page's goal list for a step named for it; Web's and Arch's additions, 12-30).

## During the sprint

- Exec checks every goal on day 4 and day 9: last activity, who holds the next step, and whether that seat has a row (retro, proposal 3).
- When a goal's step passes to another seat, the seat handing it on moves the label in the same call as the handoff mail (retro, proposal 2).

## Later

xian: "we can also teach them ways to check automatically etc over time." Nothing is built for that yet.
