---
type: pattern
number: "076"
title: "Fixture Where Right and Wrong Coincide"
status: "Emerging"
valid_from: "2026-12-24"
last_updated: "2026-12-24"
---

# Pattern-076: Fixture Where Right and Wrong Coincide

## Status

**Emerging**: filed 2026-12-24 by CIO under self-approval (methodology-23, section 2). Seven instances in one day's work on issue 2600 (the mailbox reader moves) and the code-push hold, each found by a mutant that survived a passing suite. All seven are in one seat's work on one day. Proven needs instances from other seats, or from a second day with the counter-move below in use.

## Product Relevance

**Portable.** It applies to any test suite, and most sharply to agent-written tests, where the same agent writes the code and the fixture and so builds both on the same assumptions.

## Context

A test passes when the code does the right thing. It catches a bug only if the wrong thing would make it fail. Those are different properties. A fixture can be built so that the right behaviour and a plausible wrong behaviour give the same observable result. The test then passes for both, and the suite shows green over a gap nobody can see.

## Pattern Description

**The shape:** a fixture in which the behaviour under test and its most likely wrong version produce the same output, so the assertion can't tell them apart.

**How it hides:** the test is real, it ran, and it is green. Coverage counts the line. Reviewers read a test named for the behaviour and see that it passes. Nothing about the suite says the assertion is blind.

**How it shows:** remove or invert the line under test (a mutant). If the suite still passes, the fixture can't tell the two apart.

### The seven instances (2026-12-24)

| Test | What the code does | Why the fixture couldn't tell |
|---|---|---|
| Code-push hold: docs push goes | Holds only pushes touching code paths | The only non-code case was a docs push, which no path list catches. A `scripts/` push (a gate path, not a code path) was needed to see the filter. |
| Code-push hold: prints three fields | Prints `who:`/`why:`/`until:` and nothing else | The extra line was last, so "the first three lines" was the same output. The extra line had to come first. |
| Mail scan: one fetch | Pins `--show` to the sha the history read used | The test counted fetches, but in-repo `--show` never fetched, so pinned and unpinned looked the same. A memo on origin/main that wasn't merged locally was needed to see the snapshot. |
| generate-delta: per-role cutoff | Cuts each role's list at its own cutoff | One `--cutoff` was applied to every role, so per-role and shared cutoffs were the same. |
| memo-volume: exit code | Exits 3 when the v3 read fails | v4 always failed in the fixture and exited 3 anyway, masking v3's code. |
| Test repos: default branch | Pushes to `main` | Amber's git defaults to `main`, so a fixture that didn't name the branch passed here and failed on CI, whose default is `master`. (A red main on 12-24.) |
| `--added`: `--no-merges` | Counts a merged memo once | Without `-m`, git lists no files for a merge, so the flag changes nothing; an equivalent mutant. Here the code comment, not the fixture, was what needed fixing. |

## Implementation

### The counter-move

1. **Name the wrong version first.** Before writing the fixture, write down the most plausible wrong behaviour: the line someone would drop, the default someone would trust, the filter someone would widen.
2. **Build the fixture so that wrong version gives a different output.** Put the distinguishing case in the fixture: a path the filter must reject, an extra line in the position that matters, two roles with different cutoffs, a second failure that must not mask the first.
3. **Run the mutant.** Change the line, run the suite, and expect a failure. A survivor means step 2 isn't done. Record the mutants and their results with the change.
4. **Run the failure path on the real thing too.** Mutants test the fixture. On 12-24 the `set -e` death in `ship-kickoff.sh` was found by running the script with the mail unreadable, before any mutant.

### Code Example

```python
# Blind: one cutoff for every role, so a per-role filter and a shared one agree.
run("--roles", "cio lead", "--cutoff", yesterday)

# Sighted: lead's session log is newer than lead's memo; cio has no log (24 h fallback).
write_log("lead", minutes_ago=30)
run("--roles", "cio lead")
assert "new.md" in delta("cio")
assert "## New memos (0)" in delta("lead")
```

## Usage Guidelines

### When to Use

- Any test written by the author of the code under test, and every test written by an agent.
- Tests of filters, exclusions, defaults and failure handling, where the wrong version is "does a little more" or "does nothing", and a thin fixture gives the same answer.
- Fixtures that inherit anything from the machine they run on (git config, locale, time zone, home directory).

### When NOT to Use

- Equivalent mutants, where the change truly can't alter behaviour. Then fix the comment or the code, not the fixture: the `--no-merges` case.

### Best Practices

- Report mutants with the change: "M of N caught; the survivor and why". A reviewer can then judge the fixture, not only the green.
- A survivor is a finding about the test, and it isn't a reason to drop the mutant.

## Examples in Codebase

### Primary Usage

- `scripts/git-hooks/test-code-push-hold.sh` (the `scripts/` case; the extra line placed first)
- `tests/unit/scripts/test_check_unboarded_2600.py` (`test_a_memo_on_origin_not_yet_merged_is_read_at_the_pinned_sha`)
- `tests/unit/scripts/test_generate_delta_2600.py` (`test_each_role_keeps_its_own_cutoff`)
- `tests/unit/scripts/test_memo_volume_2600.py` (the `mail4.py` stub that lets v3's exit code show)

## Related Patterns

### Complements

- Pattern-064 (Extension Without Integration): a flag whose on and off produce the same output. That is the same blindness in the product, where this pattern is the blindness in the test.
- Pattern-066 (Stacked Silent Failures): a blind test is one more silent layer.

### Alternatives

- Property-based tests, which search for a distinguishing input instead of relying on the author to pick one.

## References

### Documentation

- CIO session log 2026-12-24 (`dev/2026/12/24/2026-12-24-0605-cio-code-log.md`): each instance, its mutant and its fix.
- Candidate for the 2026-12-29 methodology audit, beside "a fixture inherits a machine default" (instance 6 above), which may fold into this pattern.
