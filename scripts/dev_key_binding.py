"""Bind the DEVELOPER's own LLM keys for an in-process script run (#1812 aftermath, #2340).

Since #1809/#1812 the LLM legs spend ONLY a key bound in the request context
(``services.llm.request_key.request_api_key``); the designated-operator /
server-key fallback that scripts silently relied on is gone. Every script that
routes or classifies in-process (the Inversion instruments, the rule-7 screens,
any judge or retest harness) binds its keys here, the way a request binds a
user's keys.

Where the keys come from (#2340, Arch's ruling of 2026-11-11, after xian's rule
that nothing a seat runs reads his login keychain without his permission):

1. ``PIPER_CREDENTIAL_STORE`` must be set, to ``db``. Unset, the app's own
   provider selection reads the OS keychain during a call (the consent and
   default-provider slots, and the server slot of any unbound provider), so an
   environment key alone does not keep the run out of the keychain. The binder
   never sets the variable itself. ``keychain`` set explicitly is xian's own
   permission; a seat does not set it.
2. Each named provider's key is taken from the environment
   (``ANTHROPIC_API_KEY`` / ``OPENAI_API_KEY``, named on the command line after
   the ``env -u`` flags), else from ``KeychainService``, which under ``db`` is
   the encrypted database store.
3. A named provider with no key refuses before the first call.

Only the providers the run names are bound. A call that lands on any other
provider raises ``UnboundLLMKeyError`` at the spend chokepoint (#1809), so a run
asked for Anthropic stops when Anthropic refuses. It does not carry on against
OpenAI.

The dollar cap (#2383, ADR-084 D2). A run that makes calls states ``max_usd``
before the first one, or the binder refuses to start. Inside the block the
provider legs keep a running total (``services/llm/spend_cap.py``) and refuse the
call that could take the run past the cap. The binder prints a ``PLANNED:`` line
on entry and a ``COST:`` line, from the provider's own token counts, on exit. It
never prints a key or the environment. A batch submit is not a live call: it is
bounded by ``router_batch.py submit --cap-usd`` before it is sent, and passes that
same figure here. A cap above $10.00 is refused unless the run passes
``approved_by``, the mail id of Exec's relay of xian's approval, which the
``PLANNED:`` line prints. A run in which any call was refused at the cap exits
non-zero when the block ends.

A known limit of "one approval pays for one run" (HOST, mail 01M95YZKW3; Arch,
01M95Z1GEH; 2026-12-06): the used-id check reads the ledger when a run starts, and
the run's own row is written when it ends. Two approved runs started together with
the same id therefore both pass. Each is still capped at $25.00, and the day line is
read the same way. Writing a zero row at the start would close it; not built.

Usage::

    from dev_key_binding import developer_keys_bound

    with developer_keys_bound(providers=("anthropic",), max_usd=2.00, planned_calls=26):
        asyncio.run(run(...))
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

KNOWN_PROVIDERS = ("anthropic", "openai")
# The most a seat's run may spend without asking (xian, 2026-11-16; ADR-084 D2,
# docs/internal/architecture/adrs/adr-084-seat-resources-are-separate-granted-once-and-bounded.md).
# A higher cap needs the mail id of Exec's relay of xian's approval.
PER_RUN_USD_WITHOUT_ASKING = 10.00
# The most ANY run may be capped at, approved or not. PROPOSED by HOST (mail 01M94FX36X:
# "an approval is for a bounded run"; $25 is the figure xian's card and the approved-run
# test used). It only tightens: before it, an approved run had no maximum at all. The
# number is xian's to change; a larger run needs this line changed on his word.
MAX_APPROVED_RUN_USD = 25.00
_MAIL_ID = re.compile(r"^01[0-9A-HJKMNP-TV-Z]{24}$")

# A provider's ceiling across EVERY seat on this machine, on top of the per-run cap
# (xian, 2026-12-04: "We may need to watch OpenAI spending more closely ... We may need
# more than a per-run cap."; Arch's ruling the same day, mail 01M9105BQZ; a shrink
# under ADR-084 D2). The OpenAI seat key's own limit was $25 a month, enforced by OpenAI
# but not instantly (CIO, 2026-12-04), so the month line here sat under it; see the
# 2026-12-21 note below for the new lines and the key limit xian is to raise.
#
# Anthropic (xian, 2026-12-05, relayed by Exec, mails 01M94EXYC6 and 01M94F4XAC): test
# spend stops at $10.00 a day, with NO month line (he named none). The card he said yes
# to read "A stop at $10 a day... It matches your $10-a-run word... Anything bigger needs
# your yes", so a run that carries the mail id of Exec's relay of his approval may pass
# the day line, for that one run only, and its ledger row says so. OpenAI's line has no
# such lift: it is absolute.
# xian's yes, 2026-12-21 (relayed by Exec, mail 01MACV6F1D0CD8J58ZRSSZ0S78, on HOST's
# proposal 01MA8F8E4DVMEQ4PZGHRF03GG1): the Anthropic day line goes $10 to $15, the OpenAI
# month line $20 to $32 (his word: "2 yes at $40", the OpenAI key's own limit to be raised
# from $25 to $40 by his hand; until he does, OpenAI itself refuses past $25 and the line
# here is the looser of the two), and the OpenAI day line $4 to $6. The per-run lines
# below are unchanged.
PROVIDER_DAY_CEILING_USD: Dict[str, float] = {"openai": 6.00, "anthropic": 15.00}
PROVIDER_MONTH_CEILING_USD: Dict[str, float] = {"openai": 32.00}
#: Providers whose DAY line an approved run (a valid ``approved_by``) may pass.
DAY_LINE_LIFTED_BY_APPROVAL: Tuple[str, ...] = ("anthropic",)
# Providers whose spend is COUNTED on the shared ledger and printed, with NO day or month
# line: a meter, not a guard (HOST's words, 2026-12-05). Anthropic was the one member
# from that morning (Arch's ruling, mail 01M93QMHQA) until xian chose its refusing line
# the same day; the set is empty now and the mechanism stays for a provider added later.
# What the meter is NOT: a billing cap. It sees only runs that go through this binder. For
# a counted-only provider an unknown DOES pass: a ledger that is missing or unreadable
# is said out loud and the run goes on. For a provider with a line, an unknown refuses.
PROVIDER_COUNTED_ONLY: Tuple[str, ...] = ()
# One file for all seats: provider, Pacific date, the time, the dollars and the run's
# name. Never a key, a token or a prompt. HOST (2026-12-04): under ~/.piper-shared/,
# mode 0600, written by this module only, and a name the fleet's deny patterns on that
# folder do not match.
SPEND_LEDGER_PATH = Path.home() / ".piper-shared" / "llm-spend-ledger.jsonl"
_PACIFIC = ZoneInfo("America/Los_Angeles")
_LEDGER_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ENV_VAR = {"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}
_ALLOWED_STORES = ("db", "keychain")


def providers_from_flag(provider: Optional[str]) -> tuple[str, ...]:
    """The ``providers=`` value for a script with a ``--provider`` flag.

    No flag means no provider named, which the binder refuses: a run says
    which account it spends on.
    """
    return (provider,) if provider else ()


def pop_provider_flag(argv: list[str]) -> Optional[str]:
    """Take ``--provider NAME`` (or ``--provider=NAME``) out of ``argv`` and return NAME.

    For the scripts whose own argument parsing runs inside the bound block.
    """
    for i, arg in enumerate(argv):
        if arg == "--provider" and i + 1 < len(argv):
            name = argv[i + 1]
            del argv[i : i + 2]
            return name
        if arg.startswith("--provider="):
            del argv[i]
            return arg.split("=", 1)[1]
    return None


def planned_calls_line(
    calls: Optional[int],
    providers: Sequence[str],
    what: str = "model calls",
    max_usd: Optional[float] = None,
    approved_by: Optional[str] = None,
) -> str:
    """The line a script prints before its first call (#2340 ask 3, #2383)."""
    named = ", ".join(providers) if providers else "no provider named"
    count = f"{calls} {what}" if calls is not None else f"{what}, count not stated"
    cap = f" Cap ${max_usd:.2f}." if max_usd is not None else ""
    if max_usd is not None and max_usd > PER_RUN_USD_WITHOUT_ASKING:
        cap += f" Above ${PER_RUN_USD_WITHOUT_ASKING:.2f} on approval {approved_by}."
    return f"PLANNED: {count} on {named}.{cap} Nothing has been sent yet."


def pop_approved_by_flag(argv: list[str]) -> Optional[str]:
    """Take ``--approved-by ID`` (or ``--approved-by=ID``) out of ``argv`` and return ID."""
    for i, arg in enumerate(argv):
        if arg == "--approved-by" and i + 1 < len(argv):
            value = argv[i + 1]
            del argv[i : i + 2]
            return value
        if arg.startswith("--approved-by="):
            del argv[i]
            return arg.split("=", 1)[1]
    return None


def pop_max_usd_flag(argv: list[str]) -> Optional[float]:
    """Take ``--max-usd N`` (or ``--max-usd=N``) out of ``argv`` and return N.

    For the scripts whose own argument parsing runs inside the bound block. A
    value that is not a number refuses here, before any call.
    """
    raw: Optional[str] = None
    for i, arg in enumerate(argv):
        if arg == "--max-usd" and i + 1 < len(argv):
            raw = argv[i + 1]
            del argv[i : i + 2]
            break
        if arg.startswith("--max-usd="):
            raw = arg.split("=", 1)[1]
            del argv[i]
            break
    if raw is None:
        return None
    try:
        return float(raw)
    except ValueError:
        _refuse(f"--max-usd takes a dollar figure, not {raw!r}.")
        return None


def _checked_cap(max_usd: Optional[float]) -> float:
    """The cap as a positive number, or a refusal before any call (#2383)."""
    if max_usd is None:
        _refuse(
            "no cap. Pass --max-usd with the most this run may spend, in dollars: a paid "
            "run states its cap before the first call and can't pass it (#2383, ADR-084 "
            "D2). Refusing before the first call."
        )
    if isinstance(max_usd, bool) or not isinstance(max_usd, (int, float)) or not max_usd > 0:
        _refuse(f"the cap must be a dollar figure above zero, not {max_usd!r}.")
    return float(max_usd)  # type: ignore[arg-type]


def _checked_approval(cap_usd: float, approved_by: Optional[str]) -> None:
    """A cap above the per-run figure needs the id of Exec's relay of xian's approval."""
    if cap_usd <= PER_RUN_USD_WITHOUT_ASKING:
        return
    if not approved_by:
        _refuse(
            f"a cap of ${cap_usd:.2f} is above the ${PER_RUN_USD_WITHOUT_ASKING:.2f} a run may "
            "spend without asking (ADR-084 D2). Ask xian through Exec, then pass "
            "--approved-by with the mail id of Exec's relay of his approval. Refusing "
            "before the first call."
        )
    if not _MAIL_ID.match(approved_by or ""):
        _refuse(
            "--approved-by takes the mail id of Exec's relay (26 characters, starting 01), "
            f"not {approved_by!r}."
        )
    if cap_usd > MAX_APPROVED_RUN_USD + 1e-9:
        _refuse(
            f"a cap of ${cap_usd:.2f} is above ${MAX_APPROVED_RUN_USD:.2f}, the most an "
            "approved run may spend. Refusing before the first call. A larger run needs "
            "that figure changed on xian's word."
        )
    if not approval_is_exec_mail(approved_by):
        # HOST (mail 01M94FX36X): the same check the day-line lift uses. Two rules that
        # check one id differently is how the weaker one gets used.
        _refuse(
            f"--approved-by {approved_by} is not a mail Exec sent today (Pacific) on the "
            "mail repo's origin/main. Fetch that clone if the relay is new. Refusing "
            "before the first call."
        )


def _refuse(message: str) -> None:
    sys.exit(f"dev_key_binding: {message}")


def _pacific_today() -> str:
    return datetime.now(_PACIFIC).strftime("%Y-%m-%d")


def init_spend_ledger() -> str:
    """Create the shared ledger, empty and mode 0600, when it does not exist. A person
    or a seat runs this once, on purpose: the binder never creates it by itself, so a
    ledger that has gone missing stops capped runs instead of quietly starting at zero."""
    if SPEND_LEDGER_PATH.exists():
        return f"the ledger already exists at {SPEND_LEDGER_PATH}; nothing changed"
    if not SPEND_LEDGER_PATH.parent.is_dir():
        _refuse(f"{SPEND_LEDGER_PATH.parent} is not a folder; the ledger was not created.")
    fd = os.open(SPEND_LEDGER_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    return f"created an empty ledger at {SPEND_LEDGER_PATH} (mode 0600)"


def recorded_provider_spend(provider: str, today: Optional[str] = None) -> Tuple[float, float]:
    """What the ledger holds for ``provider``: (today, this month), Pacific dates.

    An unknown never passes: a missing ledger, one that cannot be read, or one holding a
    line this cannot parse REFUSES the run. It never counts as zero."""
    day = today or _pacific_today()
    month = day[:7]
    if not SPEND_LEDGER_PATH.exists():
        _refuse(
            f"the shared spend ledger is missing ({SPEND_LEDGER_PATH}), so what {provider} "
            "has cost today is unknown. Refusing before the first call. If it has never "
            "existed on this machine, create it once with: "
            "python scripts/dev_key_binding.py --init-spend-ledger"
        )
    try:
        with SPEND_LEDGER_PATH.open("r", encoding="utf-8") as ledger:
            fcntl.flock(ledger, fcntl.LOCK_SH)
            try:
                lines = ledger.read().splitlines()
            finally:
                fcntl.flock(ledger, fcntl.LOCK_UN)
    except OSError as e:
        _refuse(
            f"the shared spend ledger could not be read ({type(e).__name__}), so what "
            f"{provider} has cost today is unknown. Refusing before the first call."
        )
    day_usd = month_usd = 0.0
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            row_provider, row_date, usd = row["provider"], row["date"], row["usd"]
            if (
                not isinstance(row_provider, str)
                or not isinstance(row_date, str)
                or not _LEDGER_DATE.match(row_date)
                or isinstance(usd, bool)
                or not isinstance(usd, (int, float))
                or usd < 0
            ):
                raise ValueError("a field has the wrong shape")
        except (ValueError, KeyError, TypeError):
            _refuse(
                f"line {number} of the shared spend ledger cannot be read, so the total is "
                "unknown. Refusing before the first call. Do not edit the ledger by hand; "
                "tell Lead and Arch."
            )
        if row_provider != provider:
            continue
        if row_date[:7] == month:
            month_usd += float(usd)
        if row_date == day:
            day_usd += float(usd)
    return day_usd, month_usd


def record_provider_spend(provider: str, usd: float, run: str) -> None:
    """Append one line for a finished run, under an exclusive lock, so two seats ending
    runs at the same moment cannot lose a line. Raises OSError when it cannot write."""
    row = {
        "provider": provider,
        "date": _pacific_today(),
        "at": datetime.now(_PACIFIC).strftime("%H:%M:%S"),
        "usd": round(float(usd), 6),
        "run": run,
    }
    with SPEND_LEDGER_PATH.open("a", encoding="utf-8") as ledger:
        fcntl.flock(ledger, fcntl.LOCK_EX)
        try:
            ledger.write(json.dumps(row, sort_keys=True) + "\n")
            ledger.flush()
            os.fsync(ledger.fileno())
        finally:
            fcntl.flock(ledger, fcntl.LOCK_UN)


#: The mail repo's local clone (the same default and override ``scripts/mail4.py`` uses).
MAIL_REPO = Path(
    os.environ.get("PIPER_MAIL4_REPO", str(Path.home() / "Development/piper-morgan-mail"))
)


def approval_is_exec_mail(mail_id: Optional[str]) -> bool:
    """HOST's condition (2026-12-05, mail 01M94FBPSD): an id that lifts a guard must be
    more than a string of the right shape. True only when ``mail_id`` is a message on
    the mail repo's ``origin/main`` whose front matter says ``from: exec`` and whose
    ``sent_at`` is today, Pacific (HOST, mail 01M94FX36X: a same-day act, so a stale relay
    cannot be replayed).

    A local git read of objects already fetched: no network call, nothing written, and
    the mail's body is never read past its front matter. Anything that goes wrong (no
    clone, no such message, a git error, a timeout) is False: the lift fails closed.

    Since 2026-12-17 the mail's front matter must also say ``type: ruling-relay``, so an
    ordinary note, fyi or reply of Exec's cannot lift the line.

    What it does NOT prove: that xian said yes, or that the mail is about this run. It
    proves Exec sent a ruling-relay with that id today.
    The relay id is a trust token, checked against the one seat that may relay him."""
    if not mail_id or not _MAIL_ID.match(mail_id):
        return False
    try:
        listed = subprocess.run(
            [
                "git",
                "-C",
                str(MAIL_REPO),
                "ls-tree",
                "-r",
                "--name-only",
                "origin/main",
                "--",
                "messages",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        paths = [p for p in listed.stdout.splitlines() if p.endswith(f"/{mail_id}.md")]
        if len(paths) != 1:
            return False
        shown = subprocess.run(
            ["git", "-C", str(MAIL_REPO), "show", f"origin/main:{paths[0]}"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    lines = shown.stdout.splitlines()
    if not lines or lines[0].strip() != "---":
        return False
    from_exec, sent_today, is_relay = False, False, False
    for line in lines[1:]:
        text = line.strip()
        if text == "---":
            break
        # Arch (2026-12-17, mail 01MA2CWWS2): only a TOP-LEVEL front-matter line counts. An
        # indented line is a list item or a folded continuation of a long ``subject:``, and
        # a seat could put the text ``from: exec`` or ``type: ruling-relay`` on one.
        if line[:1].isspace():
            continue
        if text == "from: exec":
            from_exec = True
        elif text == "type: ruling-relay":
            # HOST (2026-12-17, standing row approval-id-narrow-ruling-relay): any Exec
            # mail of the day used to lift the line, a note or an fyi as well as a relay.
            # Only a mail Exec sent as a ruling-relay, which is how it relays xian's
            # word, can lift it now.
            is_relay = True
        elif text.startswith("sent_at:"):
            # HOST (mail 01M94FX36X): the relay must be a same-day act, so an old mail of
            # Exec's cannot be replayed on another day. The day is the Pacific date, the
            # same day the ledger counts by.
            stamp = text[len("sent_at:") :].strip().strip("'\"")
            try:
                sent = datetime.fromisoformat(stamp)
            except ValueError:
                return False
            if sent.tzinfo is None:
                return False
            sent_today = sent.astimezone(_PACIFIC).strftime("%Y-%m-%d") == _pacific_today()
    return from_exec and sent_today and is_relay


def approval_used_today(mail_id: Optional[str]) -> Optional[str]:
    """The run that already spent on this relay id today, or None.

    Arch's ask, HOST's yes (2026-12-05, mails 01M94GMG5E and 01M94GNHHT): one relay id is
    for one run. No new store: an approved run's ledger row already ends
    ``(approved by <id>)``, so the ledger the binder reads anyway says whether the id was
    used. Only a row that SPENT counts. An approved run that stopped before its first
    call leaves a row of zero, and that does not burn the id. Yesterday's rows are not
    looked at: the same-day rule already refuses yesterday's id.

    Called only after ``recorded_provider_spend`` has read and checked the ledger, so a
    line that cannot be parsed has already refused the run; such a line is skipped here."""
    if not mail_id:
        return None
    marker = f"(approved by {mail_id})"
    today = _pacific_today()
    try:
        lines = SPEND_LEDGER_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("date") != today:
            continue
        run, usd = row.get("run"), row.get("usd")
        if (
            isinstance(run, str)
            and run.endswith(marker)
            and isinstance(usd, (int, float))
            and not isinstance(usd, bool)
            and usd > 0
        ):
            return run
    return None


def approval_lifts_day_line(provider: str, approved_by: Optional[str]) -> bool:
    """Whether this run may pass ``provider``'s day line: only a provider xian's ruling
    names, and only with the id of a mail Exec really sent (his relay of xian's
    approval), for this run only."""
    return provider in DAY_LINE_LIFTED_BY_APPROVAL and approval_is_exec_mail(approved_by)


def _checked_provider_ceilings(
    providers: Sequence[str], cap_usd: float, approved_by: Optional[str] = None
) -> List[str]:
    """For each named provider that has a ceiling: refuse when what the ledger holds plus
    this run's cap would pass the day line or the month line. Returns the sentences the
    PLANNED line prints. Runs before any key lookup and before any call.

    A provider with no month line has only its day line checked. Where the ruling allows
    it (``DAY_LINE_LIFTED_BY_APPROVAL``), a run carrying a valid approval passes the day
    line for that run, and the note says so; the ledger is still read first, so an
    unknown still refuses."""
    notes: List[str] = []
    for provider in providers:
        if provider not in PROVIDER_DAY_CEILING_USD:
            continue
        day_line = PROVIDER_DAY_CEILING_USD[provider]
        month_line = PROVIDER_MONTH_CEILING_USD.get(provider)
        day_usd, month_usd = recorded_provider_spend(provider)
        used_by = approval_used_today(approved_by)
        if used_by is not None:
            _refuse(
                f"--approved-by {approved_by} was already used today by a run that spent "
                f"on it: {used_by!r}. One relay id is for one run. Refusing before the "
                "first call. A second approved run needs a new relay from Exec."
            )
        over_day = day_usd + cap_usd > day_line + 1e-9
        if over_day and approval_lifts_day_line(provider, approved_by):
            notes.append(
                f"{provider} before this run: ${day_usd:.2f} of ${day_line:.2f} today, all "
                f"seats. This run's ${cap_usd:.2f} cap passes the day line ON APPROVAL "
                f"{approved_by} (a mail from exec, sent today), for this run only. An "
                f"approved run may be capped at ${MAX_APPROVED_RUN_USD:.2f} at most."
            )
            continue
        if over_day:
            _refuse(
                f"{provider} has ${day_usd:.2f} recorded today across all seats, and this "
                f"run's ${cap_usd:.2f} cap would pass the ${day_line:.2f} day ceiling "
                f"(${day_line - day_usd:.2f} is left). Refusing before the first call. "
                "Lower --max-usd to what is left, or run it tomorrow."
                + (
                    " A larger run needs xian's yes: pass --approved-by with the mail id "
                    "of Exec's relay of his approval (it must be a mail from exec on the "
                    "mail repo's origin/main; fetch that clone if the mail is new)."
                    if provider in DAY_LINE_LIFTED_BY_APPROVAL
                    else ""
                )
            )
        if month_line is None:
            notes.append(
                f"{provider} before this run: ${day_usd:.2f} of ${day_line:.2f} today, "
                f"${month_usd:.2f} this month (no month line), all seats."
            )
            continue
        if month_usd + cap_usd > month_line + 1e-9:
            _refuse(
                f"{provider} has ${month_usd:.2f} recorded this month across all seats, and "
                f"this run's ${cap_usd:.2f} cap would pass the ${month_line:.2f} month line "
                f"(${month_line - month_usd:.2f} is left). Refusing before the first call."
            )
        notes.append(
            f"{provider} before this run: ${day_usd:.2f} of ${day_line:.2f} today, "
            f"${month_usd:.2f} of ${month_line:.2f} this month, all seats."
        )
    return notes


def _ledger_totals_or_none(provider: str) -> Optional[Tuple[float, float]]:
    """(today, this month) for ``provider``, or None when the ledger cannot give them.
    For the counted-only providers, where an unknown is reported and never refuses."""
    try:
        return recorded_provider_spend(provider)
    except SystemExit:
        return None


def _counted_only_notes(providers: Sequence[str], when: str) -> List[str]:
    """One sentence per counted-only provider this run names: what the ledger holds
    ``when`` ("before" or "after") this run. Never refuses."""
    notes: List[str] = []
    for provider in providers:
        if provider not in PROVIDER_COUNTED_ONLY:
            continue
        totals = _ledger_totals_or_none(provider)
        if totals is None:
            notes.append(
                f"{provider} {when} this run: UNKNOWN. The shared spend ledger could not "
                f"be read, so this provider's spend is not being counted. Not refused: "
                f"{provider} is counted only and has no day line. Tell Lead."
            )
        else:
            notes.append(
                f"{provider} {when} this run: ${totals[0]:.2f} today, ${totals[1]:.2f} "
                "this month, all seats (counted only; no day line)."
            )
    return notes


def _developer_keys(providers: Sequence[str]) -> Dict[str, str]:
    """Resolve a key for each named provider; exit before any call if one is missing."""
    if not providers:
        _refuse(
            "no provider named. Pass --provider anthropic or --provider openai: a run "
            "binds only the provider it asks for, so a refusal stops it instead of "
            "switching it to another account (#2340)."
        )
    unknown = [p for p in providers if p not in KNOWN_PROVIDERS]
    if unknown:
        _refuse(f"unknown provider {unknown!r}; known: {', '.join(KNOWN_PROVIDERS)}.")

    store = os.getenv("PIPER_CREDENTIAL_STORE", "").strip().lower()
    if store not in _ALLOWED_STORES:
        _refuse(
            "PIPER_CREDENTIAL_STORE is not set. Set PIPER_CREDENTIAL_STORE=db and name a "
            "key on the command line (ANTHROPIC_API_KEY=… or OPENAI_API_KEY=…, after the "
            "env -u flags), or store one in the database store. Do not use the keychain: "
            "nothing a seat runs reads xian's login keychain without his permission "
            "(2026-11-11), and with the store unset the app reads it during a call. "
            "Refusing before the first call."
        )

    found: Dict[str, str] = {}
    missing = []
    for provider in providers:
        key = os.getenv(_ENV_VAR[provider], "")
        if key:
            found[provider] = key
        else:
            missing.append(provider)
    if missing:
        from services.infrastructure.keychain_service import get_keychain_service

        kc = get_keychain_service()
        for provider in missing:
            key = kc.get_api_key(provider)
            if isinstance(key, str) and key:
                found[provider] = key
    still_missing = [p for p in providers if p not in found]
    if still_missing:
        names = ", ".join(_ENV_VAR[p] for p in still_missing)
        _refuse(
            f"no key for {', '.join(still_missing)}. Name it on the command line ({names}=…, "
            f"after the env -u flags) or store it in the {store} store. Refusing to run an "
            "LLM script whose calls would refuse."
        )
    return found


@contextlib.contextmanager
def developer_keys_bound(
    *,
    providers: Sequence[str],
    max_usd: Optional[float] = None,
    planned_calls: Optional[int] = None,
    approved_by: Optional[str] = None,
    announce: bool = True,
    require: bool = True,
) -> Iterator[Dict[str, str]]:
    """Bind the developer's keys for ``providers``, and only those, for this block.

    ``max_usd`` is the run's dollar cap and is required when the run makes calls
    (#2383). ``planned_calls`` is the count for the ``PLANNED:`` line, when the
    script knows it. ``approved_by`` is the mail id of Exec's relay of xian's
    approval, required for a cap above ``PER_RUN_USD_WITHOUT_ASKING``. A run in
    which the cap refused any call exits non-zero here, whatever caught the
    refusal on the way: its rows are not counted. ``announce=False`` is for a batch submit, which prints its
    own two lines. ``require=False`` is for dry runs that make no model call:
    nothing is looked up, nothing is bound and no cap is needed.
    """
    from services.llm.request_key import request_api_key
    from services.llm.spend_cap import spend_cap

    if not require:
        with request_api_key({}):
            yield {}
        return

    cap_usd = _checked_cap(max_usd)
    _checked_approval(cap_usd, approved_by)
    ceiling_notes = _checked_provider_ceilings(tuple(providers), cap_usd, approved_by)
    keys = _developer_keys(tuple(providers))
    if announce:
        print(
            planned_calls_line(
                planned_calls, tuple(providers), max_usd=cap_usd, approved_by=approved_by
            ),
            flush=True,
        )
    # Printed whether or not the script announces its own PLANNED line (a batch submit).
    for note in ceiling_notes + _counted_only_notes(tuple(providers), "before"):
        print(note, flush=True)
    with spend_cap(cap_usd) as cap:
        try:
            with request_api_key(keys):
                yield keys
        finally:
            if announce:
                print(cap.cost_line(), flush=True)
            # What this run cost goes on the shared ledger for each provider that has a
            # ceiling. Calls still in flight count at their reservation: a doubt counts
            # against the total. A run naming several providers charges the whole figure
            # to each capped one, since the cap keeps no split; it can only over-count.
            spent = cap.counted_usd + cap.reserved_usd
            for provider in providers:
                if provider in PROVIDER_COUNTED_ONLY:
                    # A meter: written when the ledger is there, said out loud when it
                    # is not, and never a refusal. The ledger is not created here.
                    try:
                        if not SPEND_LEDGER_PATH.exists():
                            raise FileNotFoundError(str(SPEND_LEDGER_PATH))
                        record_provider_spend(provider, spent, os.path.basename(sys.argv[0] or "?"))
                    except OSError as e:
                        print(
                            f"NOT COUNTED: this run cost ${spent:.4f} on {provider} and "
                            f"that could not be written to the shared ledger "
                            f"({type(e).__name__}). Tell Lead.",
                            flush=True,
                        )
                    continue
                if provider not in PROVIDER_DAY_CEILING_USD:
                    continue
                run_name = os.path.basename(sys.argv[0] or "?")
                if approved_by and approval_is_exec_mail(approved_by):
                    # The meter stays honest: the row of ANY run that carried a valid
                    # approval says so, on every provider it names. That mark is also what
                    # ``approval_used_today`` reads, so the id cannot serve a second run.
                    run_name += f" (approved by {approved_by})"
                try:
                    record_provider_spend(provider, spent, run_name)
                except OSError as e:
                    _refuse(
                        f"this run cost ${spent:.4f} on {provider} and that could NOT be "
                        f"written to the shared ledger ({type(e).__name__}). Tell Lead and "
                        "Arch before any further run on that provider."
                    )
            for note in _counted_only_notes(tuple(providers), "after"):
                print(note, flush=True)
            if cap.stopped_cause:
                # Issue 2730 (HOST): one quota or billing answer ends the run, whether or
                # not the script tried another call afterwards. Its row above is written
                # even at $0.00, so the ledger shows the run happened.
                _refuse(
                    f"the run was stopped: {cap.stopped_cause}. {cap.rejected_calls} calls were "
                    "answered with an error and count nothing; nothing was sent after the "
                    "first such answer. The run is incomplete; do not count its rows."
                )
            if cap.refused:
                # Whatever caught the refusal in between, the run did not finish.
                _refuse(
                    f"the run was stopped at its ${cap_usd:.2f} cap: {cap.refused} calls were "
                    "refused and not sent. The run is incomplete; do not count its rows."
                )


if __name__ == "__main__":
    # The one thing this module does when run by itself: create the shared ledger, once.
    if sys.argv[1:] == ["--init-spend-ledger"]:
        print(init_spend_ledger())
    else:
        sys.exit("usage: python scripts/dev_key_binding.py --init-spend-ledger")
