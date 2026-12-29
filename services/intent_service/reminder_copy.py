"""Issue 2046 (CXO, 2026-10-16): the reminder/to-do delete copy that names
the user's object, held in ONE place.

CXO's two rulings (the issue's copy comment and her 10-16 08:16 memo):

1. **Ordinals with no numbered list bound.** When the user points at
   positions ("delete the first two reminders", "delete reminder 1") and
   this session has shown no numbered list, Piper never answers "There's no
   number 1" (numbers the user never saw). It shows the list, numbered, one
   item per line, and asks::

       I haven't shown you a numbered list yet. Here are your reminders:

       1. "buy milk"
       2. "call mom"

       I can delete one reminder at a time for now. Which one should I delete? Say the
       number or the name, or 'never mind' to leave them alone.

   The first sentence of that last line is the issue-2019 cap (``delete_cap``),
   said only when more than one item was asked for. #2318 (CXO 11-07): the
   question is ARMED, the #1987 pick over exactly the rows shown
   (``delete_todo_pick.arm_shown_rows_pick``), so a bare number binds; the
   list is also recorded as the session's last numbered list. With nothing
   armable the reply ends on a by-name statement and asks nothing. (The
   10-16 instruction "Tell me which one." is retired.)

2. **One noun.** #2219 (CXO 2026-11-05 19:25) superseded #2046's default: the
   list, the confirm and the result say "to-do" (the page is titled "To-dos"),
   unless the person said "reminder" or "remind", and their own word always
   wins. One spelling, "to-do", with the hyphen, everywhere a person reads it
   (issue 2655, CXO 2026-12-12, mail 01M9PFH5AA: #2219 had fixed "todo", no
   hyphen, while the product had no public word; the Terms and the pages now say
   "to-do"). A one-item delete confirm reads ``Delete the to-do "buy milk"?
   (yes/no)``, or ``Delete the reminder …`` when the person said reminder.

The noun VALUE follows the codebase's existing convention (#1569,
``reminder_clear.ClearAsk.noun`` / ``delete_todo_pick``): ``"reminder"`` or
``"todo"``. :func:`noun_word` is the display spelling CXO's copy uses
("to-do"). Detection is a word-SET check over the user's message, never a
message-parsing regex (``TestExtractionPatternRatchet``).
"""

from __future__ import annotations

import string
from typing import Any, List, Optional, Sequence

# --- CXO's strings (issue 2046) -------------------------------------------

NO_LIST_OPENING = "I haven't shown you a numbered list yet. Here are your {plural}:"
# #2328 (CXO 11-10 18:23): a list WAS shown and a line on it has since closed. The
# no-list opening would be false; this one says the list changed (true whether the
# line was completed or deleted, and for one line or several).
LIST_CHANGED_OPENING = "That list has changed since I showed it, so here it is as it stands:"
# CXO 11-07 20:35 (#2321 row 5): the cap names its noun in the no-list form too, as the
# after-list form does (#2219's one-noun rule).
DELETE_ONE_AT_A_TIME = "I can delete one {noun} at a time for now."
# Issue 2748 (CXO 2026-12-20, mail 01MABAF9KG3EBX482JGJZ67A02), verbatim: the delete gate
# saw two or more bare numbers and the router named no target. Nothing was resolved, so
# the line cannot say whether a number was wrong; it is true for "1 and 2" and for
# "1 and 99". An instruction, never a yes-invite. Nothing is armed behind it, so it asks
# for a full command (CXO and Arch, same day: mails 01MABB7M8KDFD8YMPDKH8AKCYB and
# 01MABB4MZX94EP2SG7ETEWY4A1), never a bare answer nothing would receive (issue 1855).
DELETE_SEVERAL_NUMBERS_NOT_ARMED = (
    "I can delete one to-do at a time for now, so I haven't deleted anything. "
    'Say it with one number, like "delete 1".'
)
# The one-item delete confirm, every leg. Rendered by delete_confirm_question.
DELETE_CONFIRM_QUESTION = 'Delete the {noun} "{title}"?'

# How many rows the no-list reply shows (the same cap as the unresolved
# listing it replaces; only the shown rows are bound).
NO_LIST_MAX_SHOWN = 10

# #2219 (CXO 2026-11-05 19:25): "remind me" is the person saying reminder too.
_REMINDER_WORDS = frozenset({"reminder", "reminders", "remind"})
_TODO_WORDS = frozenset({"todo", "todos", "to-do", "to-dos"})


