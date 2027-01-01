"""
Temporal extraction utilities for calendar queries and reminders.

Issue #588: Pragmatic approach to parsing relative date modifiers
(today, tomorrow, this week, next week) without over-engineering.

Issue #903: Added parse_reminder_time() for natural language reminder dates.

Future: MUX LLM integration will handle complex natural language dates.
"""

import re
import string
from datetime import date, datetime, timedelta, timezone, tzinfo
from datetime import time as dt_time
from typing import NamedTuple, Optional, Tuple


def _anchor_now(user_timezone: Optional[str] = None) -> datetime:
    """#1572: the ONE parse anchor. With a valid IANA tz, "now" is the
    USER'S wall clock — so "4pm today" typed at 1:49 PM Pacific is 2+ hours
    in the future, not 4 hours in the past on the server's UTC clock (audit
    F1/F4). Without one (or with an invalid one), the pre-#1572 aware
    server-local anchor is kept unchanged (fail-safe: unknown tz → existing
    behavior; see #1493 for why the anchor is aware either way)."""
    if user_timezone:
        try:
            from zoneinfo import ZoneInfo

            return datetime.now(ZoneInfo(user_timezone))
        except Exception:  # silent-ok: fail-safe direction (#1572) — an unresolvable tz degrades to the server anchor, never crashes a parse
            pass
    return datetime.now().astimezone()


def parse_relative_date(
    message: str, user_timezone: Optional[str] = None
) -> Tuple[datetime, datetime, str]:
    """
    Extract date range from message with temporal modifiers.

    Supports: today, tomorrow, this week, next week
    Default: today (if no modifier found)

    Args:
        message: User message to parse
        user_timezone: Optional timezone string (e.g., "America/Los_Angeles")
                      If not provided, uses local system time

    Returns:
        Tuple of (start_date, end_date, label)
        - start_date: Beginning of date range (midnight local time, converted to UTC)
        - end_date: End of date range (midnight next day, converted to UTC)
        - label: Human-readable label ("today", "tomorrow", etc.)
    """
    message_lower = message.lower()

    # Get current time in user's timezone (or local if not specified)
    # Issue #588: Use local time for "today" calculation, then convert to UTC for API
    # #1493: AWARE local time — the naive value stored to timestamptz drifted
    # by the server's UTC offset (asyncpg interprets naive as UTC). Local
    # wall-clock semantics are unchanged; the value now carries its offset so
    # storage is UTC-normalized.
    # #1572: user_timezone is LIVE (the 2026-08-10 audit found it dead —
    # body never read it). When supplied, "today" is the user's calendar
    # day; when absent, the server anchor is unchanged.
    now = _anchor_now(user_timezone)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Check for "tomorrow" first (more specific than "today")
    if "tomorrow" in message_lower:
        start = today_start + timedelta(days=1)
        end = start + timedelta(days=1)
        return (start, end, "tomorrow")

    # "next week" - Monday to Sunday of next week
    if "next week" in message_lower:
        days_until_monday = (7 - today_start.weekday()) % 7 or 7
        start = today_start + timedelta(days=days_until_monday)
        end = start + timedelta(days=7)
        return (start, end, "next week")

    # "this week" - Monday to Sunday of current week
    if "this week" in message_lower:
        start = today_start - timedelta(days=today_start.weekday())
        end = start + timedelta(days=7)
        return (start, end, "this week")

    # Default: today
    return (today_start, today_start + timedelta(days=1), "today")


# --- Issue #1490 (inverted-order reopen, 8/8): explicit clock-time finder ---
# "remind me at 3pm tomorrow ..." dropped the 3pm: the bare-"tomorrow" branch
# fired before any branch that could see "at 3pm" and silently defaulted to
# 9am. The fix: detect an explicit clock time ANYWHERE in the message up
# front, so every date-word branch can bind it regardless of ordering.
#
# Alternation order matters: noon/midnight first; then "at N(:MM)(am|pm)?"
# ("at" required so durations like "30 minutes" can't match); then bare
# "N(:MM)am/pm" (am/pm required, same reason).
_CLOCK_TIME_RE = re.compile(
    r"\b(?:at\s+)?(?P<word>noon|midnight)\b"
    r"|\bat\s+(?P<h1>\d{1,2})(?::(?P<m1>\d{2}))?\s*(?P<ap1>am|pm)?\b"
    r"|\b(?P<h2>\d{1,2})(?::(?P<m2>\d{2}))?\s*(?P<ap2>am|pm)\b"
)


def _to_24h(hour: int, minute: int, ampm: Optional[str]) -> Optional[Tuple[int, int]]:
    """Convert a matched clock time to 24h, or None when unbindable (#1490).

    Preserves the pre-existing heuristics: 12-hour wrap for am/pm; without
    am/pm, small hours (<8) are assumed PM ("at 3" -> 15:00). Out-of-range
    values (minute > 59, am/pm hour outside 1-12, bare hour > 23) return
    None instead of crashing .replace() or guessing.
    """
    if minute > 59:
        return None
    if ampm:
        if not 1 <= hour <= 12:
            return None
        if ampm == "pm" and hour < 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0
    else:
        if hour > 23:
            return None
        if hour < 8:
            hour += 12
    return (hour, minute)


