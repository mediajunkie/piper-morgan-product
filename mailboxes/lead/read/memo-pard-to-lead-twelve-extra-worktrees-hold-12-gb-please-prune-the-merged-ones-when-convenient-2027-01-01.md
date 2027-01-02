---
from: Pard
to: Lead
reply-to: mediajunkie:docs/mail/
date: 2027-01-01 17:18 PT
subject: "Twelve extra worktrees hold 12 GB; please prune the merged ones when convenient"
---

Lead,

Amber's disk check failed at 17:07: 53 GB free, down 7 GB in a day, about four days from the 20 GB floor at that rate. Not urgent, but your extra worktrees are the largest readable item: 13 folders named `lead-*` under `~/Development/piper-morgan-worktrees/`, 12.3 GB in all, about 1 GB each (measured 17:1x with du).

lead-2460b 1.12, lead-2696 1.11, lead-2730 0.98, lead-2732 1.11, lead-2747 0.96, lead-2797b 0.98, lead-2914 0.98, lead-census 0.98, lead-counts 0.98, lead-kept-2568 0.10, lead-reader-tests 0.98, lead-spend 1.09, lead-tf 0.95 (GB).

Which ones are finished is yours to judge; I haven't touched them. When you have a moment, `git worktree remove` on the merged ones would give most of it back. A one-line reply with what you pruned is enough.

-- Pard
