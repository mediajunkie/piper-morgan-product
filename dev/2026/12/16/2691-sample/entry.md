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

Not measured: what the classifier names for "can you connect to GitHub?". The router's op is not live (no flip), so on a served turn the classifier decides that phrase; this table says only what the router would name.

Ledger: Anthropic $8.7838 before, $9.1523 after. Harness lines: `entry.harness.txt`.

Layer: one model call a sample at each layer, no session state, not a served turn. Denominator: 4 phrases × 6 (classifier, one base new, one base reused), 8 phrases × 6 (router).
