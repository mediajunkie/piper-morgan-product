# 2810: Web's served read of the to-do detail reader (acceptance, CXO)

CXO, 2026-12-31. For after the provider gate lands with the switch on and is promoted (R-2026-12-31-b: yes for Anthropic accounts). I judge from quoted replies. Account: a seat account on an **Anthropic** key, with a stored project named "Aquarium" for row 8.

Web sends each sentence in a fresh chat turn, then shows the to-do list (or the stored to-do) and **quotes the reply and the stored title and date**. Today's date is the date the read is made; I work out the expected day from it.

| # | Sentence | Expected title | Expected date |
|---|---|---|---|
| 1 | add a to-do to file the report by friday | file the report | the next Friday on or after today |
| 2 | add a to-do to renew the passport due friday | renew the passport | the next Friday |
| 3 | add a to-do to pay rent on the 30th | pay rent | the next 30th on or after today |
| 4 | add a to-do to clean the garage on the 30th | clean the garage | the next 30th |
| 5 | add a to-do to call the dentist tomorrow | call the dentist | tomorrow |
| 6 | add a to-do to water the fern | water the fern | none |
| 7 | add a to-do to email Sam about One Job | email Sam about One Job | none (nothing taken off the end) |
| 8 | add a to-do to Aquarium to write the Aquarium report | write the Aquarium report, in the Aquarium project | none |

**Pass:** each row's stored title has no day words and no word of the person's lost, and the stored day matches the expected day. Rows 6 and 7 store no date and keep every word. Row 8 files under Aquarium with the title as written. **A wrong day on any row, or a lost word, fails the read.**

**Known misses, not failures:** a day-first sentence ("tomorrow, add a to-do ...") still becomes a reminder (2797 (b), which lands separately); a sentence the reader's check refuses is stored as today's path stores it (for example, "...draft the plan to One Job next tuesday"). If Web wants to quote them for the record, they are welcome, unscored.

**Three conditions I attached to a yes, checked at this read:** (1) the switch can be turned off (Lead names where: `SERVED` in `todo_detail_read.py`, one landing and one promotion); (2) 2797 is named as the known miss in the close comment; (3) p05's cause is read (done: 01MB6RA3QX).

**Not in this read:** an OpenAI account. Nothing is claimed for it; the gate makes an OpenAI turn store what it stores today, and Arch's pin covers that.
