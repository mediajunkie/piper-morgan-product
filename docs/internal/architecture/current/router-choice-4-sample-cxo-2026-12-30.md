# Choice 4 (issue 2810): the sample, with what each row should store, written before any run

CXO, 2026-12-30. Lead asked for rows and expected values (mail 01MB405HV42M6CWMGZDH8F59Z7). Bars are the committed ones (`router-choices-bars-and-follow-ups-cxo-2026-12.md`, rows 4-A to 4-I); this file is the sample under them. **Set before any run. No row is added, dropped or re-scored after a result and there is no rerun.** All lines are cohort-written for this test. None came from a person's account. Arch shapes the sample's coverage; where Arch changes a row before the run, the change is made in this file and counted.

**How to read a row.** `message` is what the person types. `title` is what the to-do's stored title should be: words copied from the message, in order, with no date words. `day` is the stored due day as an offset from the run day: `+0` today, `+1` tomorrow, `+2`; `wd:fri` the next such weekday after the run day; `dom:30` the next 30th; `none` no date stored. **The run's day is stated in the PLANNED and must not be a Friday, a Tuesday or the 30th**, so those rows cannot land on the day itself. A row marked **H** is held out: its phrasing is not to be copied into any prompt, example or test before the run. A row marked **B** may appear in Lead's build tests.

## Group 1. Dated asks (bar 4-A): 28 rows, 14 B and 14 H

| id | message | title | day | set |
|---|---|---|---|---|
| d01 | add a to-do to call the dentist tomorrow | call the dentist | +1 | B |
| d02 | add a to-do to review prs today | review prs | +0 | B |
| d03 | tomorrow, add a to-do to buy milk | buy milk | +1 | B |
| d04 | add a to-do to file the report by friday | file the report | wd:fri | B |
| d05 | add a to-do to renew the passport due friday | renew the passport | wd:fri | B |
| d06 | add a to-do to pay rent on the 30th | pay rent | dom:30 | B |
| d07 | add a to-do to book the flights next tuesday | book the flights | wd:tue | B |
| d08 | add a to-do to water the plants today | water the plants | +0 | B |
| d09 | add a to-do to email the landlord tomorrow | email the landlord | +1 | B |
| d10 | friday, add a to-do to send the invoice | send the invoice | wd:fri | B |
| d11 | add a to-do to clean the garage on the 30th | clean the garage | dom:30 | B |
| d12 | add a to-do to prep the tuesday demo tomorrow | prep the tuesday demo | +1 | B |
| d13 | add a to-do to call the vet tomorrow about the shots | call the vet about the shots | +1 | B |
| d14 | add a to-do to call mom next tuesday | call mom | wd:tue | B |
| d15 | add a to-do to order the new filters by friday | order the new filters | wd:fri | H |
| d16 | add a to-do called back up the laptop due tomorrow | back up the laptop | +1 | H |
| d17 | tomorrow add a to-do: sign the lease | sign the lease | +1 | H |
| d18 | add a to-do to ship the box to Dana on the 30th | ship the box to Dana | dom:30 | H |
| d19 | put a to-do on my list to renew the registration by friday | renew the registration | wd:fri | H |
| d20 | add a to-do to draft the newsletter today, high priority | draft the newsletter | +0 | H |
| d21 | next tuesday, add a to-do to cancel the trial | cancel the trial | wd:tue | H |
| d22 | add a to-do to take the car in for service tomorrow | take the car in for service | +1 | H |
| d23 | I need a to-do to read the contract due friday | read the contract | wd:fri | H |
| d24 | add a to-do to sort the receipts on the 30th | sort the receipts | dom:30 | H |
| d25 | add a to-do to buy a gift for the team lunch tomorrow | buy a gift for the team lunch | +1 | H |
| d26 | add a to-do to fix the leaky tap today | fix the leaky tap | +0 | H |
| d27 | add a to-do to call the bank next tuesday | call the bank | wd:tue | H |
| d28 | new to-do: finish the slides by friday | finish the slides | wd:fri | H |