def _words(message: Optional[str]) -> set:
    return {w.strip(string.punctuation + "“”‘’").lower() for w in (message or "").split()}


def said_noun(message: Optional[str]) -> Optional[str]:
    """The noun the user said: ``"reminder"`` (wins a mixed mention, #1569),
    ``"todo"``, or None when they named neither."""
    words = _words(message)
    if words & _REMINDER_WORDS:
        return "reminder"
    if words & _TODO_WORDS:
        return "todo"
    return None


def copy_noun(message: Optional[str], default: str = "todo") -> str:
    """CXO's rule (#2219, 2026-11-05 19:25, superseding #2046's default): "todo",
    unless the person said "reminder" or "remind"; their own word always wins."""
    return said_noun(message) or default


def conversation_noun(message: Optional[str], last_list_kind: Optional[str]) -> str:
    """#2219 (CXO 2026-11-05 20:47): the noun carries through the conversation.

    1. The word in the current message wins: "reminder" or "remind", or a to-do
       spelling ("todo", "to-do", and their plurals). "task" is NOT read as a to-do
       word (``said_noun``; pinned in test_clear_my_todos_lists_todos_2874.py), so a
       message that says only "tasks" names no kind and falls to rule 2.
    2. Otherwise the kind of the last numbered list shown in this conversation
       ("reminders", "due reminders", "active todos").
    3. Otherwise "todo".
    """
    said = said_noun(message)
    if said:
        return said
    kind = (last_list_kind or "").lower()
    if "reminder" in kind:
        return "reminder"
    return "todo"


def noun_word(noun: str) -> str:
    """Display spelling: "reminder" | "to-do".

    Issue 2655 (CXO 2026-12-12, mail 01M9PFH5AA) reversed #2219's "no hyphen,
    everywhere": the Terms and the pages now say "to-do", so the rule is the same shape
    pointing the other way: one spelling, "to-do", with the hyphen, everywhere a person
    reads it. The noun VALUE (``"todo"``) is a key and is not respelled."""
    return "to-do" if noun == "todo" else "reminder"


def kind_words(kind: Optional[str]) -> str:
    """Display spelling of a list kind: "active todos" reads "active to-dos" (issue
    2655). The kind VALUE is a key that the router's session snapshot also reads
    (``snapshot_assembly``), so it is never respelled; only what a person reads is."""
    return " ".join(
        "to-dos" if word == "todos" else "to-do" if word == "todo" else word
        for word in (kind or "").split()
    )


def noun_plural(noun: str) -> str:
    return f"{noun_word(noun)}s"


def one_item_deleted_line(title: str, noun: str = "todo") -> str:
    """CXO's words (2026-12-04, mail 01M91P0PZJ), verbatim: the result of a delete of ONE
    item where nothing failed and nothing was left out. It says back the noun and the
    title of the confirm the person just answered (``Delete the todo "X"? (yes/no)``),
    as ``Marked "X" as done.`` does for a completion. Issue 2521. The grouped-copy
    line, the failed form and a carve-out's "Left ... as is" line are unchanged."""
    return f'Deleted the {noun_word(noun)} "{markdown_literal(title)}".'


def due_short(day: Any, this_year: Optional[int] = None) -> str:
    """Issue 2735 (CXO): a due day as the to-dos page shows it, ``Dec 19``; never the
    ISO form. ``day`` is a ``date``; anything else gives no words.

    Issue 2794 (CXO 2026-12-24, 01MAMYHAPA): one rule for every to-do date a person
    reads: no year in the person's current year, the year otherwise (``Dec 19, 2026``).
    ``this_year`` is the year on the person's clock; without it, this turn's
    (``turn_day``), and outside a turn the UTC year."""
    try:
        said = f"{day:%b} {day.day}"
        year = day.year
    except (AttributeError, TypeError, ValueError):
        return ""
    if this_year is None:
        from datetime import datetime, timezone

        from services.consciousness.todo_consciousness import turn_day

        today = turn_day()[0]
        this_year = today.year if today is not None else datetime.now(timezone.utc).year
    return said if year == this_year else f"{said}, {year}"


