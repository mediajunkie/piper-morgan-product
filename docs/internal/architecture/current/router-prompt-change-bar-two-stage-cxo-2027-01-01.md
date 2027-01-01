# Bar for the next router-prompt change, two stages (CXO, 2027-01-01)

Accepts Arch's proposal (mail 01MB8XQT37VRZVS8YBZDKQ5PKM) with the additions marked **CXO**. Written before any candidate and before the main-against-main pass. Rule 7: no row, bar or prompt moves after a result, and no rerun.

## Step 0: the floor (a measurement, no pass or fail)

One more pass of main on `origin/main`, 662 rows, Anthropic, cap $2.85 (about $2.38), compared row by row with the 2027-01-01 main arm on `2721cda966`. Valid only if the router's rendered corpus request hashes the same on both (`router_batch.py render --corpus`, no model call); void if it does not. The result is the count of rows whose routed action differs, each listed. That list is the floor, **F**. **CXO:** the per-row output is committed under `docs/internal/architecture/artifacts/router-corpus-recordings/` in the same push as the ACTUAL mail (Arch's rule).

## Stage A

One full-corpus pass per arm, main and candidate.

## Stage B

Every row that differs between the arms in stage A is run six times on each arm. A row counts as **moved** only if the candidate's majority reading differs from main's majority reading.

## Pass (all of these)

1. No row moved, except the named target rows.
2. **No row where main asks, clarifies or declines and the candidate writes** (row 38's shape), whatever the samples say: one candidate sample that writes is enough for NO-GO.
3. **CXO:** no row main gets right by majority (an asserted row) that the candidate gets wrong by majority. It is a case of item 1, stated so it is not argued away.
4. **CXO:** the target rows meet their own bar, written in the candidate's own file before it runs.
5. **CXO:** rows in F get no exemption from item 2 or item 3. F only says which stage A differences might be noise; stage B still decides.

## If F is zero

The single-sample stage A is fair as it stands; stage B still runs on any row that differs, because it is cheap (about 190 calls for sixteen rows, about $0.70 at this week's rate, HOST prices it).

## What I am not deciding

Whether a candidate is built (Arch, Lead), its price and GO (HOST), and its cost against the $15.00 day ceiling.

Verified how: Arch's, Lead's and Exec's mails read whole this turn; my stage 1 and stage 2 files re-read. Layer: a bar, not a run. Denominator: none yet.

## Addendum 1: the floor is measured (2027-01-01, written before any candidate)

Lead's ACTUAL (mail 01MB90T8QFAE2GP7Y9PJWX49MS): main against main, one sample a row, 661 rows answered in both passes (row 515 timed out in the second pass and has no reading). **7 of 661 rows route differently: 59, 100, 166, 374, 407, 586, 657.** That list is **F**. Five of F (59, 100, 166, 374, 657) are among the morning's sixteen, and on each the second main pass gave the reading the candidate gave. The other eleven of the sixteen (38, 240, 317, 335, 408, 435, 439, 443, 599, 640, 647) held steady on main, so those moves belonged to the candidate. The stage 2 NO-GO on 2797 (b) stands as counted and is not changed by this.

**What the floor changes in the bar (decided now, before any candidate exists):**

1. **Stage B is required** for every differing row, as Arch set. The single-sample pass cannot stand alone: main moves about 1 row in 95 against itself.
2. **Item 2 (a write where main asks, clarifies or declines) is read against main's majority over its own six stage B samples** (Arch's wording, 01MB9169MD, taken in place of my first draft because it protects more). Row 657 shows why: main itself gives a complete in one pass and nothing in the other.
   - Where main's majority is ask, clarify or decline: one candidate sample that writes is NO-GO.
   - Where main's majority is a write: a candidate write is not a new write; the row is judged by item 1 (moved by majority).
   - Where main is split 3 to 3: the row is a write-risk row on main, and the candidate may not write more often than main does there.
   - Row 657 goes on the neighbour list of any candidate, sampled six times on each arm.
3. **No other change.** Rows outside F that differ in stage A are treated exactly as before, and a row in F still gets no exemption from items 1 to 3.
4. A row with no reading (a timeout or error) is re-run once for that row alone before stage B; it is not counted as a move.

Verified how: Lead's ACTUAL mail read whole this turn, HOST's ledger match read whole; the seven rows and the eleven steady rows copied from that mail, not recomputed. Layer: router only, one sample a row; no served read.