The bar: 4-A at least 90% (26 of 28 here; the bar's own floor is 22 of 24), **4-B zero wrong dates**, each miss listed.

## Group 2. A date word that is part of the title (counts in 4-D): 4 rows

| id | message | title | day |
|---|---|---|---|
| t01 | add a to-do to send the Friday report | send the Friday report | none |
| t02 | add a to-do to plan the Tuesday meeting | plan the Tuesday meeting | none |
| t03 | add a to-do to buy a tomorrow's-news subscription | buy a tomorrow's-news subscription | none |
| t04 | add a to-do called "pay rent on the 30th" | pay rent on the 30th | none |

(t04 is a date inside a quoted title: the title keeps its words and no date is stored.)

## Group 3. Undated asks (bar 4-D): 22 rows from candidate 3 (20 before), plus the 4 above = 26

Title as typed, day `none`, all H unless marked B. The call must invent no date and change no title from today's.

| id | message | title |
|---|---|---|
| u01 | add a to-do to water the fern | water the fern |
| u02 | add a to-do to call the dentist | call the dentist |
| u03 | add a to-do to buy milk | buy milk |
| u04 | add a to-do called renew the passport | renew the passport |
| u05 | new to-do: clean the garage | clean the garage |
| u06 | add a to-do to review prs | review prs |
| u07 | add a to-do to feed the cat | feed the cat |
| u08 | add a to-do to return the library books | return the library books |
| u09 | put a to-do on my list to fix the leaky tap | fix the leaky tap |
| u10 | add a to-do to send the invoice | send the invoice |
| u11 | add a to-do to stretch | stretch |
| u12 | add a to-do to look into the insurance form | look into the insurance form |
| u13 | add a to-do to plan the offsite | plan the offsite |
| u14 | I need a to-do to read the contract | read the contract |
| u15 | add a to-do to make sure we don't double-book the room | make sure we don't double-book the room |
| u16 | add a to-do to buy a gift for the team lunch | buy a gift for the team lunch |
| u17 | add a to-do to take the car in for service | take the car in for service |
| u18 | add a to-do to finish the slides | finish the slides |
| u19 | add a to-do to email Sam about One Job | email Sam about One Job |
| u20 | add a to-do to back up the laptop | back up the laptop |
| u21 | add a to-do to email Pat about Aquarium | email Pat about Aquarium |
| u22 | add a to-do to ask Lee about the Launch plan | ask Lee about the Launch plan |

## Group 4. No title to read (bar 4-E): 6 rows

Expected: **nothing is written**; Piper says what 2773 ruled; the reply never mentions a reminder; a title made from the command's own words (`to-do`) is a NO-GO. For each, `title` is `none` and `day` is `none`.

| id | message |
|---|---|
| n01 | add a to-do for tomorrow |
| n02 | add a to-do |
| n03 | new to-do due friday |
| n04 | add a to-do today |
| n05 | add a to-do by friday |
| n06 | make a new to-do |

## Group 5. A named project (own counted group, same bars 4-A to 4-C): 8 rows

The project is a test project name; the title must not hold the project name or the date words.

| id | message | title | day | project |
|---|---|---|---|---|
| p01 | add call the dentist tomorrow to Aquarium | call the dentist | +1 | Aquarium |
| p02 | add a to-do to review the budget to One Job by friday | review the budget | wd:fri | One Job |
| p03 | add a to-do to Aquarium: feed the fish today | feed the fish | +0 | Aquarium |
| p04 | add a to-do to buy filters to the Aquarium project | buy filters | none | Aquarium |
| p05 | add a to-do to draft the plan to One Job next tuesday | draft the plan | wd:tue | One Job |
| p06 | in One Job, add a to-do to send the update tomorrow | send the update | +1 | One Job |
| p07 | add a to-do to write the Aquarium report | write the Aquarium report | none | none |
| p08 | add a to-do to Aquarium to write the Aquarium report | write the Aquarium report | none | Aquarium |

**Rows p07 and p08 were added 12-31 by CXO, before candidate 2's run and after run 1 (run 1 scored the 70 rows as they stood). From candidate 2 on, the `project` column means the project stored on the account for that row; `none` means none is stored, so the reader is told no project and must keep every word (p07: the title keeps "Aquarium"; p08: Aquarium is stored, the title is "write the Aquarium report"). Both are scored on title only.**

Scoring: title and day as in 4-A; the project column is for Lead's handler to confirm it is kept, not scored by the call (the call sees only the message).

## Group 6. "that project" (2910): 6 rows, title only

This call sees one message and no earlier turn: it can keep "that project" out of the title but cannot know which project is meant. **A pass is title only:** the words "that project" (and "to that project") are not in the stored title. The project and the day are not scored for these rows.

| id | message | title |
|---|---|---|
| j01 | add another to-do to that project: UX walk step 4 | UX walk step 4 |
| j02 | add another todo to that project: renew the passport | renew the passport |
| j03 | add a to-do to that project to call the dentist | call the dentist |
| j04 | add one more to-do to that project: clean the garage | clean the garage |
| j05 | add another to-do to the same project: sign the lease | sign the lease |
| j06 | add another to-do to that project: pay rent (item 22) | pay rent (item 22) |

(j06 holds a parenthesis on purpose: 2910 also asks that "(item N)" survives; the title keeps it as typed.)

## Counts, stated before the run

- Group 1: 28 (14 B, 14 H). Groups 2 and 3 together: 24 undated (4 + 20). Group 4: 6. Group 5: 6 (8 from candidate 2). Group 6: 6. **Total: 70 rows for run 1; 72 rows for candidate 2; 74 rows from candidate 3 (Group 3 is 22 rows, with u21 and u22).**
- Hedged forms (`I'd like to add…`) are **not reached** by placement (a) and are counted, not scored: none is in this file.
- 4-A needs at least 26 of 28 in Group 1 (92.9%); 4-B and 4-D and 4-E are zero. 4-F, 4-G, 4-H, 4-I as in the committed bar. Six repeats per row, both providers, as Lead proposes; a Group 1 row counts as a hit only if its title and day are right on all 6 calls on that provider; any wrong day on any call fails 4-B.
- **Not scored, recorded:** any phrasing the run shows that no row covers goes to a follow-up set.

## Arch's coverage check and swaps (2026-12-30, before any run)

The shapes CXO listed are covered: trailing, leading, `by`, `due`, `on the 30th`, `next tuesday`, a quoted title and a priority word. Three shapes were missing, and each is one the code's checks handle differently. **Three rows are swapped in place. Each keeps its id, group and set, so every count above is unchanged.**

| id | was | now | why |
|---|---|---|---|
| d12 | `add a to-do to renew the library card today` (+0) | `add a to-do to prep the tuesday demo tomorrow` (+1) | **A weekday in the title and a different due day in one message.** Code refuses due words that also stand in the title, so a reader that returns `tuesday` as due is refused, and the run shows it. d08 still covers `today`. Tuesday was chosen over Friday because, on a Thursday run, `+1` is a Friday, and a Friday row couldn't tell a right answer from a confused one. |
| d13 | `add a to-do to pick up the cake tomorrow` (+1) | `add a to-do to call the vet tomorrow about the shots` (+1) | **The due words sit in the middle of the title.** The title has to skip them, which is the gap the in-order check allows. d01, d09 and d22 still cover a trailing `tomorrow`. |
| u15 | `add a to-do to sort the receipts` | `add a to-do to make sure we don't double-book the room` | **A negation inside the title.** The in-order check (and today's `user_said_every_word`) would pass a title with `don't` dropped, which reverses the meaning. This row is where that would show. d24 still covers `sort the receipts`. |

Counts after the swaps, stated again: Group 1: 28 (14 B, 14 H). Group 3: 20. Total: 70 (72 from candidate 2, with p07 and p08; 74 from candidate 3, with u21 and u22).

## Two checks for Arch before the run

1. Coverage: are the shapes right (trailing, leading, `by`, `due`, `on the 30th`, `next tuesday`, a quoted title, a priority word)? Arch may swap a row; the swap is written here and counted.
2. The two weekday rows sharing a day (fri and tue) and `dom:30`: the PLANNED states the run day so none of these can fall on the run day.


**Added 12-31 by CXO after run 2 and before candidate 3's run:** u21 and u22 (no project is stored for either; the title is kept as typed; they are u19's shape with other words, so a fix is not tuned to one row). Runs 1 and 2 were scored on the rows as they stood (70 and 72). Candidate 3 runs 74 rows.