def delete_confirm_question(
    title: str, noun: str = "todo", leaving: str = "", due: str = "", tag: str = ""
) -> str:
    """``Delete the reminder "buy milk"? (yes/no)`` — the one-item confirm on
    every delete leg (numbered, by title, just-created referent, pick).

    ``due`` (issue 2735, CXO 01MAA9VSVH18EMYEQTQNN0FZSP): one copy of a group whose
    copies differ in due date says which, ``Delete the to-do "call mom" (due Dec 19)?
    (yes/no)``. Empty everywhere else.

    ``tag`` (issue 2821, CXO 01MAPRB4PR52CB0QW3HRESARGV): the undated line of a title a
    dated line shares says so, ``Delete the to-do "quill the ferret" (no due date)?
    (yes/no)``. Used only when ``due`` is empty."""
    q = DELETE_CONFIRM_QUESTION.format(noun=noun_word(noun), title=markdown_literal(title))
    if due:
        q = f"{q[:-1]} (due {due})?"
    elif tag:
        q = f"{q[:-1]} ({tag})?"
    if leaving:
        q += f" {leaving}"
    return q + " (yes/no)"


def delete_summary_phrase(title: str, noun: str = "todo") -> str:
    """The confirm's ``summary`` (and so its decline, "Okay — I won't …")."""
    return f'delete the {noun_word(noun)} "{title}"'


# CXO, verbatim (mail 01MADYWKS2XMZTD39R3KY34EF8): said if nothing matched and no exclusion
# was named. It names no exception and claims nothing.
NOTHING_LEFT_FALLBACK = "I couldn't find a to-do that matches that. Nothing has been changed."
_QUOTE_CHARS = "\"'“”‘’"


def nothing_left_sentence(exclude: List[str]) -> str:
    """Issue 2768. CXO, verbatim (mail 01MADSFG2DS8RE2ZBVQD6BBKDD; carried to the complete
    and delete handlers on mail 01MADTY1GRF763J4DHVJHEYJBM): said when the exclusions the
    person named removed every match. It names each one, as the router sent it (a
    ``name:`` token without its prefix), joined with "and". With no exclusion to name it
    says ``NOTHING_LEFT_FALLBACK``, so it never renders an empty name and never speaks of
    exceptions nobody named."""
    if not exclude:
        return NOTHING_LEFT_FALLBACK
    names = []
    for tok in exclude:
        raw = tok.strip()
        name = raw[5:].strip() if raw.lower().startswith("name:") else raw
        names.append(f'"{markdown_literal(name.strip(_QUOTE_CHARS).strip())}"')
    return f"Nothing matched after leaving out {' and '.join(names)}. Nothing has been changed."


def paragraph_line(text: str) -> str:
    """Issue 2739 (CXO): ``text`` as a paragraph of its own in a reply joined line by
    line. The leading newline puts a blank line before it; a line straight after a
    list item is rendered INSIDE that item by the chat page's Markdown."""
    return f"\n{text}"


#: Issue 2885 (was ``n > 5`` in the complete confirm and ``_CLEAR_SENTENCE_MAX`` in the
#: clear question, issue 2880): above this many titles a question lists them instead
#: of naming them in a sentence.
SENTENCE_MAX_TITLES = 5

_MD_ANYWHERE = "\\`*_[]<>&~"
_MD_AT_START = "#>+-="


def markdown_literal(text: str) -> str:
    """Issue 2885 (Arch, mail 01MAYQ11MXJK3M2A1M8REBVT2G): a person's own text as one
    line the chat page's Markdown shows as typed. A title is theirs, and the page
    runs Markdown over the whole reply, so "#1 priority" would become a heading and
    "- groceries" a nested item. This is about layout, not safety: the page's
    sanitizer still runs after Markdown (issue 1732) and is untouched.

    A backslash goes before each character Markdown reads anywhere, before a
    character it reads only at the start of a line, and before the dot or bracket
    of a leading "1." or "1)". Line breaks become spaces."""
    line = " ".join(str(text).split())
    out = "".join(f"\\{ch}" if ch in _MD_ANYWHERE else ch for ch in line)
    if out[:1] in _MD_AT_START:
        return f"\\{out}"
    digits = len(out) - len(out.lstrip("0123456789"))
    if digits and out[digits : digits + 1] in (".", ")"):
        return f"{out[:digits]}\\{out[digits:]}"
    return out


def markdown_literal_lines(text: str) -> str:
    """A person's text of several lines, each line shown as typed and the line breaks
    kept (issue 2894; CXO, mail 01MB17XEQWH6DY7NCVYEBBP0XE: a comment the person is
    about to post is not shown flat). ``markdown_literal`` joins a text into one line;
    this escapes line by line. ``plain_text`` undoes it, as it undoes the one-line form."""
    return "\n".join(
        markdown_literal(line) if line.strip() else "" for line in str(text).split("\n")
    )