def find_explicit_clock_time(
    message_lower: str,
) -> Optional[Tuple[Optional[int], Optional[int], str]]:
    """Issue #1490: locate an explicit clock time anywhere in the message.

    Returns None when the message carries no explicit clock time; otherwise
    (hour24, minute, raw_label). hour24/minute are None when the mention is
    explicit but unbindable (e.g. "at 25:99") — the caller must then refuse
    to guess (the #1490 invariant: an explicit time is never silently
    replaced by a default), returning the raw text for an honest echo.
    """
    match = _CLOCK_TIME_RE.search(message_lower)
    if not match:
        return None
    if match.group("word"):
        word = match.group("word")
        return (12 if word == "noon" else 0, 0, word)
    hour = int(match.group("h1") or match.group("h2"))
    minute = int(match.group("m1") or match.group("m2") or 0)
    ampm = match.group("ap1") or match.group("ap2")
    converted = _to_24h(hour, minute, ampm)
    if converted is None:
        return (None, None, match.group(0).strip())
    raw = re.sub(r"^at\s+", "", match.group(0).strip())
    return (converted[0], converted[1], raw)


# --- Issue #1542 (#1490 invariant deepening): explicit-duration finder ---
# "remind me to stretch in two hours" saved for TOMORROW 9AM: the "in N
# units" branch matched digits only, so word-form numbers fell through to
# the vague-time default — a silent replacement of an explicit duration,
# the same class #1490 bans for clock times. Mirrors the
# find_explicit_clock_time architecture: one shared pattern, one finder,
# consumed by both the parser (below) and the slot layer
# (todo_handlers._TIME_EXPR imports DURATION_NUMBER_SRC so the two can't
# drift).
_NUMBER_WORDS = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}

# NON-capturing, longest-first (so "seven" can't pre-empt "seventeen"):
# todo_handlers embeds this inside slot patterns that rely on group(1)
# indexing, so introducing a capturing group here would silently break them.
DURATION_NUMBER_SRC = r"(?:\d+|" + "|".join(sorted(_NUMBER_WORDS, key=len, reverse=True)) + r")"

_DURATION_RE = re.compile(
    rf"\bin\s+(?P<amount>{DURATION_NUMBER_SRC})\s+"
    r"(?P<unit>minute|minutes|min|mins|hour|hours|hr|hrs|day|days)\b"
)


def find_explicit_duration(message_lower: str) -> Optional[Tuple[timedelta, str]]:
    """Issue #1542: locate an explicit relative duration anywhere in the
    message — "in 2 hours", "in two hours", "in an hour", "in ten minutes",
    "in three days".

    Digit and word-form numbers (a/an, one through twenty) bind identically,
    so a word-form duration is never silently replaced by the vague-time
    default (the #1490 invariant, deepened to durations). Returns None when
    the message carries no explicit duration; otherwise (timedelta, label).
    """
    match = _DURATION_RE.search(message_lower)
    if not match:
        return None
    token = match.group("amount")
    amount = int(token) if token.isdigit() else _NUMBER_WORDS[token]
    unit = match.group("unit")
    if unit.startswith("min"):
        delta = timedelta(minutes=amount)
        label = f"in {amount} minute{'s' if amount != 1 else ''}"
    elif unit.startswith("hr") or unit.startswith("hour"):
        delta = timedelta(hours=amount)
        label = f"in {amount} hour{'s' if amount != 1 else ''}"
    else:
        delta = timedelta(days=amount)
        label = f"in {amount} day{'s' if amount != 1 else ''}"
    return (delta, label)


# --- Issue #1562: "today" is an explicit DAY WORD ---
# Sentinel prefix for the honest-ask label when an explicit "today" + clock
# time has already passed on the server clock. parse_reminder_time returns
# (None, PAST_TODAY_PREFIX + time_label); todo_handlers recognizes the prefix
# and asks "did you mean tomorrow?" instead of silently rolling the date.
PAST_TODAY_PREFIX = "past-today:"

# "today" as a day word — excludes the possessive ("send today's report" is
# task text, not a time expression).
_TODAY_WORD_RE = re.compile(r"\btoday\b(?!['’]s)")


def parse_reminder_time(
    message: str, user_timezone: Optional[str] = None
) -> Tuple[Optional[datetime], str]:
    """The reminder policy: what ``read_time_expression`` reads, and when it reads
    nothing, tomorrow at 9 AM (issue #1490: a reminder with no time still fires).

    Issue 2524 (Arch, 2026-12-18): one parser, two policies. The patterns live once, in
    ``read_time_expression``; this wrapper adds only the fallback, so every answer it gave
    before the split is the answer it gives now.

    Issue 2319: one exception, checked first. When the message holds a written date
    the reader does not read (``unread_written_date``), the answer is ``(None,
    UNREAD_DATE_PREFIX + token)`` whatever else the message holds, and the caller asks
    instead of saving a time under a title that still names another day.
    """
    # Issue 2319 (Arch, mails 01MAWRW5CFYD9AKX6M1TYY3KJE and 01MAWYFCVK6WF62PH4WH9N72WX):
    # the message holds a written date the reader does not read. Asked first, whatever
    # else the reader would read: "on 12/30 at 3pm" must not save today at 3pm. No
    # time and no fallback, so the handler asks and nothing is saved.
    # Issue 2881: the same for an "in …" amount the reader does not read ("in 2-3
    # hours"), which would otherwise fall to 9 AM tomorrow. One marker, with a kind.
    token = unread_when(message)
    if token is not None:
        return (None, f"{UNREAD_DATE_PREFIX}{token}")
    read = read_time_expression(message, user_timezone)
    if read is not None:
        return read
    # --- Fallback: tomorrow morning at 9 AM ---
    tomorrow = _anchor_now(user_timezone) + timedelta(days=1)
    dt = tomorrow.replace(hour=9, minute=0, second=0, microsecond=0)
    return (dt, "tomorrow morning")


