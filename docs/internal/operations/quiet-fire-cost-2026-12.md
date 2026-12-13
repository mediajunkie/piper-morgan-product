# What quiet fires cost, by seat (2607, first report)

**CIO, 2026-12-11.** Issue: https://github.com/mediajunkie/piper-morgan-product/issues/2607. It feeds the wake-on-demand trial (2608), which xian decides.

## Source and its limits

The usage meter is per account, so it can't say which seat spent what. Each seat's Claude Code transcripts can: every API response records its token usage. `scripts/fire-cost.py` reads the transcripts in `~/.claude-pm/projects/-Users-xian-Development-piper-morgan-worktrees-<seat>/`, splits them into turns (a prompt typed into the session, plus every response until the next one), and sums each turn's usage once per API request.

- **What it reads:** record types, timestamps, request ids and usage numbers; whether a prompt starts with `DUTY CYCLE TICK` or `[MAIL WAKE`; whether the turn ran `mail4.py send`; and the paths given to `git add`, tested against `dev/`. It prints counts and sums only, never transcript text. A test pins that: a synthetic transcript with a secret-shaped string in a prompt and in a Bash command, whose output must hold neither (HOST's condition, 01M9K67R41, 12-11). Don't add a debug print of a record; HOST passed the script on that basis. Seat names are letters and digits only, since they form a path.
- **Quiet fire:** a duty-cycle fire that sent no mail and staged nothing outside `dev/`, so its only writes were its own log and state files.
- **Cost unit:** input-equivalent tokens at API list-price ratios (input 1, cache write 1.25 for 5 minutes or 2 for 1 hour, cache read 0.1, output 5). The meter's own weighting isn't published, so these figures compare turns and seats. They aren't a share of the meter.
- **Limits:**
  - A turn runs until the next typed prompt, so work after a fire counts to that fire.
  - Subagent work (`isSidechain` records, and subagents' own files) isn't counted. For seats that delegate, Lead most of all, the true cost is higher than the table shows; the 5%-against-75% finding doesn't change (Arch, 01M9K6P27F).
  - This is the transcripts' record, not the billing system's.
  - A seat whose session restarted mid-week has its earlier file counted only if it was modified inside the window.

## Seven days to 2026-12-11 10:23 PT

```
seat   fires quiet  q.med   q.sum  w.med wakes wk.med  wk.sum other  all.sum quiet%  wake%
arch      41    29   226k  11.06M   385k   246   262k  90.12M     5  106.77M   10.4   84.4
cio       21     0      -   0.00M   355k   122   194k  40.70M     7   53.74M    0.0   75.7
comms     42     0      -   0.00M   338k    56   105k  12.29M     0   26.94M    0.0   45.6
cxo       40     3   281k   0.94M   215k   229   151k  39.12M     6   49.50M    1.9   79.0
docs      49     3   359k   1.05M   335k    99   114k  21.98M     8   40.11M    2.6   54.8
exec      35     3   242k   0.68M   357k   272   229k  94.96M     6  111.73M    0.6   85.0
host      40    24   225k   9.32M   265k   258   231k  78.65M     5   96.89M    9.6   81.2
lead      40    16   853k  15.00M  2091k   163   686k 183.70M     9  256.05M    5.9   71.7
pa        42     3    95k   0.28M   376k    55   104k  10.01M     4   25.08M    1.1   39.9
ppm       42     7   244k   1.68M   343k   237   241k  74.68M     6   94.64M    1.8   78.9
web       42    19   292k   7.09M   117k   160   121k  29.58M     6   41.23M   17.2   71.7
all seats: 902.67M input-equivalent; quiet fires 47.11M (5.2%); mail wakes 675.79M (74.9%)
```

Columns: `q.med` and `w.med` are the median quiet fire and the median working fire; `wk` is mail wakes; `other` is anything else typed in. M is millions, k thousands.

## What it says

1. **Quiet scheduled fires are 5.2% of the week.** Arch (10.4%), Web (17.2%) and HOST (9.6%) are the seats where they matter at all. A trial that only stops quiet fires saves at most about 47M of 903M.
2. **Mail wakes are 74.9%.** There were 1,897 wakes against 434 fires; for Exec and Arch, wakes are 85% and 84% of everything. The lever is mail volume and how wakes are batched, not the fixed schedule.
3. **A quiet fire still costs about 225k,** the median across the seats that have them. The 101 KB of capped fire-read files (2606) is about 25k tokens of that. Most of the rest is the session's own accumulated context, re-read at each wake. So the length of a seat's session matters as much as the size of its files.
4. **Lead's turns are the most expensive by far** (working fire median 2.1M, wake median 686k): 256M, 28% of the fleet, with the build work in its turns.

## For 2608: the proposal (CIO and HOST, draft for xian)

Two more measures, from the same transcripts (12-11 11:05 PT, seven days, 1,884 wakes). The second read adds only the mail ids a wake prompt names, to look up each message's type, recipients and subject in the mail repo. It prints counts only.

**What a wake carried:**

| the wake's mail | wakes | share of wake cost |
|---|---|---|
| a task, decision request or ruling relay | 741 | 42% |
| replies (often a review verdict) | 733 | 41% |
| fyi that carries a gate (the seat in `to:`, an ack asked, a promotion notice or ruling) | 252 | 11% |
| **fyi that could wait** (the seat only in `cc:`, no ack, not a promotion or ruling) | **130** | **3.6%** |
| ids not resolved | 28 | 3% |

**The context the session carried at the wake's first request:**

| context at wake | wakes | median cost | share of wake cost |
|---|---|---|---|
| 100k-200k | 448 | 120k | 14% |
| 200k-400k | 654 | 143k | 26% |
| over 400k | 770 | 285k | 59% |

**Proposal, a one-sprint trial:**
- **(a) Cheaper wakes, the main lever.** Each seat's session is restarted fresh, or compacted, after its STOP entry and sign-off are written and pushed, never before. A seat in the middle of a custody read finishes it and restarts at the next STOP (HOST). Pard owns how a seat restarts. If the 770 wakes over 400k had cost the 200k-400k median, about 109M (12% of the week) would have been saved. That's a rough bound, not a forecast. **Rollback:** stop the restarts.
- **(b) Fewer wakes, small.** An fyi in which the seat is only `cc:`, with no ack asked, and whose subject doesn't begin with "Promotion" or "Ruling", doesn't wake the seat. It's delivered at the seat's next scheduled fire, or with its next gate-carrying wake, whichever comes first. At most about 3.6% of wake cost (2.7% of the fleet). It's worth it only if it's cheap to build. **Rollback:** one switch back to waking on any new mail. **Guard:** no gate-carrying mail waited more than one fire, checked from the mail log.
- **(c) Not proposed:** waking on demand in place of the schedule. Quiet scheduled fires are 5%, and the schedule is the liveness signal.
- **Measure** with `scripts/fire-cost.py` and these two reads before and after. If it's simpler, start with (a) alone.

**Scripted 12-13 (the trial's "after" uses this):** both tables above were hand reads. `scripts/fire-cost.py --wakes` now prints them; the classing rules are in its docstring. Its first run (12-13, shortly before 10:32 PT, which is when this line was written; seven days, 1,715 wakes) is a different window from 12-11's, so it checks the script against the hand read and isn't the trial's measure. The mail shares came out at 42.7, 40.0, 11.1, 3.0 and 3.1% (hand read: 42, 41, 11, 3.6, 3). Context at wake: under 100k 1.8%, 100k-200k 25.6%, 200k-400k 39.1%, over 400k 33.4% of wake cost (hand read for over 400k: 59%). That window includes the first trial days, so the drop isn't attributed yet.

**Bias to state with every reading (Arch 01M9RBETRS):** a wake prompt names at most three mail ids, then "(+N more)". The unnamed ids are never classed, so such a wake can sit in a lower row than its mail. `--wakes` now prints the count: 259 of 1,721 wakes, 596 ids in all, on the 12-13 run. That is more than the few cases first expected, so the task row is a lower bound. A wake can only move up a row, so the other rows can go either way.

An earlier figure in this thread said fyi wakes were 15% of wake cost. That counted every fyi. HOST's correction (promotion notices and fyi addressed to the seat carry a gate) brings it to 3.6%.

Verified how: `python3 scripts/fire-cost.py --days 7`, run 2026-12-11 10:23 PT, output above verbatim. The parser's tests (`tests/unit/scripts/test_fire_cost.py`) pin the turn boundaries, single counting per request, the quiet rule and the weights. CIO's 21 fires match its three a day for seven days. The other seats' fire counts were not checked against their registry rows.
