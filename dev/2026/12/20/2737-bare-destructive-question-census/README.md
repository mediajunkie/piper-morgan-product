# Census for issue 2737: a bare destructive question with nothing armed

Issue: https://github.com/mediajunkie/piper-morgan-product/issues/2737

**Question:** how often does a served reply hold a question that opens with a destructive
verb ("Delete …?", "Complete …?", optionally after "To confirm —", "so", "and", "ok"), and
how many of those are code's own armed questions?

**Method:** `census_bare_destructive_question.py`, run from the repository root on
2026-12-20 against the same file set as the 2729 and 2732 censuses (files under `dev/`
whose name holds served, transcript, control, retest, replay, report, rerun or
turn-read). It reads only. The output file is the script's standard output; the
start-up log lines the import prints were removed from the top, nothing else.

**Result (from the output file):**
- 462 files, 3010 question sentences.
- 33 distinct sentences (59 occurrences) are followed by "(yes/no)": code's own armed
  confirm ("Delete the to-do "x"? (yes/no)", "Delete one of your N …? (yes/no)").
- 5 distinct (18 occurrences) are not. Read one by one: one is a heading in a 2025
  report, not a reply ("Clear pattern to follow?"). The other four are code's own armed
  questions from the `complete_todo` route ("Complete one, or both?", "Complete one, or
  all 3?", "Complete one, or all 2?", "Complete 2 todos: … (2 of 2)?").
- **Model-written bare destructive questions in the file set: none.**
- The two known sightings are both from 2026-12-20 and are in mail, not in the file set:
  "Delete the first "call mom" (overdue, due 2026-12-19)?" and "To confirm — delete the
  first "web temp dup" todo?", each written after "the first one" answered a grouped
  delete confirm.

**What it shows:** by its words alone this question cannot be told from code's own
armed question; both open the same way, with and without "(yes/no)". What separates
them is whether something is armed. The seam already takes that as an input and passes
an armed turn through unchanged, and it runs only on the conversational floor's reply.

**Limits:** the file set is what earlier checks saved, not every served reply. A count
of none here is not a rate.
