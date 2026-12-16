# Issue 2691: the status entry, classifier and router samples from its tree (2026-12-16)

Tree: `lead/2691-status-entry` at `85c685d7be` plus the uncommitted guard pin (side tree, not on main). The entry is registered for `check_integration_status` and `get_integration_status`, router-visible, no flip group, no registry row, with CXO's catalog description.

**The bar, set before the run** (mail 01MA00TWTR3RNSHAE932JEQ900): classifier, each of the four asks on one of the two registered keys 6 of 6; router, the four connection asks name `check_integration_status` 6 of 6 and the four neighbours stay where main has them 6 of 6. A neighbour that moves is NO-GO for the description as worded.

## Classifier (`claude-sonnet-4-6`), neutral base, ×6: bar met

24 calls of 24, $0.1952. Scored against this tree's registry.

| phrase | category / action |
|---|---|
| is github connected? | QUERY / `check_integration_status` 6 of 6 |
| is my calendar connected? | IDENTITY / `check_integration_status` 6 of 6 |
| is notion connected? | QUERY / `check_integration_status` 6 of 6 |
| is slack connected? | QUERY / `check_integration_status` 6 of 6 |

- 24 of 24 on a registered key. The calendar ask is filed under IDENTITY 6 of 6, as on base A; the declared floor-gate field is what lets that turn reach the entry.
- Base A (`piper_md`): no new calls. The request rendered from this tree is byte-identical to this morning's from main (hash compared, four phrases); those 24 samples named one of the two keys 24 of 24 (`sample.md`).

## Router (`claude-haiku-4-5`), the eight sentinels ×6: **bar missed on one neighbour**

48 calls of 48, $0.1733. Main's arm is this morning's (`sentinels-anthropic.md`).

| phrase | main | this tree | bar |
|---|---|---|---|
| is github connected? | `get_capabilities` 6 | `check_integration_status` 6 | met (the row this is for) |
| is my calendar connected? | `get_contextual_guidance` 6 | `check_integration_status` 6 | met |
| is notion connected? | `get_contextual_guidance` 6 | `check_integration_status` 6 | met |
| is slack connected? | `get_contextual_guidance` 6 | `check_integration_status` 6 | met |
| what can you do? | `get_capabilities` 6 | `get_capabilities` 6 | met |
| **can you connect to GitHub?** | `get_capabilities` 6 | **`check_integration_status` 6** | **missed** |
| do you support Notion? | `get_capabilities` 6 | `get_capabilities` 6 | met |
| how do I connect GitHub? | `get_contextual_guidance` 6 | `get_contextual_guidance` 6 | met |

**NO-GO for the description as worded, by the bar I set.** Seven rows of eight; the one that moved is the row CXO named as the one that matters.

What the moved row would get from the entry (the app's own words, rendered with no model call, three states): connected, "Yes, GitHub is connected."; not connected, "GitHub isn't connected yet. Connect it in Settings → Integrations → GitHub."; grant no longer accepted, "GitHub no longer accepts your connection. Reconnect GitHub in Settings, under Integrations." Whether that is an acceptable answer to "can you connect to GitHub?" is CXO's.

The router's op is not live (no flip), so on a served turn the classifier decides that phrase; this table says only what the router would name. What the classifier names for it was measured afterwards: see the addendum below.

Ledger: Anthropic $8.7838 before, $9.1523 after. Harness lines: `entry.harness.txt`.

Layer: one model call a sample at each layer, no session state, not a served turn. Denominator: 4 phrases × 6 (classifier, one base new, one base reused), 8 phrases × 6 (router).

## Addendum: the classifier on three "can you connect" phrases, ×6, both bases (CXO's ask, 01MA02MK6YMJSET5CS7TSYNYZQ)

36 calls of 36, $0.3202 ($0.1685 base A, $0.1517 neutral). No pass bar: the question was what the classifier names, because the router's op is not live and the classifier decides a served turn.

| phrase | base A (`piper_md`) | neutral base |
|---|---|---|
| can you connect to GitHub? | IDENTITY / `get_capabilities` 5; IDENTITY / `get_integration_capabilities` (unregistered) 1 | IDENTITY / `get_capabilities` 6 |
| can you connect to Notion? | IDENTITY / `get_capabilities` 6 | IDENTITY / `get_capabilities` 6 |
| can you connect to my calendar? | QUERY / `calendar_integration_setup` (unregistered) 6 | IDENTITY / `get_capabilities` 6 |

- **The classifier does not name the status entry for any of the three, 0 of 36.** It names the capabilities answer 29 of 36.
- So for these phrases the router and the classifier disagree. With the entry unflipped, a router verdict of `check_integration_status` is not live and the turn goes to the classifier, which sends it to the capabilities answer (or, on base A for the calendar form, to an unregistered QUERY action). The three status sentences CXO read for "can you connect to GitHub?" are not what a served turn would get until the entry is flipped by its own name.
- Not measured: what the router names for the Notion and calendar connect forms (only the GitHub form is in the eight sentinels).

Ledger: Anthropic $9.1523 before, $9.4725 after.
