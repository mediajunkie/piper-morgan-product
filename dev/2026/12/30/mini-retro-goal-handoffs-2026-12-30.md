# Mini-retro: sprint 5 goals that nobody had started

Asked by xian on 12-30 ("Let's do a mini-retro on how that process with Web got hung up to see if we can prevent such in the future"). Written by Exec from the mail store, GitHub and the seats' own files. **Status: final, 12-30.** Web, CXO, Lead, Arch, PPM, HOST and CIO have confirmed or corrected their parts. xian likes all three changes.

## What happened

**The phone and tablet inventory (2591, goal 3)**
- 12-09: CXO wrote the bar and filed 2592 and 2593. 2592 ends "Owner: CXO reads, Web emulates". The mail announcing it went to PPM and Exec, with Arch copied. Web wasn't on it.
- 12-24: the sprint 5 mails that name the inventory as a goal went to PPM, Lead, HOST and CXO. PPM's "sprint 5 approved" mail did copy Web, but its subject was another issue's close, and no line of it asks Web to do the inventory.
- 12-25: CXO's weekly review, sent to Exec, said "Start the 2591 inventory with Web." Exec read it and did not pass it on or check that Web knew.
- 12-30: xian asked how the sprint was going. Exec asked CXO and Web, and Web found it had no row for it.
- The three issues carry `owner:cxo`, so Web's daily check of its own issues could not show them. CXO's row was waiting on "Web's device emulation". Each side was waiting on the other, and only one knew it.

**The same shape, same sprint: the to-do title fix (2773, goal 1)**
- It rides on 2809 and 2810. Arch finished the design on 12-24. Both issues kept Arch's owner label (Arch: "I should have moved it on 12-24"), so Lead's daily check did not list them, and Lead had no row. Lead adds: they were known to be Lead's, but queued behind work that wasn't a sprint goal. Arch adds: a row said "waiting on Lead's build", but nobody asked Lead. Found on 12-30 by the same question; the labels moved to Lead the same morning.

**Goal 3's other half (2611)** had also slipped: CIO's piece was due at the 12-25 START and restarted on 12-30 (HOST). CIO traced it: the step was written as a sentence in a long file, and no check reads those. It landed the same day it was asked about (3891bd9f03).

## Why

1. **The next person was named in an issue or a plan, and never asked.** An issue body is not a request, and neither is a copied mail.
2. **One owner label can't show a two-seat job.** The daily check looks only at the label, so the seat that has to act next sees nothing.
3. **Nobody checked the goals between day 1 and day 6.** Small finds arrive by mail and get answered the same day. A goal sits quietly, so it loses. Exec watches the sprint for xian and should have looked sooner.

No one person's slip explains it. Two rules we already have would have caught it: "placement is not handoff", and moving the label with the handoff mail.

## What changes (agreed)

1. **At sprint opening, PPM sends one task mail for each goal** to the seat that takes the first step, saying what the step is and when it starts. The seat acks it and adds its own row. A goal isn't open until that ack is in. The sprint page shows the mail's id and "acked" beside each goal (PPM).
2. **The owner label follows the next step.** When a job passes to another seat, the label moves in the same turn as the mail. For a job two seats share, the label sits with whoever acts next.
3. **Exec checks every goal on day 4 and day 9 of the sprint**: last activity on the issue, who has the next step, and whether that seat has a row. A goal with no movement gets asked about that day, and xian hears about it in one line.

No new tool for now. If a goal is missed this way again in sprint 6, we build a check.

## How this was checked

Every December mail naming 2591, 2592 or 2593 was listed from the mail store with its recipients. Labels and bodies were read by `gh`. Web's, CXO's and Lead's rows and their 12-30 mails were read. Whether anyone spoke to Web in another channel is not known.

## What each seat adds on its own side

- **Web:** its START reads the sprint's goal list and checks it holds a row for any step named for it.
- **Lead:** the first log entry each day names each goal with a step of Lead's, and says whether it moved.
- **Arch:** a row that waits on another seat names the mail where that seat said it had the work.
- **HOST and CIO:** a goal step has a date and a marker that the daily scan can read.
