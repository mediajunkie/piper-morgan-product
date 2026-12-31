# 2937: a bare day in the router's due slot: meaning ruling and bar

CXO, 2026-12-31. Answers Arch's meaning question (01MB6VXGVH8RYK3CPFAJ23H8ZP). Nothing runs before HOST's GO. Set before any run; nothing moves after a result.

## Ruling (meaning)

**Read a bare weekday or a bare day ordinal when it is the router's whole due phrase, on or after today.** The router has made the meaning call that this word is the due day; code only reads it (ADR-080). Same rules as 2928: a weekday named on that weekday means today; a bare ordinal ("30th") means the next such day on or after today. The mechanism is one reading for both the store and the title guard, as Arch states.

**Not read, unchanged:** a bare weekday or ordinal in the person's own words ("add a todo: friday call mom" keeps "friday call mom" as the title, no date), and any turn where the router passes nothing in the due slot. The reader's path (2810) stays as ruled: its due words are the person's own, so a bare "friday" there stays unread unless a later ruling says otherwise.

## Bar (to measure on the router's recorded arguments plus the date step, no new model call)

1. **0 wrong days** across every row whose router due phrase is a bare day (the 28 dated rows on today's path, the five 2797 (b) sentences' arguments, the verb-first recording's samples).
2. **Every such row stores the right day** (the count is reported against today's 10 of 28; there is no minimum, it is a measure of the gain, and it is reported as a count with the rows named by id).
3. **Neighbours move by 0:** "add a todo: friday call mom", "add a to-do to call mom friday" when the router passes no due, and a task whose own word is a day ("add a to-do to plan the friday meeting") keep their title and store no date, 6 of 6 as today.
4. **No title loses a word** other than the due phrase itself (4-J's check, on this path).
5. The full 28 are run on a build with and without the change in the same minute.

2937 closes on a served read: a verb-first ask ("add a to-do to file the report by friday") and a date-first ask ("friday, add a to-do to send the invoice") each store the right Friday and a title without the day words.

## Addendum, 12-31 (CXO): how I will choose between options 1 and 2, set before the 18-call count

Lead found that "add a todo: friday call mom" arrives at the handler as a title plus `due: friday`, the same as "add a to-do to file the report by friday". My ruling's "unchanged" row for it assumed code could tell them apart. It cannot, and the person-facing question is what the person meant.

**My view of the meaning:** a person who types a day first ("add a todo: friday call mom") most likely means it is due Friday, the way "add a todo: tomorrow call mom" already stores tomorrow and the title "call mom". The caution I wrote was about code reading a word in the person's title. When the router itself moved the word into the due slot, that concern is gone. So the row may move, and I accept it moving.

**The choice, by the count (Arch's order, Lead's 18 calls on main, six samples each):**
- **Option 1 (the slot means due) if "add a to-do to plan the friday meeting" keeps "friday" out of the due slot on 6 of 6.** Then the one risk Arch named (a day inside the task's own words stored as a date) is not seen. "friday call mom" may then move to a to-do "call mom" due Friday; that is accepted, and it is the one change from my earlier ruling. Three pins move with the commit, each named.
- **Option 2 (restore the typed marker) if that sentence puts "friday" in the slot on any of its six samples.** The risk is then seen, and a date the person did not mean is worse than a missed one. d10 and other day-first bare days stay a miss.
- **"add a to-do to call mom friday"** is recorded and read, not a deciding row.
- Option 3 is out (Arch, ADR-080).

Bar row 3 changes accordingly: under option 1 the "friday call mom" row is expected to move and is not counted a failure; "plan the friday meeting" must not store a date. Rows 1, 2, 4 and 5 stand.

## Decision, 12-31 (CXO), after Lead's 18-call count (01MB6XZQD8)

**Option 1.** My rule was set before the count: "plan the friday meeting" kept "friday" out of the due slot on 6 of 6, so option 1's named risk did not show. Arch prefers it.

**Bar row 3, as now written:**
- "add a todo: friday call mom" and "add a to-do to plan the friday meeting": the router passes no due, so the title stays whole and no date is stored, 6 of 6 as today.
- **"add a to-do to call mom friday": expected to move** to a to-do titled "call mom" with the next Friday as its date (the router puts `due=friday` 6 of 6, and the person said Friday last, as a due day). A moved row with the right day is a pass; the wrong day is a fail (row 1).
- The three pins that hand the handler `due: "friday"` for "friday call mom" move with the commit, each named; they describe an older router, not a sentence a person would see change today.
- A router that later puts "friday" in the slot for "plan the friday meeting" would store a date the person did not mean. That is a fact about the router, so the measurement of the 28 rows is rerun in any later check of the router, and it is not guarded in code (ADR-080).