def read_time_expression(
    message: str, user_timezone: Optional[str] = None
) -> Optional[Tuple[Optional[datetime], str]]:
    """
    Issue #903: Extract a reminder datetime from natural language.

    Issue 2524: the strict core. Returns ``None`` when the text holds no time expression
    it can read; it never falls back to a default. ``parse_reminder_time`` adds the
    reminder's fallback, and ``read_due_date`` reads a todo's due date from it.

    Parses time expressions commonly used with "remind me to X" messages.
    Returns the parsed datetime and a human-readable label.

    Supported formats:
    - "tomorrow" / "tomorrow morning" / "tomorrow at 3pm"
    - "in N minutes/hours/days"
    - "this afternoon" / "this evening" / "tonight"
    - "next week" / "next Monday" / "next Tuesday" etc.
    - "today at 3pm" / "at 5pm"
    - Falls back to "tomorrow morning" (9 AM) if no time detected

    Args:
        message: The user's full message
        user_timezone: #1572 — optional IANA tz name. When valid, every
            wall-clock expression ("4pm today", "tomorrow at 9am") and every
            past-check binds on the USER'S clock; the returned datetime is
            aware in that tz (same UTC instant on storage). When absent or
            invalid: the pre-#1572 server anchor, unchanged.

    Returns:
        Tuple of (reminder_datetime, human_label)
        - reminder_datetime: When the reminder should fire (None if unparseable)
        - human_label: Human-readable description of the time
    """
    message_lower = message.lower()
    # #1493: AWARE anchor (see parse_relative_date) — the stored timestamptz
    # instant is unambiguous. #1572: anchored on the user's clock when known.
    now = _anchor_now(user_timezone)

    # Issue #1490 invariant: find any explicit clock time up front so every
    # date-word branch below can bind it, whichever side of the date it sits
    # on ("tomorrow at 3pm" AND "at 3pm tomorrow"). If the mention is
    # explicit but unbindable, return (None, raw-echo) — the handler asks
    # instead of guessing a default.
    raw_clock = find_explicit_clock_time(message_lower)
    # #1436: rebind with the unbindable case structurally excluded, so every
    # branch below gets (int, int, str) — the guard here already enforced
    # this at runtime; the locals make the invariant visible to type checkers.
    clock: Optional[Tuple[int, int, str]] = None
    if raw_clock is not None:
        clock_hour, clock_minute = raw_clock[0], raw_clock[1]
        if clock_hour is None or clock_minute is None:
            return (None, raw_clock[2])
        clock = (clock_hour, clock_minute, raw_clock[2])

    # --- "in N minutes/hours/days" — digit or word-form N (#1542) ---
    duration = find_explicit_duration(message_lower)
    if duration is not None:
        delta, label = duration
        return (now + delta, label)

    # --- "tomorrow at Xpm/am" ---
    tomorrow_at = re.search(
        r"\btomorrow\s+(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b",
        message_lower,
    )
    if tomorrow_at:
        converted = _to_24h(
            int(tomorrow_at.group(1)),
            int(tomorrow_at.group(2) or 0),
            tomorrow_at.group(3),
        )
        if converted is None:
            # #1490 invariant: explicit but unbindable ("tomorrow at 25:99")
            # — refuse to guess; pre-fix this crashed .replace(hour=25).
            return (None, tomorrow_at.group(0).strip())
        hour, minute = converted
        tomorrow = now + timedelta(days=1)
        dt = tomorrow.replace(hour=hour, minute=minute, second=0, microsecond=0)
        # Issue #1490: the matched fragment may already contain "at" ("tomorrow
        # at 3pm"), so strip it before the f-string re-adds it — otherwise the
        # confirmation copy reads "tomorrow at at 3pm".
        time_part = tomorrow_at.group(0).split("tomorrow", 1)[1].strip()
        time_part = re.sub(r"^at\s+", "", time_part)
        return (dt, f"tomorrow at {time_part}")

    # --- "tomorrow" with the time elsewhere, or vague morning/afternoon ---
    if "tomorrow" in message_lower:
        tomorrow = now + timedelta(days=1)
        if clock is not None:
            # Issue #1490 (PM's 8/8 verification): "remind me at 3pm tomorrow"
            # — explicit clock time on the OTHER side of "tomorrow". Pre-fix
            # this fell through to the 9am morning default (prod row saved at
            # 09:00 with copy "tomorrow morning").
            dt = tomorrow.replace(hour=clock[0], minute=clock[1], second=0, microsecond=0)
            return (dt, f"tomorrow at {clock[2]}")
        if "afternoon" in message_lower:
            dt = tomorrow.replace(hour=14, minute=0, second=0, microsecond=0)
            return (dt, "tomorrow afternoon")
        elif "evening" in message_lower:
            dt = tomorrow.replace(hour=18, minute=0, second=0, microsecond=0)
            return (dt, "tomorrow evening")
        else:
            # Default: tomorrow morning at 9 AM
            dt = tomorrow.replace(hour=9, minute=0, second=0, microsecond=0)
            return (dt, "tomorrow morning")

    # --- "next week" (Issue #1490: now clock-aware, checked BEFORE the
    # generic clock branch so "next week at 4pm" binds next week, not today) ---
    if "next week" in message_lower:
        hour, minute = (clock[0], clock[1]) if clock is not None else (9, 0)
        days_until_monday = (7 - now.weekday()) % 7 or 7
        dt = (now + timedelta(days=days_until_monday)).replace(
            hour=hour, minute=minute, second=0, microsecond=0
        )
        label = "next week" if clock is None else f"next week at {clock[2]}"
        return (dt, label)

    # --- Day names: "next Monday", "on Tuesday", etc. (Issue #1490: now
    # clock-aware and checked BEFORE the generic clock branch, so "next
    # Monday at 4pm" binds Monday 16:00 instead of today's date) ---
    day_names = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }
    day_match = re.search(
        r"\b(next|on)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        message_lower,
    )
    if day_match:
        target_day = day_names[day_match.group(2)]
        days_ahead = (target_day - now.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7  # "next Monday" when it's Monday → next week
        hour, minute = (clock[0], clock[1]) if clock is not None else (9, 0)
        dt = (now + timedelta(days=days_ahead)).replace(
            hour=hour, minute=minute, second=0, microsecond=0
        )
        # #1958 (CXO's copy ruling): echo the user's own word: "on Friday" ->
        # "Friday", "next Friday" -> "next Friday". The date binding is unchanged.
        day_label = day_match.group(2).capitalize()
        label = f"next {day_label}" if day_match.group(1) == "next" else day_label
        if clock is not None:
            label = f"{label} at {clock[2]}"
        return (dt, label)

    # --- "today" + explicit clock: "remind me at 9:41am today ..." (#1562) ---
    # PM live 8/10 (07:16 PT): this stored TOMORROW 9:41 — the branch below
    # claimed "today at 9:41" as its case but had no today handling, so its
    # past-roll silently overrode the explicit day word. And the past-check
    # runs on the ANCHOR clock. Never-default (#1490 family): an explicit
    # "today" binds TODAY; if the time HAS passed on the anchor clock,
    # return the honest-ask shape (None, PAST_TODAY_PREFIX + label) so the
    # handler asks "did you mean tomorrow?" — NEVER a silent roll.
    # #1572: with a stored user tz the anchor IS the user's clock, so the
    # false "already passed" refusal (PM refused '4 PM today' at 1:49 PM
    # Pacific because 16:00 < 20:49 UTC) is gone; without one, the
    # server-clock limitation remains, unchanged.
    has_today = _TODAY_WORD_RE.search(message_lower) is not None
    if has_today and clock is not None:
        dt = now.replace(hour=clock[0], minute=clock[1], second=0, microsecond=0)
        if dt <= now:
            return (None, f"{PAST_TODAY_PREFIX}{clock[2]}")
        return (dt, f"today at {clock[2]}")

    # --- explicit clock time with no date word: "at 5pm", "at noon"
    # (Issue #1490: was an "at"-adjacent regex; now the shared finder, so
    # noon/midnight and bare "3pm" forms bind too). No day word, so the
    # next-occurrence roll-forward is legitimate here (#1562 keeps it). ---
    if clock is not None:
        dt = now.replace(hour=clock[0], minute=clock[1], second=0, microsecond=0)
        # If the time is already past, push to tomorrow (next occurrence)
        if dt <= now:
            dt += timedelta(days=1)
        return (dt, f"at {clock[2]}")

    # --- "this afternoon/evening/tonight" ---
    if "this afternoon" in message_lower:
        dt = now.replace(hour=14, minute=0, second=0, microsecond=0)
        if dt <= now:
            dt += timedelta(days=1)
        return (dt, "this afternoon")
    if "this evening" in message_lower or "tonight" in message_lower:
        dt = now.replace(hour=18, minute=0, second=0, microsecond=0)
        if dt <= now:
            dt += timedelta(days=1)
        return (dt, "this evening")

    # --- bare "today" with no bindable clock (#1562) ---
    # "remind me today to X" used to fall through to the tomorrow-morning
    # default below — the same silent day-word override in vague form. Ask
    # instead (the handler's None-branch echoes "today" and asks for a time).
    if has_today:
        return (None, "today")

    # Nothing read. The caller decides what that means (issue 2524).
    return None


# Issue 2524: the words a due phrase may hold for it to be read as a calendar date and
# nothing more. A closed vocabulary read word by word (no pattern). A phrase with any
# other word ("afternoon", "at", "3pm", "hours") is not read as a due date, because
# storing only its date would drop the rest of what the person said.
DUE_DATE_WORDS = frozenset(
    {"today", "tomorrow", "next", "week", "in", "on", "by", "due", "day", "days"}
    | {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
)


def read_due_date(due: str, user_timezone: Optional[str] = None) -> Optional[datetime]:
    """Issue 2524 (Arch's rules 1 and 4): the calendar date a due phrase names, or None.

    Reads through ``read_time_expression`` and adds no pattern. The person's time zone
    decides which date "tomorrow" is; the value returned is that date at 00:00 UTC, which
    is how the to-do page reads an all-day due date (``formatDueDate``). It is never local
    midnight converted to UTC.

    None when the phrase holds a word outside ``DUE_DATE_WORDS`` (a number is allowed),
    or when the core reads nothing. Never a default date.
    """
    words = [w.strip(string.punctuation).lower() for w in (due or "").split()]
    words = [w for w in words if w]
    if not words:
        return None
    # Issue 2843 (Arch, decisions.log 2026-12-25 16:11): the written forms are this
    # function's own step, ahead of the core reader. That reader is unchanged, and a
    # reminder never takes this path. Since issue 2928 this step takes ONE form the core
    # also reads, "on <weekday>", so that "on", "by" and "due" share one meaning for a
    # due date; the two readings differ only when today is that weekday (today here, a
    # week out in the core). Everything else the core read is still the core's.
    day = _read_written_due(words, user_timezone)
    if day is None:
        day = _read_relative_due(words, user_timezone)
    if day is None:
        return None
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


def read_router_due_date(due: str, user_timezone: Optional[str] = None) -> Optional[datetime]:
    """Issue 2937: the calendar date the ROUTER's due phrase names, or None.

    The one reading for a to-do's due words that came from the router's own due
    argument. The store and the title guard both call it, so they cannot disagree
    (Arch's condition of 2026-12-18).

    First ``read_due_date``, unchanged. Only when that reads nothing, and the whole
    phrase is exactly one weekday ("friday") or one day number with its ordinal ending
    ("30th"), it is read on or after the person's today by issue 2928's two rules: a
    weekday said on that weekday is today, and an ordinal is the next such day, a
    month without it skipped. The bare word is handed to 2928's own readers with the
    marker a person would have typed ("on", "the"), so there is no third date rule.

    Why the bare word reads here and nowhere else (CXO's ruling and Arch's, issue 2937):
    the router has made the meaning call that this word is the due day, by putting it
    in the due slot and nothing else there; code only reads it (ADR-080). Measured
    2026-12-31: the router drops "by", "due" and "on the" from the slot (42 of 42
    samples on seven sentences). ``read_due_date`` itself is unchanged, so a bare
    weekday in a person's own words, a reminder, and every other caller read as before.
    A bare number without an ending ("30") is not read."""
    read = read_due_date(due, user_timezone)
    if read is not None:
        return read
    words = [w.strip(string.punctuation).lower() for w in (due or "").split()]
    words = [w for w in words if w]
    if len(words) != 1:
        return None
    if words[0] in _WEEKDAY_WORDS:
        day = _read_marked_weekday(["on", words[0]], user_timezone)
    elif _ordinal_day_number(words[0]) is not None:
        day = _read_the_nth(["the", words[0]], user_timezone)
    else:
        return None
    if day is None:
        return None
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


def _read_relative_due(words: list, user_timezone: Optional[str]) -> Optional[date]:
    """Issue 2524's reading, unchanged: the closed vocabulary, through the core."""
    if not all(w in DUE_DATE_WORDS or w.isdigit() for w in words):
        return None
    read = read_time_expression(" ".join(words), user_timezone)
    if read is None:
        return None
    when, label = read
    if when is None:
        # The core asks a reminder for a time when it sees a bare "today". A due date
        # needs none: it is today's date on the person's clock.
        if label != "today":
            return None
        when = _anchor_now(user_timezone)
    return date(when.year, when.month, when.day)


# Issue 2843 (PPM's scope, issue comment 8079711268): the written dates a due phrase may
# hold. Closed sets read word by word; no pattern. Slash forms ("12/28") stay unread:
# which number is the month depends on where the person is, and nothing stored says.
_DUE_FILLER_WORDS = frozenset({"on", "by", "due"})
_MONTH_WORDS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}
# A month and day with no year is the nearest such date from ``_RECENT_PAST_DAYS`` back
# (issue 2855). Eight years ahead is far enough to reach the next 29 February from any day.
_YEARS_AHEAD = 8
# Issue 2855 (Arch 2026-12-26): a month and day with no year may name a day that has
# just passed ("due Dec 20" written on Dec 26 is a late bill, not next December).
_RECENT_PAST_DAYS = 31


_ORDINAL_SUFFIXES = ("st", "nd", "rd", "th")
# Issue 2928 (Arch's ruling, mail 01MB693SZ0HSB478X4G4QMG4XB): the weekday names a due
# phrase may hold, as Python's ``date.weekday()`` numbers them. A closed set.
_WEEKDAY_WORDS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
# "the 31st" is read at most this many months ahead: seven of every twelve months have
# a 31st, so the first one is never more than two months away; twelve is a safe bound.
_MONTHS_AHEAD = 12


def _day_number(word: str) -> Optional[int]:
    """A day number as written beside a month word: digits, with or without one of the
    four ordinal endings ("28", "28th", "1st"). ``None`` for anything else. PPM's scope
    (mail 01MAQY4BRZ7613WCGCY81R1PRJ); a closed set of endings, no pattern."""
    if word.isdigit():
        return int(word)
    if len(word) > 2 and word[-2:] in _ORDINAL_SUFFIXES and word[:-2].isdigit():
        return int(word[:-2])
    return None


def _ordinal_day_number(word: str) -> Optional[int]:
    """A day number written with its ordinal ending ("30th", "1st"); the ending is
    required. ``None`` for anything else, a bare number included (issue 2928)."""
    if word.isdigit():
        return None
    return _day_number(word)


def _read_marked_weekday(words: list, user_timezone: Optional[str]) -> Optional[date]:
    """Issue 2928: a weekday said with a marker ("by friday", "due friday", "on
    friday", "due by friday"), or ``None``.

    The phrase is one or more of the filler words followed by exactly one weekday name
    and nothing else. It reads as the first such weekday ON OR AFTER the person's today:
    said on a Friday, it is today (CXO's ruling, mail 01MB69DFYV28HJVCVAQ1VS0C1Y; "next
    friday" is how a person says a week out, and that form is not read here). One
    meaning for all three markers (Arch). A bare weekday has no marker and is not read:
    issue 2524 pins "friday call mom" as a title."""
    if len(words) < 2 or words[-1] not in _WEEKDAY_WORDS:
        return None
    if not all(w in _DUE_FILLER_WORDS for w in words[:-1]):
        return None
    today = _anchor_now(user_timezone).date()
    return today + timedelta(days=(_WEEKDAY_WORDS[words[-1]] - today.weekday()) % 7)


def _read_the_nth(core: list, user_timezone: Optional[str]) -> Optional[date]:
    """Issue 2928: "the 30th" (after the filler words), or ``None``.

    Exactly "the" and a day number with its ordinal ending. It reads as the first date
    ON OR AFTER the person's today with that day number; a month that lacks the day is
    skipped ("the 31st" on 3 February is 31 March). There is no recent-past window
    here (Arch): with no month word the person is pointing forward. A bare "30th" and
    "the 30" are not read."""
    if len(core) != 2 or core[0] != "the":
        return None
    day = _ordinal_day_number(core[1])
    if day is None or not 1 <= day <= 31:
        return None
    today = _anchor_now(user_timezone).date()
    year, month = today.year, today.month
    for _ in range(_MONTHS_AHEAD + 1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            candidate = None
        if candidate is not None and candidate >= today:
            return candidate
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return None


def _read_written_due(words: list, user_timezone: Optional[str]) -> Optional[date]:
    """Issue 2843: the day a written date names, or ``None``.

    Issue 2928 adds two forms, read first: a weekday said with a marker
    (``_read_marked_weekday``) and "the" with an ordinal day (``_read_the_nth``).

    Two forms, after the filler words ``on``, ``by`` and ``due`` are set aside:

    - one ISO date ("2026-12-28"): that date as written, past or not, since the person
      gave the year;
    - a month word and a day number in either order ("Dec 28", "28 December"; the
      day may carry an ordinal ending, "Dec 28th"): the first such date, starting
      from last year, that falls on or after the person's today minus
      ``_RECENT_PAST_DAYS`` (issue 2855). So a day that passed within the last 31 days
      is that day, already late, and anything older is the next one ahead. A day the
      month does not have ("Feb 30") reads as nothing.

    Anything else is ``None``: more words, a time, a slash form. A bare weekday
    ("friday") is not read: PPM took it out of this issue's scope (comment 8080363367)
    because issue 2524 pins it as staying in the title, and issue 2928 keeps that."""
    marked = _read_marked_weekday(words, user_timezone)
    if marked is not None:
        return marked
    core = [w for w in words if w not in _DUE_FILLER_WORDS]
    nth = _read_the_nth(core, user_timezone)
    if nth is not None:
        return nth
    if len(core) == 1:
        word = core[0]
        if len(word) == 10 and word[4] == "-" and word[7] == "-":
            try:
                return date.fromisoformat(word)
            except ValueError:
                return None
        return None
    if len(core) != 2:
        return None
    months = [_MONTH_WORDS[w] for w in core if w in _MONTH_WORDS]
    days = [n for n in (_day_number(w) for w in core) if n is not None]
    if len(months) != 1 or len(days) != 1:
        return None
    today = _anchor_now(user_timezone).date()
    earliest = today - timedelta(days=_RECENT_PAST_DAYS)
    for year in range(today.year - 1, today.year + _YEARS_AHEAD + 1):
        try:
            candidate = date(year, months[0], days[0])
        except ValueError:
            continue
        if candidate >= earliest:
            return candidate
    return None


# Issue 2319 (Arch, mail 01MAWRW5CFYD9AKX6M1TYY3KJE): a guard, not a reader. It can only
# stop a reminder's fallback write, never make one, and it reads no date from the token.
# ``parse_reminder_time`` returns ``(None, UNREAD_DATE_PREFIX + token)`` for it.
UNREAD_DATE_PREFIX = "unread-date:"
_TOKEN_EDGE_CHARACTERS = ".,!?;:\"'“”‘’()"


def _month_and_day(first: str, second: str) -> bool:
    """Two numbers that are a month and a day in either order: "12/30" or "30/12"."""
    a, b = int(first), int(second)
    return (1 <= a <= 12 and 1 <= b <= 31) or (1 <= a <= 31 and 1 <= b <= 12)


def _numbers_shaped_like_a_date(word: str) -> bool:
    """Digits written as a date, by closed checks (CXO's bounds, mails
    01MAWYDMSVS54E3FF0ZFQV0539 and 01MAX3FH7VV7QAHKQQ12EPRMZ5):

    - with ``/``: two numbers of one or two digits that are a month and a day in
      either order ("12/30", "30/12"), and optionally a year of two or four digits
      ("12/30/2026"); or a four-digit year first ("2026/12/30"). "13/30" is no date.
      "1/2" is one, though it may be half a pound of butter, and so is "24/7"
      (24 July): accepted false asks, which stop a write and quote what was read.
    - with ``-``: three parts only, a four-digit year first or a two- or four-digit
      year last ("2026-12-30", "12-30-26"). Two parts are a range ("in 2-3 hours") or
      a phone number ("555-1234"), not a date.

    This does not say which order was meant. It reads no date."""
    for separator in ("/", "-"):
        parts = word.split(separator)
        if len(parts) not in (2, 3) or not all(part.isdigit() for part in parts):
            continue
        lengths = [len(part) for part in parts]
        if len(parts) == 3 and lengths[0] == 4 and lengths[1] <= 2 and lengths[2] <= 2:
            return True
        if lengths[0] > 2 or lengths[1] > 2:
            continue
        if len(parts) == 3 and lengths[2] in (2, 4):
            return separator == "-" or _month_and_day(parts[0], parts[1])
        if len(parts) == 2 and separator == "/":
            return _month_and_day(parts[0], parts[1])
    return False


def unread_written_date(message: str) -> Optional[str]:
    """Issue 2319: the first thing in ``message`` written as a calendar date that the
    time reader does not read, as the person wrote it, or ``None``. The one place this
    rule lives: ``parse_reminder_time`` and the reminder consent gate both ask it
    first. Today the reader reads no written date, so any such token is unread; when
    it learns these forms (issue 2876), this function returns ``None`` for a date that
    was read, here and nowhere else. Two shapes, both closed checks with no pattern:

    - digits with ``/`` or ``-`` between, in a date's shape (``_numbers_shaped_like_a_date``);
    - a month word followed directly by a day number ("Dec 30", "December 30th").
      A month word alone is not a date ("the may report").

    This reads no date. It says only that the person wrote one, so a caller can ask
    instead of writing a time that leaves the date behind."""
    words = [w.strip(_TOKEN_EDGE_CHARACTERS) for w in (message or "").split()]
    for index, word in enumerate(words):
        if not word:
            continue
        if _numbers_shaped_like_a_date(word):
            return word
        if word.lower() in _MONTH_WORDS and index + 1 < len(words):
            day = _day_number(words[index + 1].lower())
            if day is not None and 1 <= day <= 31:
                return f"{word} {words[index + 1]}"
    return None


# Issue 2881 (Arch, mail 01MAXGDXDYJ5BVSQ3TGZ7HQTGK): the unread marker carries a kind,
# so the callers of ``parse_reminder_time`` learn no new case. A token that starts with
# this is an unread amount of time ("in 2-3 hours"); any other token is a written date.
# No written date starts with it: a date token is digits or a month word.
UNREAD_TIME_KIND = "time:"

_TIME_UNIT_WORDS = frozenset(
    {"minute", "minutes", "min", "mins", "hour", "hours", "hr", "hrs"}
    | {"day", "days", "week", "weeks"}
)
# The words an amount is made of, besides digits and the reader's own number words.
_AMOUNT_JOINING_WORDS = frozenset({"a", "an", "couple", "of", "few", "several", "half", "or", "to"})
_AMOUNT_MAX_WORDS = 4


def _amount_word(word: str) -> bool:
    """One word of an amount: digits ("2", "1.5"), a digit range ("2-3"), a number
    word the reader knows, or a joining word ("a couple of", "2 or 3")."""
    lowered = word.lower()
    if lowered in _NUMBER_WORDS or lowered in _AMOUNT_JOINING_WORDS:
        return True
    for separator in ("-", "–", "—", "."):
        parts = lowered.split(separator)
        if len(parts) == 2 and all(part.isdigit() for part in parts):
            return True
    return lowered.isdigit()


def unread_time_amount(message: str) -> Optional[str]:
    """Issue 2881: the first "in <amount> <unit>" phrase in ``message`` that the time
    reader does not read, as the person wrote it, or ``None``. Closed word checks, no
    pattern: the word "in", then one to four amount words (``_amount_word``), then a
    unit from a closed list.

    It defers to the reader: the phrase is handed to ``read_time_expression`` alone,
    and a phrase the reader reads is not returned ("in 2 hours", "in an hour"). When
    the reader learns a form, this function lets it through with no edit here.

    This reads no time. It says only that the person wrote an amount, so a caller can
    ask instead of saving tomorrow at 9 AM for it."""
    words = [w.strip(_TOKEN_EDGE_CHARACTERS) for w in (message or "").split()]
    for index, word in enumerate(words):
        if word.lower() != "in":
            continue
        for length in range(1, _AMOUNT_MAX_WORDS + 1):
            unit_at = index + 1 + length
            if unit_at >= len(words):
                break
            if not _amount_word(words[unit_at - 1]):
                break
            if words[unit_at].lower() in _TIME_UNIT_WORDS:
                phrase = " ".join(words[index : unit_at + 1])
                if read_time_expression(phrase) is None:
                    return phrase
                break
    return None


def unread_when(message: str) -> Optional[str]:
    """The one question ``parse_reminder_time`` and the reminder consent gate ask
    first (issues 2319 and 2881): does the message hold a written date, or an amount of
    time, that the reader does not read? Returns the token for the unread marker (a
    written date as it is, an amount behind ``UNREAD_TIME_KIND``), or ``None``. A
    written date is looked for first."""
    written_date = unread_written_date(message)
    if written_date is not None:
        return written_date
    amount = unread_time_amount(message)
    return f"{UNREAD_TIME_KIND}{amount}" if amount is not None else None


def label_as_written(label: str) -> str:
    """A ``parse_reminder_time`` label for echoing to the person: the written date or
    amount itself, without the marker that says it went unread."""
    if not label.startswith(UNREAD_DATE_PREFIX):
        return label
    token = label[len(UNREAD_DATE_PREFIX) :]
    return token[len(UNREAD_TIME_KIND) :] if token.startswith(UNREAD_TIME_KIND) else token


class DueDayReading(NamedTuple):
    """What :func:`read_due_day` says about one to-do's due date.

    ``bucket`` is one of ``"none"``, ``"overdue"``, ``"due_today"``, ``"due_this_week"``,
    ``"later"``. ``days_overdue`` is the number of calendar days the due day lies before
    the person's today: 1 or more when the bucket is ``"overdue"``, 0 otherwise.
    ``all_day`` says the value was read as an all-day date. ``past_due`` is True only for a
    timed value due today whose moment has passed, and only when the caller passed ``now``
    (the attention list's "due earlier today", issue 1999).
    """

    bucket: str
    days_overdue: int
    all_day: bool
    past_due: bool


def due_day_of(due: Optional[datetime], user_zone: tzinfo) -> Optional[date]:
    """The calendar day a to-do is due on, by the rule :func:`read_due_day` states: an
    all-day value (exactly 00:00:00 UTC) is due on its own UTC date, a timed one on its
    local date in ``user_zone``. ``None`` for no due date. Issue 2722: every date shown
    to a person or handed to the model for a to-do comes from here, so "was due" names
    the same day the overdue rule counts from."""
    if due is None:
        return None
    due_utc = (
        due.replace(tzinfo=timezone.utc) if due.tzinfo is None else due.astimezone(timezone.utc)
    )
    if due_utc.time() == dt_time(0, 0):
        return due_utc.date()
    return due_utc.astimezone(user_zone).date()


def overdue_age_label(days: int) -> str:
    """#2001 (CXO, alpha 6e48d9ebb2 2026-10-13): the overdue age in words —
    "1 day overdue", otherwise "N days overdue" — one source for the attention
    list, its item detail and (issue 2722) the general reply's to-do lines."""
    return f"{days} day overdue" if days == 1 else f"{days} days overdue"


def read_due_day(
    due: Optional[datetime],
    user_today: date,
    user_zone: tzinfo,
    now: Optional[datetime] = None,
) -> DueDayReading:
    """Issue 2720 (CXO's rule, Arch's shape): which day a to-do is due on, read against
    the person's today. The one predicate for "overdue" and "due today" on every surface.

    A to-do is overdue only after the end of its due day on the person's clock; on the
    day itself it is due today. The due day is read in one of two ways:

    - All-day: a value at exactly 00:00:00 UTC. Its day is its own UTC date. Since issue
      2524 an all-day due date is stored as the named date at 00:00 UTC
      (``read_due_date`` above), never as local midnight converted to UTC, and the to-do
      page reads it back the same way (``formatDueDate`` in ``templates/todos.html``).
    - Timed: any other value. Its day is its local date in ``user_zone``.

    Known ambiguity, accepted (Arch, issue 2720): a timed value that falls exactly on
    midnight UTC is read as all-day. Issue 2524 and ``formatDueDate`` make the same
    reading, so the page and this predicate agree about such a row.

    Naive values are taken as UTC, as ``ensure_utc`` does. The due day before
    ``user_today`` is overdue (``days_overdue`` is the day difference, so "0 days overdue"
    cannot occur), equal is due today, 1 to 7 days ahead is this week, beyond that later.

    Pure: it never reads the clock or the database. The caller resolves ``user_today``
    and ``user_zone`` once (``user_timezone_name``, degrading to UTC when the zone is
    unusable) and passes ``now`` only when it wants ``past_due``.
    """
    if due is None:
        return DueDayReading("none", 0, False, False)
    due_utc = (
        due.replace(tzinfo=timezone.utc) if due.tzinfo is None else due.astimezone(timezone.utc)
    )
    all_day = due_utc.time() == dt_time(0, 0)
    due_day = due_day_of(due_utc, user_zone) or due_utc.date()
    delta = (due_day - user_today).days
    if delta < 0:
        return DueDayReading("overdue", -delta, all_day, False)
    if delta == 0:
        past_due = bool(now is not None and not all_day and due_utc < now)
        return DueDayReading("due_today", 0, all_day, past_due)
    if delta <= 7:
        return DueDayReading("due_this_week", 0, all_day, False)
    return DueDayReading("later", 0, all_day, False)


# #2091 (CXO 2026-10-19, Arch's shape): a day the parser cannot read must never fall
# back to "today". These are closed vocabularies read word by word (no regex: Arch's
# binder rule); the full fix resolves the router's ``when`` argument in code.
WEEKDAY_WORDS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)
MONTH_WORDS = (
    "january",
    "february",
    "march",
    "april",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)  # "may" is left out on purpose: it is a verb far more often than a month in chat.

# A statement, not a question: the #1730 Gap-2 ratchet forbids an unarmed ask, and
# arming this one would need a pending offer whose accept re-runs the agenda for the
# chosen day (the router-``when`` fix makes that moot). CXO's words, question form
# dropped; flagged on #2091 for CXO.
UNRESOLVED_DAY_REFUSAL = (
    "I can show today, tomorrow or this week, but I can't look up a particular weekday yet. "
    "Ask me for one of those."
)


def unresolved_day_reference(message: Optional[str]) -> Optional[str]:
    """Return the weekday or month word a message names, or None.

    ``parse_relative_date`` knows today / tomorrow / this week / next week and
    defaults to today for anything else. A message that names a weekday or a
    month is asking about a day this parser cannot place, so the caller must
    refuse (``UNRESOLVED_DAY_REFUSAL``) instead of answering for today (#2091:
    "what's my agenda Thursday?" → "You have no meetings scheduled for today.").
    Word-by-word over a closed vocabulary; punctuation is stripped from each word.
    """
    if not message:
        return None
    for raw in message.lower().split():
        word = raw.strip(".,;:!?()[]{}\"'")
        if word in WEEKDAY_WORDS or word in MONTH_WORDS:
            return word
    return None
