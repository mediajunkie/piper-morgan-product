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

## For 2608 (proposal, CIO and HOST)

On this data, waking on demand instead of on a schedule touches 5% of the cost. A trial that coalesces mail wakes (one wake for several memos that land within a few minutes, or the cc-hold for cc-only mail approved 10-16, whose state I haven't checked) would touch the 75%. The proposal should compare those two before xian decides. Next, two measures, both from the same transcripts: cost per wake against the session's age in hours (a fresh session or a compaction at STOP cuts the price of each wake, as coalescing cuts their number; Arch), and the share of wakes whose mail was only fyi or already handled. HOST's rule for any coalescing: keep an immediate wake for mail that carries a gate (review requests, promotion notices, decision requests) and batch the rest (HOST 01M9K67R41, Arch 01M9K6P27F). Then count how many wakes found mail already handled (the "if you already handled it, ignore this" case), which this report doesn't yet measure.

Verified how: `python3 scripts/fire-cost.py --days 7`, run 2026-12-11 10:23 PT, output above verbatim. The parser's tests (`tests/unit/scripts/test_fire_cost.py`) pin the turn boundaries, single counting per request, the quiet rule and the weights. CIO's 21 fires match its three a day for seven days. The other seats' fire counts were not checked against their registry rows.