#: Every character ``markdown_literal`` may put a backslash before. The Slack converter
#: (``services/integrations/slack/mrkdwn.py``) undoes the same set; a test pins the two.
MD_ESCAPED_CHARS = _MD_ANYWHERE + _MD_AT_START + ".)"

#: What a Markdown renderer treats as an escape: a backslash before any ASCII
#: punctuation character (CommonMark). ``plain_text`` takes these off, so it also
#: undoes ``unwired_writes._escape_echo``, whose set is wider than the one above.
_MD_PUNCTUATION = frozenset(string.punctuation)
_ENTITIES = (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&"))


def _fence_marker(line: str) -> str:
    """The run of three or more backticks or tildes that opens or closes a fenced
    block on ``line`` (after at most three spaces), or "" when there is none."""
    body = line.lstrip(" ")
    if len(line) - len(body) > 3 or body[:1] not in ("`", "~"):
        return ""
    run = len(body) - len(body.lstrip(body[0]))
    return body[:run] if run >= 3 else ""


def _unescape_segment(text: str) -> str:
    """One line's text outside a fenced block: escapes and the three entities are
    resolved outside inline code spans, which are copied as they are."""
    out: List[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in _MD_PUNCTUATION:
            out.append(text[i + 1])
            i += 2
            continue
        if ch == "`":
            run = len(text) - len(text[i:].lstrip("`")) - i
            close = i + run
            while True:
                close = text.find("`" * run, close)
                if close == -1:
                    break
                end = close + run
                if (end >= n or text[end] != "`") and text[close - 1] != "`":
                    break
                close = end
                while close < n and text[close] == "`":
                    close += 1
            if close != -1:
                out.append(text[i : close + run])
                i = close + run
                continue
            out.append(text[i : i + run])
            i += run
            continue
        if ch == "&":
            for entity, char in _ENTITIES:
                if text.startswith(entity, i):
                    out.append(char)
                    i += len(entity)
                    break
            else:
                out.append(ch)
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def plain_text(text: str) -> str:
    """Issue 2896 (Arch, mail 01MAZWGE7AMCDXYRYT0ZBT3P1S): a reply as a reader that does
    not render Markdown should get it. Each backslash escape is taken off, as a
    Markdown renderer would, so a title reads as the person typed it.

    A reply is stored with its escapes, because the chat page renders the stored turn
    on reload. Every other reader of a stored reply or a stored question (a model
    prompt, a saved file, a parse of the question) calls this first.

    - It is exact for ``markdown_literal``: that function escapes the backslash too,
      so ``plain_text(markdown_literal(x))`` is ``x`` with runs of whitespace joined
      (which ``markdown_literal`` does on the way in).
    - It also undoes ``unwired_writes._escape_echo`` (a backslash before any ASCII
      punctuation, and the entities for ``&``, ``<`` and ``>``).
    - Code is left alone: inside a fenced block or an inline code span a backslash is
      text, in Markdown and here. A reply the model wrote can hold a regular
      expression or a path in code; saving it must not change it.
    - The reply's own Markdown (``**bold**``, lists, links) is not touched. This is
      not a Markdown-to-text converter; it resolves escapes only."""
    lines = str(text).split("\n")
    out: List[str] = []
    fence = ""
    pending: List[str] = []

    def flush() -> None:
        if pending:
            out.append(_unescape_segment("\n".join(pending)))
            pending.clear()

    for line in lines:
        marker = _fence_marker(line)
        if fence:
            out.append(line)
            if marker and marker[0] == fence[0] and len(marker) >= len(fence):
                if not line.strip().strip(fence[0]):
                    fence = ""
            continue
        if marker:
            flush()
            fence = marker
            out.append(line)
            continue
        pending.append(line)
    flush()
    return "\n".join(out)


def listed(
    lead: str,
    items: Sequence[str],
    after: Sequence[str] = (),
    suffixes: Optional[Sequence[str]] = None,
) -> str:
    """Issue 2885 (CXO, mail 01MAYPMWVJN0GP959VS6C1J0WZ): THE one way a reply lists
    titles. ``lead``, a blank line, one ``- title`` line per item, then each of
    ``after`` as a paragraph of its own. The chat page renders Markdown: single
    newlines inside a paragraph collapse and a bullet glyph is not a list marker, so
    the hand-written bullet lines this replaces read as one run-on paragraph (Web's
    served read of issue 2880's row r). Every item is written; nothing is cut here.

    ``items`` are the person's titles and are escaped (``markdown_literal``).
    ``suffixes``, one per item, are code's own words (" (3 items)") and are not.
    No reply builder writes a bullet line by hand (pinned in
    test_listed_replies_2885.py)."""
    tails = list(suffixes) if suffixes is not None else [""] * len(items)
    # strict: a suffix list of another length raises. A plain zip would stop at the
    # shorter one and the reply would name fewer rows than it binds (the 2878 rule).
    rows = [f"- {markdown_literal(item)}{tail}" for item, tail in zip(items, tails, strict=True)]
    parts = [lead, "\n".join(rows)] if rows else [lead]
    parts.extend(part for part in after if part)
    return "\n\n".join(parts)


def overflow_line(hidden: int) -> str:
    """Issue 2739: "…and N more." after a capped list, as its own paragraph."""
    return paragraph_line(f"…and {hidden} more.")


def no_list_reply(
    texts: Sequence[str],
    noun: str,
    tail: str,
    copies: Optional[Sequence[int]] = None,
    opening: Optional[str] = None,
    dues: Optional[Sequence[str]] = None,
) -> str:
    """CXO line 1: the opening, the numbered list (quoted titles, one per
    line), then ``tail``. ``dues`` (issue 2794, CXO row 4): each to-do line's due
    words as the list says them (``due_tag``), after the title; reminders pass none.
    Blank lines around the list: the chat page renders Markdown, and a line straight
    after a list item renders INSIDE it (the #2002 run-together)."""
    shown = list(texts)[:NO_LIST_MAX_SHOWN]
    counts = list(copies) if copies is not None else [1] * len(shown)
    # #2318: a grouped line shows its count, as "show my todos" and the cap do.
    tags = list(dues) if dues is not None else [""] * len(shown)
    items = [
        # Issue 2886: the title as typed (``markdown_literal``), as in ``listed``.
        f'{i}. "{markdown_literal(t)}"{d}' + (f" (×{n})" if n > 1 else "")
        for i, (t, n, d) in enumerate(zip(shown, counts, tags), 1)
    ]
    # Issue 2739 (CXO): the overflow words are their own paragraph. As a line
    # straight after the last item they rendered INSIDE it ("10. … …and 9 more.").
    more = f"…and {len(texts) - len(shown)} more.\n\n" if len(texts) > len(shown) else ""
    opening = opening or NO_LIST_OPENING.format(plural=noun_plural(noun))
    return opening + "\n\n" + "\n".join(items) + "\n\n" + more + tail


def delete_no_list_lead(requested: int, noun: str = "todo") -> str:
    """#2318: the issue-2019 cap sentence when more than one item was asked for, else
    nothing. Leads CXO's armed question in the delete path's no-list reply."""
    from services.intent_service.delete_cap import exceeds_delete_cap

    return (
        DELETE_ONE_AT_A_TIME.format(noun=noun_word(noun)) if exceeds_delete_cap(requested) else ""
    )


# Issue 2319. CXO's words (mail 01MAWSWZHWN5BK1KC76NW77ESY): the reply when a reminder's
# message holds a written date the time reader does not read. Nothing is saved and no
# question is armed: the person sends the whole reminder again. The advice names only a
# form the reader reads, and the example is pinned as a turn that schedules.
UNREAD_DATE_STATEMENT = (
    "I haven't saved a reminder yet. I couldn't read \"{token}\" as a date. "
    "Tell me what to remind you of in one message, with the date as a day, "
    "for example: 'remind me to call mom on Friday at 3pm'."
)


# Issue 2881 (CXO 2026-12-27, mail 01MAXGBNPHGNXMJXH0CF1ZYV01): the same for an amount
# of time the reader does not read ("in 2-3 hours"). "With one time" turns a range into
# one answer without code choosing an end of it. The example is a form the reader reads.
UNREAD_TIME_STATEMENT = (
    "I haven't saved a reminder yet. I couldn't read \"{token}\" as a time. "
    "Tell me what to remind you of in one message, with one time, "
    "for example: 'remind me to call mom in 2 hours'."
)


def unread_date_statement(token: str) -> str:
    """The line for an unread marker's token. The token's kind chooses the line
    (``temporal_utils.UNREAD_TIME_KIND``), so a caller passes what it was given."""
    from services.intent_service.temporal_utils import UNREAD_TIME_KIND

    if token.startswith(UNREAD_TIME_KIND):
        return UNREAD_TIME_STATEMENT.format(token=markdown_literal(token[len(UNREAD_TIME_KIND) :]))
    return UNREAD_DATE_STATEMENT.format(token=markdown_literal(token))
