"""
Todo Intent Handlers - Natural language interface for todo operations

Issue #285: CORE-ALPHA-TODO-INCOMPLETE
Wires chat commands to TodoManagementService. NOTE (#1427 → 2026-08-30):
services/api/todo_management.py — the mocked, unmounted todos REST surface
this file once borrowed request models from (PM-081) — was disposed in the
census disposal Batch 3 (the model import here had long been unused). Chat —
this file — and the Lists API are the live todos surfaces. The live
/api/v1/todos REST routes are web/api/routes/todos.py (a different module).

Enhanced with consciousness injection (#407 MUX-VISION-STANDUP-EXTRACT)
for more alive, present-feeling responses.

Issue #904: CANONICAL-TODO-COMPLETE — Added fuzzy text matching for
completion ("complete the PR review" matches "Review the PR for auth").

Example commands:
- "add todo: Review PR #285"
- "show my todos"
- "show all my todos" (includes completed)
- "mark todo 1 as complete"
- "complete the PR review todo"
- "delete todo about meeting"
"""

import asyncio
import re
import string
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, Dict, FrozenSet, List, Optional, Sequence, Set, Tuple
from uuid import UUID

import structlog
from sqlalchemy.exc import SQLAlchemyError

from services.consciousness.todo_consciousness import (
    _todo_is_done,
    due_tag,
    format_completed_todos,
    format_next_todo_conscious,
    format_next_todo_line,
    format_todo_completed_conscious,
    format_todo_created_conscious,
    format_todo_deleted_conscious,
    format_todo_list_conscious,
    group_todo_lines,
    with_due_clause,
)
from services.domain.models import Intent, Todo
from services.intent_service.reminder_copy import (
    SENTENCE_MAX_TITLES,
    conversation_noun,
    copy_noun,
    delete_confirm_question,
    delete_no_list_lead,
    kind_words,
    listed,
    markdown_literal,
    nothing_left_sentence,
    noun_plural,
    noun_word,
    overflow_line,
    paragraph_line,
    said_noun,
)
from services.intent_service.temporal_utils import DURATION_NUMBER_SRC, label_as_written
from services.todo.todo_management_service import TodoManagementService
from services.utils.utterance_log import utterance_fields

if TYPE_CHECKING:
    from services.todo.create_due import CreateDue

logger = structlog.get_logger()

# #2219 (Arch 11-06 07:54): the todo selector's await never exceeds this; a
# timeout is "failed" and renders today's list.
SELECTOR_CEILING_S = 2.5

# Words that don't contribute to meaningful matching
_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "in",
        "on",
        "at",
        "to",
        "for",
        "of",
        "with",
        "and",
        "or",
        "but",
        "is",
        "it",
        "my",
        "your",
        "this",
        "that",
        "i",
        "me",
        "we",
        "do",
        "did",
        "has",
        "have",
        "had",
        "be",
        "been",
        "todo",
        "task",
        "item",
        "thing",
    }
)

# Minimum fuzzy match score to consider a match
_FUZZY_MATCH_THRESHOLD = 0.3


# --- shared title matcher (pure, module-level) ------------------------------
#
# #904 built this as TodoIntentHandlers methods for the completion path;
# the #1527 named-target delete gate (destructive_confirm.
# build_todo_delete_confirmation) needs the SAME matching — same word-overlap
# score, same _FUZZY_MATCH_THRESHOLD — so the mechanism lives here as pure
# functions and both callers delegate. One matcher, two policies: completion
# takes the best match (unchanged #904 behavior); the DESTRUCTIVE delete gate
# branches on the candidate count (single → title-bound confirm, several →
# ask which, none → honest didn't-find). Pure functions by design (the
# SessionSnapshot-lift note): no self, no I/O — the todos list comes in as
# an argument.


def _meaningful_words(text: str) -> frozenset:
    """The non-stopword word set of ``text`` (lowercased)."""
    return frozenset(w for w in re.findall(r"\w+", text.lower()) if w not in _STOPWORDS)


def fuzzy_todo_match_score(query: str, candidate: str) -> float:
    """Score how well query words match candidate words (0.0 to 1.0).

    Word overlap with stopword filtering: the fraction of meaningful query
    words found in the candidate (#904's mechanism, verbatim).
    """
    query_words = _meaningful_words(query)
    candidate_words = _meaningful_words(candidate)

    if not query_words:
        return 0.0

    overlap = query_words & candidate_words
    return len(overlap) / len(query_words)


_KIND_NOUN_WORDS = frozenset({"reminder", "reminders", "todos"})
# Arch and CXO, 2026-12-26: a polite exact title completes. Taken off the named side
# only, in ``named_title_exactly`` only; the shared ``_STOPWORDS`` is left alone because
# matching uses it. ("for" and "me" are already stopwords.)
_EXACT_CLOSING_WORDS = frozenset({"please", "thanks", "thank", "you", "now"})


def named_title_exactly(named: str, title: str) -> bool:
    """Issue 2854 (Arch 2026-12-26): the exact tier, one test for both roads. True when
    the meaningful words named equal the title's (case, punctuation and stopwords
    aside), or the two strings are the same. The kind's own noun ("reminder") in what
    was named does not count against it, and neither does a closing word ("please",
    "thanks", "now"); a title that has such a word still has to be named with it. No
    words at all is never exact."""
    if (named or "").strip().lower() == (title or "").strip().lower() and (named or "").strip():
        return True
    named_words = _meaningful_words(named)
    title_words = _meaningful_words(title)
    if not named_words:
        return False
    # "complete my hydrate reminder" names "hydrate": the kind's own noun is not part
    # of the name unless the title has it. ("todo" is already a stopword.)
    if named_words == title_words:
        return True
    return any(
        (named_words - aside) == title_words
        for aside in (
            _KIND_NOUN_WORDS,
            _EXACT_CLOSING_WORDS,
            _KIND_NOUN_WORDS | _EXACT_CLOSING_WORDS,
        )
    )


# Issue 2864 change B (Arch 2026-12-26, mail 01MATWJBW0AD6ECNGKARFNFRZG): words that
# point at a row without naming it ("the overdue one", "the big ones"). They are not
# stopwords: the exact tier reads ``_STOPWORDS``, and a to-do titled "one" named "one"
# stays exact. In the loose tier a candidate has to share a word outside this set.
# Served on beta 9b0959cbdc: "complete the overdue one" asked about "zz throwaway one",
# the only title holding "one". Shrink only. A word is added here by review, with the
# census of callers re-read, never because one phrasing failed.
_REFERENCE_ONLY_WORDS = frozenset({"one", "ones"})


def _rests_on_a_reference_word_only(search_text: str, title: str) -> bool:
    """True when every meaningful word the two share is a reference word, and they
    are not the same words outright (the exact tier's own test)."""
    named = _meaningful_words(search_text)
    titled = _meaningful_words(title)
    if named == titled:
        return False
    return not ((named & titled) - _REFERENCE_ONLY_WORDS)


def match_todos_by_text(search_text: str, todos: List[Todo]) -> List[Tuple[float, Todo]]:
    """All todos scoring >= _FUZZY_MATCH_THRESHOLD against ``search_text``,
    best first (stable sort: list order breaks ties). A candidate whose only shared
    words are reference words ("one", "ones") is not a match (issue 2864)."""
    if not todos or not search_text:
        return []
    scored = [(fuzzy_todo_match_score(search_text, todo.text), todo) for todo in todos]
    scored = [
        (score, todo)
        for score, todo in scored
        if score >= _FUZZY_MATCH_THRESHOLD
        and not _rests_on_a_reference_word_only(search_text, todo.text)
    ]
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def resolve_named_todo_target(search_text: str, todos: List[Todo]) -> List[Todo]:
    """Resolve a NAMED todo target to its candidate rows — exact → fuzzy.

    Exact tier: a candidate whose meaningful word set equals the query's
    exactly. A UNIQUE exact match wins outright (so "call mom" against
    ["call mom", "call the dentist"] is one match, not an ambiguity).
    Otherwise every fuzzy candidate at the shared threshold comes back,
    best first — the caller decides what multiple candidates mean (the
    delete gate asks which; completion's best-match policy never calls
    this, it takes ``match_todos_by_text``'s head).
    """
    query_words = _meaningful_words(search_text)
    if not query_words:
        return []
    scored = match_todos_by_text(search_text, todos)
    exact = [todo for _, todo in scored if _meaningful_words(todo.text) == query_words]
    if len(exact) == 1:
        return exact
    return [todo for _, todo in scored]


# --- #1914: clause-boundary split + ordinal binding for complete_todo -------
#
# PM live (alpha v156, 2026-10-01): "Mark the first one complete and leave
# the second one pending." The old single-pattern extractor took EVERYTHING
# after the completion verb as the target, including the conjunction and a
# whole second clause that is an explicit no-op ("...and leave the second
# one pending.") — so the fuzzy matcher had nothing sane to search against.
#
# Fix is two bounded pieces:
#   1. Split the message at an UNQUOTED clause joiner ("and"/"but"/"then")
#      followed by a no-op/imperative verb ("leave", "keep", "don't", ...)
#      BEFORE any extraction runs. A quoted/named todo title containing
#      "and" is never split (the boundary must fall outside any quoted
#      span) — "mark 'review the PR and ship it' done" keeps its title.
#   2. When the surviving target is ordinal/positional ("the first one",
#      "#2", "the last one"), bind it by POSITION against the same
#      candidate list the floor just rendered (due reminders) via the
#      #1906 pick-target binder (``_resolve_pick_target`` — shared, not
#      reimplemented) rather than fuzzy word-matching a sentence like
#      "first one" against todo text, which can never score.

# Quoted/named-title spans — same shape as reminder_clear's named-target
# regex, used here only to PROTECT an "and" inside a title from the clause
# split below (never to extract from).
_QUOTE_SPAN_RE = re.compile(r"[\"'“‘]([^\"'”’]*)[\"'”’]")

# Clause joiner ("and" / "and then" / "but" / "then") immediately followed
# by a no-op/imperative verb phrase — the shape of a trailing instruction
# the completion handler must acknowledge, never fold into the target or
# act on (#1914). Deliberately narrow: an "and" followed by anything NOT in
# this verb list is left alone (it may be part of the todo's own text).
_CLAUSE_JOINER_RE = re.compile(
    r"""
    ,?\s+(?:and\s+then|and|but|then)\s+
    (?=(?:please\s+)?
        (?:leave|keep|don'?t|do\s+not|skip|ignore|
           wait(?:\s+on)?|hold\s+off(?:\s+on)?|stop)\b
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)

# --- Arch's (a), #1943 (2026-10-06): the ROUTER names the targets ---------
#
# "LLM decides meaning, code decides permission." The Inversion router emits
# ``args.targets`` / ``args.exclude`` for complete_todo (the mini-grammar in the
# rail entry's description: "1" ordinal · "1-3" range · "last" · "all" ·
# "name:<text>"). Code here does two things only: RESOLVE those tokens against
# the real candidate list, and hold the MUTATION BOUNDARY — one resolved item
# completes; two or more, or any carve-out, arms the #1190 confirm that
# enumerates what will be touched and what won't. No regex interprets the
# user's words on this path; the binders below it are what this replaces.

BATCH_COMPLETE_IDS_KEY = "batch_complete_ids"
BATCH_COMPLETE_TEXTS_KEY = "batch_complete_texts"
BATCH_COMPLETE_LEFT_KEY = "batch_complete_left_texts"
#: Issue 2506 follow-on (Arch and CXO, 2026-12-04): written by code, and only where the
#: ONE-ITEM confirm arms (one loosely bound todo, no carve-out). Read on the ``yes``
#: re-entry to choose the one-item completion line. Never inferred from a count: a
#: batch confirm can also bind one item (a carve-out that spares the rest), and that
#: one keeps the leftovers line.
ONE_ITEM_CONFIRM_KEY = "one_item_complete_confirm"

# Clear-family build plan piece 1 (2026-10-07): delete_todo's own carrier
# keys on the #1190 pending-action record — same shape as the complete
# batch keys above, kept separate so a clear_todos resolver entry (piece 2)
# can bind either verb's ids without the two colliding on one context key.
BATCH_DELETE_IDS_KEY = "batch_delete_ids"
BATCH_DELETE_TEXTS_KEY = "batch_delete_texts"
BATCH_DELETE_LEFT_KEY = "batch_delete_left_texts"
# #2219 Gap A (CXO 11-06 08:3x): a delete confirm that touches ONE copy of a grouped
# line carries the line's copy count, so the yes can say how many are left without
# re-deriving it from the words.
BATCH_DELETE_LINE_COPIES_KEY = "batch_delete_line_copies"
# Issue 2794: the confirm's date words (``shared_title_due``), carried to the result.
BATCH_DELETE_LINE_DUE_KEY = "batch_delete_line_due"
# Issue 2821: the date words a ONE-row confirm said (``shared_title_one_row_due``: another
# line shares the title), carried to the result so it can say which one went. For the
# undated line of such a title it holds ``NO_DUE_DATE_TAG``.
BATCH_DELETE_ONE_ROW_DUE_KEY = "batch_delete_one_row_due"

#: Issue 2675: the numbered delete could not ask its question (no session or no offer
#: store to hold the answer). Nothing is deleted. CXO reads this line.
NUMBERED_DELETE_NOT_ASKED = "I can't ask you to confirm that here, so I haven't deleted anything."
#: Issue 2675: the list read failed while building the question. The confirm gate's
#: own words for the same failure (destructive_confirm.build_todo_delete_confirmation).
NUMBERED_DELETE_LOOKUP_FAILED = (
    "I couldn't look up your to-dos just now, so I haven't deleted anything. "
    "Try again in a moment."
)

_ORDINAL_TOKEN_RE = re.compile(r"^#?(\d{1,3})$")
_RANGE_TOKEN_RE = re.compile(r"^#?(\d{1,3})\s*[-–—]\s*#?(\d{1,3})$")


def _project_kwargs(project: Optional[Any]) -> Dict[str, Any]:
    """#2297: ``project_id`` for the create call only when a project was resolved,
    so a plain create's call is byte-for-byte what it was."""
    return {"project_id": str(project.id)} if project is not None else {}


def _router_target_tokens(value: Any) -> List[str]:
    """``targets``/``exclude`` as the router sent them: a list of strings, or
    one comma/semicolon-joined string. Anything else is "no targets"."""
    if isinstance(value, str):
        return [p.strip() for p in re.split(r"[,;]", value) if p.strip()]
    if isinstance(value, list):
        return [str(p).strip() for p in value if str(p).strip()]
    return []


def router_target_names_a_set(token: str) -> bool:
    """Issue 2752: does this one router target point at more than one shown line by
    itself? ``all`` and a range (``1-12``) do; a number, ``last`` and a name do not.
    The same reading ``resolve_router_targets`` gives the token, with no new pattern."""
    tok = (token or "").strip().strip("\"'“”‘’").strip()
    return tok.lower() == "all" or bool(_RANGE_TOKEN_RE.match(tok))


def _norm_for_containment(text: Optional[str]) -> str:
    """Lower case, one space between words, straight quotes: for asking whether the
    person's message contains a stored title (issue 2513). No words are dropped."""
    out = (text or "").casefold()
    for curly, straight in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"')):
        out = out.replace(curly, straight)
    return " ".join(out.split())


def resolve_router_targets(
    tokens: List[str],
    candidates: List[Todo],
    ordinal_candidates: Optional[Sequence[Optional[Todo]]] = None,
    *,
    loose: Optional[set] = None,
    said: Optional[str] = None,
    name_candidates: Optional[List[Todo]] = None,
) -> Tuple[List[Todo], List[str]]:
    """Resolve mini-grammar tokens against ``candidates`` (list order = the
    order the user saw). Returns (resolved, unresolved-tokens). Never guesses:
    an ordinal past the end, a range with nothing in it, or a name matching
    nothing is UNRESOLVED and reported; a name matching several candidates
    with the SAME text resolves to all of them (two reminders both called
    "check the test card again" are both meant); a name matching several
    DIFFERENT texts is unresolved (the caller asks).

    ``loose`` (issue 2506, Arch 2026-12-04): when a set is passed, it collects the
    ids of every item bound LOOSELY: by a partial or word-set name match, or by
    ``all``. An exact title (case and surrounding whitespace aside), an ordinal, a
    range and ``last`` are firm and never added. A caller that writes uses it to
    ask before acting on a loose binding: the router can lift a fragment the
    person never used as a reference to a todo ("make handle mean mark it done"
    gave ``name:handle``), and a fragment is not permission.

    ``said`` (issue 2513, Arch 2026-12-04): the person's own message. When it is
    passed with ``loose``, an exact title the message does NOT contain (case and
    whitespace normalised) is loose too. The router sees the stored titles in its
    context and can pass a whole one for a fragment the person typed: served on beta
    1804c804d2, "mark the room done" completed "zz book the room" at once. That was
    the right todo; 2506 was the wrong-expansion case of the same thing. "The person
    named it exactly" means their words held the title, not the router's.

    ``name_candidates`` (issue 2822, Arch 2026-12-24, mail 01MANGJX2ZA05ADBKABJWWNHE7):
    the rows a NAME is looked up in, when they differ from ``candidates``. ``all``
    still takes ``candidates``, and positions still index the list shown. A caller
    whose ``candidates`` are only the due reminders passes every open to-do here, so
    an exact title anywhere beats a partial match to a reminder."""
    said_norm = _norm_for_containment(said) if said is not None else None
    named_in: List[Todo] = candidates if name_candidates is None else name_candidates
    picked: List[Todo] = []
    unresolved: List[str] = []
    seen: set = set()

    def _add(t: Todo) -> None:
        if t.id not in seen:
            seen.add(t.id)
            picked.append(t)

    # CXO's rule (1943): positions index ONLY the numbered list the user saw.
    # Callers that have no such list pass [] — every ordinal is then unresolved.
    positional: Sequence[Optional[Todo]] = (
        candidates if ordinal_candidates is None else ordinal_candidates
    )
    n = len(positional)
    for raw in tokens:
        tok = raw.strip().strip("\"'“”‘’").strip()
        low = tok.lower()
        if not tok:
            continue
        if low == "all":
            for t in candidates:
                _add(t)
                if loose is not None:
                    loose.add(t.id)
            continue
        # Issue 2675 (Arch 2026-12-14): a slot may be empty (``None``: the line shown
        # there is gone). A number that lands on one is unresolved, never moved to a
        # neighbour; a range takes the slots in it that still hold something.
        if low == "last":
            # Arch 2026-12-14 (mail 01M9THRC5W): "last" names the last line the person
            # saw. If that line is gone it is unresolved; it never moves to the line
            # before.
            slot = positional[-1] if n else None
            if slot is not None:
                _add(slot)
            else:
                unresolved.append(raw)
            continue
        m = _RANGE_TOKEN_RE.match(tok)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            lo, hi = min(a, b), max(a, b)
            span = filled_slots([positional[i - 1] for i in range(lo, hi + 1) if 1 <= i <= n])
            if span:
                for t in span:
                    _add(t)
            else:
                unresolved.append(raw)
            continue
        m = _ORDINAL_TOKEN_RE.match(tok)
        if m:
            i = int(m.group(1))
            slot = positional[i - 1] if 1 <= i <= n else None
            if slot is not None:
                _add(slot)
            else:
                unresolved.append(raw)
            continue
        name = tok[5:].strip().strip("\"'“”‘’").lower() if low.startswith("name:") else low
        # Issue 2854: word-set equality, so "Call Mom!" and "call mom" bind alike.
        exact = [t for t in named_in if named_title_exactly(name, t.text or "")]
        bound_by_exact_title = bool(exact)
        if not exact:
            partial = [
                t
                for t in named_in
                if name in (t.text or "").lower() or (t.text or "").strip().lower() in name
            ]
            if len({(t.text or "").strip().lower() for t in partial}) == 1:
                exact = partial
            elif not partial:
                exact = resolve_named_todo_target(name, named_in)
                if len({(t.text or "").strip().lower() for t in exact}) > 1:
                    exact = []
        if exact:
            for t in exact:
                _add(t)
                if loose is None:
                    continue
                if not bound_by_exact_title:
                    loose.add(t.id)
                elif said_norm is not None and _norm_for_containment(t.text) not in said_norm:
                    loose.add(t.id)  # issue 2513: the router supplied the title
        else:
            unresolved.append(raw)
    return picked, unresolved


def _grouped_line_target(
    targets: List[str], exclude: List[str], lines: List[List[Todo]]
) -> Optional[List[Todo]]:
    """#2219 Gap A: the rows of the one shown line a lone ordinal names ("1",
    "#3", "last"), when that line holds more than one copy. ``None`` for every
    other ask (names, ranges, several targets, a carve-out, a one-copy line),
    which binds as before. Reuses the resolver's own token patterns."""
    if len(targets) != 1 or exclude or not lines:
        return None
    tok = targets[0].strip().strip("\"'“”‘’").strip().lower()
    if tok == "last":
        line = lines[-1]
    else:
        m = _ORDINAL_TOKEN_RE.match(tok)
        if not m or not 1 <= int(m.group(1)) <= len(lines):
            return None
        line = lines[int(m.group(1)) - 1]
    return line if len(line) > 1 else None


# CXO 2026-10-06 (flaw 1), verbatim: some targets resolved and nothing holds the rest.
NOTHING_CHANGED_SAY_AGAIN = "Nothing has been changed. Say it again with the right name or number."


def gone_line_number(token: str, slots: Sequence[Optional[Todo]]) -> Optional[str]:
    """Issue 2675 (Arch 2026-12-14): the number, as a string, when ``token`` names one
    line of the shown list whose item is gone ("2", "#2", or "last" when the last shown
    line is the gone one); else None. A number past the end of the list is not this
    (the list never had that number)."""
    tok = token.strip().strip("\"'“”‘’").strip().lower()
    if tok == "last":
        return str(len(slots)) if slots and slots[-1] is None else None
    m = _ORDINAL_TOKEN_RE.match(tok)
    if m and 1 <= int(m.group(1)) <= len(slots) and slots[int(m.group(1)) - 1] is None:
        return m.group(1)
    return None


HERE_THEY_ARE = "Here they are:"


def already_done_line(title: str) -> str:
    """CXO's words (2026-12-14, issue 2677), verbatim: marking a to-do done that is
    already done. No praise, and nothing changes."""
    return f'"{markdown_literal(title)}" is already done.'


def _count_tail(count: Optional[int]) -> str:
    """How a positional head ends. Issue 2677 (CXO 2026-12-14, mail 01M9TQY0B9): the
    count is said only when it is the number of to-dos. When lines group copies
    ("(×2)") the line count is not the to-do count, so the head says no number
    (``None``) and ends ``Here they are:``, and never contradicts the list reply's
    "You have N open to-dos" on the same page."""
    return HERE_THEY_ARE if count is None else f"You have {count}:"


def gone_line_head(number: str, count: Optional[int]) -> str:
    """CXO's words (2026-12-14, mail 01M9TFG9E7), verbatim, for a number the person saw
    whose item is gone. The list as it stands follows, numbered from 1, then the
    which-one question, which binds to that list."""
    return f"Number {number} isn't on your list any more. {_count_tail(count)}"


def not_on_shown_list_head(count: Optional[int]) -> str:
    """CXO's words (2026-12-14, mail 01M9THPGW1), verbatim, for a number that is on the
    list as it stands but was not on the list last shown. It never denies a number the
    person can see in the reply below it."""
    return f"That number wasn't on the list I showed you. {_count_tail(count)}"


def positional_miss_head(
    token: str,
    slots: Sequence[Optional[Todo]],
    listing_kind: str,
    count: int,
    say_count: bool = True,
) -> str:
    """The first line of the reply for a position that did not resolve. ``slots`` is
    the list last shown (one per line), ``count`` the length of the list the reply is
    about to show; ``say_count`` False when that list's lines are not its to-dos
    (issue 2677). CXO's three heads (2026-12-14): the number was shown and its item is
    gone; the number is on the list now but was not on the one shown; the number is on
    neither. One function, so complete, delete and clear say the same heads."""
    said = count if say_count else None
    gone = gone_line_number(token, slots)
    if gone is not None:
        return gone_line_head(gone, said)
    n = re.sub(r"^#", "", token.strip())
    if slots and n.isdigit() and len(slots) < int(n) <= count:
        return not_on_shown_list_head(said)
    if _RANGE_TOKEN_RE.match(n):
        # Issue 2752, CXO's words (2026-12-21, mail 01MACMXG0W9GBMNJP110EYDH1M): a range
        # holds more than one number, so no number is named. The head clear already says.
        return f"I can't find that number in your {kind_words(listing_kind)}. {HERE_THEY_ARE}"
    return f"There's no number {n} in your {kind_words(listing_kind)}. {_count_tail(said)}"


def filled_slots(slots: Sequence[Optional[Todo]]) -> List[Todo]:
    """The shown lines that still hold something, in shown order (issue 2675)."""
    return [t for t in slots if t is not None]


def _is_positional(token: str) -> bool:
    t = token.strip().strip("\"'“”‘’").lower()
    return t == "last" or bool(_ORDINAL_TOKEN_RE.match(t)) or bool(_RANGE_TOKEN_RE.match(t))


def _reads_the_due_reminders(tokens: List[str]) -> bool:
    """Issue 2867: the ask says ``all``, or names nothing. Those two read the due
    reminders when any are due (``_name_pools``). A position, a range or a name
    does not: it reads every open to-do. (Issue 2822's ``_names_only`` stood here;
    it sent a position to the due reminders too.)"""
    cleaned = [t.strip().strip("\"'“”‘’").strip().lower() for t in tokens if t and t.strip()]
    return not cleaned or "all" in cleaned


# #2328: words that point at something without naming it. A completion target made
# only of these is not a todo title (a word-set check, not an extraction pattern).
_PRONOUN_TARGET_WORDS = frozenset(
    {"them", "it", "that", "this", "those", "these", "they", "one", "ones"}
)
_PRONOUN_TARGET_HEADS = frozenset({"them", "it", "that", "this", "those", "these", "they"})


def _clear_bound_ids(ctx: Dict[str, Any]) -> Optional[set]:
    """Issue 2785: the ids a clear ask bound, when this turn is its re-entry. ``None``
    for every other turn: the key counts only beside both markers the clear flow's
    own code sets on a re-entry (Arch, mail 01MAG475P0HTQRJVQRRSR9X1N5), so nothing
    else that reaches an intent's context can supply a target set this way. The keys
    are read as strings so this module does not import the clear flow at load time
    (``clear_todos.CLEAR_BOUND_IDS_KEY``, ``clear_todos.VIA_CLEAR_VERB_CONTEXT_KEY``,
    ``reminder_clear.CLEAR_FAMILY_RESOLVED_KEY``)."""
    if not (ctx.get("via_clear_verb") and ctx.get("clear_family_resolved") is True):
        return None
    ids = ctx.get("clear_bound_ids")
    if not isinstance(ids, list) or not ids:
        return None
    return {str(i) for i in ids}


def _is_pronoun_only_target(text: Optional[str]) -> bool:
    words = [w.strip(".,!?;:\"'“”‘’") for w in (text or "").lower().split()]
    words = [w for w in words if w]
    return (
        bool(words)
        and all(w in _PRONOUN_TARGET_WORDS for w in words)
        and any(w in _PRONOUN_TARGET_HEADS for w in words)
    )


def _pronoun_only_router_target(token: Optional[str]) -> bool:
    """Whether one router target names only a pronoun, as the resolver would read the
    token: outer quotes off, then a ``name:`` prefix off (issue 2951, Arch's review).
    Before, only the resolver took the quotes off, so ``"name:it"`` got past the guard
    on complete and on delete and was then matched by its letters."""
    text = (token or "").strip().strip("\"'“”‘’").strip()
    if text.lower().startswith("name:"):
        text = text[5:]
    return _is_pronoun_only_target(text)


def _requested_count(tokens: List[str]) -> int:
    """How many items the router's tokens ask for, before any resolution
    (issue 2046: the 2019 cap sentence is said when more than one was
    asked). A range counts its span; "all" counts as more than one; every
    other token counts one. Reuses the resolver's own token patterns."""
    total = 0
    for raw in tokens:
        tok = raw.strip().strip("\"'“”‘’").strip()
        if not tok:
            continue
        m = _RANGE_TOKEN_RE.match(tok)
        if m:
            total += abs(int(m.group(2)) - int(m.group(1))) + 1
        elif tok.lower() == "all":
            total += 2
        else:
            total += 1
    return total


def _collapse_titles(texts: List[str]) -> List[Tuple[str, int]]:
    """Duplicate titles collapse with a count, order of first appearance kept
    (CXO: two identical quoted titles read as a rendering bug)."""
    out: List[Tuple[str, int]] = []
    index: dict = {}
    for t in texts:
        if t in index:
            out[index[t]] = (t, out[index[t]][1] + 1)
        else:
            index[t] = len(out)
            out.append((t, 1))
    return out


def _title_phrase(texts: List[str], notes: Optional[dict] = None) -> str:
    """``notes`` (#2219 Gap A): a title's own note, e.g. "1 of 3" for one copy of a
    grouped line, said in place of the collapsed count.

    Issue 2886: each title goes through ``markdown_literal``, so a title holding
    Markdown reads as typed in the sentence form, as it does in the list form."""
    notes = notes or {}
    parts = [
        f'"{markdown_literal(t)}"'
        + (f" ({notes[t]})" if t in notes else f" ({c} items)" if c > 1 else "")
        for t, c in _collapse_titles(texts)
    ]
    if len(parts) <= 1:
        return parts[0] if parts else ""
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def _leaving_line(left: List[str]) -> str:
    """CXO: titles when 3 or fewer are left, a count above that, nothing when none."""
    if not left:
        return ""
    if len(left) <= 3:
        return f"Leaving {_title_phrase(left)} as is."
    return f"Leaving the other {len(left)} as is."


def _confirm_question(
    verb: str,
    targets: List[str],
    left: List[str],
    *,
    one_item_template: Optional[str] = None,
    noun_kind: str = "todo",
    notes: Optional[dict] = None,
) -> str:
    """Shared body of the enumerating #1190 confirm: count first, titles
    verbatim in the user's order, duplicates collapsed; bullets instead of a
    sentence above 5 targets. ``verb`` is the imperative ("Complete" /
    "Delete"). ``one_item_template`` (delete's DESTRUCTIVE always-confirm
    rule, #1943 follow-on) renders a SINGLE target as its own sentence
    ("Delete the reminder \"X\"?") instead of "{Verb} 1 reminder: \"X\"?" —
    complete_todo never calls this path with one target (a single resolved
    item completes directly, no confirm), so this branch is additive and
    does not change complete_todo's pinned strings."""
    n = len(targets)
    # #2219 (CXO): the noun the person used ("Complete the PR review todo" says to-do),
    # through the one rule every confirm uses (reminder_copy.copy_noun).
    noun = noun_word(noun_kind) if n == 1 else noun_plural(noun_kind)
    leaving = _leaving_line(left)
    if n == 1 and one_item_template is not None:
        q = one_item_template.format(title=markdown_literal(targets[0]))
        if leaving:
            q += f" {leaving}"
        return q + " (yes/no)"
    if n > SENTENCE_MAX_TITLES:
        notes = notes or {}
        collapsed = _collapse_titles(targets)
        # Issue 2885: the list through the one helper; the leaving clause and the
        # answer words share a closing paragraph, as they share the sentence below.
        return listed(
            f"{verb} {n} {noun}?",
            [t for t, _ in collapsed],
            [f"{leaving} (yes/no)" if leaving else "(yes/no)"],
            suffixes=[
                f" ({notes[t]})" if t in notes else f" ({c} items)" if c > 1 else ""
                for t, c in collapsed
            ],
        )
    q = f"{verb} {n} {noun}: {_title_phrase(targets, notes)}?"
    if leaving:
        q += f" {leaving}"
    return q + " (yes/no)"


def _batch_confirm_question(
    targets: List[str], left: List[str], noun: str = "todo", notes: Optional[dict] = None
) -> str:
    """CXO string 1: count first, titles verbatim in the user's order,
    duplicates collapsed; bullets instead of a sentence above 5 targets.
    ``notes``: #2219 Gap A's "1 of 3" for one copy of a grouped line."""
    return _confirm_question("Complete", targets, left, noun_kind=noun, notes=notes)


def _grouped_copy_notes(picked: List[Todo], lines: List[List[Todo]]) -> dict:
    """#2219 Gap A (CXO 11-06 08:3x): a batch that binds ONE copy of a grouped line
    names it ``review prs (1 of 3)``, so the person who saw ``(×3)`` doesn't read it
    as all three. Title → note, for each picked row whose shown line has copies."""
    notes: dict = {}
    for line in lines:
        if len(line) < 2:
            continue
        ids = {t.id for t in line}
        hit = sum(1 for t in picked if t.id in ids)
        if hit:
            notes[line[0].text] = f"{hit} of {len(line)}"
    return notes


def _grouped_line_of(row: Todo, lines: List[List[Todo]]) -> Optional[List[Todo]]:
    """The shown line holding ``row`` when that line has more than one copy."""
    for line in lines:
        if len(line) > 1 and any(t.id == row.id for t in line):
            return line
    return None


def shared_title_day(row: Any, rows: Any, line_ids: Any = None) -> Any:
    """Issue 2794: ``row``'s due day when the title alone does not say which line is
    meant: ``row`` is dated and another open row in ``rows`` has the same title on a
    different line (another date, or none). None otherwise. ``line_ids``: the ids of
    the line asked about, never counted as "another line" (a line recorded before
    2794 may hold copies with different dates)."""
    from services.consciousness.todo_consciousness import due_day

    day = due_day(row, site="shared_title_due")
    if day is None or not another_line_shares_title(row, rows, line_ids):
        return None
    return day


def another_line_shares_title(row: Any, rows: Any, line_ids: Any = None) -> bool:
    """Issue 2794: another row in ``rows`` has ``row``'s title on a different list line
    (another due day, or one dated and one not). ``line_ids`` are the ids of the line
    asked about, never counted as another line."""
    from services.consciousness.todo_consciousness import due_day

    day = due_day(row, site="shared_title_due")
    title = getattr(row, "text", None)
    own = {str(i) for i in line_ids or []}
    return any(
        getattr(t, "text", None) == title
        and str(getattr(t, "id", "")) not in own
        and due_day(t, site="shared_title_due") != day
        for t in rows or []
    )


def shared_title_line_tag(row: Any, rows: Any, line_ids: Any = None) -> str:
    """Issue 2794 (CXO 2026-12-24, 01MAMYHAPA): the words in the parenthesis that name
    ONE line of a title several lines share: ``due Dec 26`` for a dated line (the date,
    never the word "overdue"), ``no due date`` for the undated one. Empty when no other
    line shares the title: the sentence then stays as it was."""
    from services.consciousness.todo_consciousness import due_day
    from services.intent_service.reminder_copy import due_short

    if not another_line_shares_title(row, rows, line_ids):
        return ""
    day = due_day(row, site="shared_title_due")
    return f"due {due_short(day)}" if day is not None else "no due date"


def shared_title_due(row: Any, rows: Any, line_ids: Any = None) -> str:
    """Issue 2794 (CXO 2026-12-24, 01MAMTR5S9): the date words a GROUPED confirm and its
    result say when another line shares the title (:func:`shared_title_day`): ``Dec
    19``, with the year when it is not the person's current year (``due_short``).
    Empty otherwise: the words then stay as they were."""
    from services.intent_service.reminder_copy import due_short

    day = shared_title_day(row, rows, line_ids)
    return due_short(day) if day is not None else ""


def shared_title_one_row_due(row: Any, rows: Any) -> str:
    """Issue 2794: the date words of the ONE-row confirm, in issue 2735's form 3 words
    (``Delete the to-do "call mom" (due Dec 19)? (yes/no)``), when another line shares
    the row's title. The same sentence "the overdue one" reaches, so the row reads the
    same however the person named it."""
    from services.intent_service.reminder_copy import due_short

    day = shared_title_day(row, rows, [getattr(row, "id", "")])
    return due_short(day) if day is not None else ""


#: Issue 2821: the words for the undated line of a title a dated line shares (the same
#: words :func:`shared_title_line_tag` gives a complete).
NO_DUE_DATE_TAG = "no due date"


def shared_title_one_row_undated_tag(row: Any, rows: Any) -> str:
    """Issue 2821 (CXO 2026-12-25, 01MAPRB4PR52CB0QW3HRESARGV): ``no due date`` when
    ``row`` is an undated ONE-row line and a dated line shares its title, so the delete
    question and its result can say which one. Empty otherwise. Two undated rows of one
    title are one grouped line and never reach this."""
    tag = shared_title_line_tag(row, rows, [getattr(row, "id", "")])
    return tag if tag == NO_DUE_DATE_TAG else ""


def one_row_delete_decline_line(title: str, noun: str, due: str) -> str:
    """Issue 2821 (CXO 2026-12-25, 01MAPSVTQ7EDKY2B8D8G6QERVB), verbatim: ``Okay — I
    won't delete the to-do "quill the ferret" (due Dec 28). Nothing has been changed.``
    The "no" to a ONE-row question that named its line (another line shares the title):
    it names the line the same way, so the person knows which one they declined.
    ``due`` is the question's date words, or :data:`NO_DUE_DATE_TAG`."""
    from services.intent_service.reminder_copy import noun_word

    words = due if due == NO_DUE_DATE_TAG else f"due {due}"
    return f'Okay — I won\'t delete the {noun_word(noun)} "{markdown_literal(title)}" ({words}). Nothing has been changed.'


def delete_no_place_to_ask_line(title: str, noun: str = "todo", tag: str = "") -> str:
    """Issue 2858 (CXO, mail 01MAYRK6ZTV5CPE2RMYB52S06T), verbatim: ``I found the to-do
    "{title}", but I can't ask you to confirm here, so I haven't deleted it. Nothing has
    been deleted.`` Said when one row is picked for delete and there is nowhere to hold
    the confirm. ``tag`` is the date words the confirm would show ("due Dec 19",
    "no due date"), in brackets after the title; empty when the confirm shows none."""
    shown = f' "{markdown_literal(title)}" ({tag})' if tag else f' "{markdown_literal(title)}"'
    return (
        f"I found the {noun_word(noun)}{shown}, but I can't ask you to confirm here, "
        "so I haven't deleted it. Nothing has been deleted."
    )


def grouped_delete_confirm_question(
    title: str, copies: int, noun: str = "todo", due: str = ""
) -> str:
    """CXO 11-06 08:3x, verbatim: ``Delete one of your 3 "review prs" todos? (yes/no)``.
    The one-copy delete of a grouped line under xian's #2019 cap. Issue 2794 (CXO):
    ``due`` (:func:`shared_title_due`) when another line shares the title:
    ``Delete one of your 2 "call mom" to-dos (due Dec 19)? (yes/no)``."""
    dated = f" (due {due})" if due else ""
    return f'Delete one of your {copies} "{markdown_literal(title)}" {noun_plural(noun)}{dated}? (yes/no)'


def one_copy_deleted_from_dated_line(title: str, due: str, title_left: int, noun: str) -> str:
    """Issue 2794 (CXO 2026-12-24, 01MAMTR5S9), verbatim: ``Deleted one "call mom" (due
    Dec 19). 3 "call mom" to-dos are left.`` / ``1 "call mom" to-do is left.`` The
    number counts the TITLE, the thing the person named, never the line."""
    from services.intent_service.reminder_copy import noun_word

    if title_left == 1:
        return f'Deleted one "{markdown_literal(title)}" (due {due}). 1 "{markdown_literal(title)}" {noun_word(noun)} is left.'
    return f'Deleted one "{markdown_literal(title)}" (due {due}). {title_left} "{markdown_literal(title)}" {noun_plural(noun)} are left.'


def one_row_deleted_from_shared_title(title: str, due: str, title_left: int, noun: str) -> str:
    """Issue 2821 (CXO 2026-12-24, 01MANB33XJ), verbatim: ``Deleted the to-do "quill the
    ferret" (due Dec 24). 1 "quill the ferret" to-do is left.`` The result of deleting a
    ONE-row line whose title another line shares: it says the date the question said and
    how many of that title are still open. ``due`` is the question's date words, or
    :data:`NO_DUE_DATE_TAG` for the undated line (CXO 01MAPRB4PR52CB0QW3HRESARGV):
    ``Deleted the to-do "quill the ferret" (no due date). 1 "quill the ferret" to-do is
    left.``"""
    from services.intent_service.reminder_copy import noun_word

    left = (
        f'1 "{markdown_literal(title)}" {noun_word(noun)} is left.'
        if title_left == 1
        else f'{title_left} "{markdown_literal(title)}" {noun_plural(noun)} are left.'
    )
    words = due if due == NO_DUE_DATE_TAG else f"due {due}"
    return f'Deleted the {noun_word(noun)} "{markdown_literal(title)}" ({words}). {left}'


def completed_line_naming_its_line(todo: Any, tag: str) -> str:
    """Issue 2821 (CXO 2026-12-24, 01MANB33XJ), verbatim: ``Nice - I've marked 'mend the
    glimmer' (no due date) as done. Good progress!`` The ordinary completed line with
    the line's tag (:func:`shared_title_line_tag`) after the title, when another open
    line shares the title. No tag: the line as it was."""
    line = format_todo_completed_conscious(todo)
    # Both sides are rendered text: the line is written with the title escaped, so the
    # fragment looked for is escaped the same way. Do not change one side alone.
    quoted = f"'{markdown_literal(todo.text)}'"
    if not tag or line.count(quoted) != 1:
        return line
    return line.replace(quoted, f"{quoted} ({tag})")


def grouped_delete_decline_line(title: str, copies: int, noun: str = "todo", due: str = "") -> str:
    """Issue 2761 (CXO's words, 2026-12-21): the "no" to the question above. It was
    asked about one of several copies, so the decline names the group and its count;
    before, it said ``the to-do "call mom"`` as if there were one. Issue 2794 (CXO
    2026-12-24, 01MAMYHAPA): ``due`` as in the question, when another line shares the
    title: ``… any of your 2 "call mom" to-dos (due Dec 19). Nothing has been changed.``"""
    dated = f" (due {due})" if due else ""
    return (
        f'Okay — I won\'t delete any of your {copies} "{markdown_literal(title)}" {noun_plural(noun)}{dated}. '
        "Nothing has been changed."
    )


def one_copy_result(verb: str, title: str, left: int, due: str = "") -> str:
    """CXO 11-06 08:3x, verbatim: ``Deleted one "review prs". 2 are left on your
    list.`` / ``Marked one "review prs" as done. 2 are still open.`` ``left`` is the
    copies remaining, carried by the armed record. One left reads "1 is".

    Issue 2743 (CXO): ``due`` is the completed copy's date in the page form, given when
    the person chose the copy by date: ``Marked one "x" (due Dec 17) as done. 1 is
    still open.``"""
    be = "is" if left == 1 else "are"
    if verb == "delete":
        return f'Deleted one "{markdown_literal(title)}". {left} {be} left on your list.'
    dated = f" (due {due})" if due else ""
    return f'Marked one "{markdown_literal(title)}"{dated} as done. {left} {be} still open.'


def _delete_confirm_question(targets: List[str], left: List[str], noun: str = "todo") -> str:
    """CXO string D1/D2/D3 (clear-family build plan piece 1, 2026-10-07):
    delete_todo's DESTRUCTIVE counterpart of ``_batch_confirm_question`` —
    delete ALWAYS confirms, even a single resolved target, so the n==1 case
    (never reached by complete_todo) renders its own sentence. Issue 2046:
    that sentence is ``reminder_copy.delete_confirm_question``, the ONE
    one-item confirm every delete leg says; ``noun`` is the user's
    ("reminder" unless they said "to-do")."""
    if len(targets) == 1:
        return delete_confirm_question(targets[0], noun, _leaving_line(left))
    return _confirm_question("Delete", targets, left, noun_kind=noun)


def _mutation_summary(
    verb_past: str,
    header_suffix: str,
    none_header: str,
    fail_verb: str,
    fail_suffix: str,
    done: List[str],
    failed: List[Tuple[str, str]],
    left: List[str],
    noun: str = "todo",
) -> str:
    """Shared body of the post-"yes" summary (CXO string 3 and its delete
    counterpart, D4): the count and bullets report only what actually
    happened; a target that was gone by the time "yes" landed is named
    separately with its own reason; the summary never restates the confirm."""
    n = len(done)
    word = noun_word(noun)
    lead = f"{verb_past} {n} {word}{'s' if n != 1 else ''}{header_suffix}:" if n else none_header
    collapsed = _collapse_titles(done)
    after = [
        f"Couldn't {fail_verb} \"{markdown_literal(text)}\"{fail_suffix} — it's {why}."
        for text, why in failed
    ]
    if left:
        after.append(f"Left {_title_phrase(left)} as is.")
    if not collapsed:
        # Nothing was done, so there is no list: the header and its reasons stay
        # joined line by line, as before issue 2885 (unchanged words and layout).
        return "\n".join([lead] + after)
    # Issue 2885: the list through the one helper, each closing line its own paragraph.
    return listed(
        lead,
        [t for t, _ in collapsed],
        after,
        suffixes=[f" ({c} items)" if c > 1 else "" for _, c in collapsed],
    )


def _batch_summary(done: List[str], failed: List[Tuple[str, str]], left: List[str]) -> str:
    """CXO string 3: the count and bullets report only what actually
    completed; a target that was gone by the time "yes" landed is named
    separately; the summary never restates the confirm."""
    return _mutation_summary(
        "Marked", " done", "Marked nothing done:", "mark", " done", done, failed, left
    )


def _delete_summary(
    done: List[str], failed: List[Tuple[str, str]], left: List[str], noun: str = "todo"
) -> str:
    """CXO string D4 (clear-family build plan piece 1): delete_todo's
    counterpart of ``_batch_summary`` — "Deleted" rather than "Marked …
    done", and a missing id reports "already gone" (delete's own ``why``,
    parallel to complete's "no longer there"). Issue 2046: the one result
    line every delete leg says after a yes, in the user's noun."""
    if len(done) == 1 and not failed and not left:
        # Issue 2521 (CXO 2026-12-04): one item, plainly deleted, says the confirm's own
        # noun and title back. Every other shape keeps the count-and-bullets summary.
        from services.intent_service.reminder_copy import one_item_deleted_line

        return one_item_deleted_line(done[0], noun)
    return _mutation_summary(
        "Deleted", "", "Deleted nothing:", "delete", "", done, failed, left, noun
    )


def _delete_decline_message(targets: List[str]) -> str:
    """CXO string D5/D6: the Okay-family decline for a delete confirm —
    names the one title when there's exactly one target, else the count."""
    n = len(targets)
    if n == 1:
        return f'Okay — I won\'t delete "{markdown_literal(targets[0])}". Nothing has been changed.'
    return f"Okay — I won't delete those {n}. Nothing has been changed."


def _in_quoted_span(text: str, pos: int) -> bool:
    """Is ``pos`` inside one of ``text``'s quoted spans?"""
    return any(m.start() <= pos < m.end() for m in _QUOTE_SPAN_RE.finditer(text))


def _split_completion_clause(message: str) -> Tuple[str, Optional[str]]:
    """Split ``message`` at the first UNQUOTED clause-joiner boundary.

    Returns (head, tail) — ``tail`` is the trailing no-op clause text (never
    acted on, only acknowledged), or None when no boundary is found. A
    boundary inside a quoted/named title is skipped (#1914): the title
    keeps any "and" it contains.
    """
    for m in _CLAUSE_JOINER_RE.finditer(message):
        if _in_quoted_span(message, m.start()):
            continue
        head = message[: m.start()].rstrip()
        tail = message[m.end() :].strip()
        if head and tail:
            return head, tail
    return message, None


# --- #1648: the reminder time-clarify carrier -------------------------------
#
# Instance 2 of the #1648 fabrication incident: handle_create_reminder's
# honest time-clarify ask ("When should I remind you?") returned a bare
# question with NOTHING armed — so the answer turn ("at 3pm") had nothing to
# bind to, traversed the whole routing chain as an orphan, and landed on the
# floor, which roleplayed the save ("Reminder set for 3pm today", no 📅
# line, no row). The fix is the #1190/#846 deferred-action carrier shape the
# drafted-issue flow uses: the clarify ask ARMS a pending offer (kind
# ``reminder_time_question``) binding the task text; the next turn's time
# answer is consumed at the offer seam — before any classification surface —
# and the REAL save runs (the 📅 confirmation is composed from the actual
# row write, never improvised). A turn that answers with no parseable time
# RE-ASKS honestly and RE-ARMS; a full reminder restatement or an unrelated
# command abandons via the pop and routes normally, per the carrier's rules.

REMINDER_TIME_QUESTION_KIND = "reminder_time_question"

# Generic-accept landing (a bare "yes" doesn't answer "when?") — registered
# action_triggered=False in workflow_entries, the #1605 clarify precedent.
CLARIFY_REMINDER_TIME_WORKFLOW = "clarify_reminder_time"

# A full reminder restatement ("remind me to X at 3pm") carries its own task
# AND time — it must route normally (the pre-classifier claims it
# deterministically) so the full handler re-extracts both, rather than this
# seam saving the OLD task text under the new time. Mirrors
# PreClassifier.REMINDER_PATTERNS.
_REMINDER_RESTATEMENT_RE = re.compile(
    r"\b(?:remind\s+me\s+(?:to|about)\b|set\s+(?:a\s+)?reminder\b|"
    r"create\s+(?:a\s+)?reminder\b|don'?t\s+let\s+me\s+forget\b|"
    r"need\s+to\s+remember\s+to\b)",
    re.IGNORECASE,
)

_TIME_SIGNAL_RE = None  # compiled lazily — needs TodoIntentHandlers._TIME_EXPR


# Issue 2770: the operations that ARE an answer to "When should I remind you?".
_TIME_ANSWER_OPERATIONS = frozenset({"create_reminder"})


def _time_question_summary(pending_offer: dict) -> Optional[str]:
    """Issue 2770 (Arch's design note, mail 01MADT4QVS8ZY5ZP8YNGT1NSPK): the one
    code-held line that tells the router a reminder is waiting for its time, built
    from the armed record's own summary (``set a reminder for "<task>"``). Without
    it the router read "set it for 3pm" and "list my meetings at 3pm" alike as
    fragments with nothing open, and answered CLARIFY for both. Data, with no
    instruction around it. None when the record holds no summary: the consult is
    then stateless, as before."""
    payload = (pending_offer or {}).get("pending_action") or {}
    summary = payload.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        return None
    return f"{summary.strip()}; waiting for the time"


# Issue 2770, the end state (Arch's rulings, mail 01MAF8FGDG8N5V6GFTTGMZTYAP): what the
# router's reading of a command-shaped message with a time word means for the pending
# reminder.
TIME_READ_SAVE = "save"
TIME_READ_RELEASE = "release"
TIME_READ_REASK = "reask"

# The detail sentence of the re-ask said when the reading was not a positive one. CXO's
# words (mail 01MAF8SACAXHM8QV9GXFR59XBS): the same sentence for every such reading,
# never a time label or a parsed time (nothing was converted), inside the existing
# ``_time_reask`` frame with its tail unchanged (issue 2779 carries the tail). The task
# is shown as the person wrote it, cut at ``TIME_UNSURE_TASK_CHARS`` then "…".
TIME_UNSURE_DETAIL = "I wasn't sure that was the time for it."
TIME_UNSURE_TASK_CHARS = 60


async def _read_command_shaped_time_answer(
    text: str,
    session_id: Optional[str],
    principal,
    intent_service,
    pending_offer_summary: Optional[str] = None,
) -> str:
    """Issue 2770 (Arch's rule, mail 01MADPM2PCF7E1JRC87DW1GKG0; the end state, mail
    01MAF8FGDG8N5V6GFTTGMZTYAP). Called only for a message that carries a time word AND
    is command-shaped. Asks the shared armed-turn consult, shown the one line that says
    a reminder is waiting for its time, what the message is:

    - ``create_reminder`` at or above the threshold: ``TIME_READ_SAVE``. The one
      positive reading that the message answers the question ("set it for 3pm").
    - any other operation at or above the threshold, read or write:
      ``TIME_READ_RELEASE``. Nothing is saved and the message is routed normally,
      where a write meets its own confirm.
    - everything else (``none``, ``clarify``, any operation under the threshold,
      ``create_reminder`` included, a refusal, an error): ``TIME_READ_REASK``. Nothing
      is saved and the time question is asked again, armed. Until this rule those
      readings fell through to a save, which is a write on uncertain meaning (measured
      2026-12-22: ``create a to-do for tomorrow`` read ``create_todo`` at 0.75 and the
      reminder was saved 6 of 6).

    A released turn is marked so the reply says the reminder was not saved (CXO's
    line), and marked for the live consult only when the operation is a registered
    READ. A message that is not command-shaped never reaches this function, so the
    ordinary answer costs no router call and binds on the parse."""
    from services.intent_service.armed_turn_consult import (
        ArmedReplyOutcome,
        classify_armed_reply,
    )
    from services.intent_service.released_question import (
        note_read_claimed,
        note_reminder_not_saved,
    )

    consult = await classify_armed_reply(
        text,
        principal,
        session_id=session_id,
        intent_service=intent_service,
        answering_operations=_TIME_ANSWER_OPERATIONS,
        pending_offer_summary=pending_offer_summary,
    )
    if consult.outcome is ArmedReplyOutcome.RELEASE:
        logger.info(
            "reminder_time_question_other_operation_released",
            session_id=session_id,
            claimed_action=consult.operation,
            confidence=consult.confidence,
        )
        note_reminder_not_saved()
        note_read_claimed(consult.operation)
        return TIME_READ_RELEASE
    if consult.outcome is ArmedReplyOutcome.BIND and consult.operation in _TIME_ANSWER_OPERATIONS:
        return TIME_READ_SAVE
    logger.info(
        "reminder_time_question_reading_not_positive",
        session_id=session_id,
        consult_outcome=consult.outcome.value,
        reason=consult.reason,
    )
    return TIME_READ_REASK


def _has_time_signal(message: str) -> bool:
    """Does the turn carry any time expression parse_reminder_time could
    bind? Uses the class's _TIME_EXPR (kept mirrored with the parser) plus
    the bare day words the parser handles honestly ("today" → ask-shaped
    when unbindable, never a silent default). Without this gate, an
    arbitrary answer would fall into the parser's tomorrow-morning DEFAULT
    and save a time the user never said (#1490's silent-default class)."""
    global _TIME_SIGNAL_RE
    if _TIME_SIGNAL_RE is None:
        _TIME_SIGNAL_RE = re.compile(
            rf"(?:{TodoIntentHandlers._TIME_EXPR})|\btoday\b|\btonight\b",
            re.IGNORECASE,
        )
    return bool(_TIME_SIGNAL_RE.search(message))


def _strip_trailing_time_expressions(text: str) -> str:
    """Shed trailing punctuation and time expressions so the saved todo text
    is clean ("buy milk at 3pm tomorrow." → "buy milk"). Loop until stable:
    the tail sheds ".", then "at 3pm", then "tomorrow" (#1490). Factored
    from _extract_reminder_text so the #1654 task-answer seam and the
    primary extraction share one strip."""
    while text:
        stripped = text.rstrip(".,!?;: ").strip()
        stripped = re.sub(
            rf"\s+{TodoIntentHandlers._TIME_EXPR}\s*$",
            "",
            stripped,
            flags=re.IGNORECASE,
        ).strip()
        if stripped == text:
            break
        text = stripped
    return text


_PURE_TIME_RE = None  # compiled lazily — needs TodoIntentHandlers._TIME_EXPR


def _is_pure_time_expression(text: str) -> bool:
    """Is the WHOLE text just time expressions ("at 3pm", "tomorrow at 9")?
    #1654: a pure-time answer to the TASK question means the task is still
    missing — it must re-ask, never save the time expression AS the task.
    (The trailing strip can't catch it: a time at the very start of the
    string has no preceding whitespace for the tail regex to anchor on.)"""
    global _PURE_TIME_RE
    if _PURE_TIME_RE is None:
        unit = rf"(?:{TodoIntentHandlers._TIME_EXPR}|today|tonight)"
        _PURE_TIME_RE = re.compile(rf"\s*{unit}(?:[\s,]+{unit})*[\s.!?]*", re.IGNORECASE)
    return bool(_PURE_TIME_RE.fullmatch(text))


def _format_reminder_when(when, user_tz=None) -> str:
    """#1572: the ONE reminder clock-face renderer (save confirmation + list).

    With a stored user tz: the USER'S wall clock, labeled with the zone
    abbreviation ("Saturday, August 29 at 4:00 PM PDT"). Without one: the
    pre-#1572 face labeled "UTC", unchanged (fail-safe; never an unlabeled
    face — #1535/#1589's rule)."""
    from services.utils.user_timezone import resolve_zone

    zone = resolve_zone(user_tz)
    if zone is not None:
        local = when.astimezone(zone)
        # %Z can render empty for some zones; the IANA name is the honest
        # fallback label ("America/Los_Angeles" beats an unlabeled face).
        label = local.strftime("%Z") or user_tz
        return local.strftime("%A, %B %-d at %-I:%M %p ") + label
    return when.strftime("%A, %B %-d at %-I:%M %p UTC")


def _reminder_saved_message(text: str, reminder_dt, time_label: str, user_tz=None) -> str:
    """The one true save confirmation (📅 line included) — composed only
    beside an actual row write. Factored from handle_create_reminder so the
    #1648 time-answer seam and the primary path share one copy source."""
    time_display = time_label
    if reminder_dt:
        # PM live 2026-08-15: this rendered a UTC instant with no label
        # ("Saturday at 11:42 PM" for a 4:42 PM PT save) — the #1542/#1589
        # unlabeled-clock-face shape. #1572: with a stored user tz the face
        # is now the user's clock, labeled; without one it stays UTC and
        # SAYS so (the reminders list uses the same renderer).
        time_display = _format_reminder_when(reminder_dt, user_tz)

    # #1562: labels from the bare-clock branch start with "at" ("at 5pm") —
    # strip a LEADING "at" so the copy never reads "(scheduled for at 5pm)".
    # Same doublet family as #1490's "tomorrow at at 3pm".
    schedule_label = re.sub(r"^at\s+", "", time_label)

    # Issue #1096 slice 2 (Pattern-073 discipline): verification-bounded
    # phrasing — surfaced "in conversation", the mechanism we actually have.
    # #1569: reminders ARE todos in storage (unified model, PM-ratified) —
    # the closing sentence TEACHES that relationship.
    return (
        f"Reminder saved: **{markdown_literal(text)}** "
        f"(scheduled for {schedule_label}).\n\n"
        f"📅 {time_display}\n\n"
        f"It lives with your to-dos (you'll see it on the To-dos page) "
        f"and I'll surface it in conversation once it's due."
    )


# --- #1654: the reminder task-clarify carrier -------------------------------
#
# #1648's class, one question earlier: handle_create_reminder's OTHER honest
# ask — the no-task clarify ("I didn't catch what you'd like to be reminded
# about", the one PM hit twice on 08-18 via the colon-form parse misses) —
# armed nothing, so its answer (a bare task phrase) orphaned into the routing
# chain. Same carrier treatment, task-question kind: the ask ARMS a pending
# offer holding the ORIGINAL message; the next turn's answer binds as the
# TASK. Then either the time is already known from the original message
# (rare — e.g. "remind me at 3pm", where a time parsed but the task didn't)
# and the REAL save runs, or the flow chains into the EXISTING #1648 time
# question. The colon-form PARSE miss itself stays #1606/corpus — this
# carrier only guarantees the ask, once fired, holds its answer.

REMINDER_TASK_QUESTION_KIND = "reminder_task_question"

# Generic-accept landing (a bare "yes" doesn't answer "what?") — registered
# action_triggered=False in workflow_entries (the #1605/#1648 clarify
# precedent).
CLARIFY_REMINDER_TASK_WORKFLOW = "clarify_reminder_task"

# #1665: ONE render of the time ask, shared by the primary time-clarify
# branch (#1648) and the #1654 chain arm — stored on the armed record
# verbatim, embedded in the reply, never re-rendered.
_TIME_ASK = "When should I remind you? " "(For example: 'at 3pm tomorrow' or 'in 2 hours'.)"


def build_reminder_task_offer(original_message: str, user_id, question=None) -> dict:
    """The #846 pending-offer record arming the task question (#1654).

    Carries the ORIGINAL message — strings only, so the payload snapshots
    cleanly — letting the answer turn recover a time the user already gave
    ("remind me at 3pm"); the time is re-parsed at answer time, never
    serialized. ``question`` (#1665): the ALREADY-RENDERED ask the caller
    returns this turn — stored verbatim, never re-rendered. An open
    question, NOT a yes/no (pinned outside the #1664 confirm-kind set)."""
    return {
        "workflow_type": CLARIFY_REMINDER_TASK_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": REMINDER_TASK_QUESTION_KIND,
            "action": "create_reminder",
            "original_message": original_message,
            "user_id": str(user_id) if user_id else None,
            "summary": "set a reminder",
        },
        "decline_message": ("Okay — I haven't set a reminder. Nothing was saved."),
    }


def build_reminder_time_offer(
    task_text: str, user_id, question=None, *, consent_owed: bool = False
) -> dict:
    """The #846 pending-offer record arming the time question (the generic
    deferred-action carrier shape documented in destructive_confirm.py).

    ``consent_owed`` (issue 2802, Arch 2026-12-23, the #2082 pattern): True only
    when the rail's consent gate held the reminder and asked for the time first
    (``write_confirm_words.create_reminder_write_ask``). The time answer then binds
    and asks the reminder's yes/no question; it never saves. The key is written
    only when True, so the direct road's record is the one it always was.

    ``question`` (#1665): the ALREADY-RENDERED "when?" ask the caller returns
    this turn — stored verbatim, never re-rendered, so the SessionSnapshot's
    pending_offer_question matches what the user saw. An open question, NOT
    a yes/no (pinned outside the #1664 confirm-kind set)."""
    offer: Dict[str, Any] = {
        "workflow_type": CLARIFY_REMINDER_TIME_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": REMINDER_TIME_QUESTION_KIND,
            "action": "create_reminder",
            "task_text": task_text,
            "user_id": str(user_id) if user_id else None,
            "summary": f'set a reminder for "{task_text}"',
        },
        "decline_message": ("Okay — I haven't set that reminder. Nothing was saved."),
    }
    if consent_owed:
        offer["pending_action"][REMINDER_TIME_CONSENT_OWED_KEY] = True
    return offer


# Issue 2802: the flag on a time question asked before consent (see
# build_reminder_time_offer), and the decline of the yes/no question that follows
# the time answer (CXO 2026-12-23, verbatim).
REMINDER_TIME_CONSENT_OWED_KEY = "consent_owed"
REMINDER_CONSENT_DECLINE = "Okay — I won't set that reminder. Nothing has been saved."


class TodoIntentHandlers:
    """
    Chat integration for todo operations.
    Wires natural language commands to TodoManagementService for persistence.
    """

    def __init__(self):
        """Initialize with TodoManagementService, wrapped so the person's day is set
        on a turn's first load of their rows (issue 2794)."""
        from services.intent_service.person_day_todos import PersonDayTodoService

        self.todo_service = PersonDayTodoService(TodoManagementService())

    async def get_due_reminders(self, user_id: UUID) -> Optional[List[str]]:
        """
        Issue #903: Get reminders that are due now or overdue.

        Returns a list of reminder text strings for surfacing at greeting time.
        Queries todos where reminder_date <= now and status != completed.

        Issue #1491: both sides of the due-ness comparison are normalized to
        aware-UTC (the #1429 standup guard shape). reminder_date comes back
        tz-aware from Postgres timestamptz but tz-naive from backends that
        drop tzinfo (e.g. SQLite in tests); the old naive `datetime.now()`
        against an aware row raised TypeError, which the swallow below turned
        into the None sentinel — so saved reminders never surfaced (live on
        v30, 2026-08-07). Naive rows are assumed UTC per ensure_utc().
        """
        from datetime import datetime, timezone

        from services.utils.datetime_utils import ensure_utc

        todo_count: Optional[int] = None
        reminders_considered = 0
        try:
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
            todo_count = len(todos)
            now = datetime.now(timezone.utc)
            due = []
            for todo in todos:
                reminder_date = getattr(todo, "reminder_date", None)
                if reminder_date is None or todo.completed:
                    continue
                reminders_considered += 1
                # #1491/#1429 guard: coerce the row aware-UTC before comparing.
                if ensure_utc(reminder_date) <= now:
                    due.append(todo.text)
            return due
        except Exception as e:  # silent-ok: logged at error w/ exc_info; None sentinel -> assembler flags source_failed instead of "no reminders due" (#1425)
            # #1491/#1423: error-level, never warning-swallow — this failure
            # hid the v30 TypeError for days because warnings don't surface.
            logger.error(
                "Failed to fetch due reminders (source failed)",
                error=str(e),
                todo_count=todo_count,
                reminders_considered=reminders_considered,
                exc_info=True,
            )
            return None

    async def _name_pools(
        self, user_id: Any, tokens: List[str], said: Optional[str] = None
    ) -> Tuple[List[Todo], str, List[Todo]]:
        """Issues 2822 and 2823 (Arch, mail 01MANGJX2ZA05ADBKABJWWNHE7): the rows a
        router-named complete, delete or clear ask reads. Returns ``(name_pool,
        pool_kind, named_in)``. ``named_in`` is every open to-do, and names are
        looked up there. ``name_pool`` is what ``all`` means and what a miss lists.

        Issue 2867 (CXO 2026-12-27, mail 01MAW1V761CZDYVQ0P6RC6E481): the due
        reminders are the pool when any are due and the ask says ``all`` (CXO
        2026-10-06: that is what ``all`` means) or names nothing (the clear ask's own
        list, unchanged). A position, a range or a name reads every open to-do, so a
        reply that lists the pool under "Here are your to-dos" lists the to-dos.
        Before, any due reminder made the due reminders the list a bare number got:
        one line shown of thirty, served on beta.

        Issue 2878 (Arch, mail 01MAWV8SDSARHQRSTNXRD29F51; CXO, mail
        01MAWVPGN19AAD7BBP1YRD0AF5): ``said`` is the noun the person said in the
        message that acts (``reminder_copy.said_noun``; never the kind of a list shown
        earlier). When it is ``"todo"``, ``all`` and an ask that names nothing read
        every open to-do too: "all my to-dos" is not the one reminder that is due.
        Complete, delete and clear pass the same value, so a clear ask's re-entry
        resolves the set it bound (issue 2785's check). This function takes the noun
        as a value and reads no text."""
        due = await self._due_reminder_todos(user_id)
        open_rows = list(
            await self.todo_service.list_todos(user_id=user_id, include_completed=False) or []
        )
        if due and _reads_the_due_reminders(tokens) and said != "todo":
            return due, "due reminders", open_rows
        return open_rows, "active todos", open_rows

    async def handle_complete_todo_targets(
        self,
        intent: Intent,
        session_id: Optional[str],
        user_id: UUID,
        offer_service: Any,
        principal: Optional[str],
    ) -> Optional[Tuple[str, bool]]:
        """Arch's (a), #1943: act on ROUTER-named targets. Returns
        ``(message, question_armed)`` when this path owns the turn, or
        ``None`` when the router named no targets (the legacy handler runs).

        Copy: CXO's ruling 2026-10-06 (five strings, verbatim). Scope rule
        (CXO): an ORDINAL or RANGE resolves ONLY against the list the user was
        last shown NUMBERED (``conversation_context.last_numbered_list``);
        with no numbered list shown, an ordinal is unresolved — the reply
        shows the active list numbered (which then grounds the next turn).
        "all" resolves against the due reminders when any, else the active
        to-dos; a name and the no-list reply read every open to-do (issues 2822
        and 2867). Nothing changes on an unresolved turn.

        - confirmed re-entry (the #1190 "yes" re-dispatches this intent with
          ``destructive_confirmed`` + the bound ids): complete exactly the
          bound rows (#1666) and report only what actually completed.
        - one resolved item, no carve-out: complete it (today's reply).
        - two or more, or any ``exclude``: arm the enumerating confirm —
          nothing changes this turn.
        """
        from services.intent_service.destructive_confirm import (
            CONFIRM_PENDING_ACTION_WORKFLOW,
            CONFIRMED_CONTEXT_KEY,
        )

        ctx = dict(intent.context or {})
        args = ctx.get("inversion_args") or {}
        targets = _router_target_tokens(args.get("targets")) if isinstance(args, dict) else []
        exclude = _router_target_tokens(args.get("exclude")) if isinstance(args, dict) else []
        if not targets and not ctx.get(BATCH_COMPLETE_IDS_KEY):
            return None

        # ── confirmed re-entry: complete exactly what the user confirmed ──
        if ctx.get(CONFIRMED_CONTEXT_KEY) and ctx.get(BATCH_COMPLETE_IDS_KEY):
            ids = list(ctx.get(BATCH_COMPLETE_IDS_KEY) or [])
            texts = list(ctx.get(BATCH_COMPLETE_TEXTS_KEY) or [])
            left = list(ctx.get(BATCH_COMPLETE_LEFT_KEY) or [])
            done_texts: List[str] = []
            failed: List[Tuple[str, str]] = []
            for tid, text in zip(ids, texts):
                try:
                    ok = await self.todo_service.complete_todo(todo_id=UUID(tid), user_id=user_id)
                except Exception as e:  # silent-ok: counted + reported per item (CXO: the summary reports only what completed)
                    logger.warning("batch_complete_item_failed", todo_id=tid, error=str(e))
                    ok = None
                if ok:
                    done_texts.append(text)
                else:
                    failed.append((text, "no longer there"))
            logger.info(
                "Todo batch completed via router targets",
                completed=len(done_texts),
                failed=len(failed),
                left=len(left),
                user_id=user_id,
            )
            summary = _batch_summary(done_texts, failed, left)
            if ctx.get(ONE_ITEM_CONFIRM_KEY) is True and len(done_texts) + len(failed) == 1:
                # The person said yes to the one-item confirm: CXO's one-item lines,
                # for the todo that was marked and for one that was gone by then.
                from services.intent_service.floor_write_ask import (
                    one_item_completed_line,
                    one_item_gone_line,
                )

                summary = (
                    one_item_completed_line(done_texts[0])
                    if done_texts
                    else one_item_gone_line(failed[0][0])
                )
            # Clear-family build plan piece 2 (2026-10-07): a mutation
            # re-entered via the clear_todos resolver (services.
            # intent_service.clear_todos) threads this marker through the
            # bound Intent's context — CXO ruling point 2's "then" clause:
            # the confirm itself arms with NO extra clause, but the
            # post-"yes" summary gets the variant-2 disclosure appended.
            # Additive only: absent for every non-clear_todos caller.
            if ctx.get("via_clear_verb"):
                from services.intent_service.clear_todos import _clear_disclosure_clause

                summary = f"{summary}\n\n{_clear_disclosure_clause()}"
            return summary, False

        # Issue 2864 change A (Arch, mail 01MATWJBW0AD6ECNGKARFNFRZG): the person's
        # message, or the one name the router lifted from it, is the overdue ask. It
        # describes a row and is never matched to a title. Not on a re-entry that
        # carries bound ids (a confirm's yes above, or a clear ask's set).
        if (
            targets
            and not exclude
            and not ctx.get(BATCH_COMPLETE_IDS_KEY)
            and _clear_bound_ids(ctx) is None
        ):
            overdue_reply = await self._overdue_reference_reply(
                intent, targets, session_id, user_id, offer_service, principal
            )
            if overdue_reply is not None:
                return overdue_reply

        # #2328: the router named only a pronoun ("them"). No title to look for:
        # the armed which-one pick, as the legacy handler gives it.
        if not exclude and targets and all(_pronoun_only_router_target(t) for t in targets):
            from services.intent_service.destructive_confirm import _shown_line_numbering

            _active = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
            if _active:
                return self._pronoun_target_pick(
                    list(_active),
                    _shown_line_numbering(session_id, principal or user_id, _active),
                    intent.original_message or ctx.get("original_message") or "",
                    session_id,
                    principal or user_id,
                    offer_service,
                )

        # ── candidate sets: what names/"all" index, and what ordinals may index ──
        # Issue 2822 (Arch 2026-12-24, mail 01MANGJX2ZA05ADBKABJWWNHE7): a NAME is looked
        # up among every open to-do, due or not. Before, any due reminder made the due
        # reminders the only rows a name could reach, so "mark sort the plinth as done"
        # was answered "couldn't find it in your due reminders" while it sat open.
        # ``all`` still means the due reminders when any are due (CXO 2026-10-06).
        # Issue 2867: a position or a range reads every open to-do as well, so the
        # no-list reply and a miss list the to-dos. Issue 2823: delete and the
        # clear ask choose by the same rule (``_name_pools``), so a re-entry from a
        # clear ask (issue 2785) resolves the set the ask bound.
        name_pool, pool_kind, named_in = await self._name_pools(
            user_id,
            list(targets) + list(exclude),
            said_noun(intent.original_message or ctx.get("original_message")),
        )
        if not name_pool:
            return (f"You have no {kind_words(pool_kind)} to mark done.", False)
        numbered = self._recall_numbered_list(session_id, principal or user_id)
        ordinal_pool, ordinal_kind, shown_lines = await self._ordinal_pool(
            numbered, name_pool, pool_kind, user_id, open_only=True
        )
        # #2219 Gap A (CXO 11-06 07:35): an ordinal on a grouped line asks one, or all.
        grouped = _grouped_line_target(targets, exclude, shown_lines)
        if grouped is not None and not grouped[0].completed:  # a done line has nothing to ask
            return self._ask_group_line(
                "complete",
                grouped,
                conversation_noun(
                    intent.original_message or ctx.get("original_message"),
                    numbered.kind if numbered is not None else None,
                ),
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                offer_service,
                principal,
                others=list(name_pool) + [t for ln in shown_lines for t in ln],
            )

        # #2315 (Lead 11-06; CXO 18:32/18:47/19:22): one NAMED target reads the
        # lines the person saw, as the legacy complete and the delete gate do.
        # Issue 2785: a re-entry from a clear ask carries the ids it bound and showed.
        # Its name token is code's, not a name the person said, so 2315's word-set
        # reading (which also takes a longer title holding the same words) is skipped,
        # and what resolves below must be exactly the bound set.
        clear_bound_ids = _clear_bound_ids(ctx)
        named_reply = (
            None
            if clear_bound_ids is not None
            else await self._named_complete_target_reply(
                targets,
                exclude,
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                user_id,
                offer_service,
                principal,
            )
        )
        if named_reply is not None:
            return named_reply

        loosely_bound: set = set()  # issue 2506: ids bound by a partial name or "all"
        picked, unresolved = resolve_router_targets(
            targets,
            name_pool,
            ordinal_candidates=ordinal_pool,
            loose=loosely_bound,
            # Issue 2513: a title the person's own words did not contain is loose.
            said=intent.original_message or ctx.get("original_message") or "",
            name_candidates=named_in,  # issue 2822
        )
        excluded, unresolved_ex = (
            resolve_router_targets(
                exclude, name_pool, ordinal_candidates=ordinal_pool, name_candidates=named_in
            )
            if exclude
            else ([], [])
        )
        unresolved += unresolved_ex
        if unresolved and numbered is None and any(_is_positional(t) for t in unresolved):
            # Issue 2046: positions with no numbered list shown — never "no
            # number 1"; show the list and bind it. Nothing changes.
            # #2318 (CXO 11-07): armed — a bare number now binds.
            return self._no_list_ordinal_pick(
                name_pool,
                conversation_noun(
                    intent.original_message or ctx.get("original_message"),
                    numbered.kind if numbered is not None else None,
                ),
                "complete",
                "",
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                principal or user_id,
                offer_service,
            )
        if unresolved and not picked and _is_positional(unresolved[0]):
            # Issue 2675 (CXO 01M9THPGW1, Arch 01M9THRC5W): a position that did not
            # resolve against the list shown gets the list as it stands, with its true
            # count, recorded as the session's numbered list and armed.
            return self._positional_miss_pick(
                unresolved[0],
                ordinal_pool,
                name_pool,
                conversation_noun(
                    intent.original_message or ctx.get("original_message"), numbered.kind
                ),
                "complete",
                "",
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                principal or user_id,
                offer_service,
            )
        if unresolved and picked and _is_positional(unresolved[0]):
            mixed = self._partly_resolved_reply(
                unresolved[0],
                ordinal_pool,
                name_pool,
                conversation_noun(
                    intent.original_message or ctx.get("original_message"),
                    numbered.kind if numbered is not None else None,
                ),
                session_id,
                principal or user_id,
            )
            if mixed is not None:
                return mixed, False
        if unresolved:
            # CXO string 4: nothing changes; name the list actually searched;
            # show it numbered (which grounds the next ordinal), cap 10.
            shown_still = filled_slots(ordinal_pool)  # issue 2675: no empty slots listed
            from_shown = bool(shown_still) and any(_is_positional(t) for t in unresolved)
            listing_pool = shown_still if from_shown else name_pool
            listing_kind = ordinal_kind if from_shown else pool_kind
            first = unresolved[0]
            if _is_positional(first):
                head = positional_miss_head(first, ordinal_pool, listing_kind, len(listing_pool))
            else:
                name = first[5:].strip() if first.lower().startswith("name:") else first
                # Issue 2822 (CXO, mail 01MANM5RETN6SMCCBMEMZF3PGJ): the miss names what
                # the person asked for, never a pool they did not say.
                head = f'I couldn\'t find a to-do called "{markdown_literal(name)}". You have:'
            lines = [head] + [
                f"{i + 1}. {markdown_literal(t.text)}" for i, t in enumerate(listing_pool[:10])
            ]
            if len(listing_pool) > 10:
                lines.append(overflow_line(len(listing_pool) - 10))
            if picked:
                # CXO 2026-10-06 (flaw 1): some targets DID resolve, but nothing holds
                # the rest of the ask — a one-item answer would complete ONE item and
                # silently drop the others. Promise only what the state holds (#1766).
                lines.append(paragraph_line(NOTHING_CHANGED_SAY_AGAIN))
            # CXO 2026-10-06 (flaw 2): "the numbered list last shown" is the rows ON
            # SCREEN — record only the capped slice, so ordinal 11 can never ground
            # against a row the user never saw.
            shown = listing_pool[:10]
            self._remember_numbered_list(
                session_id,
                principal or user_id,
                listing_kind,
                [t.id for t in shown],
                [t.text for t in shown],
            )
            if picked:
                return "\n".join(lines), False
            # #2318 (CXO 11-07): nothing was changed, so ask which one, armed over the
            # rows shown (blank line first: #2002).
            return self._armed_shown_rows_reply(
                "complete",
                lines,
                shown,
                listing_kind,
                intent,
                ctx,
                session_id,
                principal or user_id,
                offer_service,
            )

        ex_ids = {t.id for t in excluded}
        picked = [t for t in picked if t.id not in ex_ids]
        if clear_bound_ids is not None and {str(t.id) for t in picked} != clear_bound_ids:
            # Issue 2785: never wider or other than the set the person was shown.
            from services.intent_service.clear_todos import bound_set_changed_line

            logger.info(
                "complete_todo_clear_bound_set_changed",
                bound=len(clear_bound_ids),
                resolved=len(picked),
                session_id=session_id,
            )
            return (bound_set_changed_line(pool_kind), False)
        if not picked:
            return (nothing_left_sentence(exclude), False)
        left = [t.text for t in name_pool if t.id not in {p.id for p in picked}]

        # Issue 2506 (Arch's ruling R1, 2026-12-04): one resolved item completes
        # with no question only when it is FIRMLY bound: an exact title, or an
        # ordinal, range or ``last`` on a list the person was shown. One item bound
        # by a partial name or by ``all`` gets the confirm below, naming it. Code
        # decides permission here; it reads no words of the message.
        single_loose = len(picked) == 1 and not exclude and picked[0].id in loosely_bound
        if len(picked) == 1 and not exclude and not single_loose:
            if _todo_is_done(picked[0]):
                # Issue 2677 (CXO 01M9TQY0B9): it is already done; say so, change nothing.
                return already_done_line(picked[0].text), False
            completed = await self.todo_service.complete_todo(
                todo_id=UUID(picked[0].id), user_id=user_id
            )
            if completed:
                logger.info(
                    "Todo completed via router target", todo_id=str(picked[0].id), user_id=user_id
                )
                # Issue 2821: say which line it was when another open line shares the title.
                tag = shared_title_line_tag(picked[0], name_pool, [picked[0].id])
                return completed_line_naming_its_line(completed, tag), False
            return ("I couldn't complete that to-do. It might have been deleted.", False)

        # ── two or more, a carve-out, or one loosely bound item: the mutation
        #    boundary asks, enumerating ──
        if single_loose:
            # CXO 2026-12-04 (mails 01M90NSX0B, 01M90PF6W4): the one-item form, her
            # words of 11-06, verbatim; the title as stored, never the router's
            # fragment. The batch form ("Complete 1 todo: …") reads as a tally.
            from services.intent_service.floor_write_ask import complete_confirm_question

            question = complete_confirm_question(picked[0].text)
        else:
            question = _batch_confirm_question(
                [t.text for t in picked],
                left,
                conversation_noun(
                    intent.original_message or ctx.get("original_message"),
                    numbered.kind if numbered is not None else None,
                ),
                notes=_grouped_copy_notes(picked, shown_lines),
            )
        from services.intent_service.floor_write_ask import one_item_declined_line

        bound_ctx = {
            # The marker is set here or nowhere: a stale one never rides in from ``ctx``.
            **{k: v for k, v in ctx.items() if k != ONE_ITEM_CONFIRM_KEY},
            **({ONE_ITEM_CONFIRM_KEY: True} if single_loose else {}),
            BATCH_COMPLETE_IDS_KEY: [t.id for t in picked],
            BATCH_COMPLETE_TEXTS_KEY: [t.text for t in picked],
            BATCH_COMPLETE_LEFT_KEY: left,
        }
        bound = Intent(
            category=intent.category,
            action=intent.action,
            original_message=intent.original_message,
            confidence=intent.confidence,
            context=bound_ctx,
        )
        if offer_service is None or not session_id:
            # No way to bind the answer — never arm what nothing can pop.
            if single_loose:
                return (
                    # Issue 2858: CXO's words, the same as the tight match's line below.
                    f'I found "{markdown_literal(picked[0].text)}", but I can\'t ask you to confirm here, '
                    "so I haven't marked it done. Nothing has been changed.",
                    False,
                )
            return (
                "I can mark several at once, but I can't ask you to confirm here. "
                "Nothing has been changed. Try them one at a time: 'complete to-do 1'.",
                False,
            )
        offer_service.set_pending_offer(
            session_id,
            {
                "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
                "question": question,
                "pending_action": {
                    "kind": "todo_batch_complete",
                    "action": "complete_todo",
                    "intent": bound,
                    "summary": f"complete {len(picked)} items",
                },
                # CXO: the existing Okay-family decline, not a fourth phrasing.
                "decline_message": (
                    # CXO 2026-12-04 (mail 01M90PF6W4): the title as stored, verbatim.
                    # Issue 2868: one function for this line on every road.
                    one_item_declined_line(picked[0].text)
                    if single_loose
                    else "Okay — I won't mark those done. Nothing has been changed."
                ),
            },
            user_id=principal,
        )
        logger.info(
            "Todo batch confirm armed via router targets",
            picked=len(picked),
            left=len(left),
            session_id=session_id,
        )
        return question, True

    async def _overdue_reference_reply(
        self,
        intent: Intent,
        targets: List[str],
        session_id: Optional[str],
        user_id: UUID,
        offer_service: Any,
        principal: Optional[str],
        todos: Optional[List[Todo]] = None,
    ) -> Optional[Tuple[str, bool]]:
        """Issue 2864 change A: the turn's reply when a complete is the overdue ask
        (``overdue_reference.asks_for_overdue_row``), else ``None`` and the caller
        goes on as before. ``targets`` are the router's (``[]`` on the classifier's
        road). Returns ``(reply, armed)``; nothing is completed here. Exactly one
        overdue row gets the one-item confirm (:meth:`_ask_before_loose_complete`)."""
        from services.intent_service.overdue_reference import (
            asks_for_overdue_row,
            resolve_overdue_reference,
            router_name_targets,
        )

        message = intent.original_message or (intent.context or {}).get("original_message") or ""
        if not asks_for_overdue_row(message, router_name_targets(targets)):
            return None
        if todos is None:
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
        if not todos:
            return None  # the caller's own "no to-dos" line
        overdue = await resolve_overdue_reference(
            self, list(todos), message, session_id, user_id, principal or user_id, offer_service
        )
        if overdue.row is None:
            return overdue.reply or "", overdue.armed
        left = [t.text for t in todos if t.id != overdue.row.id]
        return self._ask_before_loose_complete(
            intent, overdue.row, left, session_id, offer_service, principal
        )

    def _ask_before_loose_complete(
        self,
        intent: Intent,
        todo: Todo,
        left: List[str],
        session_id: Optional[str],
        offer_service: Any,
        principal: Optional[str],
    ) -> Tuple[str, bool]:
        """Issue 2854: the one-item confirm of issue 2506, for the classifier's road.

        The same record the router road arms for one loosely bound row (CXO's words
        of 11-06 and 12-04, verbatim; the title as stored), so the yes and the no are
        answered by the same handler. Nothing is completed here. Returns
        ``(reply, armed)``."""
        from services.intent_service.destructive_confirm import (
            CONFIRM_PENDING_ACTION_WORKFLOW,
        )
        from services.intent_service.floor_write_ask import (
            complete_confirm_question,
            one_item_declined_line,
        )

        if offer_service is None or not session_id:
            return (
                f'I found "{markdown_literal(todo.text)}", but I can\'t ask you to confirm here, so I '
                "haven't marked it done. Nothing has been changed.",
                False,
            )
        question = complete_confirm_question(todo.text)
        ctx = dict(intent.context or {})
        bound = Intent(
            category=intent.category,
            action="complete_todo",
            original_message=intent.original_message,
            confidence=intent.confidence,
            context={
                **{k: v for k, v in ctx.items() if k != ONE_ITEM_CONFIRM_KEY},
                ONE_ITEM_CONFIRM_KEY: True,
                BATCH_COMPLETE_IDS_KEY: [todo.id],
                BATCH_COMPLETE_TEXTS_KEY: [todo.text],
                BATCH_COMPLETE_LEFT_KEY: left,
            },
        )
        offer_service.set_pending_offer(
            session_id,
            {
                "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
                "question": question,
                "pending_action": {
                    "kind": "todo_batch_complete",
                    "action": "complete_todo",
                    "intent": bound,
                    "summary": "complete 1 items",
                },
                "decline_message": one_item_declined_line(todo.text),
            },
            user_id=principal,
        )
        logger.info(
            "Todo one-item confirm armed on a loose match (2854)",
            todo_id=str(todo.id),
            session_id=session_id,
        )
        return question, True

    async def _named_complete_target_reply(
        self,
        targets: List[str],
        exclude: List[str],
        message: str,
        session_id: Optional[str],
        user_id: UUID,
        offer_service: Any,
        principal: Optional[str],
    ) -> Optional[Tuple[str, bool]]:
        """#2315: a router-named complete with ONE name target (no carve-out) names
        todos the way the legacy complete path does (Arch 11-06 17:52: every word
        the person named is in the title, the delete gate's #2169 rule):

        - after a grouped "show my todos": copies of ONE shown line are that line
          (the armed one-or-all question, as delete since 699891f8fe); several
          shown lines are the ARMED pick labelled by the shown numbers; no match
          is CXO's line (18:32), nothing armed;
        - with no list shown: several different todos are the ARMED pick 1..k
          (CXO 19:22).

        ``None`` (the resolver below runs unchanged) for anything else: ordinals,
        ranges, "all", several targets, a carve-out, or one row. With no list, one
        line of identical copies asks one-or-both too (CXO 21:05)."""
        if len(targets) != 1 or exclude or _is_positional(targets[0]):
            return None
        tok = targets[0].strip().strip("\"'“”‘’").strip()
        name = tok[5:].strip().strip("\"'“”‘’") if tok.lower().startswith("name:") else tok
        if not name or name.lower() == "all":
            return None
        from services.intent_service.delete_todo_pick import (
            VERB_COMPLETE,
            arm_named_line_pick,
            match_lines,
        )
        from services.intent_service.destructive_confirm import (
            _shown_line_numbering,
            named_line_no_match,
            named_line_pick_unarmable,
        )

        active = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
        matches = resolve_named_todo_target(name, active or [])
        if len(matches) > 1:
            named_words = _meaningful_words(name)
            matches = [t for t in matches if named_words <= _meaningful_words(t.text)]
        shown = _shown_line_numbering(session_id, principal or user_id, active or [])

        def _pick(lines: List[List[Todo]], labels: Optional[List[int]]) -> Tuple[str, bool]:
            question = arm_named_line_pick(
                VERB_COMPLETE,
                message,
                session_id,
                principal,
                user_id,
                lines,
                labels,
                offer_service,
            )
            if question is None:
                return named_line_pick_unarmable(len(lines), "complete"), False
            return question, True

        if shown:
            if not matches:
                return named_line_no_match(name), False
            line_of = {str(t.id): n for n, line in enumerate(shown, 1) for t in line}
            if all(str(t.id) in line_of for t in matches):
                hit = sorted({line_of[str(t.id)] for t in matches})
                if len(hit) > 1:
                    return _pick([shown[n - 1] for n in hit], hit)
                line = shown[hit[0] - 1]
                if len(line) > 1:
                    return self._ask_group_line(
                        "complete",
                        line,
                        conversation_noun(message, "todos"),
                        message,
                        session_id,
                        offer_service,
                        principal,
                        others=[t for ln in shown for t in ln],
                    )
                return None
        lines = match_lines(matches, active or [])
        if len(lines) > 1:
            return _pick(lines, None)
        if len(lines) == 1 and len(lines[0]) > 1:
            # CXO 11-06 21:05: identical copies with no list shown ask one-or-both on
            # this path too, the same question as the legacy path (19:22); a batch
            # "Complete 2 todos …" hid that the person may want only one.
            return self._ask_group_line(
                "complete",
                lines[0],
                conversation_noun(message, "todos"),
                message,
                session_id,
                offer_service,
                principal,
                others=active or [],
            )
        return None

    async def handle_delete_todo_targets(
        self,
        intent: Intent,
        session_id: Optional[str],
        user_id: UUID,
        offer_service: Any,
        principal: Optional[str],
    ) -> Optional[Tuple[str, bool]]:
        """Clear-family build plan piece 1 (2026-10-07): act on ROUTER-named
        targets, mirroring ``handle_complete_todo_targets`` (#1943). Returns
        ``(message, question_armed)`` when this path owns the turn, or
        ``None`` when the router named no targets (the legacy
        ``handle_delete_todo`` / #1666 single-delete gate runs unchanged).

        Resolution is identical to complete_todo's: the SAME resolver
        (``resolve_router_targets``), the SAME ordinal scope rule (an
        ordinal/range binds ONLY against ``conversation_context.
        last_numbered_list`` — the list the user was last shown numbered),
        and the SAME unresolved reply, with "mark it done" swapped for
        "delete it" (CXO: "delete" in place of "mark done"; nothing else
        about the ask changes, and there is no separate verb question here —
        the verb is already "delete", unlike the clear-family resolver's
        own ambiguous-verb ask).

        DESTRUCTIVE departs from complete_todo in exactly one place: delete
        ALWAYS arms the enumerating #1190 confirm, even for a single
        resolved target with no carve-out (every consent cell for a
        DESTRUCTIVE effect is CONFIRM — Arch's ruling carried from #1666).
        The confirmed "yes" re-entry deletes EXACTLY the ids bound onto the
        carrier at ask time (``BATCH_DELETE_IDS_KEY``) — never a re-resolve
        of ``inversion_args`` — and reports only what actually deleted.

        Issue 2019 (xian 2026-10-14, interim until soft delete): a resolved
        set of MORE than one item arms nothing and deletes nothing — the
        reply is ``delete_cap.capped_delete_reply`` (CXO's copy). A carrier
        bound to several ids before the cap shipped is capped at the
        confirmed re-entry too. Single deletes keep the D1 confirm.
        """
        from services.intent_service.delete_cap import capped_delete_reply, exceeds_delete_cap
        from services.intent_service.destructive_confirm import (
            CONFIRM_PENDING_ACTION_WORKFLOW,
            CONFIRMED_CONTEXT_KEY,
            RESOLVED_TODO_CONTEXT_KEY,
        )

        ctx = dict(intent.context or {})
        # Issue 2046: the user's noun for every line this path says.
        noun = copy_noun(intent.original_message or ctx.get("original_message"))
        # #1975: a confirmed "yes" whose ask was armed by the #1666 rail gate
        # (build_todo_delete_confirmation's named-target leg) carries the row
        # it named under RESOLVED_TODO_CONTEXT_KEY, not BATCH_DELETE_IDS_KEY.
        # That gate resolves against ALL active todos, so an UPCOMING reminder
        # named by title is confirmed by name — and must then be deleted by
        # that bound id in handle_delete_todo, never re-resolved here against
        # the due-reminders pool (where an upcoming row is absent, so the user
        # was told "couldn't find it in your due reminders" on the very item
        # they had just confirmed). The gate ran first on the classified turn
        # precisely because the router also named the target; the binding it
        # made is the one the confirmed yes honours.
        if ctx.get(CONFIRMED_CONTEXT_KEY) and ctx.get(RESOLVED_TODO_CONTEXT_KEY):
            return None
        args = ctx.get("inversion_args") or {}
        targets = _router_target_tokens(args.get("targets")) if isinstance(args, dict) else []
        exclude = _router_target_tokens(args.get("exclude")) if isinstance(args, dict) else []
        if not targets and not ctx.get(BATCH_DELETE_IDS_KEY):
            return None

        # ── confirmed re-entry: delete exactly what the user confirmed ──
        if ctx.get(CONFIRMED_CONTEXT_KEY) and ctx.get(BATCH_DELETE_IDS_KEY):
            ids = list(ctx.get(BATCH_DELETE_IDS_KEY) or [])
            texts = list(ctx.get(BATCH_DELETE_TEXTS_KEY) or [])
            left = list(ctx.get(BATCH_DELETE_LEFT_KEY) or [])
            if exceeds_delete_cap(len(ids)):
                # Issue 2019 belt: a multi-item carrier armed before the cap
                # shipped (or by any arm site the cap missed) deletes nothing.
                logger.info("todo_batch_delete_capped_at_confirm", count=len(ids))
                # #2219 (CXO 11-05 20:47): the noun carries through the conversation.
                recalled = self._recall_numbered_list(session_id, principal or user_id)
                cap_noun = conversation_noun(
                    intent.original_message or ctx.get("original_message"),
                    getattr(recalled, "kind", None),
                )
                # #2318 (CXO 11-07): the belt asks the cap's armed pick too, labelled by
                # the recalled list when it holds every line, else 1..N.
                from services.intent_service.delete_todo_pick import arm_capped_delete_pick

                at = {str(i): n for n, i in enumerate(getattr(recalled, "ids", None) or [], 1)}
                belt_labels = (
                    [at[str(i)] for i in ids] if at and all(str(i) in at for i in ids) else None
                )
                belt_question = arm_capped_delete_pick(
                    intent.original_message or ctx.get("original_message") or "",
                    session_id,
                    principal,
                    cap_noun,
                    [str(i) for i in ids],
                    texts,
                    [None] * len(ids),
                    [1] * len(ids),
                    None,
                    belt_labels,
                    offer_service,
                )
                if belt_question is not None:
                    return belt_question, True
                return capped_delete_reply(texts, cap_noun), False
            done_texts: List[str] = []
            failed: List[Tuple[str, str]] = []
            for tid, text in zip(ids, texts):
                try:
                    ok = await self.todo_service.delete_todo(todo_id=UUID(tid), user_id=user_id)
                except Exception as e:  # silent-ok: counted + reported per item (same shape as the complete batch path)
                    logger.warning("batch_delete_item_failed", todo_id=tid, error=str(e))
                    ok = None
                if ok:
                    done_texts.append(text)
                else:
                    failed.append((text, "already gone"))
            copies = ctx.get(BATCH_DELETE_LINE_COPIES_KEY)
            if copies and len(done_texts) == 1 and not failed:
                dated = await self._dated_line_delete_result(
                    done_texts[0], ctx.get(BATCH_DELETE_LINE_DUE_KEY), noun, user_id
                )
                if dated is not None:
                    return dated, False
                # #2219 Gap A (CXO 11-06 08:3x): one copy of a grouped line went; say
                # how many are left, from the count the confirm carried.
                return one_copy_result("delete", done_texts[0], int(copies) - 1), False
            if len(done_texts) == 1 and not failed and not left:
                # Issue 2821: the one-row confirm said its date; the result says it too.
                shared = await self._one_row_shared_title_delete_result(
                    done_texts[0], ctx.get(BATCH_DELETE_ONE_ROW_DUE_KEY), noun, user_id
                )
                if shared is not None:
                    return shared, False
            logger.info(
                "Todo batch deleted via router targets",
                deleted=len(done_texts),
                failed=len(failed),
                left=len(left),
                user_id=user_id,
            )
            return _delete_summary(done_texts, failed, left, noun), False

        # Issue 2951: a target that is only a pronoun ("it", "that one") names no
        # title. Looked up as one, the partial match binds any row whose title holds
        # the letters ("it" is in "kitchen"), and the person is asked to confirm
        # deleting a to-do they never meant. So it never reaches the resolver: the
        # armed which-one pick, as complete asks it (issue 2328), in delete's words.
        # ANY pronoun-only target asks, also beside a real name: for a delete, binding
        # half of what was asked and dropping the rest unsaid is the wrong side to err
        # on (complete's guard needs all of them to be pronouns). As in complete, not
        # with an exclude. A confirmed re-entry returned above, by its bound ids.
        if targets and not exclude and any(_pronoun_only_router_target(t) for t in targets):
            from services.intent_service.delete_todo_pick import VERB_DELETE
            from services.intent_service.destructive_confirm import _shown_line_numbering

            _active = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
            if _active:
                return self._pronoun_target_pick(
                    list(_active),
                    _shown_line_numbering(session_id, principal or user_id, _active),
                    intent.original_message or ctx.get("original_message") or "",
                    session_id,
                    principal or user_id,
                    offer_service,
                    verb=VERB_DELETE,
                )

        # ── candidate sets: what names/"all" index, and what ordinals may index ──
        # Issue 2823: a name is looked up among every open to-do, as in complete
        # (issue 2822). ``all`` is unchanged; a position reads every open to-do
        # (issue 2867).
        name_pool, pool_kind, named_in = await self._name_pools(
            user_id,
            list(targets) + list(exclude),
            said_noun(intent.original_message or ctx.get("original_message")),
        )
        if not name_pool:
            return (f"You have no {kind_words(pool_kind)} to delete.", False)
        numbered = self._recall_numbered_list(session_id, principal or user_id)
        ordinal_pool, ordinal_kind, shown_lines = await self._ordinal_pool(
            numbered, name_pool, pool_kind, user_id, open_only=False
        )
        # #2219 Gap A: CXO's "Delete one, or all 3?" waits on xian's #2019 cap
        # (delete_cap.DELETE_CAP = 1: one item per delete until soft delete and undo,
        # issue 2021). Until it lifts, an ordinal on a grouped line binds its first
        # copy below and gets the one-item confirm; the question never offers "all".
        # #2219 (CXO 20:47): the noun carries from the last numbered list shown.
        noun = conversation_noun(
            intent.original_message or ctx.get("original_message"),
            numbered.kind if numbered is not None else None,
        )

        picked, unresolved = resolve_router_targets(
            targets, name_pool, ordinal_candidates=ordinal_pool, name_candidates=named_in
        )
        excluded, unresolved_ex = (
            resolve_router_targets(
                exclude, name_pool, ordinal_candidates=ordinal_pool, name_candidates=named_in
            )
            if exclude
            else ([], [])
        )
        unresolved += unresolved_ex
        if unresolved and numbered is None and any(_is_positional(t) for t in unresolved):
            # Issue 2046 (CXO line 1): positions with no numbered list shown
            # get the list, numbered and bound, never "There's no number 1";
            # the 2019 cap sentence when more than one was asked. Nothing
            # changes, nothing is armed.
            # #2318 (CXO 11-07): armed — the cap sentence when two or more were
            # asked, then the armed question over the shown rows.
            return self._no_list_ordinal_pick(
                name_pool,
                noun,
                "delete",
                delete_no_list_lead(_requested_count(targets), noun),
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                principal or user_id,
                offer_service,
            )
        if unresolved and not picked and _is_positional(unresolved[0]):
            # Issue 2675: as in complete_todo, the list as it stands, true count, armed.
            return self._positional_miss_pick(
                unresolved[0],
                ordinal_pool,
                name_pool,
                noun,
                "delete",
                delete_no_list_lead(_requested_count(targets), noun),
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                principal or user_id,
                offer_service,
            )
        if unresolved and picked and _is_positional(unresolved[0]):
            mixed = self._partly_resolved_reply(
                unresolved[0], ordinal_pool, name_pool, noun, session_id, principal or user_id
            )
            if mixed is not None:
                return mixed, False
        if unresolved:
            # Same unresolved reply as complete_todo's; nothing changes.
            shown_still = filled_slots(ordinal_pool)  # issue 2675: no empty slots listed
            from_shown = bool(shown_still) and any(_is_positional(t) for t in unresolved)
            listing_pool = shown_still if from_shown else name_pool
            listing_kind = ordinal_kind if from_shown else pool_kind
            first = unresolved[0]
            if _is_positional(first):
                head = positional_miss_head(first, ordinal_pool, listing_kind, len(listing_pool))
            else:
                name = first[5:].strip() if first.lower().startswith("name:") else first
                # Issue 2823: complete's ruled head (CXO, mail 01MANM5RETN6SMCCBMEMZF3PGJ).
                head = f'I couldn\'t find a to-do called "{markdown_literal(name)}". You have:'
            lines = [head] + [
                f"{i + 1}. {markdown_literal(t.text)}" for i, t in enumerate(listing_pool[:10])
            ]
            if len(listing_pool) > 10:
                lines.append(overflow_line(len(listing_pool) - 10))
            if picked:
                lines.append(paragraph_line(NOTHING_CHANGED_SAY_AGAIN))
            shown = listing_pool[:10]
            self._remember_numbered_list(
                session_id,
                principal or user_id,
                listing_kind,
                [t.id for t in shown],
                [t.text for t in shown],
            )
            if picked:
                return "\n".join(lines), False
            # #2318 (CXO 11-07): ask which one, armed over the rows shown.
            return self._armed_shown_rows_reply(
                "delete",
                lines,
                shown,
                listing_kind,
                intent,
                ctx,
                session_id,
                principal or user_id,
                offer_service,
            )

        ex_ids = {t.id for t in excluded}
        picked = [t for t in picked if t.id not in ex_ids]
        if not picked:
            return (nothing_left_sentence(exclude), False)
        if len(picked) > 1 and not exclude:
            # CXO 11-06 15:58 (Web's "delete the review prs todos"): a name that resolves
            # to copies of ONE shown grouped line names that line, so it asks the same
            # one-copy question as its ordinal, never the cap over one line's copies.
            same_line = _grouped_line_of(picked[0], shown_lines)
            if same_line is not None and {t.id for t in picked} <= {t.id for t in same_line}:
                picked = picked[:1]
        left = [t.text for t in name_pool if t.id not in {p.id for p in picked}]
        if len(picked) == 1 and not exclude:
            # CXO 2026-10-07 source review: the Leaving line names what a CARVE-OUT spared.
            # A single named target with no exclude is exactly D1 — it does not recite
            # the rest of the list (and the summary says nothing about the rest either).
            left = []

        if exceeds_delete_cap(len(picked)):
            # Issue 2019 (xian 2026-10-14, interim until soft delete): a
            # multi-item set arms NO delete carrier and deletes nothing — CXO's
            # capped reply names the set in the order resolved.
            from services.intent_service.delete_cap import remember_capped_list
            from services.intent_service.delete_todo_pick import arm_capped_delete_pick
            from services.intent_service.reminder_clear import _due_iso

            logger.info("todo_batch_delete_capped", picked=len(picked), session_id=session_id)
            # Issue 2758: a set that holds several copies of one grouped line ("all",
            # a range across it) names that line once. Before, each copy was listed
            # as the whole line with the line's number, so two lines shared a number.
            _seen_lines: set = set()
            _one_per_line = []
            for t in picked:
                _line = _grouped_line_of(t, shown_lines) or [t]
                _key = str(_line[0].id)
                if _key not in _seen_lines:
                    _seen_lines.add(_key)
                    _one_per_line.append(t)
            picked = _one_per_line
            # #2219 (CXO 11-06): a pick that is one copy of a grouped line shows the
            # line as the list showed it, "review prs" (×3).
            cap_lines = [_grouped_line_of(t, shown_lines) or [t] for t in picked]
            copies = [len(line) for line in cap_lines]
            # #2219 (CXO 11-05 20:47): the noun carries through the conversation;
            # todos read "one todo", a reminders list "one reminder" (Web 11-06).
            cap_noun = conversation_noun(
                intent.original_message or ctx.get("original_message"),
                getattr(numbered, "kind", None) or pool_kind,
            )
            # #2318 (CXO 11-07): the cap asks an armed pick over these lines, each
            # labelled with the number the person saw (1..N when no list was shown).
            label_of = {
                str(t.id): n for n, line in enumerate(shown_lines or [], 1) for t in line
            } or {str(i): n for n, i in enumerate(getattr(numbered, "ids", None) or [], 1)}
            labels = (
                [label_of[str(t.id)] for t in picked]
                if label_of and all(str(t.id) in label_of for t in picked)
                else None
            )
            question = arm_capped_delete_pick(
                intent.original_message or ctx.get("original_message") or "",
                session_id,
                principal,
                cap_noun,
                [str(t.id) for t in picked],
                [t.text for t in picked],
                [_due_iso(t, cap_noun) for t in picked],
                copies,
                [[str(r.id) for r in line] for line in cap_lines],
                labels,
                offer_service,
            )
            if labels is None:
                # The capped lines ARE the numbered list now (context, not an arm), so
                # "delete the first one" binds to what the user was just shown. With
                # shown labels the shown list stays the numbered one.
                remember_capped_list(
                    session_id,
                    principal or user_id,
                    [t.id for t in picked],
                    [t.text for t in picked],
                    pool_kind,
                )
            if question is not None:
                return question, True
            return capped_delete_reply([t.text for t in picked], cap_noun, copies=copies), False

        # ── DESTRUCTIVE: always confirm (issue 2019: one item at most) ──
        question = _delete_confirm_question([t.text for t in picked], left, noun)
        bound_ctx = {
            **ctx,
            BATCH_DELETE_IDS_KEY: [t.id for t in picked],
            BATCH_DELETE_TEXTS_KEY: [t.text for t in picked],
            BATCH_DELETE_LEFT_KEY: left,
        }
        line = _grouped_line_of(picked[0], shown_lines) if len(picked) == 1 else None
        _confirm_tag = ""  # issue 2858: the date words the confirm shows, if any
        if line is not None and not exclude:
            # #2219 Gap A (CXO 11-06 08:3x): one copy of a grouped line says the count.
            # Issue 2794: the date, when another shown line has this title.
            _due = shared_title_due(
                picked[0], [t for ln in shown_lines for t in ln], [t.id for t in line]
            )
            question = grouped_delete_confirm_question(picked[0].text, len(line), noun, _due)
            bound_ctx[BATCH_DELETE_LINE_COPIES_KEY] = len(line)
            if _due:
                bound_ctx[BATCH_DELETE_LINE_DUE_KEY] = _due
                _confirm_tag = f"due {_due}"
            decline = grouped_delete_decline_line(picked[0].text, len(line), noun, _due)
        else:
            decline = _delete_decline_message([t.text for t in picked])
            if len(picked) == 1 and not exclude:
                # Issue 2821: a ONE-row line whose title another open line shares says
                # its date, as the gate's and the pick's one-row confirms do (2794).
                _one_due = shared_title_one_row_due(picked[0], name_pool)
                # The undated line of a title a dated line shares says "no due date".
                _one_tag = (
                    "" if _one_due else shared_title_one_row_undated_tag(picked[0], name_pool)
                )
                if _one_due or _one_tag:
                    question = delete_confirm_question(
                        picked[0].text, noun, due=_one_due, tag=_one_tag
                    )
                    bound_ctx[BATCH_DELETE_ONE_ROW_DUE_KEY] = _one_due or _one_tag
                    _confirm_tag = f"due {_one_due}" if _one_due else _one_tag
                    decline = one_row_delete_decline_line(
                        picked[0].text, noun, _one_due or _one_tag
                    )
        bound = Intent(
            category=intent.category,
            action=intent.action,
            original_message=intent.original_message,
            confidence=intent.confidence,
            context=bound_ctx,
        )
        if offer_service is None or not session_id:
            # No way to bind the answer — never arm what nothing can pop.
            # Issue 2858 (CXO, mail 01MAYRK6ZTV5CPE2RMYB52S06T): since issue 2019 only
            # one picked row reaches here, so the line names it, as the confirm would.
            return delete_no_place_to_ask_line(picked[0].text, noun, _confirm_tag), False
        offer_service.set_pending_offer(
            session_id,
            {
                "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
                "question": question,
                "pending_action": {
                    "kind": "todo_batch_delete",
                    "action": "delete_todo",
                    "intent": bound,
                    "summary": f"delete {len(picked)} item(s)",
                },
                "decline_message": decline,
            },
            user_id=principal,
        )
        logger.info(
            "Todo batch delete confirm armed via router targets",
            picked=len(picked),
            left=len(left),
            session_id=session_id,
        )
        return question, True

    async def _ordinal_pool(
        self,
        numbered: Any,
        name_pool: List[Todo],
        pool_kind: str,
        user_id: UUID,
        open_only: bool,
    ) -> Tuple[List[Optional[Todo]], str, List[List[Todo]]]:
        """What an ordinal may index: ``(one slot per shown line, the list's kind,
        the shown lines' rows)``. A list without groups binds as before (#1943):
        its ids that are still in ``name_pool``, and no lines.

        Issue 2675 (Arch 2026-12-14): positions never close up. A shown line whose
        item is gone, or no longer in the pool, keeps its place as an empty slot
        (``None`` in the first value, ``[]`` in the third), so "2" can never come to
        mean what was shown as line 3. ``resolve_router_targets`` reports a position
        that lands on an empty slot as unresolved.

        #2219 Gap A: the "show my todos" list records every copy per line. Its
        rows are read from the whole list (done rows included) rather than the
        name pool, because the due-reminder pool or a done line would otherwise
        drop lines and shift the numbers the person saw. ``open_only`` (complete)
        keeps a line's open copies when it has any."""
        if numbered is None:
            return [], pool_kind, []
        if not numbered.groups:
            by_id = {t.id: t for t in name_pool}
            return [by_id.get(i) for i in numbered.ids], numbered.kind, []
        rows = await self.todo_service.list_todos(user_id=user_id, include_completed=True)
        by_id = {t.id: t for t in rows or []}
        lines: List[List[Todo]] = []
        for group in numbered.groups:
            present = [by_id[i] for i in group if i in by_id]
            if open_only:
                present = [t for t in present if not t.completed] or present
            lines.append(present)
        return [line[0] if line else None for line in lines], numbered.kind, lines

    def _ask_group_line(
        self,
        verb: str,
        rows: List[Todo],
        noun: str,
        original_message: str,
        session_id: Optional[str],
        offer_service: Any,
        principal: Optional[str],
        others: Optional[List[Todo]] = None,
    ) -> Tuple[str, bool]:
        """#2219 Gap A: arm CXO's one-or-all question for a grouped line
        (``todo_line_pick``). Nothing changes this turn. Issue 2794: ``others`` are
        the rows the person can see or name beside this line; when one of them has this
        title on another line, the question names the line (``shared_title_line_tag``)."""
        from services.intent_service.todo_line_pick import arm_group_line_question

        tag = shared_title_line_tag(rows[0], others, [t.id for t in rows]) if rows else ""
        question = arm_group_line_question(
            verb, rows, noun, original_message, session_id, offer_service, principal, tag=tag
        )
        if question is None:
            # No way to bind the answer — never arm what nothing can pop.
            return (
                f'"{markdown_literal(rows[0].text)}" is on your list {len(rows)} times, and I need a '
                "session to ask which you mean. Nothing has been changed.",
                False,
            )
        return question, True

    def _armed_shown_lines_reply(
        self,
        verb: str,
        lines: List[str],
        shown: List[List[Todo]],
        listing_kind: str,
        intent: Intent,
        ctx: Dict[str, Any],
        session_id: Optional[str],
        principal: Any,
        offer_service: Any,
    ) -> Tuple[str, bool]:
        """#2321 row 7: :meth:`_armed_shown_rows_reply` over shown LINES (a grouped
        line keeps every copy), as the #1605 clear path's out-of-range reply needs."""
        from services.intent_service.delete_todo_pick import (
            arm_shown_lines_pick,
            by_name_statement,
            shown_rows_question,
        )

        message = intent.original_message or ctx.get("original_message") or ""
        noun = conversation_noun(message, listing_kind)
        reply = "\n".join(lines) + "\n\n" + shown_rows_question(verb)
        if arm_shown_lines_pick(
            verb, reply, message, session_id, principal, noun, shown, offer_service
        ):
            return reply, True
        return "\n".join(lines) + "\n\n" + by_name_statement(verb, noun), False

    def _armed_shown_rows_reply(
        self,
        verb: str,
        lines: List[str],
        shown: List[Todo],
        listing_kind: str,
        intent: Intent,
        ctx: Dict[str, Any],
        session_id: Optional[str],
        principal: Any,
        offer_service: Any,
    ) -> Tuple[str, bool]:
        """#2318 (CXO 11-07): the unresolved reply's head and numbered rows, then
        CXO's armed question for ``verb`` with the pick armed over ``shown``; with
        nothing armable, CXO's by-name statement and no question."""
        from services.intent_service.delete_todo_pick import (
            arm_shown_rows_pick,
            by_name_statement,
            shown_rows_question,
        )

        message = intent.original_message or ctx.get("original_message") or ""
        noun = conversation_noun(message, listing_kind)
        reply = "\n".join(lines) + "\n\n" + shown_rows_question(verb)
        if arm_shown_rows_pick(
            verb, reply, message, session_id, principal, noun, shown, offer_service
        ):
            return reply, True
        return "\n".join(lines) + "\n\n" + by_name_statement(verb, noun), False

    def _no_list_ordinal_reply(
        self,
        name_pool: List[Todo],
        noun: str,
        tail: str,
        session_id: Optional[str],
        principal: Any,
        opening: Optional[str] = None,
    ) -> str:
        """Issue 2046 (CXO line 1): ordinals arrived and this session has shown
        no numbered list. Show the user's rows numbered (reminders — rows with
        a reminder date, soonest first — when the noun is "reminder" and any
        exist; else the pool), then ``tail``; RECORD exactly the shown rows as
        the session's numbered list, so the next "delete reminder 1" binds to
        these numbers. Copy: ``reminder_copy.no_list_reply``. #2318: the lines are
        numbered as "show my todos" numbers them (:meth:`_no_list_lines`)."""
        from services.intent_service.reminder_copy import (
            NO_LIST_MAX_SHOWN,
            no_list_reply,
            noun_plural,
        )

        lines = self._no_list_lines(name_pool, noun)
        shown = lines[:NO_LIST_MAX_SHOWN]
        self._remember_numbered_list(
            session_id,
            principal,
            noun_plural(noun),
            [line[0].id for line in shown],
            [line[0].text for line in shown],
            groups=[[t.id for t in line] for line in shown],
        )
        return no_list_reply(
            [line[0].text for line in lines],
            noun,
            tail,
            copies=[len(line) for line in lines],
            opening=opening,
            # Issue 2794: a to-do line says its date; a reminder keeps its own form.
            dues=None if noun == "reminder" else [due_tag(line[0]) for line in lines],
        )

    @staticmethod
    def _no_list_lines(name_pool: List[Todo], noun: str) -> List[List[Todo]]:
        """The no-list reply's LINES, numbered the way "show my todos" numbers them
        (#2318, PA 14:12: the same account was 8 lines here and 7 there). Reminders
        (rows with a reminder date, soonest first) when the noun is "reminder" and any
        exist, one row per line as the reminders list shows them; else the todos
        grouped into lines (``group_todo_lines``, #2219: identical copies are one line)."""
        from services.consciousness.todo_consciousness import group_todo_lines
        from services.intent_service.delete_todo_pick import _candidates

        if noun == "reminder":
            # Arch 11-07 16:33: never one kind's rows under another kind's noun; with
            # no reminders there are no lines (the caller says so).
            return [[t] for t in _candidates(name_pool, "reminder")]
        return group_todo_lines(list(name_pool))

    def _no_list_ordinal_pick(
        self,
        name_pool: List[Todo],
        noun: str,
        verb: str,
        lead: str,
        message: str,
        session_id: Optional[str],
        principal: Any,
        offer_service: Any,
        opening: Optional[str] = None,
        arm_every_line: bool = False,
    ) -> Tuple[str, bool]:
        """#2318 (CXO 11-07): the #2046 no-list reply, armed. The opening and the
        numbered list as :meth:`_no_list_ordinal_reply` shows them, then ``lead``
        (the 2019 cap sentence, or nothing) and CXO's armed question for ``verb``;
        the pick is armed over exactly the shown rows. Nothing armable: CXO's
        by-name statement, no question. Returns ``(reply, armed)``."""
        from services.intent_service.delete_todo_pick import (
            arm_shown_lines_pick,
            by_name_statement,
            no_reminders_statement,
            shown_rows_question,
        )
        from services.intent_service.reminder_copy import NO_LIST_MAX_SHOWN

        every = self._no_list_lines(name_pool, noun)
        shown = every[:NO_LIST_MAX_SHOWN]
        if not shown and noun == "reminder":
            # CXO 11-07 16:41: the reminders list's own empty line; arms nothing. The
            # read was real (name_pool is a completed read; a failed one never gets
            # here, it says the trouble line upstream).
            return no_reminders_statement(verb), False
        prefix = f"{lead} " if lead else ""
        reply = self._no_list_ordinal_reply(
            name_pool, noun, prefix + shown_rows_question(verb), session_id, principal, opening
        )
        if arm_shown_lines_pick(
            verb,
            reply,
            message,
            session_id,
            principal,
            noun,
            every if arm_every_line else shown,
            offer_service,
        ):
            return reply, True
        return (
            self._no_list_ordinal_reply(
                name_pool,
                noun,
                prefix + by_name_statement(verb, noun),
                session_id,
                principal,
                opening,
            ),
            False,
        )

    def _positional_miss_pick(
        self,
        token: str,
        slots: Sequence[Optional[Todo]],
        name_pool: List[Todo],
        noun: str,
        verb: str,
        lead: str,
        message: str,
        session_id: Optional[str],
        principal: Any,
        offer_service: Any,
    ) -> Tuple[str, bool]:
        """Issue 2675 (CXO 01M9THPGW1, Arch 01M9THRC5W): a position that did not
        resolve against the list last shown. The reply is the #2318 armed pick over
        the list as it stands: every open line of the kind, numbered from 1, recorded
        with its groups as the session's numbered list, so the pick and any later
        bare number bind to the numbers in this reply. Its opening is CXO's head for
        the case, counted from that same list. Changes nothing."""
        from services.intent_service.reminder_copy import noun_plural

        lines = self._no_list_lines(name_pool, noun)
        return self._no_list_ordinal_pick(
            name_pool,
            noun,
            verb,
            lead,
            message,
            session_id,
            principal,
            offer_service,
            opening=positional_miss_head(
                token,
                slots,
                noun_plural(noun),
                len(lines),
                say_count=all(len(line) == 1 for line in lines),
            ),
            # Issue 2677 (CXO 01M9TQY0B9): the head invites a number, so a delete pick
            # binds over every line of the list as it stands, not only the ten shown.
            # Delete only (Arch 01M9TTEJAF): a bound delete names the item back in its
            # own question before anything happens. A bound complete or clear writes
            # at once, so a line the reply did not list must not bind there.
            arm_every_line=verb == "delete",
        )

    def _partly_resolved_reply(
        self,
        token: str,
        slots: Sequence[Optional[Todo]],
        name_pool: List[Todo],
        noun: str,
        session_id: Optional[str],
        principal: Any,
    ) -> Optional[str]:
        """Issue 2675 (CXO 2026-12-14, mail 01M9TK4M64): part of an ask resolved and a
        position did not ("mark 1 and 9 done"). The true-count rule reaches this reply
        too: the list as it stands from the same builder, the head counted from it, and
        CXO's 10-06 closing words kept. Recorded as the session's numbered list; arms
        nothing and changes nothing. None when there is nothing of that kind to list
        (the caller's older reply stands)."""
        from services.intent_service.reminder_copy import noun_plural

        lines = self._no_list_lines(name_pool, noun)
        if not lines:
            return None
        return self._no_list_ordinal_reply(
            name_pool,
            noun,
            NOTHING_CHANGED_SAY_AGAIN,
            session_id,
            principal,
            opening=positional_miss_head(
                token,
                slots,
                noun_plural(noun),
                len(lines),
                say_count=all(len(line) == 1 for line in lines),
            ),
        )

    def _pronoun_target_pick(
        self,
        todos: List[Todo],
        shown_lines: List[List[Todo]],
        message: str,
        session_id: Optional[str],
        principal: Any,
        offer_service: Any,
        verb: Optional[str] = None,
    ) -> Tuple[str, bool]:
        """#2328: a completion whose only target is a pronoun. With the numbered list
        still on screen and every line open, CXO's armed question alone, armed over
        those lines (the numbers the person saw). Otherwise the #2318 no-list armed
        pick (it shows the list and arms it). Completes nothing. ``(reply, armed)``.

        Issue 2951: delete asks the same question, in delete's words (``verb``).
        It deletes nothing and arms no delete confirm."""
        from services.intent_service.delete_todo_pick import (
            VERB_COMPLETE,
            arm_shown_lines_pick,
            shown_rows_question,
        )

        verb = verb or VERB_COMPLETE
        noun = conversation_noun(message, "todos")
        if shown_lines and all(shown_lines):
            question = shown_rows_question(verb)
            if arm_shown_lines_pick(
                verb,
                question,
                message,
                session_id,
                principal,
                noun,
                shown_lines,
                offer_service,
            ):
                return question, True
        # CXO 11-10 18:23: a list was shown and a line has closed. Show it afresh
        # (numbers never shift silently) under an opening that says it changed.
        from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

        return self._no_list_ordinal_pick(
            todos,
            noun,
            verb,
            "",
            message,
            session_id,
            principal,
            offer_service,
            opening=LIST_CHANGED_OPENING if shown_lines and not all(shown_lines) else None,
        )

    @staticmethod
    def _remember_numbered_list(
        session_id: Optional[str],
        user_id: Any,
        kind: str,
        ids: List[str],
        texts: List[str],
        groups: Optional[List[List[str]]] = None,
    ) -> None:
        """Record the NUMBERED list just rendered on the session context (1943).
        ``groups`` (#2219 Gap A): every copy's id per grouped line; omitted by
        lists that show one row per line. Best-effort: a context failure never
        breaks the reply."""
        if not session_id:
            return
        try:
            from services.intent_service.conversation_context import (
                NumberedList,
                get_or_create_context,
            )

            ctx = get_or_create_context(session_id, user_id=user_id)
            ctx.last_numbered_list = NumberedList(
                kind=kind,
                ids=list(ids),
                texts=list(texts),
                groups=[list(g) for g in groups or []],
            )
        except (
            Exception
        ) as e:  # silent-ok: logged; ordinals then read as unresolved (honest ask), never a guess
            logger.warning("numbered_list_remember_failed", error=str(e), session_id=session_id)

    def _remember_todo_list_lines(
        self, session_id: Optional[str], user_id: Any, todos: List[Todo]
    ) -> None:
        """#2219 Gap A (CXO 11-06 07:35): the "show my todos" lines are numbered,
        so record them as the last numbered list, one entry per LINE with every
        copy's id, and "complete the first one" binds to what was shown.
        Best-effort, like the record itself: the reply is already composed."""
        try:
            lines = group_todo_lines(todos)
            ids = [line[0].id for line in lines]
            texts = [line[0].text for line in lines]
            groups = [[t.id for t in line] for line in lines]
        except (
            Exception
        ) as e:  # silent-ok: logged; ordinals then get the no-list reply, never a guess
            logger.warning("todo_list_lines_remember_failed", error=str(e), session_id=session_id)
            return
        self._remember_numbered_list(session_id, user_id, "todos", ids, texts, groups=groups)

    @staticmethod
    def _recall_numbered_list(session_id: Optional[str], user_id: Any):
        if not session_id:
            return None
        try:
            from services.intent_service.conversation_context import get_or_create_context

            return get_or_create_context(session_id, user_id=user_id).last_numbered_list
        except Exception as e:  # silent-ok: logged; treated as "no numbered list shown"
            logger.warning("numbered_list_recall_failed", error=str(e), session_id=session_id)
            return None

    @staticmethod
    def _remember_created_todo(
        session_id: Optional[str], user_id: Any, todo: Any, kind: str
    ) -> None:
        """Record the row a create turn just made on the session context (#1987),
        so the next turn's "delete that reminder" / "delete it" resolves to IT
        (the #1666 gate's just-created referent leg). ``kind`` is "reminder" or
        "todo". Best-effort: a context failure never breaks the save reply."""
        if not session_id or todo is None:
            return
        try:
            from services.intent_service.conversation_context import (
                CreatedTodo,
                get_or_create_context,
            )

            ctx = get_or_create_context(session_id, user_id=user_id)
            ctx.last_created_todo = CreatedTodo(id=str(todo.id), text=todo.text or "", kind=kind)
            # #2095: the ledger row for this create (ADR-078 D1 amendment). The
            # handler answers with a string, so it cannot declare
            # intent_data["created_activity"]; the central observer pops this.
            ctx.pending_created_activity = {
                "action_type": f"{kind}_created",
                "target_ref": f"{kind}:{todo.id}",
                "target_title": todo.text or "",
            }
        except Exception as e:  # silent-ok: logged; a pointer then falls to the honest which-todo ask, never a guess
            logger.warning("created_todo_remember_failed", error=str(e), session_id=session_id)

    @staticmethod
    def _recall_created_todo(session_id: Optional[str], user_id: Any):
        if not session_id:
            return None
        try:
            from services.intent_service.conversation_context import get_or_create_context

            return get_or_create_context(session_id, user_id=user_id).last_created_todo
        except Exception as e:  # silent-ok: logged; treated as "nothing created this session"
            logger.warning("created_todo_recall_failed", error=str(e), session_id=session_id)
            return None

    async def get_due_reminder_rows(self, user_id: UUID) -> Optional[List[Todo]]:
        """#2233: the due-reminder Todo rows (ids and reminder_date), or None when the
        read FAILED, so a failure is never "no reminders" (#2151). Same filter as
        ``get_due_reminders``, which keeps its text-only return shape."""
        from datetime import datetime, timezone

        from services.utils.datetime_utils import ensure_utc

        try:
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
            now = datetime.now(timezone.utc)
            rows: List[Todo] = []
            for t in todos:
                when = getattr(t, "reminder_date", None)
                if when is not None and not t.completed and ensure_utc(when) <= now:
                    rows.append(t)
            return rows
        except (
            Exception
        ) as e:  # silent-ok: logged at error; None tells the caller the read failed (#2151)
            logger.error("Due reminder rows lookup failed", error=str(e), exc_info=True)
            return None

    async def _due_reminder_todos(self, user_id: UUID) -> List[Todo]:
        """The SAME filter ``get_due_reminders`` applies (reminder_date set,
        not completed, reminder_date <= now), but returning the full Todo
        rows in list order rather than just their text — so an ordinal
        answer turn ("the first one") can bind by POSITION against exactly
        the candidates the floor's "flagging N reminders" copy rendered
        (#1914), via the shared #1906 pick-target binder. Kept as its own
        small query rather than refactoring ``get_due_reminders`` to share
        it — that method's error-path logging (todo_count,
        reminders_considered) is a distinct, already-depended-on contract.
        A query failure here fails open to an empty list (never a crash):
        the caller falls back to fuzzy text matching or an honest clarify.
        """
        from datetime import datetime, timezone

        from services.utils.datetime_utils import ensure_utc

        try:
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
        except Exception as e:  # silent-ok: logged; caller treats [] as "no candidate list" (#1914)
            logger.error(
                "Due reminder todo lookup failed", error=str(e), user_id=user_id, exc_info=True
            )
            return []
        now = datetime.now(timezone.utc)
        due: List[Todo] = []
        for todo in todos:
            reminder_date = getattr(todo, "reminder_date", None)
            if reminder_date is None or todo.completed:
                continue
            if ensure_utc(reminder_date) <= now:
                due.append(todo)
        return due

    async def _create_todos_from_items(
        self,
        items: List[str],
        session_id: str,
        user_id: UUID,
        original_message: str,
        project: Optional[Any] = None,
        priority: Optional[str] = None,
        reply: Optional[Any] = None,
        due_date: Optional[Any] = None,
        this_year: Optional[int] = None,
    ) -> str:
        """#2094: one todo per router-named title; the reply names every one.

        Each row is remembered (the last stays the #1987 referent) and every
        row is parked for the #2095 ledger (a list; the observer writes one
        row per element). A failure after some writes says what was saved.
        ``project`` (#2297): a resolved ``ProjectRef``; every row is written
        with its id and the reply names the project. ``reply`` (#2297): the
        success line for the rows written, given their stored titles.
        ``due_date`` (issue 2820): a date a project question bound for ONE title,
        stored on that row and said in the reply. With two or more titles nothing
        is stored, as in the direct create."""
        from services.consciousness.todo_consciousness import format_todos_created_conscious

        if priority is None:
            priority = self._extract_priority(original_message)
        if len(items) != 1:
            due_date = None
        due_kwargs = {"due_date": due_date} if due_date is not None else {}
        created = []
        try:
            for title in items:
                # Arch (#2094 validation): a router title is the user's words as
                # the router read them; only the regex fallback strips a leading "to".
                todo = await self.todo_service.create_todo(
                    user_id=user_id,
                    text=title,
                    priority=priority,
                    **due_kwargs,
                    **_project_kwargs(project),
                )
                created.append(todo)
                self._remember_created_todo(session_id, user_id, todo, "todo")
        except (ValueError, SQLAlchemyError, OSError) as e:
            logger.error(
                "Todo batch creation failed", error=str(e), user_id=user_id, saved=len(created)
            )
            if created:
                self._park_created_activities(session_id, user_id, created, "todo")
                names = ", ".join(f"'{markdown_literal(t.text)}'" for t in created)
                return (
                    f"I saved {len(created)} of {len(items)}: {names}. The rest didn't save — "
                    "it may be a temporary issue; say the missing ones again and I'll add them."
                )
            return "I had trouble saving those to-dos — it may be a temporary issue. You can try again."
        self._park_created_activities(session_id, user_id, created, "todo")
        logger.info(
            "Todos created from router items",
            count=len(created),
            user_id=user_id,
            in_project=project is not None,
        )
        if project is not None:
            from services.intent_service.todo_project_attach import render_attached

            attached = render_attached([t.text for t in created], project.name)
            return with_due_clause(
                attached, due_date, this_year, await self._person_today(user_id, due_date)
            )
        if reply is not None:
            return with_due_clause(
                str(reply([t.text for t in created])),
                due_date,
                this_year,
                await self._person_today(user_id, due_date),
            )
        return format_todos_created_conscious(created)

    async def create_titles_without_project(
        self,
        titles: List[str],
        session_id: str,
        user_id: UUID,
        priority: str,
        due_date: Optional[Any] = None,
        this_year: Optional[int] = None,
    ) -> str:
        """#2297 (CXO 11-20): the yes to "Want it added without a project?" writes
        the titles bound at ask time, with no project. No extraction. Issue 2820:
        and the due date bound with them."""
        from services.intent_service.todo_project_attach import render_without_project

        return await self._create_todos_from_items(
            list(titles),
            session_id,
            user_id,
            "",
            priority=priority,
            reply=render_without_project,
            due_date=due_date,
            this_year=this_year,
        )

    async def create_titles_in_project(
        self,
        titles: List[str],
        session_id: str,
        user_id: UUID,
        priority: str,
        project: Any,
        due_date: Optional[Any] = None,
        this_year: Optional[int] = None,
    ) -> str:
        """#2297: write titles bound at ask time (the which-project pick) into the
        project bound by id. No extraction: what the question was asked about is
        what is written. Issue 2820: and the due date bound with them."""
        return await self._create_todos_from_items(
            list(titles),
            session_id,
            user_id,
            "",
            project=project,
            priority=priority,
            due_date=due_date,
            this_year=this_year,
        )

    def resolve_create_titles(
        self, intent: Intent, original_message: str, due: Optional["CreateDue"] = None
    ) -> List[str]:
        """The titles ``handle_create_todo`` would write, by its own chain: the
        bound title of a confirmed ask (#2304), the router's items (#2094), the
        router's text (#1976), then the regex extractor with a leading "to"
        dropped (#2095). Empty when nothing names a title.

        ``due`` is this turn's due decision (``_decide_create_due``). A route passes
        the one it made, so the title and the stored date go by it and nothing is
        decided twice."""
        from services.intent_service.write_confirm_words import bound_write_values

        bound_text = bound_write_values(intent, "create_todo").get("text")
        if bound_text:
            return [bound_text]
        items = self._router_todo_items(intent, original_message)
        if len(items) >= 2:
            return items
        text = (items[0] if items else "") or self._router_todo_text(
            intent, original_message, decision=due
        )
        if not text:
            # The regex fallback only: a router title is never stripped (Arch, #2094).
            text = self._strip_leading_to(self._extract_todo_text(original_message))
        return [text] if text else []

    @staticmethod
    def _park_created_activities(
        session_id: Optional[str], user_id: Any, todos: list, kind: str
    ) -> None:
        """#2094/#2095: park EVERY created row for the ledger observer (a list)."""
        if not session_id or not todos:
            return
        try:
            from services.intent_service.conversation_context import get_or_create_context

            ctx = get_or_create_context(session_id, user_id=user_id)
            ctx.pending_created_activity = [
                {
                    "action_type": f"{kind}_created",
                    "target_ref": f"{kind}:{t.id}",
                    "target_title": t.text or "",
                }
                for t in todos
            ]
        except Exception as e:  # silent-ok: logged; the ledger misses rows, the save reply stands
            logger.warning("created_activities_park_failed", error=str(e), session_id=session_id)

    async def handle_create_todo(
        self,
        intent: Intent,
        session_id: str,
        user_id: UUID,
        project: Optional[Any] = None,
        due: Optional["CreateDue"] = None,
        reader: Optional[Any] = None,
    ) -> str:
        """
        Handle: "add todo: Review PR #285"
        Extract text, create todo with database persistence, format response.

        ``project`` (#2297): a ``ProjectRef`` the rail adapter resolved from the
        router's ``project`` arg (one exact match among the person's own active
        projects). The todo is written with its id and the reply names it.

        ``due``: the turn's due decision when the caller has already made it (the
        create entry). Without one it is made here, once, before the title is built.

        ``reader``: the to-do reader's answer for this turn (issue 2810), or None when
        it was not asked. Its reading is taken whole or not at all
        (``_reader_stands``).
        """
        # Note: original_message may be in intent.original_message OR intent.context["original_message"]
        # depending on how the Intent was created (Issue #744)
        original_message = intent.original_message or intent.context.get("original_message", "")

        # #2304 (Arch 11-06 13:23): a confirmed "yes" writes the title its question
        # showed, bound at ask time; no second extraction. #2094: a LIST of titles
        # from the router makes one todo per element; code never splits a string.
        # #1976/#2095: a single router title wins over the regex.
        # Step 0 (issue 2945): the due date is decided ONCE, before the title, by
        # ``services/todo/create_due.py``. The title guard and the store go by it.
        if due is None:
            due = await self._decide_create_due(intent, original_message, user_id, reader=reader)
        reader_title = self._reader_title(due, reader)
        if reader_title is not None:
            titles = [reader_title]
        else:
            titles = self.resolve_create_titles(intent, original_message, due)
        if len(titles) >= 2:
            return await self._create_todos_from_items(
                titles, session_id, user_id, original_message, project=project
            )
        text = titles[0] if titles else ""
        if not text:
            return "I didn't catch what you'd like me to add. Could you try: 'add to-do: [description]'?"

        # Parse optional priority
        priority = self._extract_priority(original_message)

        # Issue 2524: the router's ``due`` words, when they read as a date, are stored
        # as the due date and said in the reply. When they do not, nothing is stored
        # and the title has kept the words (``_typed_after_colon``).
        due_date, this_year = due.due, due.this_year
        due_kwargs = {"due_date": due_date} if due_date is not None else {}

        try:
            # Create todo via service (database persistence)
            todo = await self.todo_service.create_todo(
                user_id=user_id,
                text=text,
                priority=priority,
                **due_kwargs,
                **_project_kwargs(project),
            )

            # #1987: the row just made is the referent of a following
            # "delete that" / "delete it" — recorded on the session, not
            # re-parsed from the user's words.
            self._remember_created_todo(session_id, user_id, todo, "todo")

            logger.info(
                "Todo created successfully",
                todo_id=str(todo.id),
                **utterance_fields(text, key="text"),
                priority=priority,
                user_id=user_id,
                in_project=project is not None,
            )

            if project is not None:
                # #2297 (CXO 11-06): true only because the row was written with
                # the project's id on the line above.
                from services.intent_service.todo_project_attach import render_attached

                attached = render_attached([todo.text], project.name, priority=todo.priority)
                return with_due_clause(
                    attached, due_date, this_year, await self._person_today(user_id, due_date)
                )
            # Format response with consciousness
            created_line = format_todo_created_conscious(
                todo,
                due_date=due_date,
                this_year=this_year,
                today=await self._person_today(user_id, due_date),
            )
            # Issue 2939 (CXO): saved in no project with a stored project's name in
            # the title: say so, and say how to put it in that project.
            from services.intent_service.todo_project_attach import not_in_project_note

            return created_line + await not_in_project_note(user_id, todo.text or "")

        except ValueError as e:
            logger.warning("Todo creation validation failed", error=str(e), user_id=user_id)
            return f"I had trouble with that: {str(e)}"

        # #1423: narrowed from `except Exception` — expected failures here are DB-layer
        # (unreachable/timeout/constraint), which SQLAlchemyError covers. Anything else
        # (a formatting bug, an attribute error) is a CODE bug and now propagates to the
        # route's degradation boundary instead of masquerading as "a temporary issue".
        except (SQLAlchemyError, OSError) as e:
            logger.error("Todo creation failed", error=str(e), user_id=user_id, exc_info=True)
            return "I had trouble saving that to-do — it may be a temporary issue. You can try again, or rephrase with 'add to-do: [your task]'."

    @staticmethod
    async def _person_today(user_id: Any, due_date: Any) -> Optional[Any]:
        """Issue 2855: the date on the person's own clock, for a reply that says
        whether a stored due day is already past. ``None`` when there is no due date
        (nothing to compare), when the person has no zone set, or when the zone cannot
        be read or built. The day is then said as "due", never as overdue: with no
        zone the only clock left is the server's, and a day that has ended there may
        not have ended for the person."""
        if due_date is None:
            return None
        from zoneinfo import ZoneInfo

        from services.intent_service.temporal_utils import _anchor_now
        from services.utils.user_timezone import get_user_timezone

        try:
            zone = await get_user_timezone(user_id)
            if not zone:
                return None
            ZoneInfo(zone)  # a zone that cannot be built is no zone
            return _anchor_now(zone).date()
        except Exception as e:  # silent-ok: logged; the reply says "due", as before 2855
            logger.warning("person_today_read_failed", error=type(e).__name__)
            return None

    @staticmethod
    def _reader_stands(due: "CreateDue", reader: Optional[Any]) -> bool:
        """Issue 2810 (Addendum 2 of the create-due design note, ruling 1): the reader's
        reading is taken WHOLE or not at all. It stands only when it is usable, the
        router read no date, and the reader's own due words, if it gave any, ARE the
        stored date. Its title is then the title, and the date is the decision's.

        - When the router read a date the turn is today's, title and date both, and
          the reading is only counted.
        - When the reader gave due words that were not used as the date (they did not
          read), nothing would store them: its title left them out. The reading is not
          used, and today's title keeps them (Arch's review of the build, mail
          01MB9XYYQ9DD9AK22ART3M9QE1; issue 2524's rule on the reader's own words)."""
        if reader is None or not reader.usable:
            return False
        if due.source == "reader":
            return True
        return due.source == "none" and reader.due is None

    @staticmethod
    def _reader_title(due: "CreateDue", reader: Optional[Any]) -> Optional[str]:
        """The reader's title when its reading stands (``_reader_stands``), else None."""
        if reader is not None and TodoIntentHandlers._reader_stands(due, reader):
            return str(reader.title)
        return None

    async def _decide_create_due(
        self,
        intent: Intent,
        message: str,
        user_id: Any,
        *,
        use_bound: bool = True,
        reader: Optional[Any] = None,
    ) -> "CreateDue":
        """Step 0 (issue 2945): gather what this route knows and ask the ONE decision,
        ``services.todo.create_due.decide_create_due``. Nothing here reads a date.

        A title bound by a confirmed question stores exactly what the question bound
        (issue 2797): the date it showed, or no date when it showed none. Then no zone
        is fetched and nothing is read again, so a yes after midnight or after a zone
        change stores the date the person was shown. ``use_bound=False`` is for the
        consent question itself, which is asked before anything is bound.

        The person's zone is fetched only when the router or the reader returned
        date words, and is never a reading of them.

        ``reader`` is the to-do reader's answer (issue 2810), handed in by the one
        place that called it, or None when it was not asked: then ``reader_asked`` is
        false, as on every route while the reader's switch is off."""
        from services.intent_service.temporal_utils import _anchor_now
        from services.intent_service.write_confirm_words import bound_write_values
        from services.todo.create_due import CreateDueInputs, decide_create_due
        from services.utils.user_timezone import get_user_timezone

        args = (intent.context or {}).get("inversion_args")
        bound = bound_write_values(intent, "create_todo") if use_bound else {}
        user_tz = None
        today = None
        reader_due = reader.due if reader is not None and reader.usable else None
        if not bound.get("text") and (self._router_returned_due_words(args) or reader_due):
            user_tz = await get_user_timezone(user_id)
            today = _anchor_now(user_tz).date()
        decision = decide_create_due(
            CreateDueInputs(
                router_args=args,
                bound=bound if bound.get("text") else None,
                reader_due=reader_due,
                reader_asked=reader is not None,
                message=message,
                user_tz=user_tz,
                person_today=today,
            )
        )
        if reader is not None:
            # Counts only (HOST's condition 4). The refusal's name beside the decision's
            # source is how a measured run counts the two cases Arch named (mail
            # 01MB9V0NHYN3A8MYAGDA4V7MVX): ``router_due_words_lost`` with ``router`` is
            # the two readings disagreeing and the router's date standing; with
            # ``none`` it is a hybrid prevented.
            logger.info(
                "todo_detail_read_outcome",
                refusal=getattr(reader, "refused_reason", None),
                source=decision.source,
                stands=self._reader_stands(decision, reader),
                reader_refused=decision.reader_refused,
                reader_due_overruled=decision.reader_due_overruled,
            )
        return decision

    @staticmethod
    def _router_returned_due_words(args: Any) -> bool:
        """Whether any of the router's date keys holds words at all. It reads nothing:
        it only saves the zone lookup on a create the router gave no date words for."""
        if not isinstance(args, dict):
            return False
        return any(
            isinstance(args.get(key), str) and args[key].strip()
            for key in TodoIntentHandlers.ROUTER_TODO_DUE_KEYS
        )

    def _arm_time_question(
        self,
        intent_service,
        session_id: str,
        user_id,
        task_text: str,
        question: Optional[str] = None,
    ) -> None:
        """#1648: arm the reminder time-clarify carrier beside the honest
        ask, so the answer turn binds at the offer seam instead of orphaning
        into the routing chain (where the floor roleplayed the save live).
        Best-effort: a store failure is logged and the ask still goes out —
        the copy never claims anything was armed. ``question`` (#1665): the
        rendered ask the caller is about to return, stored on the record."""
        if intent_service is None or not session_id:
            return
        try:
            intent_service.workflow_offer_service.set_pending_offer(
                session_id,
                build_reminder_time_offer(task_text, user_id, question=question),
                user_id=str(user_id) if user_id else None,
            )
        except Exception as e:  # silent-ok: #1648 — arming is additive; the honest ask must go out regardless; logged ERROR
            logger.error(
                "reminder_time_question_arm_failed",
                error=str(e),
                session_id=session_id,
            )

    def _arm_task_question(
        self,
        intent_service,
        session_id: str,
        user_id,
        original_message: str,
        question: Optional[str] = None,
    ) -> None:
        """#1654: arm the reminder task-clarify carrier beside the honest
        no-task ask (the #1648 shape, one question earlier), so the answer
        turn binds at the offer seam instead of orphaning into the routing
        chain. Best-effort: a store failure is logged and the ask still goes
        out — the copy never claims anything was armed. ``question``
        (#1665): the rendered ask the caller is about to return, stored on
        the record."""
        if intent_service is None or not session_id:
            return
        try:
            intent_service.workflow_offer_service.set_pending_offer(
                session_id,
                build_reminder_task_offer(original_message, user_id, question=question),
                user_id=str(user_id) if user_id else None,
            )
        except Exception as e:  # silent-ok: #1654 — arming is additive; the honest ask must go out regardless; logged ERROR
            logger.error(
                "reminder_task_question_arm_failed",
                error=str(e),
                session_id=session_id,
            )

    async def handle_create_reminder(
        self,
        intent: Intent,
        session_id: str,
        user_id: UUID,
        intent_service=None,
    ) -> str:
        """
        Issue #903: Handle "remind me to X" — creates a time-annotated todo.

        Extracts the reminder text and time from the message, creates a todo
        with reminder_date set, and confirms with the parsed time.

        #1648: ``intent_service`` (optional, back-compat default None) lets
        the time-clarify asks arm the ``reminder_time_question`` carrier so
        the answer turn binds at the offer seam. Callers without it still
        get the honest ask — just without the binding.
        """
        from services.intent_service.temporal_utils import (
            PAST_TODAY_PREFIX,
            UNREAD_DATE_PREFIX,
            parse_reminder_time,
        )

        original_message = intent.original_message or intent.context.get("original_message", "")

        from services.intent_service.write_confirm_words import bound_write_values

        # #2304 (Arch 11-06 13:23): a confirmed "yes" writes the task and the time its
        # question showed, bound at ask time; no second extraction or parse.
        bound = bound_write_values(intent, "create_reminder")

        # Extract reminder text (strip "remind me to/about", "set a reminder to", etc.)
        text = bound.get("text") or self._extract_reminder_text(original_message)
        if not text:
            # #1654: the no-task clarify is #1648's class one question
            # earlier — it must ARM the task-question carrier so the answer
            # (a bare task phrase) binds at the offer seam, never orphans
            # into the routing chain (PM hit this twice on 08-18 via the
            # colon-form parse misses; the parse miss itself stays #1606).
            # #1665: rendered ONCE, stored on the armed record, returned.
            ask = (
                "I didn't catch what you'd like to be reminded about. "
                "Tell me the task (for example: 'review the beta notes'), "
                "or give me the whole thing — 'remind me to check in with "
                "the team in 2 hours'."
            )
            self._arm_task_question(
                intent_service,
                session_id,
                user_id,
                original_message,
                question=ask,
            )
            return ask

        # Parse time from message — on the USER'S clock when a tz is stored
        # (#1572; captured at login from the browser). None → the pre-#1572
        # server anchor, unchanged.
        from services.utils.user_timezone import get_user_timezone

        user_tz = await get_user_timezone(user_id)
        if bound.get("when_at") and bound.get("when"):
            from datetime import datetime

            reminder_dt: Optional[Any] = datetime.fromisoformat(bound["when_at"])
            time_label = bound["when"]
        else:
            reminder_dt, time_label = parse_reminder_time(original_message, user_timezone=user_tz)

        # Issue #1490 invariant: parse_reminder_time returns None ONLY when
        # the message carried an explicit clock time it couldn't bind (e.g.
        # "at 25:99"). Never save with a silently-guessed default — echo the
        # unparsed time honestly and ask.
        # (RESTORED 2026-08-08: reverted by the arch-seat merge-drop incident,
        # d99b3d068/d5ae5484f — second casualty after the audit doc.)
        if reminder_dt is None:
            # #1648: BOTH honest asks arm the time-question carrier — the
            # answer turn ("at 3pm") must bind at the offer seam, never
            # orphan into the routing chain. #1665: the ask is rendered
            # ONCE, stored on the armed record, and returned — never two
            # renders that could drift.
            # #1562: explicit "today" + a clock time that has already passed
            # on the server clock — honest ask, never a silent roll to
            # tomorrow. (The server's clock is not the user's until
            # #1535/#747 lands, so this can fire while the time is still in
            # the user's future; the ask keeps the user in control either way.)
            if time_label.startswith(UNREAD_DATE_PREFIX):
                # Issue 2319: a written date the reader does not read. CXO's words;
                # nothing saved, nothing armed (the person sends the reminder again).
                from services.intent_service.reminder_copy import unread_date_statement

                return unread_date_statement(time_label[len(UNREAD_DATE_PREFIX) :])
            if time_label.startswith(PAST_TODAY_PREFIX):
                passed_time = time_label[len(PAST_TODAY_PREFIX) :]
                ask = (
                    f"Did you mean tomorrow? "
                    f"Say 'remind me at {passed_time} tomorrow' — or give me "
                    f"another time — and I'll set it."
                )
                self._arm_time_question(intent_service, session_id, user_id, text, question=ask)
                return (
                    f"I caught the task — **{markdown_literal(text)}** — but {passed_time} today "
                    f"has already passed on my clock. {ask}"
                )
            ask = _TIME_ASK  # #1665: one render, shared with the #1654 chain
            self._arm_time_question(intent_service, session_id, user_id, text, question=ask)
            return (
                f"I caught the task — **{markdown_literal(text)}** — but couldn't work out "
                f'the time from "{markdown_literal(time_label)}". {ask}'
            )

        try:
            todo = await self.todo_service.create_todo(
                user_id=user_id,
                text=text,
                priority="medium",
                reminder_date=reminder_dt,
                due_date=reminder_dt,
            )

            # #1987: same record as create_todo — "delete that reminder" the
            # turn after "Reminder saved: …" binds to THIS row.
            self._remember_created_todo(session_id, user_id, todo, "reminder")

            logger.info(
                "Reminder created",
                todo_id=str(todo.id),
                **utterance_fields(text, key="text"),
                reminder_date=str(reminder_dt),
                time_label=time_label,
                user_id=user_id,
            )

            # Format confirmation with time (#1648: factored to module level
            # so the time-answer seam shares the ONE real save confirmation —
            # per-line rationale comments live on _reminder_saved_message).
            return _reminder_saved_message(text, reminder_dt, time_label, user_tz=user_tz)

        except Exception as e:
            logger.error(
                "Reminder creation failed",
                error=str(e),
                user_id=user_id,
                exc_info=True,
            )
            return (
                "I had trouble saving that reminder. "
                "You can try again, or use 'add to-do: [your task]' as a fallback."
            )

    # Issue #1490: time expressions a reminder message may carry, shared by the
    # time-first patterns (skip them to find the task) and the trailing strip
    # (remove them from the saved todo text). Mirrors what parse_reminder_time
    # in temporal_utils can actually parse.
    _TIME_EXPR = (
        r"(?:tomorrow(?:\s+(?:morning|afternoon|evening))?|tonight|"
        r"this\s+(?:morning|afternoon|evening)|"
        r"next\s+week|"
        r"(?:next|on)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
        # Issue #1542: duration numbers are digit OR word form ("in two
        # hours", "in an hour"). DURATION_NUMBER_SRC is imported from
        # temporal_utils (non-capturing) so this stays mirrored with what
        # find_explicit_duration can actually bind.
        rf"in\s+{DURATION_NUMBER_SRC}\s+(?:minutes?|mins?|hours?|hrs?|days?)|"
        # Issue #1490 (inverted-order reopen): "at" forms now cover
        # noon/midnight and an optional TRAILING "today" ("at 9:41 today"),
        # plus bare "3pm"/"9:41am" and bare noon/midnight — mirroring what
        # find_explicit_clock_time can bind. (RESTORED 2026-08-08, merge-drop.)
        r"(?:today\s+)?at\s+(?:\d{1,2}(?::\d{2})?\s*(?:am|pm)?|noon|midnight)(?:\s+today)?|"
        r"\d{1,2}(?::\d{2})?\s*(?:am|pm)|"
        r"noon|midnight)"
    )

    def _extract_reminder_text(self, message: str) -> Optional[str]:
        """
        Issue #903: Extract the actionable text from a reminder request.

        Strips command phrases like "remind me to", "set a reminder to", etc.

        Issue #1490: also handles [time-first, task-after-'to'] ordering
        ("remind me tomorrow at 3pm to review the PR"), trailing punctuation,
        and compound trailing time expressions ("tomorrow at 3pm").
        """
        import re

        time_expr = self._TIME_EXPR

        # Order matters — try most specific patterns first.
        # Time-first variants (Issue #1490) precede the generic forms: the
        # generic forms can't match them ('to|about' must directly follow the
        # command phrase), and the time-first forms can't match task-first
        # messages (a time expression must directly follow the command phrase),
        # so neither shadows the other.
        patterns = [
            rf"(?:please\s+)?remind\s+me\s+(?:{time_expr}\s+)+(?:to|about)\s+(.+)",
            rf"(?:please\s+)?set\s+(?:a\s+)?reminder\s+(?:for\s+)?(?:{time_expr}\s+)+(?:to|about)\s+(.+)",
            rf"(?:please\s+)?create\s+(?:a\s+)?reminder\s+(?:for\s+)?(?:{time_expr}\s+)+(?:to|about)\s+(.+)",
            r"(?:please\s+)?remind\s+me\s+(?:to|about)\s+(.+)",
            r"(?:please\s+)?set\s+(?:a\s+)?reminder\s+(?:to|for|about)\s+(.+)",
            r"(?:please\s+)?create\s+(?:a\s+)?reminder\s+(?:to|for|about)\s+(.+)",
            r"don'?t\s+let\s+me\s+forget\s+(?:to\s+)?(.+)",
            r"(?:i\s+)?need\s+to\s+remember\s+to\s+(.+)",
        ]

        message_lower = message.lower().strip()
        for pattern in patterns:
            match = re.search(pattern, message_lower)
            if match:
                # Strip trailing punctuation and time expressions so the todo
                # text is clean (#1490; shared with the #1654 task-answer
                # seam via the module-level helper).
                text = _strip_trailing_time_expressions(match.group(1).strip())
                # #1679: "set a reminder for tomorrow at 3pm" matches the
                # generic 'for'-form with group(1)="tomorrow at 3pm"; the
                # trailing strip sheds "at 3pm" but a LEADING time word has no
                # preceding whitespace to anchor on, leaving the residue
                # "tomorrow" — which then saved as a reminder literally titled
                # "tomorrow". A pure-time residue is NO task: return None so
                # the #1654 task-clarify carrier asks, instead of saving a
                # time expression as the thing to be reminded of.
                if text and not _is_pure_time_expression(text):
                    return text

        return None

    async def handle_list_reminders(self, intent: Intent, session_id: str, user_id: UUID) -> str:
        """
        Issue #1521: Handle "what reminders do I have?" — list the STORED
        reminders instead of misrouting to the temporal/calendar answer.

        Reads this user's active todos (owner-scoped via user_id, the #1493
        discipline) and reports the ones carrying a reminder_date, split into
        due-now/overdue vs upcoming. Both sides of the due-ness comparison are
        normalized aware-UTC per the #1491/#1429 guard shape (naive rows from
        tz-dropping backends are assumed UTC via ensure_utc, never TypeError).
        """
        from datetime import datetime, timezone

        from services.utils.datetime_utils import ensure_utc

        try:
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)

            reminders = [
                todo
                for todo in todos
                if getattr(todo, "reminder_date", None) is not None and not todo.completed
            ]

            logger.info(
                "Reminder list retrieved",
                user_id=user_id,
                todo_count=len(todos),
                reminder_count=len(reminders),
            )

            if not reminders:
                # Pattern-073 discipline: describe what was actually queried
                # (saved reminders), not a categorical "nothing scheduled".
                return (
                    "I checked your saved reminders and there are none right now. "
                    "You can set one with 'remind me to [task] tomorrow at 9am'."
                )

            now = datetime.now(timezone.utc)
            due: List[tuple] = []
            upcoming: List[tuple] = []
            for todo in reminders:
                when = ensure_utc(todo.reminder_date)
                (due if when <= now else upcoming).append((when, todo))
            due.sort(key=lambda pair: pair[0])
            upcoming.sort(key=lambda pair: pair[0])

            # #1572: render each line on the user's clock when a tz is
            # stored ("4:00 PM PDT"), else the labeled-UTC face unchanged
            # (#1521's honest label). Due-ness math above stays UTC.
            from services.utils.user_timezone import get_user_timezone

            user_tz = await get_user_timezone(user_id)

            # 1943 (CXO's rule, 2026-10-06): the list is NUMBERED, due first,
            # and exactly what was shown is recorded on the session so an
            # ordinal ("the first three", "#2") can resolve against it — and
            # against nothing else.
            ordered = list(due) + list(upcoming)
            numbers = {todo.id: i + 1 for i, (_when, todo) in enumerate(ordered)}

            def _line(when, todo) -> str:
                return f"{numbers[todo.id]}. **{markdown_literal(todo.text)}** — {_format_reminder_when(when, user_tz)}"

            count = len(reminders)
            parts = [f"You have {count} reminder{'s' if count != 1 else ''} saved:"]
            # The blank line after each header is load-bearing (CXO's render check,
            # 10-06): under CommonMark an ordered list may interrupt a paragraph only
            # when it starts at 1, so "📅 Upcoming:" followed directly by "3. …" rendered
            # as one run-on paragraph. With the blank line, marked emits <ol start="3">
            # and the screen shows the same numbers the handler remembers.
            if due:
                parts.append("\n⏰ Due now:\n")
                parts.extend(_line(when, todo) for when, todo in due)
            if upcoming:
                parts.append("\n📅 Upcoming:\n")
                parts.extend(_line(when, todo) for when, todo in upcoming)
            self._remember_numbered_list(
                session_id,
                user_id,
                "reminders",
                [todo.id for _w, todo in ordered],
                [todo.text for _w, todo in ordered],
            )
            return "\n".join(parts)

        except Exception as e:  # silent-ok: logged at error w/ exc_info; user gets honest trouble-loading copy, never a false "no reminders" (#1425)
            logger.error(
                "Reminder list retrieval failed", error=str(e), user_id=user_id, exc_info=True
            )
            # #1425 discipline: a source failure must read as trouble-loading,
            # never as "no reminders".
            return (
                "I had trouble loading your reminders right now. "
                "You can try 'what reminders do I have?' again in a moment."
            )

    async def handle_list_todos(self, intent: Intent, session_id: str, user_id: UUID) -> str:
        """Handle: "show my todos" or "list todos" - shows active todos from database.

        Issue #904: "show all my todos" includes completed items. Issue 2660 (Arch
        2026-12-12): whether done items are wanted is the selector's ``all`` outcome,
        not a list of typed phrases (the list held only the unhyphenated spelling). The
        open list is read concurrently with the selector, as before; ``all`` and
        ``completed`` read once more with done rows included. A failed selector gives
        the open list.
        """
        original_message = intent.original_message or intent.context.get("original_message", "")
        # #2219 / #2295 (Arch 11-06 07:31, option (b)): the router picked the list op;
        # whether the person wants the list, only the next todo or only the completed
        # ones is resolved op-locally, CONCURRENTLY with the read (#2250's shape: the
        # turn pays the slower of the two). Started on the router's pick, never on words.
        selector_task = asyncio.ensure_future(
            self._resolve_list_selection(original_message, user_id)
        )
        try:
            include_completed = False

            # Get todos from database
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)

            try:
                # #2219 (Arch 11-06 07:54): a hard ceiling above the measured range
                # (1.0 to 1.9 s); it fires only on provider trouble, never inside the
                # normal range, so the same ask never answers differently by timing.
                selection = await asyncio.wait_for(selector_task, timeout=SELECTOR_CEILING_S)
            except asyncio.TimeoutError:
                logger.warning("todo_selector_ceiling", ceiling_s=SELECTOR_CEILING_S)
                selection = SimpleNamespace(outcome="failed")
            if selection.outcome == "next":
                open_todos = [t for t in todos if not _todo_is_done(t)]
                if not open_todos:
                    return (
                        "I checked your active to-dos and there are none. "
                        "If something comes to mind, just say 'add to-do: [task]'."
                    )
                return format_next_todo_line(open_todos)
            if selection.outcome == "completed":
                rows = await self.todo_service.list_todos(user_id=user_id, include_completed=True)
                return format_completed_todos([t for t in rows if _todo_is_done(t)])
            if selection.outcome == "all":
                # Issue 2660: the person asked for done items too.
                include_completed = True
                todos = await self.todo_service.list_todos(user_id=user_id, include_completed=True)
            # #2151 TODO-CAP: TodoPage says whether the window was full (a plain list: no).
            capped = bool(getattr(todos, "capped", False))

            logger.info(
                "Todo list retrieved",
                user_id=user_id,
                count=len(todos),
                capped=capped,
                include_completed=include_completed,
            )

            # Format with consciousness
            # Issue 2794: a dated line says its date, in the person's own day (this
            # turn's, set by the load above; ensured here for a service that is not
            # the wrapper).
            from services.intent_service.person_day_todos import ensure_turn_day

            await ensure_turn_day(user_id)
            reply = format_todo_list_conscious(todos, include_completed=include_completed)
            if todos:
                self._remember_todo_list_lines(session_id, user_id, todos)
            if capped:
                # #2151 TODO-CAP (CXO 10-23 17:55): a silent cap reads as the whole list.
                # CXO 11-14: "todos", the noun the list's own header uses ("You
                # have N open todos"); "tasks" changed the noun inside one reply.
                reply = f"{reply}\n\nShowing your first {len(todos)} to-dos."
            return reply

        # #1423: narrowed from `except Exception` — expected failures are DB-layer
        # (unreachable/timeout), covered by SQLAlchemyError. Code bugs (e.g. in the
        # conscious formatter) now propagate to the route's degradation boundary
        # instead of vanishing into "try again in a moment".
        except (SQLAlchemyError, OSError) as e:
            # #2250's rule: the selector task must not dangle past a failed read.
            selector_task.cancel()
            logger.error("Todo list retrieval failed", error=str(e), user_id=user_id, exc_info=True)
            return "I had trouble loading your to-dos right now. You can try 'show my to-dos' again in a moment, or add a new one with 'add to-do: [task]'."
        except BaseException:
            # #2250 (Arch 13:13): a cancelled turn stays cancelled; never wait on the selector.
            if not selector_task.done():
                selector_task.cancel()
            raise

    async def project_status_todos(self, session_id: str, user_id: UUID, project: Any) -> str:
        """#2301 (handler-only; Arch and CXO 11-20): the open todos of ONE project
        (a ``ProjectRef``, the person's own, by id) for the status reply. The main
        list's own render under CXO's header; the shown lines are recorded as the
        last numbered list, so "complete the first one" binds to what was shown.
        A failed read RAISES: the caller says CXO's couldn't-check line."""
        from services.consciousness.todo_consciousness import format_todo_list_grouped
        from services.intent_service.project_status_todos import (
            CAP_LINE,
            NO_OPEN_TODOS_LINE,
            OPEN_TODOS_HEADER,
        )

        todos = await self.todo_service.list_todos(
            user_id=user_id, include_completed=False, project_id=str(project.id)
        )
        logger.info("Project status todos retrieved", user_id=user_id, count=len(todos))
        if not todos:
            return NO_OPEN_TODOS_LINE
        from services.intent_service.person_day_todos import ensure_turn_day

        await ensure_turn_day(user_id)  # issue 2794
        reply = format_todo_list_grouped(
            todos, header=OPEN_TODOS_HEADER.format(project=project.name)
        )
        self._remember_todo_list_lines(session_id, user_id, todos)
        if bool(getattr(todos, "capped", False)):
            reply = f"{reply}\n\n" + CAP_LINE.format(count=len(todos), project=project.name)
        return reply

    async def _dated_line_delete_result(
        self, title: str, due: Any, noun: str, user_id: Any
    ) -> Optional[str]:
        """Issue 2794 (CXO): the result line after one copy of a DATED grouped line was
        deleted, when the confirm said its date (``due``): the count is of open rows
        with that title, read now. None when the confirm carried no date, the read
        fails, or none is left: the caller's own words stand."""
        if not due:
            return None
        try:
            rows = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
        except Exception as e:  # silent-ok: logged by type; the caller's own result line stands
            logger.warning("dated_line_delete_count_failed", error_type=type(e).__name__)
            return None
        left = sum(1 for t in rows or [] if getattr(t, "text", None) == title)
        if left < 1:
            return None
        return one_copy_deleted_from_dated_line(title, str(due), left, noun)

    async def _one_row_shared_title_delete_result(
        self, title: str, due: Any, noun: str, user_id: Any
    ) -> Optional[str]:
        """Issue 2821 (CXO): the result line after a ONE-row line was deleted, when its
        question said its date (``due``) because another line shares the title: the
        count is of open rows with that title, read now. None when the question carried
        no date, the read fails, the page read is capped (more rows matched than it
        holds), or none is left: the caller's own words stand."""
        if not due:
            return None
        try:
            rows = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
        except Exception as e:  # silent-ok: logged by type; the caller's own result line stands
            logger.warning("one_row_delete_count_failed", error_type=type(e).__name__)
            return None
        if getattr(rows, "capped", False):
            # Arch (01MAPRDWE5SJDA45YZCM7EJ523): a capped page holds only part of the
            # list, so a count from it can be short. Say no number: the old line stands.
            return None
        left = sum(1 for t in rows or [] if getattr(t, "text", None) == title)
        if left < 1:
            return None
        return one_row_deleted_from_shared_title(title, str(due), left, noun)

    async def _resolve_list_selection(self, message: str, user_id: Any):
        """#2219 / #2295: the op-local selector call (``todo_select_resolve``). Its own
        failures are outcome ``failed`` (today's list); this guards the client's build."""
        from services.intent_service.todo_select_resolve import (
            OUTCOME_FAILED,
            TodoSelection,
            resolve_todo_selection,
        )

        try:
            if getattr(self, "_llm_client", None) is None:
                from services.llm.clients import LLMClient

                self._llm_client = LLMClient()
            return await resolve_todo_selection(
                message, llm_service=self._llm_client, user_id=str(user_id) if user_id else None
            )
        except Exception as e:  # silent-ok: logged; the person gets today's list
            logger.warning("todo_selector_unavailable", error_class=type(e).__name__)
            return TodoSelection(outcome=OUTCOME_FAILED)

    async def handle_next_todo(self, intent: Intent, session_id: str, user_id: UUID) -> str:
        """Handle: "what's my next todo?" or "next task" - shows highest priority todo."""
        try:
            # Get active todos from database (already sorted by priority)
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)

            logger.info("Next todo retrieved", user_id=user_id, has_todos=len(todos) > 0)

            if not todos:
                # Issue #1096 slice 3 (Pattern-073 discipline): describe what
                # was actually queried ("active todos") rather than the
                # categorical "nothing pending" (which would imply "nothing
                # pending in your life").
                return (
                    "I checked your active to-dos and there are none. "
                    "If something comes to mind, just say 'add to-do: [task]'."
                )

            # Get the first todo (highest priority due to sorting in repository)
            next_todo = todos[0]

            # Format with consciousness
            return format_next_todo_conscious(next_todo, len(todos))

        except Exception as e:
            logger.error("Next todo retrieval failed", error=str(e), user_id=user_id, exc_info=True)
            return "I had trouble finding your next to-do right now. You can try 'show my to-dos' to see your full list, or ask again in a moment."

    async def handle_complete_todo(
        self,
        intent: Intent,
        session_id: str,
        user_id: UUID,
        offer_service: Any = None,
        principal: Optional[str] = None,
    ) -> str:
        """Handle: "mark todo 1 as complete" or "complete the PR review todo"

        Issue #904: Supports both number-based and fuzzy text-based matching.
        Number path: "mark todo 3 as complete" → completes todo #3 by position.
        Text path: "complete the PR review" → fuzzy matches against todo texts.

        Issue #1914: the message is first split at an unquoted clause
        boundary ("...and leave the second one pending") — the trailing
        clause is an explicit no-op, acknowledged in the reply but never
        acted on and never folded into the completion target. When the
        surviving target is ordinal/positional ("the first one", "#2"),
        it's bound by POSITION against the due-reminder candidates (the
        same source the floor's "flagging N reminders" copy renders from)
        via the shared #1906 pick-target binder, before falling back to
        fuzzy text matching.
        """
        # Note: original_message may be in intent.original_message OR intent.context["original_message"]
        # depending on how the Intent was created (Issue #744)
        original_message = intent.original_message or intent.context.get("original_message", "")
        primary_message, noop_tail = _split_completion_clause(original_message)

        def _reply(message: str) -> str:
            # #1914: acknowledge a trailing no-op clause once, on every
            # return path — never silently dropped, never acted on.
            if noop_tail:
                return f"{message} Left the other one as is."
            return message

        try:
            # Get user's todo list
            todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)

            if not todos:
                return _reply(
                    "You don't have any active to-dos to complete. "
                    "Add one with 'add to-do: [task]' first."
                )

            # Issue 2864 change A: the overdue ask describes a row; it never reaches
            # the number or the name paths below.
            overdue_reply = await self._overdue_reference_reply(
                intent, [], session_id, user_id, offer_service, principal, todos=list(todos)
            )
            if overdue_reply is not None:
                return _reply(overdue_reply[0])

            # #2219 Gap A (Arch 11-06 17:52; PA's served run on 34efff2af8): after a
            # grouped "show my todos", numbers and match lists read the lines shown.
            from services.intent_service.destructive_confirm import _shown_line_numbering

            shown_lines = _shown_line_numbering(session_id, principal or user_id, todos)

            # Path 1: Try number-based matching first
            todo_number = self._extract_todo_id(primary_message)
            if todo_number is not None and shown_lines:
                try:
                    line_idx = int(todo_number) - 1
                except ValueError:
                    line_idx = -1
                line = shown_lines[line_idx] if 0 <= line_idx < len(shown_lines) else []
                if not line:
                    return _reply(
                        f"I couldn't find to-do #{todo_number} on the list I showed you. "
                        "Say 'show my to-dos' to see it again."
                    )
                if len(line) > 1:
                    question, _armed = self._ask_group_line(
                        "complete",
                        line,
                        conversation_noun(original_message, "todos"),
                        original_message,
                        session_id,
                        offer_service,
                        principal,
                        others=[t for ln in shown_lines for t in ln],
                    )
                    return question
                todo = line[0]
            elif todo_number is not None:
                # Issue 2854 (Arch 2026-12-26, mail 01MAT2H9PREXJ8PH61RMEDXW9B): a number
                # with no list shown points at nothing the person saw, so it never binds
                # a row in stored order. The router road's reply (issue 2046, armed by
                # 2318): nothing changes, and the list is shown numbered and bound.
                no_list_reply, _armed = self._no_list_ordinal_pick(
                    todos,
                    conversation_noun(original_message, None),
                    "complete",
                    "",
                    original_message,
                    session_id,
                    principal or user_id,
                    offer_service,
                )
                return _reply(no_list_reply)
            else:
                # Path 2: Fuzzy text matching (Issue #904)
                completion_text = self._extract_completion_text(primary_message)
                if not completion_text:
                    return _reply(
                        "Which to-do would you like to complete? "
                        "Try 'complete to-do 1' or 'complete the [description]'."
                    )

                if _is_pronoun_only_target(completion_text):
                    # #2328 (CXO 11-10 17:36): "them" / "it" is no todo title. Ask which
                    # one, armed, never a not-found for a word that names nothing.
                    question, _armed = self._pronoun_target_pick(
                        todos,
                        shown_lines,
                        original_message,
                        session_id,
                        principal or user_id,
                        offer_service,
                    )
                    return _reply(question)

                # #1943 step 6 (Arch's (a), 2026-10-08): the #1914 ordinal binder that
                # bound "the first one" / "the last one" / "#2" by POSITION against the
                # due reminders is RETIRED now that complete_todo is live on alpha —
                # the ROUTER names the targets and handle_complete_todo_targets resolves
                # them against the numbered list last shown (CXO's scope rule). This
                # legacy path only runs when the router named no targets; an ordinal
                # here falls through to the honest "couldn't find" below.
                todo = None

                # #1930 (CXO's 2026-10-04 ruling §1): an ambiguous text
                # target (more than one plausible match) asks WHICH one —
                # disambiguation, separate from the #1190 consent gate.
                # Reuses the SAME resolver the delete gate already asks
                # with (resolve_named_todo_target, destructive_confirm.py's
                # named-target leg) rather than building a new picker; a
                # unique exact-word-set match still collapses to one
                # (resolve_named_todo_target's own contract), so this is
                # behaviour-preserving for every single-match case the old
                # single-best-match helper handled (removed, issue 2866).
                if todo is None:
                    matches = resolve_named_todo_target(completion_text, todos)
                    if len(matches) > 1:
                        # Arch 11-06 17:52: one rule for naming a todo across ops, the
                        # delete gate's #2169 word subset (every named word in the title).
                        named_words = _meaningful_words(completion_text)
                        matches = [t for t in matches if named_words <= _meaningful_words(t.text)]
                    if len(matches) > 1 and shown_lines:
                        line_of = {
                            str(t.id): n for n, line in enumerate(shown_lines, 1) for t in line
                        }
                        hit = sorted({line_of[str(t.id)] for t in matches if str(t.id) in line_of})
                        if hit and all(str(t.id) in line_of for t in matches):
                            if len(hit) == 1:
                                question, _armed = self._ask_group_line(
                                    "complete",
                                    shown_lines[hit[0] - 1],
                                    conversation_noun(original_message, "todos"),
                                    original_message,
                                    session_id,
                                    offer_service,
                                    principal,
                                    others=[t for ln in shown_lines for t in ln],
                                )
                                return question
                            # #2219 Gap A follow-up (CXO 11-06 18:32/18:47; Arch 18:45):
                            # several shown lines → the ARMED #1987 pick over those
                            # lines, labelled by the numbers the person saw.
                            from services.intent_service.delete_todo_pick import (
                                VERB_COMPLETE,
                                arm_named_line_pick,
                            )
                            from services.intent_service.destructive_confirm import (
                                named_line_pick_unarmable,
                            )

                            pick = arm_named_line_pick(
                                VERB_COMPLETE,
                                original_message,
                                session_id,
                                principal,
                                user_id,
                                [shown_lines[n - 1] for n in hit],
                                hit,
                                offer_service,
                            )
                            return pick or _reply(named_line_pick_unarmable(len(hit), "complete"))
                    if len(matches) > 1:
                        # #2219 (CXO 11-06 19:22): no list shown. Identical copies are
                        # ONE line (one-or-all); different todos, the ARMED pick over the
                        # matches numbered 1..k. Never an unarmed list (#1730).
                        from services.intent_service.delete_todo_pick import (
                            VERB_COMPLETE,
                            arm_named_line_pick,
                            match_lines,
                        )
                        from services.intent_service.destructive_confirm import (
                            named_line_pick_unarmable,
                        )

                        lines = match_lines(matches, todos)
                        if len(lines) == 1:
                            question, _armed = self._ask_group_line(
                                "complete",
                                lines[0],
                                conversation_noun(original_message, "todos"),
                                original_message,
                                session_id,
                                offer_service,
                                principal,
                                others=todos,
                            )
                            return question
                        pick = arm_named_line_pick(
                            VERB_COMPLETE,
                            original_message,
                            session_id,
                            principal,
                            user_id,
                            lines,
                            None,
                            offer_service,
                        )
                        return pick or _reply(named_line_pick_unarmable(len(lines), "complete"))
                    todo = matches[0] if matches else None
                    if todo is not None and not named_title_exactly(completion_text, todo.text):
                        # Issue 2854 (Arch 2026-12-26): a lone row completes at once only
                        # when the words named equal its title's. Any other single match
                        # is a guess, and gets the router road's one-item confirm.
                        question, _armed = self._ask_before_loose_complete(
                            intent,
                            todo,
                            [t.text for t in todos if t.id != todo.id],
                            session_id,
                            offer_service,
                            principal,
                        )
                        return _reply(question)

                if todo is None and shown_lines:
                    # #2219 Gap A follow-up (CXO 11-06 18:32): after the list, the miss
                    # names what was asked for, as the code extracted it.
                    from services.intent_service.destructive_confirm import named_line_no_match

                    return _reply(named_line_no_match(completion_text))

                if todo is None:
                    return _reply(
                        f"I couldn't find a to-do matching '{markdown_literal(completion_text)}'. "
                        "Try 'show my to-dos' to see your list, then "
                        "'complete to-do [number]'."
                    )

            if todo is None:  # every branch above returned or bound; this narrows the type (1947)
                return _reply(
                    "I couldn't work out which to-do you meant. Try 'show my to-dos' first."
                )

            # Mark as complete
            # #1436: domain Todo.id is a str(uuid4); the service is typed UUID.
            # Same value either way — this makes the contract explicit.
            completed_todo = await self.todo_service.complete_todo(
                todo_id=UUID(todo.id), user_id=user_id
            )

            if completed_todo:
                logger.info("Todo completed", todo_id=str(todo.id), user_id=user_id)
                return _reply(format_todo_completed_conscious(completed_todo))
            else:
                return _reply("I couldn't complete that to-do. It might have been deleted.")

        except Exception as e:
            logger.error("Todo completion failed", error=str(e), user_id=user_id, exc_info=True)
            return _reply(
                "I had trouble marking that as complete. You can try again with "
                "'complete to-do [number]', or say 'show my to-dos' to check the list first."
            )

    async def handle_delete_todo(
        self,
        intent: Intent,
        session_id: str,
        user_id: UUID,
        offer_service: Any = None,
        principal: Optional[str] = None,
    ) -> str:
        """Handle: "delete todo 3" or "remove todo about meeting"

        #1987 half 2: ``offer_service`` / ``principal`` (passed by the rail
        entry point) let the no-number ask list the candidates numbered and
        ARM the pick via the #846 store (``delete_todo_pick.arm_delete_pick``).
        """
        # #1666: a rail-confirmed delete carries the todo resolved AT ASK TIME
        # (destructive_confirm.build_todo_delete_confirmation stashed it before
        # the #1190 gate asked 'Delete todo N: "text"?'). Delete exactly what
        # the user confirmed — never a positional re-resolve of "todo N"
        # against a list that may have shifted between the ask and the yes.
        # Honored ONLY together with the confirmed marker: an unconfirmed
        # intent never carries a usable binding.
        from services.intent_service.destructive_confirm import (
            CONFIRMED_CONTEXT_KEY,
            RESOLVED_TODO_CONTEXT_KEY,
        )

        _ctx = intent.context or {}
        _resolved = _ctx.get(RESOLVED_TODO_CONTEXT_KEY)
        if _resolved and _ctx.get(CONFIRMED_CONTEXT_KEY):
            try:
                deleted = await self.todo_service.delete_todo(
                    todo_id=UUID(_resolved["todo_id"]), user_id=user_id
                )
            except Exception as e:  # silent-ok: error-logged with exc_info; user gets honest failure copy, no silent default (#1666 gate path)
                logger.error("Todo deletion failed", error=str(e), user_id=user_id, exc_info=True)
                return "I had trouble removing that to-do. You can try again with 'delete to-do [number]', or say 'show my to-dos' to verify the list."
            # Issue 2046: the same result line the numbered leg says (D4), in
            # the noun the confirm used.
            _noun = _resolved.get("noun") or "reminder"
            if deleted:
                logger.info("Todo deleted", todo_id=str(_resolved["todo_id"]), user_id=user_id)
                _copies = int(_resolved.get("copies") or 1)
                if _copies > 1:
                    _dated = await self._dated_line_delete_result(
                        _resolved["text"], _resolved.get("line_due"), _noun, user_id
                    )
                    if _dated is not None:
                        return _dated
                    # #2219 (CXO 11-06 08:30): one copy of a grouped line; say what's left.
                    return one_copy_result("delete", _resolved["text"], _copies - 1)
                from services.intent_service.destructive_confirm import ONE_ROW_DUE_KEY

                _shared = await self._one_row_shared_title_delete_result(
                    _resolved["text"], _resolved.get(ONE_ROW_DUE_KEY), _noun, user_id
                )
                if _shared is not None:
                    return _shared
                return _delete_summary([_resolved["text"]], [], [], _noun)
            return _delete_summary([], [(_resolved["text"], "already gone")], [], _noun)

        # #2294 (Arch 11-06 08:06): ``delete_item`` is the legacy classifier's invented
        # noun for "delete the first one" (and ``delete_items`` its plural, Arch 15:59). It reaches the todo delete path only when
        # this session just showed a numbered todo or reminder list; with none, an
        # honest ask and no presumption that the person meant todos.
        if intent.action in ("delete_item", "delete_items"):
            from services.intent_service.delete_todo_pick import (
                DELETE_ITEM_NO_LIST_ASK,
                arm_delete_kind_choice,
                last_numbered_list,
            )

            if last_numbered_list(session_id, principal or user_id) is None:
                # #2321 (Arch 14:41 (d); CXO 14:44): no presumption of todos — a kind
                # the person named ("delete the second reminder") goes straight to that
                # kind's no-list reply; otherwise the armed todos-or-reminders choice.
                from services.intent_service.reminder_copy import said_noun

                _asked = intent.original_message or (intent.context or {}).get(
                    "original_message", ""
                )
                _kind = said_noun(_asked)
                if _kind:
                    _active = await self.todo_service.list_todos(
                        user_id=user_id, include_completed=False
                    )
                    _reply, _armed = self._no_list_ordinal_pick(
                        list(_active or []),
                        _kind,
                        "delete",
                        "",
                        _asked,
                        session_id,
                        principal or str(user_id),
                        offer_service,
                    )
                    return _reply
                _choice = arm_delete_kind_choice(
                    _asked, session_id, principal or str(user_id), offer_service
                )
                return _choice or DELETE_ITEM_NO_LIST_ASK

        # Note: original_message may be in intent.original_message OR intent.context["original_message"]
        # depending on how the Intent was created (Issue #744)
        original_message = intent.original_message or intent.context.get("original_message", "")
        todo_number = self._extract_todo_id(original_message)
        if not todo_number:
            # #1987 half 2 (CXO's bar + Arch's condition): list the known
            # candidates numbered IN the question and arm the pick through
            # the #846 store, so the answer ("2", "the first one", a title)
            # binds against exactly the rows the question named. None →
            # the ask cannot be armed here (no session / no store / list
            # read failed): an instruction, not a question — never an
            # unarmed ask (#1766 / #2000 census).
            from services.intent_service.delete_todo_pick import arm_delete_pick

            armed = await arm_delete_pick(
                original_message, session_id, principal, user_id, self.todo_service, offer_service
            )
            if armed is not None:
                return armed
            return "Tell me which to-do to remove — 'delete to-do [number]' works, or say 'show my to-dos' to see the list."

        # Issue 2675 (Arch's ruling 2026-12-13, ADR-080: code decides permission, at
        # the write): this leg never deletes. It used to read a fresh open-only list and
        # delete by position at once, trusting that a gate upstream had asked. On beta
        # 1e05be911a a turn reached it with nothing asked and a to-do the person was
        # never asked about was removed. The number now goes to the router-target
        # path's own resolver, which reads it against the list the person last saw and
        # always arms the one-item question. The only delete left in this function is
        # the confirmed, bound one above.
        try:
            idx = int(todo_number) - 1
        except ValueError:
            return f"'{markdown_literal(todo_number)}' doesn't look like a number. Try: 'delete to-do 1'"
        if self._recall_numbered_list(session_id, principal or user_id) is None:
            # No list was shown, so the number can only mean a row of the open list.
            # Past its end, the same honest miss as before (read-only, nothing armed).
            try:
                todos = await self.todo_service.list_todos(user_id=user_id, include_completed=False)
            except (
                Exception
            ) as e:  # silent-ok: error-logged with exc_info; the reply says nothing was deleted
                logger.error("Todo lookup failed", error=str(e), user_id=user_id, exc_info=True)
                return NUMBERED_DELETE_LOOKUP_FAILED
            if idx < 0 or idx >= len(todos):
                return (
                    f"I couldn't find to-do #{todo_number}. You have {len(todos)} active "
                    f"to-do{'s' if len(todos) != 1 else ''}."  # #2129
                )
        return await self._ask_before_numbered_delete(
            intent, str(todo_number), session_id, user_id, offer_service, principal
        )

    async def _ask_before_numbered_delete(
        self,
        intent: Intent,
        todo_number: str,
        session_id: Optional[str],
        user_id: UUID,
        offer_service: Any,
        principal: Optional[str],
    ) -> str:
        """The question for "delete to-do N" when nothing upstream asked it (issue
        2675). Resolution, wording and arming are ``handle_delete_todo_targets``'s, with
        the number as its one target. Nothing is deleted here on any path."""
        context = {
            k: v
            for k, v in (intent.context or {}).items()
            if k not in (BATCH_DELETE_IDS_KEY, BATCH_DELETE_TEXTS_KEY, BATCH_DELETE_LEFT_KEY)
        }
        from services.intent_service.destructive_confirm import (
            CONFIRMED_CONTEXT_KEY,
            RESOLVED_TODO_CONTEXT_KEY,
        )

        # A marker with no binding confirms nothing: the ask below must not inherit it.
        context.pop(CONFIRMED_CONTEXT_KEY, None)
        context.pop(RESOLVED_TODO_CONTEXT_KEY, None)
        if offer_service is None or not session_id:
            # No way to hold the answer: never ask what nothing can pop, never delete.
            return NUMBERED_DELETE_NOT_ASKED
        context["inversion_args"] = {"targets": [todo_number]}
        asking = Intent(
            category=intent.category,
            action=intent.action,
            original_message=intent.original_message or context.get("original_message", ""),
            confidence=intent.confidence,
            context=context,
        )
        try:
            asked = await self.handle_delete_todo_targets(
                asking, session_id, user_id, offer_service, principal
            )
        except (
            Exception
        ) as e:  # silent-ok: error-logged with exc_info; the reply says nothing was deleted
            logger.error("numbered_delete_ask_failed", error=str(e), user_id=user_id, exc_info=True)
            return NUMBERED_DELETE_LOOKUP_FAILED
        if asked is None:
            return NUMBERED_DELETE_NOT_ASKED
        return asked[0]

    # #1693: the create-todo command TOKEN — 'todo', 'to-do', or 'to do'.
    # Accepted in the command position ONLY (the pattern lead-in), never by
    # normalizing the whole message: a pre-extraction rewrite of 'to do' →
    # 'todo' would corrupt captured task text ("add todo: remember to do
    # laundry" must save "remember to do laundry", not "remember todo
    # laundry").
    _TODO_TOKEN = r"to[-\s]?do"
    # #1693: separator between the token and the task text — colon
    # (existing), dash/en-dash/em-dash ('new todo - water the plants'), or
    # plain whitespace ('add todo buy oat milk', unchanged).
    _TODO_SEP = r"(?:\s*[:\-–—]\s*|\s+)"

    #: The router's arg keys for one todo's title, in the order they are read (2411).
    #: Issue 2843 (Arch, mail 01MASGY4NP7SF39Y59HMSE2C9C): ``title`` is read last.
    #: Measured 2026-12-26 on the served catalog: the router named the title ``title``
    #: in 21 of 24 titled create samples, and a create with ``title`` and a date
    #: counted as "no title" and was asked to say it all again.
    #: Issue 2938 (Arch, mail 01MB7ACWK2JM31ERNSGCEQ904A): ``description`` is read last.
    #: Measured 2026-12-31: "I need a to-do to read the contract due friday" comes back
    #: with its task under ``description`` and no other title key, 6 of 6, so nothing
    #: was written and the person was asked again. An argument-name alias like ``task``
    #: and ``title``: the same word guard, no binder. The first non-empty key wins, so a
    #: turn that carries an earlier key keeps it.
    ROUTER_TODO_TEXT_KEYS = ("text", "task", "title", "description")
    #: The router arg that holds a list of titles (issue 2094), read by
    #: ``_router_todo_items``.
    ROUTER_TODO_ITEMS_KEY = "items"
    #: Issue 2525 (Arch, 2026-12-05): OpenAI's router returns a list of titles for one
    #: create message under ``targets`` (6 of 6 on "Add three todos for the launch: …").
    #: Read by ``_router_todo_items`` only when ``items`` and ``titles`` are absent.
    ROUTER_TODO_TARGETS_KEY = "targets"

    #: Issue 2524: the router's key for the words that say when a todo is due.
    ROUTER_TODO_DUE_KEY = "due"
    # Issue 2788 (Arch, mail 01MAGCM9HAB6V2QEBD73G9DPK2): the router does not always
    # name the date under ``due``. Measured 2026-12-22, "create a to-do for tomorrow":
    # ``when`` 11 of 12, ``due_date`` 1. Read under the other two, the words were
    # dropped: "add a to-do to call the dentist tomorrow" stored "call the dentist"
    # with no date and no word about it (served, beta 71f3b29ec1). An argument-key
    # alias, as ``task`` is for the title (issue 2411): the ONE list of keys, in the
    # order they are tried. It reads no meaning from the person's words.
    #
    # Issue 2797 (Arch, mail 01MAJQV0R0PAXCKT60R67Q0624; measured 2026-12-23, mail
    # 01MAJQNZ6G6NXHZADJX2JX3RWR): the router also names the date ``time``. "I'd like
    # to add a to-do to call the dentist tomorrow" drew ``{"task": "call the dentist",
    # "time": "tomorrow"}`` 6 of 6; the consent question showed a clean title and no
    # date, and a yes stored none (served, beta e34baeb1ef). ``time`` goes LAST, so a
    # date under one of the first three wins. Words under it that do not read as a
    # date ("3pm") go back into the title by issue 2524's rule, as for any due key.
    #
    # Issue 2796 (Arch, mail 01MATHKN06HRYKBW7Y1TEKFZJY; measured 2026-12-26, mail
    # 01MATH4EHFNAE2TJ65TQTGDJ4C): the router also names the date ``date``. With the
    # argument rule widened to dates, "add a to-do to oil the hinges today" drew
    # ``{"text": "oil the hinges", "date": "today"}`` 6 of 6, and ``date`` held the
    # date in 15 of 90 samples. Until then it had not been seen, and was left out on
    # purpose. ``date`` goes LAST: a date under one of the first four wins, and words
    # under it that do not read as a date go back into the title (issue 2524's rule).
    # Only the to-do create reads this list.
    ROUTER_TODO_DUE_KEYS = ("due", "when", "due_date", "time", "date")

    @staticmethod
    def create_consumed_router_keys() -> Tuple[str, ...]:
        """Every router arg key the create-todo path CAN consume: the title keys, the
        list of titles, the project (``todo_project_attach``) and, since issue 2524,
        ``due``. A key the router returns that is NOT here is thrown away by this path,
        so nothing may treat it as kept. Add a key here in the commit that makes the
        handler consume it.

        ``due`` is consumed only on a turn where it reads as a date
        (``consumed_keys_this_turn``). The title guard goes by that turn's set, never
        by this static one."""
        from services.intent_service.todo_project_attach import ROUTER_PROJECT_ARGS

        # Issue 2695: the project reader takes ``project`` then ``project_name``, so
        # both are consumed here.
        return (
            TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS
            + (
                TodoIntentHandlers.ROUTER_TODO_ITEMS_KEY,
                TodoIntentHandlers.ROUTER_TODO_TARGETS_KEY,
                TodoIntentHandlers.ROUTER_TODO_DUE_KEY,
            )
            + ROUTER_PROJECT_ARGS
        )

    @staticmethod
    def _router_due_phrase(args: Any, message: str) -> str:
        """Issue 2524 (Arch's rule 2): the router's ``due`` words, under the same honesty
        guard as the title: every word of it must occur in the person's message (a
        word-set check, no pattern). Absent, not a string, or holding a word the person
        did not say: ""."""
        if not isinstance(args, dict):
            return ""
        raw = args.get(TodoIntentHandlers.ROUTER_TODO_DUE_KEY)
        if not isinstance(raw, str) or not raw.strip():
            return ""
        phrase = " ".join(raw.split())
        said = {w.strip(string.punctuation).lower() for w in (message or "").split()}
        wanted = {w.strip(string.punctuation).lower() for w in phrase.split()}
        wanted.discard("")
        if not wanted or not wanted <= said:
            return ""
        return phrase

    @staticmethod
    def _due_under_one_key(args: Any, message: str) -> Any:
        """Issue 2788: the router's arguments with its date words under ``due``, whichever
        of ``ROUTER_TODO_DUE_KEYS`` it used. The first key whose words pass the honesty
        guard (``_router_due_phrase``: every word is the person's own) wins; the other
        date keys are dropped, so every reader below sees one key and one phrase. With
        no key passing the guard, ``due`` is left as the router gave it (and is refused
        downstream, as before). Not a dict: returned as given."""
        if not isinstance(args, dict):
            return args
        due_key = TodoIntentHandlers.ROUTER_TODO_DUE_KEY
        keys = TodoIntentHandlers.ROUTER_TODO_DUE_KEYS
        out = {k: v for k, v in args.items() if k not in keys}
        for key in keys:
            phrase = TodoIntentHandlers._router_due_phrase({due_key: args.get(key)}, message)
            if phrase:
                out[due_key] = phrase
                return out
        if due_key in args:
            out[due_key] = args[due_key]
        return out

    @staticmethod
    def consumed_keys_this_turn(
        args: Any,
        message: str,
        consume_due: bool = True,
        decision: Optional["CreateDue"] = None,
    ) -> FrozenSet[str]:
        """Issue 2524 (Arch's rule 3): the router keys the create path consumes ON THIS
        TURN. It is the static set, with ``due`` left out unless the turn's due
        decision took its date from the router's words. ``consume_due=False`` is for a
        caller that will not store a due date (the confirm question, which shows a
        title and nothing else): there the words stay in the title.

        Step 0 (Arch's ruling 5, Addendum 1 of the create-due design note): this
        asks the same question as the decision, so it takes the decision and reads
        nothing itself. A route passes the one it made. A caller with none (a test,
        or a check that is not a create turn) gets the decision made here from the
        router's arguments and the message alone, which is the reading this guard
        always used: the words, with no zone."""
        keys = set(TodoIntentHandlers.create_consumed_router_keys())
        if consume_due and decision is None:
            from services.todo.create_due import CreateDueInputs, decide_create_due

            decision = decide_create_due(
                CreateDueInputs(
                    router_args=args,
                    bound=None,
                    reader_due=None,
                    reader_asked=False,
                    message=message,
                    user_tz=None,
                    person_today=None,
                )
            )
        if not consume_due or decision is None or decision.source != "router":
            keys.discard(TodoIntentHandlers.ROUTER_TODO_DUE_KEY)
        return frozenset(keys)

    @staticmethod
    def _router_todo_text(
        intent: Intent,
        message: str,
        consume_due: bool = True,
        decision: Optional["CreateDue"] = None,
    ) -> str:
        """#1976 (Web, alpha 4bd1a236e9: 'add a todo to web test one' stored
        'to web test one'): the router's extracted ``text`` arg
        (``context["inversion_args"]["text"]``, the #1943 family — consume the
        router's args, add no binder) is the todo's own words without the
        command lead-in. Honesty guard: every word of it must occur in the
        user's message (a word-SET check, no regex) — an LLM-written arg
        never puts words in the stored title the user did not say. Empty,
        absent, non-string or unsupported → "" and the caller falls back to
        the regex extractor (the legacy path, byte-for-byte unchanged).

        2411 (2026-11-23): the router also names this arg ``task`` when the
        person says "task" ("add a task: book the venue" drew
        ``{"task": "book the venue"}`` 6 of 6 on main's request), and the regex
        fallback finds no title in those. ``task`` is read when ``text`` is
        absent or empty, under the same guard. An arg-key alias, not a binder:
        nothing here reads the person's words for meaning.

        2843 (2026-12-26): ``title`` is a third alias, read after ``text`` and
        ``task``, under the same guard. The first non-empty key wins, and a value
        that fails the guard does not fall through to the next key."""
        ctx = intent.context or {}
        # Issue 2788: the date words under one key, whichever the router used.
        args = TodoIntentHandlers._due_under_one_key(ctx.get("inversion_args"), message)
        raw = None
        if isinstance(args, dict):
            for key in TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS:
                value = args.get(key)
                if isinstance(value, str) and value.strip():
                    raw = value
                    break
        if raw is None:
            return ""
        text = " ".join(raw.split())
        said = {w.strip(string.punctuation).lower() for w in (message or "").split()}
        wanted = {w.strip(string.punctuation).lower() for w in text.split()}
        wanted.discard("")
        if not wanted or not wanted <= said:
            return ""
        # Issue 2524: the guard goes by what this turn consumes. ``consume_due=False``
        # (the confirm question) keeps a due word in the title, as typed.
        consumed = TodoIntentHandlers.consumed_keys_this_turn(args, message, consume_due, decision)
        router_args = dict(args or {})
        title = TodoIntentHandlers._typed_after_colon(router_args, message, text, consumed)
        return TodoIntentHandlers._with_unconsumed_due(router_args, message, title, said, consumed)

    @staticmethod
    def _with_unconsumed_due(
        args: Dict[str, Any], message: str, title: str, said: Set[str], consumed: FrozenSet[str]
    ) -> str:
        """Issue 2524 (Arch, 2026-12-18, mail 01MA52C8PMG5T8SNQXJDGSMZ4W): the 2512 restore
        completed, under one invariant: WHEN NO DATE IS STORED, NO WORD THE PERSON TYPED
        IS LOST FROM THE TITLE.

        The router can move date words out of ``text`` into ``due``: on main it does so
        for a leading date (``tomorrow call mom``, measured 12-18), and a provider or a
        later catalog may do it for other words or places (``{"text": "call mom", "due":
        "by friday"}``, ``{"text": "call mom", "due": "tomorrow at 3pm"}``). When the
        strict reader refuses the words, nothing is stored as a date, and without this
        step the title was "call mom": the person's words gone with nothing said. The
        rule holds wherever a ``due`` comes from.

        When ``due`` was not consumed on this turn, its words pass the same word-set
        guard as the title, and they are not already in the title:

        - with a colon, the title is the words the person typed after it, whole (the
          colon nearest the end whose words hold both the router's ``text`` and its
          ``due``). That keeps "on" in "call mom on friday" when ``due`` is "friday";
        - with no such colon, the title is ``text`` and ``due`` joined in the order they
          occur in the message (``str.rfind``).

        It decides no meaning and stores no date: it compares the router's two fields
        with the message, as 2512 does, and holds no pattern. Not a third string step
        (Arch's ruling above). When a date IS stored, ``due`` is in ``consumed`` and the
        router's ``text`` stands."""
        due_key = TodoIntentHandlers.ROUTER_TODO_DUE_KEY
        raw = (args or {}).get(due_key)
        if not title or not isinstance(raw, str) or due_key in consumed:
            return title
        due_words = " ".join(raw.split())
        wanted = {w.strip(string.punctuation).lower() for w in due_words.split()}
        wanted.discard("")
        if not wanted or not wanted <= said:
            return title
        in_title = {w.strip(string.punctuation).lower() for w in title.split()}
        if wanted <= in_title:
            return title
        needed = wanted | in_title
        rest = message or ""
        while ":" in rest:
            rest, _colon, _after = rest.rpartition(":")
            typed = " ".join(message[len(rest) + 1 :].split())
            typed_words = {w.strip(string.punctuation).lower() for w in typed.split()}
            if needed <= typed_words:
                return typed
        lowered = (message or "").lower()
        at_due = lowered.rfind(due_words.lower())
        at_title = lowered.rfind(title.lower())
        if 0 <= at_due < at_title:
            return f"{due_words} {title}"
        return f"{title} {due_words}"

    @staticmethod
    def _typed_after_colon(
        args: Dict[str, Any], message: str, text: str, consumed: Optional[FrozenSet[str]] = None
    ) -> str:
        """Issue 2512 (Arch's re-ruling on xian's point, 2026-12-04; CXO's shape): keep a
        leading word the router dropped from a title the person typed after a colon.

        ``add a todo: zz handle the vendor call`` came back ``{"text": "handle the vendor
        call"}``. A leading ``zz`` is a mark people use on purpose to sort an item last,
        so the stored title was not what the person typed.

        The router's OWN output says when it moved words into a field and when it only
        dropped them: ``add a todo: tomorrow call mom`` comes back with ``text`` AND
        ``due``; the ``zz`` rows come back with ``text`` alone. So:

        1. only when the router's args hold the text key and no other key THIS PATH
           CONSUMES (a project: the router put the words there and they are kept, so
           its text stands). A key that is returned and thrown away, as ``due`` is
           today, does not count (issue 2524);
        2. only when the message holds a colon, the person's own delimiter;
        3. the title becomes the message's words after a colon, as typed, only when the
           router's text is the end of them (the dropped words are the only
           difference). With several colons it is the one nearest the title that
           leaves words before the router's text. Anything else: the router's text, as
           before.

        The word-set guard above has already run, so no word is added that the person did
        not say. This reads no meaning: it compares the router's fields with the message.
        Only ONE dropped word is restored; more than one is left to the router. A title
        with no colon is not covered. THE SECOND NON-PATTERN STRING STEP IN THE
        EXTRACTION LEDGER (``str.rpartition(":")`` and ``str.endswith``, no pattern),
        named beside ``TestExtractionPatternRatchet``'s ``todo-create`` entry; a third
        needs its own ruling."""
        # Issue 2524 (Arch, 2026-12-04): the guard stands down only for a field the create
        # path actually CONSUMES. The router returns ``due`` for "tomorrow call mom" and
        # nothing here reads it, so standing down for it lost the word everywhere. A key
        # that is returned but not consumed does not count. Issue 2524 (Arch,
        # 2026-12-18): ``consumed`` is the set consumed ON THIS TURN, computed by the
        # create path (``consumed_keys_this_turn``); ``due`` is in it only when it read
        # as a date. With no set given, ``due`` is treated as not consumed.
        if consumed is None:
            consumed = frozenset(TodoIntentHandlers.create_consumed_router_keys()) - {
                TodoIntentHandlers.ROUTER_TODO_DUE_KEY
            }
        keys = {k for k, v in args.items() if v not in (None, "", [], {})}
        text_keys = set(TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS)
        if not keys & text_keys:
            return text
        if (keys - text_keys) & consumed:
            return text
        # Walk the colons from the one nearest the end. At each, ``typed`` is what the
        # person wrote after it.
        # - ``typed`` equals the router's text: nothing was dropped. STOP. (Arch's catch,
        #   2026-12-04: without this, "note: add a todo: call mom" walked on to the first
        #   colon and stored "add a todo: call mom".)
        # - ``typed`` is longer and ends with the router's text at a word: those leading
        #   words are what was dropped. Keep ``typed``.
        # - ``typed`` is the END of the router's text: this colon is inside the title
        #   ("re: send the contract"). Look at the colon before it.
        # - anything else: the router's text.
        rest = message or ""
        want = text.lower()
        while ":" in rest:
            rest, _colon, _after = rest.rpartition(":")
            typed = " ".join(message[len(rest) + 1 :].split())
            low = typed.lower()
            if low == want:
                return text
            if len(low) > len(want):
                if low.endswith(want) and typed[len(typed) - len(text) - 1].isspace():
                    # ONE dropped word only (CXO's choice, 2026-12-04, on a probe of the
                    # router: it trims "um" and "also" after a colon, and it also trims
                    # "can you add", which is a second command and not part of a title).
                    # A sort mark is one token. More than one dropped word is left to
                    # the router's reading. A count, not a list of words.
                    if len(typed[: len(typed) - len(text)].split()) == 1:
                        return typed
                return text
            if not want.endswith(low):
                return text
        return text

    @staticmethod
    def _router_todo_items(intent: Intent, message: str) -> List[str]:
        """#2094 (Arch's shape): the router's list of todo titles for one message.

        Measured 2026-10-19 ×3 on alpha's Haiku-class router: "Add three todos
        for the launch: draft brief, book venue, send invites" →
        ``args={"items": ["draft brief", "book venue", "send invites"],
        "context": "launch"}`` with no prompt change. Accepts ``items`` or
        ``titles``; each element must be a non-empty string whose every word
        occurs in the user's message (the #1976 honesty guard, a word set);
        any element failing it empties the whole list (never a partial write
        from a half-trusted arg). Code never splits a string here.

        Issue 2525 (Arch's ruling, 2026-12-05): OpenAI's router returns the same
        list under ``targets``, which no create path read, so the turn said it
        didn't catch the ask. ``targets`` is read only when ``items`` and
        ``titles`` are both absent, and only as a list. On every other todo op
        ``targets`` means REFERENCES to stored todos, so a reference token must
        never become a title: one element that is ``all``, ``last``, an ordinal
        or a range (the resolver's own ``_is_positional``, no new pattern)
        empties the whole list and the path falls back as before. A ``name:``
        prefix is dropped the way the resolver drops it. Each element then
        meets the same word-set guard as ``items``. An arg-key alias, not a
        binder: nothing here reads the person's words for meaning.
        """
        ctx = intent.context or {}
        args = ctx.get("inversion_args")
        if not isinstance(args, dict):
            return []
        raw = args.get(TodoIntentHandlers.ROUTER_TODO_ITEMS_KEY)
        if raw is None:
            raw = args.get("titles")
        from_targets = False
        if raw is None:
            raw = args.get(TodoIntentHandlers.ROUTER_TODO_TARGETS_KEY)
            from_targets = True
        if not isinstance(raw, list) or not raw:
            return []
        said = {w.strip(string.punctuation).lower() for w in (message or "").split()}
        out: List[str] = []
        for item in raw[:20]:
            if not isinstance(item, str) or not item.strip():
                return []
            if from_targets:
                token = item.strip().strip("\"'“”‘’").strip()
                if token.lower() == "all" or _is_positional(token):
                    return []
                if token.lower().startswith("name:"):
                    item = token[5:].strip().strip("\"'“”‘’")
                    if not item:
                        return []
            text = " ".join(item.split())
            wanted = {w.strip(string.punctuation).lower() for w in text.split()}
            wanted.discard("")
            if not wanted or not wanted <= said:
                return []
            out.append(text)
        return out

    @staticmethod
    def _strip_leading_to(text: str) -> str:
        """#2095 (CXO): 'add todo to review the roadmap' stores 'review the roadmap',
        not 'to review the roadmap'. Only a leading 'to ' goes; 'to-do …' stays."""
        if text[:3].lower() == "to " and len(text) > 3:
            return text[3:].lstrip()
        return text

    def _extract_todo_text(self, message: str) -> str:
        """Extract todo text from 'add todo: TEXT' pattern.

        Issue #940 UAT Finding 5: Accept natural phrasing with articles
        ('Add a todo:', 'create a new todo:') not just rigid 'add todo:'.

        Issue #1693 (PM live 8/29, v64): the routing delivered these to this
        handler and the EXTRACTION dropped them — 'new todo - water the
        plants' (dash separator, 'new' lead-in), 'add to-do: water the
        plants' (the teach-copy's own suggested form plus a hyphen — teach-
        then-deny in miniature), 'one more to-do - water the plants'. Fix is
        extraction-only: hyphenated/spaced token + dash separators + the
        new/another/one-more lead-ins. Task text is captured verbatim.
        """
        token, sep = self._TODO_TOKEN, self._TODO_SEP
        patterns = [
            # "add/create [a] [new|one more] todo: TEXT" (#940 + #1693)
            rf"(?:add|create)\s+(?:a\s+)?(?:new\s+|one\s+more\s+)?{token}{sep}(.+)",
            # "new todo - TEXT" / "another todo: TEXT" / "one more to-do - TEXT" (#1693)
            rf"(?:new|another|one\s+more)\s+{token}{sep}(.+)",
            # "todo: TEXT" at start of message
            rf"^{token}{sep}(.+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return ""

    def _extract_priority(self, message: str) -> str:
        """Extract priority from message (low, medium, high, urgent).

        Whole-word matching (#1758): the bare substring checks fired on task
        text that merely contains the letters — 'highlight', 'thigh', 'below',
        'follow'. A bare word still sets priority when it stands alone
        ('this is high importance' → high); telling that apart from a content
        word ('buy a high chair') needs a marker vocabulary this extractor
        doesn't have — a known gap, pinned as such in the #1758 tests.
        """
        words = {w.strip(string.punctuation) for w in message.lower().split()}

        if "urgent" in words:
            return "urgent"
        elif "high" in words:
            return "high"
        elif "low" in words:
            return "low"
        else:
            return "medium"

    def _extract_todo_id(self, message: str) -> Optional[str]:
        """Extract todo ID from message (by number)."""
        # Try "todo N", "to-do N" or "todo #N". Issue 2655 (Arch 01M9PGZ78N): the
        # optional hyphen reads the spelling Piper's own replies now teach. Not
        # ``to[-\s]?do``: "I need to do 3 things" must not read as number 3.
        # Deletion candidate (1943 router-argument list): the router's targets
        # already carry this number.
        match = re.search(r"to-?do\s+#?(\d+)", message, re.IGNORECASE)
        if match:
            return match.group(1)

        # Try just a number after "mark" or "complete" or "delete"
        match = re.search(r"(?:mark|complete|delete|remove)\s+(\d+)", message, re.IGNORECASE)
        if match:
            return match.group(1)

        return None

    # ------------------------------------------------------------------
    # Issue #904: Fuzzy text matching for todo completion
    # ------------------------------------------------------------------

    def _extract_completion_text(self, message: str) -> Optional[str]:
        """Extract the descriptive text from a completion request.

        Extracts the part of the message that describes which todo to complete.
        Returns None if the message uses a number (handled by _extract_todo_id).

        Examples:
            "complete the PR review todo" → "PR review"
            "finish the deployment task" → "deployment"
            "mark todo 3 as complete" → None (number-based)
        """
        # If a number is present, defer to number-based path
        if self._extract_todo_id(message) is not None:
            return None

        # Try various completion patterns and extract the descriptive part
        patterns = [
            # "complete todo X" (strip "todo" prefix from descriptive text)
            r"(?:complete|finish)\s+todo\s+(.+?)(?:\s*$)",
            # "complete the X todo/task"
            r"(?:complete|finish|done with)\s+(?:the\s+)?(.+?)(?:\s+todo|\s+task|\s*$)",
            # "mark the X as done/complete"
            r"mark\s+(?:the\s+)?(.+?)\s+(?:as\s+)?(?:done|complete|finished)",
            # "mark done: X" or "mark done the X"
            r"mark\s+done:?\s+(?:the\s+)?(.+?)(?:\s+todo|\s+task|\s*$)",
            # "I'm done with X"
            r"(?:i'?m\s+)?done\s+with\s+(?:the\s+)?(.+?)(?:\s+todo|\s+task|\s*$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                text = match.group(1).strip()
                # Clean up trailing noise
                text = re.sub(r"\s+(todo|task|item|thing)$", "", text, flags=re.IGNORECASE)
                if text:
                    return text

        return None

    # Shared with the named-target delete gate — one matcher, both callers
    # (see the module-level "shared title matcher" block).
    _fuzzy_match_score = staticmethod(fuzzy_todo_match_score)


# --- #1648: the reminder time-question turn handler -------------------------


# #1665: the re-ask turns' open question — one constant, embedded in the
# re-ask reply AND stored on the re-armed record (same string, no drift).
# Issue 2779 (CXO): the exit is ``never mind``, the word the other to-do and
# reminder questions teach. ``no`` still declines; it is just not the word taught.
_TIME_REASK_TAIL = (
    "Tell me when (for example: 'at 3pm tomorrow' or 'in 2 hours'), "
    "or say 'never mind' to drop it."
)


def _rearm_time_question(intent_service, session_id, user_id, pending_offer) -> bool:
    """Re-arm the SAME offer (the pop already consumed it; a re-ask turn must
    re-store it or the next answer has nothing to bind to). Returns False on
    a store failure so the copy never claims a binding that isn't there.
    #1665: the re-armed record's open question becomes the re-ask tail every
    re-ask turn renders (set BEFORE the store — what's stored is what's said)."""
    try:
        pending_offer["question"] = _TIME_REASK_TAIL
        intent_service.workflow_offer_service.set_pending_offer(
            session_id, pending_offer, user_id=user_id
        )
        return True
    except Exception as e:  # silent-ok: #1648 — a store failure must not crash the turn; logged ERROR, and callers keep the user-facing copy honest
        logger.error("reminder_time_question_rearm_failed", error=str(e))
        return False


def _time_reask(
    task_text: str,
    detail: str,
    rearmed: bool,
) -> dict:
    """The honest re-ask shape: nothing saved, here's why, here's what works."""
    if rearmed:
        tail = _TIME_REASK_TAIL
    else:
        tail = (
            "I couldn't keep the reminder bound either — ask me again "
            "('remind me to … at …') and I'll set it fresh."
        )
    return {
        "message": (f"Nothing has been saved yet for **{task_text}** — {detail} {tail}"),
        "intent_data": {
            "category": "execution",
            "action": "create_reminder",
            "reminder_time_question_pending": rearmed,
            "reminder_time_reasked": True,
        },
        "requires_clarification": True,
    }


def _ask_reminder_consent(
    intent_service, session_id: str, principal, task_text: str, reminder_dt, time_label: str
) -> dict:
    """Issue 2802 (Arch 2026-12-23, the #2082 pattern): the time is known, the yes
    is still owed. Arms the reminder's own yes/no question with the task and the
    time bound, so its yes writes what the question showed through the ordinary
    confirmed road (``handle_create_reminder`` reads the bound values) and its no
    gets CXO's decline. Writes nothing. If the question cannot be armed it is
    still asked, and nothing is saved: a failure costs a turn, never a write."""
    from services.intent_service.consent_gate import build_consent_check_offer
    from services.intent_service.write_confirm_words import (
        bind_write_values,
        reminder_confirm_words,
    )
    from services.shared_types import IntentCategory

    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_reminder",
        original_message=f"remind me to {task_text} {time_label}",
        confidence=1.0,
        context={},
    )
    bind_write_values(
        intent, "create_reminder", text=task_text, when=time_label, when_at=reminder_dt.isoformat()
    )
    # No teach line (CXO): this is the second question of a turn the person hedged on.
    check = build_consent_check_offer(
        intent,
        reminder_confirm_words(task_text, time_label, decline=REMINDER_CONSENT_DECLINE),
        teach=False,
    )
    armed = False
    try:
        intent_service.workflow_offer_service.set_pending_offer(
            session_id, check.offer, user_id=str(principal) if principal else None
        )
        armed = True
    except Exception as e:  # silent-ok: issue 2802 — the question still goes out and nothing is saved; logged ERROR
        # The failing call holds the person's task text and an error's text can quote
        # it, so the type is logged, never the text (HOST and Arch, 2026-12-23).
        logger.error(
            "reminder_time_consent_confirm_arm_failed",
            error_type=type(e).__name__,
            session_id=session_id,
        )
    logger.info("reminder_time_bound_consent_asked", session_id=session_id, armed=armed)
    return {
        "message": check.question,
        "intent_data": {
            "category": "execution",
            "action": "create_reminder",
            "reminder_consent_question_pending": armed,
            REMINDER_TIME_CONSENT_OWED_KEY: True,
        },
        "requires_clarification": True,
    }


async def handle_reminder_time_turn(
    pending_offer: dict,
    message: str,
    *,
    session_id: str,
    user_id,
    intent_service,
) -> Optional[dict]:
    """#1648 — kind-specific turn handling for a pending reminder time
    question, run at the offer seam BEFORE any classification surface (the
    #1605/#1571 sanctioned handler-internal seam; the pop already happened).

    Returns a ``{"message", "intent_data", ...}`` dict when this turn is
    consumed here; ``None`` falls through to the generic offer flow
    (declines and bare exits drop honestly via ``decline_message``; full
    reminder restatements and unrelated commands abandon via the pop and
    route normally — the pre-classifier claims restatements
    deterministically, so the full handler re-extracts task AND time).

    The save path is the REAL one: a row write via TodoManagementService,
    confirmed with the same 📅 copy the primary path composes — never an
    improvised confirmation (the floor roleplayed exactly that, live).

    #1654 (#1739 acceptance-contract adoption, epic 3 — 2026-09-12): the
    seam consults THE predicate (``acceptance.evaluate_acceptance``) at its
    REGISTRY-DECLARED axes with the arm-site's stored ask threaded (#1665),
    replacing the legacy ``detect_offer_response``. See the in-body comments
    for the tier judgment and the stated arm-survival form.
    """
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.intent_service.destructive_confirm import detect_bare_exit
    from services.intent_service.drafted_issue import is_command_shaped
    from services.intent_service.temporal_utils import (
        PAST_TODAY_PREFIX,
        parse_reminder_time,
    )

    payload = pending_offer.get("pending_action") or {}
    task_text = (payload.get("task_text") or "").strip()
    text = (message or "").strip()
    if not task_text or not text:
        if not task_text:
            logger.error("reminder_time_question_missing_task", session_id=session_id)
        return None

    # Principal binding (the #1605 discipline): the offer belongs to the user
    # who asked — a different principal's turn must not save under it.
    offer_user = payload.get("user_id")
    if offer_user and user_id and str(user_id) != str(offer_user):
        logger.warning(
            "reminder_time_question_principal_mismatch",
            offer_user=offer_user,
            turn_user=str(user_id),
        )
        return {
            "message": "Let's hold off on that — nothing has been saved.",
            "intent_data": {
                "category": "execution",
                "action": "create_reminder",
                "principal_mismatch": True,
            },
        }

    if detect_bare_exit(text):
        return None  # generic flow → honest decline via decline_message

    # ── #1654 (#1739 adoption). AXES, MAPPED EXPLICITLY: the ARMED workflow
    #    (clarify_reminder_time) is registry-declared READ×PRIVATE →
    #    LOW_CEREMONY — the seam itself writes nothing off a verdict; the
    #    REAL save below runs only off an ANSWER turn that names a time.
    #    Zero-widening: the LOW-tier accept vocabulary is the legacy
    #    detect_offer_response rows plus only the crisp CONFIRM superset,
    #    and ACCEPT at this seam only ever re-asks (never fires), so the
    #    accept surface loosens nothing (#1652's argument, verbatim).
    _axes = declared_axes_for_workflow(CLARIFY_REMINDER_TIME_WORKFLOW)
    verdict = evaluate_acceptance(
        text,
        effect=_axes[0] if _axes else None,
        outwardness=_axes[1] if _axes else None,
        armed_question=pending_offer.get("question"),  # #1665: from the record
    )
    if verdict is AcceptanceVerdict.DECLINE:
        return None  # generic flow → honest decline via decline_message

    if _REMINDER_RESTATEMENT_RE.search(text):
        # A full restatement carries its own task and time — abandon via the
        # pop and let it route normally (deterministic pre-classifier claim).
        # Checked before the question gate: a restatement REPLACES the flow
        # regardless of shape, and the full handler re-asks anything unclear.
        logger.info("reminder_time_question_restatement_released", session_id=session_id)
        return None

    # ── ARM SURVIVAL — the SILENT LOW-tier form, stated per CXO's
    #    survival-must-be-stated rule (contract doc §5a READ row): a
    #    STATE_QUESTION verdict returns None, landing the turn on the
    #    generic seam's already-adopted READ branch — that branch re-arms
    #    THIS offer silently and normal processing answers the question.
    #    Silent (not the standup_complete_todo visible form) because nothing
    #    can fire from the survived arm: the save runs only off a fresh
    #    answer naming a time. Checked BEFORE the time-signal bind —
    #    contract axis (a): "did I say 3pm?" carries a parseable clock time,
    #    and before adoption it SAVED A REMINDER off a state question.
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        logger.info(
            "reminder_time_question_state_question_falls_through",
            session_id=session_id,
        )
        return None

    # Issue 2770: a time word inside a command-shaped message ("show my calendar for
    # tomorrow") was bound as the answer and the pending reminder saved. On that
    # overlap only, the router says what the message is, and the reminder is saved
    # only when it reads the message as the reminder's own answer.
    if (
        _has_time_signal(text)
        and verdict is not AcceptanceVerdict.ACCEPT
        and is_command_shaped(text)
    ):
        reading = await _read_command_shaped_time_answer(
            text,
            session_id,
            user_id or offer_user,
            intent_service,
            pending_offer_summary=_time_question_summary(pending_offer),
        )
        if reading == TIME_READ_RELEASE:
            return None
        if reading == TIME_READ_REASK:
            rearmed = _rearm_time_question(intent_service, session_id, user_id, pending_offer)
            logger.info(
                "reminder_time_question_unsure_reasked",
                session_id=session_id,
                rearmed=rearmed,
            )
            # ask-census: armed-in-turn via _rearm_time_question
            shown = task_text
            if len(shown) > TIME_UNSURE_TASK_CHARS:
                shown = shown[:TIME_UNSURE_TASK_CHARS] + "…"
            return _time_reask(shown, TIME_UNSURE_DETAIL, rearmed)

    if _has_time_signal(text):
        # #1572: the answer's time binds on the USER'S clock when known —
        # same anchor the primary path uses.
        from services.utils.user_timezone import get_user_timezone

        user_tz = await get_user_timezone(user_id or offer_user)
        reminder_dt, time_label = parse_reminder_time(text, user_timezone=user_tz)
        if reminder_dt is None:
            rearmed = _rearm_time_question(intent_service, session_id, user_id, pending_offer)
            if time_label.startswith(PAST_TODAY_PREFIX):
                passed_time = time_label[len(PAST_TODAY_PREFIX) :]
                detail = (
                    # This re-ask is emitted AFTER _rearm_time_question()
                    # above re-armed the one-slot store with this seam's
                    # stored ask (#1654) — the arm lives in the callee,
                    # outside the census's holder-local scan (#1766).
                    # ask-census: armed-in-turn via _rearm_time_question
                    f"{passed_time} today has already passed on my clock. "
                    f"Did you mean tomorrow?"
                )
            else:
                detail = f'I couldn\'t work out the time from "{markdown_literal(label_as_written(time_label))}".'
            logger.info(
                "reminder_time_question_unbindable_reasked",
                session_id=session_id,
                rearmed=rearmed,
            )
            return _time_reask(task_text, detail, rearmed)

        if payload.get(REMINDER_TIME_CONSENT_OWED_KEY):
            # Issue 2802: the consent gate held this reminder and asked for the time
            # first. The answer is a time, not a yes, so nothing is written here.
            return _ask_reminder_consent(
                intent_service,
                session_id,
                user_id or offer_user,
                task_text,
                reminder_dt,
                time_label,
            )

        # The REAL save — the same write the primary path performs.
        principal = user_id or offer_user
        try:
            user_uuid = UUID(str(principal))
        except (ValueError, TypeError):
            return {
                "message": (
                    "I need you to be logged in to set reminders. " "Nothing has been saved."
                ),
                "intent_data": {
                    "category": "execution",
                    "action": "create_reminder",
                    "error_type": "AuthenticationRequired",
                },
            }
        try:
            todo = await intent_service.todo_handlers.todo_service.create_todo(
                user_id=user_uuid,
                text=task_text,
                priority="medium",
                reminder_date=reminder_dt,
                due_date=reminder_dt,
            )
        except Exception as e:  # silent-ok: #1648 — a failed write must surface as an HONEST failure (never a crash, never a success claim); logged ERROR + traceback
            logger.error(
                "reminder_time_question_save_failed",
                error=str(e),
                session_id=session_id,
                exc_info=True,
            )
            rearmed = _rearm_time_question(intent_service, session_id, user_id, pending_offer)
            return _time_reask(
                task_text,
                "I had trouble saving it just now.",
                rearmed,
            )

        logger.info(
            "reminder_time_question_saved",
            todo_id=str(todo.id),
            reminder_date=str(reminder_dt),
            time_label=time_label,
            session_id=session_id,
        )
        return {
            "message": _reminder_saved_message(task_text, reminder_dt, time_label, user_tz=user_tz),
            "intent_data": {
                "category": "execution",
                "action": "create_reminder",
                "confidence": 1.0,
                "reminder_saved": True,
                # #2095: the ledger row (ADR-078 OQ-3 contract).
                "created_activity": {
                    "action_type": "reminder_created",
                    "target_ref": f"reminder:{todo.id}",
                    "target_title": task_text,
                },
            },
        }

    # No time signal in the turn.
    if verdict is not AcceptanceVerdict.ACCEPT and is_command_shaped(text):
        # An unrelated command abandons via the pop and routes normally —
        # the carrier's documented off-intent rule.
        return None

    # A bare "yes" doesn't answer "when?", and anything else unrecognized
    # gets the honest re-ask — never a silent abandon into the routing chain
    # mid-flow (#1648 direction 2).
    rearmed = _rearm_time_question(intent_service, session_id, user_id, pending_offer)
    logger.info(
        "reminder_time_question_reasked",
        session_id=session_id,
        rearmed=rearmed,
    )
    return _time_reask(
        task_text,
        "I still need a time for it.",
        rearmed,
    )


async def run_clarify_reminder_time_workflow(
    session_id: str,
    user_id=None,
    context=None,
):
    """Generic-accept landing for the time question (defense in depth — the
    kind-specific seam claims accepts itself, but a registered landing means
    a stray generic accept can never fall into _handle_unknown_intent and
    reach the floor): re-ask and re-arm. effect: READ (nothing written; the
    real write happens on an ANSWERED turn at the offer seam)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != REMINDER_TIME_QUESTION_KIND or intent_service is None:
        logger.error(
            "clarify_reminder_time_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    task_text = (payload.get("task_text") or "").strip() or "that"
    offer = {
        "workflow_type": CLARIFY_REMINDER_TIME_WORKFLOW,
        "pending_action": dict(payload),
        "decline_message": ("Okay — I haven't set that reminder. Nothing was saved."),
    }
    rearmed = _rearm_time_question(intent_service, session_id, user_id, offer)
    return _time_reask(task_text, "I still need a time for it.", rearmed)


# --- #1654: the reminder task-question turn handler --------------------------


# #1665: the re-ask turns' open question — one constant, embedded in the
# re-ask reply AND stored on the re-armed record (same string, no drift).
_TASK_REASK_TAIL = (
    "Tell me what the reminder should say (for example: "
    "'review the beta notes'), or say 'never mind' to drop it."  # issue 2779
)


def _rearm_task_question(intent_service, session_id, user_id, pending_offer) -> bool:
    """Re-arm the SAME offer (the pop already consumed it; a re-ask turn must
    re-store it or the next answer has nothing to bind to). Returns False on
    a store failure so the copy never claims a binding that isn't there.
    #1665: the re-armed record's open question becomes the re-ask tail every
    re-ask turn renders (set BEFORE the store — what's stored is what's said)."""
    try:
        pending_offer["question"] = _TASK_REASK_TAIL
        intent_service.workflow_offer_service.set_pending_offer(
            session_id, pending_offer, user_id=user_id
        )
        return True
    except Exception as e:  # silent-ok: #1654 — a store failure must not crash the turn; logged ERROR, and callers keep the user-facing copy honest
        logger.error("reminder_task_question_rearm_failed", error=str(e))
        return False


def _task_reask(detail: str, rearmed: bool) -> dict:
    """The honest re-ask shape: nothing saved, here's why, here's what works."""
    if rearmed:
        tail = _TASK_REASK_TAIL
    else:
        tail = (
            "I couldn't keep the question open either — ask me again "
            "('remind me to … at …') and I'll set it fresh."
        )
    return {
        "message": f"No reminder has been saved yet — {detail} {tail}",
        "intent_data": {
            "category": "execution",
            "action": "create_reminder",
            "reminder_task_question_pending": rearmed,
            "reminder_task_reasked": True,
        },
        "requires_clarification": True,
    }


def _chain_time_question(
    intent_service, session_id, user_id, task_text: str, detail: str = ""
) -> dict:
    """#1654 → #1648 chaining: the task just bound but no usable time exists
    — arm the EXISTING time-question carrier (the same record the primary
    time-clarify branch arms) and ask. The two-question recovery: task
    answer here, time answer at handle_reminder_time_turn, REAL save there.
    #1665: _TIME_ASK is rendered once, stored on the armed record, and
    embedded verbatim in the reply."""
    armed = True
    try:
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            build_reminder_time_offer(task_text, user_id, question=_TIME_ASK),
            user_id=str(user_id) if user_id else None,
        )
    except Exception as e:  # silent-ok: #1654 — a chain-arm failure must surface as the honest fallback tail below, never a crash; logged ERROR
        logger.error("reminder_task_chain_arm_failed", error=str(e), session_id=session_id)
        armed = False
    if armed:
        tail = _TIME_ASK
    else:
        tail = (
            "I couldn't keep the question open, though — ask me again "
            f"('remind me to {task_text} at …') and I'll set it."
        )
    prefix = f"Got it — **{task_text}**. "
    if detail:
        prefix += f"{detail} "
    return {
        "message": prefix + tail,
        "intent_data": {
            "category": "execution",
            "action": "create_reminder",
            "reminder_task_bound": True,
            "reminder_time_question_pending": armed,
        },
        "requires_clarification": True,
    }


async def handle_reminder_task_turn(
    pending_offer: dict,
    message: str,
    *,
    session_id: str,
    user_id,
    intent_service,
) -> Optional[dict]:
    """#1654 — kind-specific turn handling for a pending reminder TASK
    question (the no-task clarify's carrier), run at the offer seam BEFORE
    any classification surface (the #1605/#1648 sanctioned handler-internal
    seam; the pop already happened).

    Returns a ``{"message", "intent_data", ...}`` dict when this turn is
    consumed here; ``None`` falls through to the generic offer flow
    (declines and bare exits drop honestly via ``decline_message``; full
    reminder restatements and router-released commands abandon via the pop
    and route normally).

    #1886(b) (Arch's binding ruling, 2026-10-07, superseding the #1648/#1899
    history below): off-intent discrimination is the SHARED, stateless
    armed-turn router consult (``armed_turn_consult.classify_armed_reply``),
    replacing BOTH of this carrier's former layers — the unconditional
    ``PreClassifier.pre_classify`` release and the #1899/#1920
    ``read_op_claims_turn`` second oracle (READ-only + allowlisted
    cross-family-write, gated on the live-dispatch flag). "Is this reply the
    answer to my question, or a new request?" is a meaning decision (D1), so
    the router decides it for ANY operation at/above the live-consult
    threshold — read or write, live-flagged or not; a release dispatches
    nothing, so the live-dispatch flag's dispatch-safety purpose doesn't
    apply to a classify-only consult. Below threshold, refused, errored, or
    unreachable (no key/quota/timeout) falls back to this carrier's own
    existing CLARIFY re-ask (no yes/no confirm copy exists for this carrier
    — see the in-body comment). ``read_op_claims_turn`` itself is UNCHANGED
    and still lives in ``inversion_live.py`` for ``first_contact.py``'s FTUX
    carrier and ``reminder_clear.py``'s pick-target carrier, out of #1886's
    scope.

    Pre-#1886(b) history, preserved for context: off-intent discrimination
    deviated from #1648's ``is_command_shaped`` DELIBERATELY — the
    task-answer space is arbitrary imperative phrases, and the shared
    shape-read's verb heads (check/get/set/find/…) claim legitimate task
    answers — "check in with the team" is this ask's own example copy. The
    discriminator used to be the pre-classifier's DETERMINISTIC claim
    (probed 2026-08-22: it claimed every product command tried — "close
    issue #108", "give me my standup" — and NO bare task phrase), then
    (#1899) a second oracle for what #1595 Phase 3's deletions stopped
    letting the pre-classifier claim (READ-only, live-flagged). Both are now
    the one router consult described above.

    A bound task with no bindable time CHAINS into the EXISTING #1648 time
    question; a time already known (from the original message — rare — or
    given in the answer itself) saves for REAL: the same row write and 📅
    copy the primary path composes, never an improvised confirmation.

    #1654 (#1739 acceptance-contract adoption, epic 3 — 2026-09-12): the
    seam consults THE predicate (``acceptance.evaluate_acceptance``) at its
    REGISTRY-DECLARED axes with the arm-site's stored ask threaded (#1665),
    replacing the legacy ``detect_offer_response``. The load-bearing gain is
    contract axis (a): before adoption a question the pre-classifier could
    not claim BOUND AS THE TASK ("what do you mean?" → "Got it — **what do
    you mean**"), and one it could claim was released with the arm's
    survival left to the generic seam by composition rather than decided
    here. See the in-body comments for tier + survival form.
    """
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.intent_service.destructive_confirm import detect_bare_exit
    from services.intent_service.temporal_utils import parse_reminder_time

    payload = pending_offer.get("pending_action") or {}
    original_message = (payload.get("original_message") or "").strip()
    text = (message or "").strip()
    if not text:
        return None

    # Principal binding (the #1605 discipline): the offer belongs to the user
    # who asked — a different principal's turn must not save under it.
    offer_user = payload.get("user_id")
    if offer_user and user_id and str(user_id) != str(offer_user):
        logger.warning(
            "reminder_task_question_principal_mismatch",
            offer_user=offer_user,
            turn_user=str(user_id),
        )
        return {
            "message": "Let's hold off on that — nothing has been saved.",
            "intent_data": {
                "category": "execution",
                "action": "create_reminder",
                "principal_mismatch": True,
            },
        }

    if detect_bare_exit(text):
        return None  # generic flow → honest decline via decline_message

    # ── #1654 (#1739 adoption). AXES, MAPPED EXPLICITLY: the ARMED workflow
    #    (clarify_reminder_task) is registry-declared READ×PRIVATE →
    #    LOW_CEREMONY — the seam itself writes nothing off a verdict; the
    #    REAL save runs only off an ANSWER turn (and usually only after the
    #    chained time question). Zero-widening: the LOW-tier accept
    #    vocabulary is the legacy detect_offer_response rows plus only the
    #    crisp CONFIRM superset, and ACCEPT at this seam only ever re-asks
    #    (never fires) — before adoption "confirm" wasn't accept vocabulary
    #    at all and BOUND as the task text, so the widening is a strict
    #    improvement here.
    _axes = declared_axes_for_workflow(CLARIFY_REMINDER_TASK_WORKFLOW)
    verdict = evaluate_acceptance(
        text,
        effect=_axes[0] if _axes else None,
        outwardness=_axes[1] if _axes else None,
        armed_question=pending_offer.get("question"),  # #1665: from the record
    )
    if verdict is AcceptanceVerdict.DECLINE:
        return None  # generic flow → honest decline via decline_message

    if _REMINDER_RESTATEMENT_RE.search(text):
        # A full restatement carries its own task (and possibly time) —
        # abandon via the pop and let it route normally (deterministic
        # pre-classifier claim; the full handler re-extracts both). Checked
        # before the question gate: a restatement REPLACES the flow
        # regardless of shape.
        logger.info("reminder_task_question_restatement_released", session_id=session_id)
        return None

    # ── ARM SURVIVAL — the SILENT LOW-tier form, stated per CXO's
    #    survival-must-be-stated rule (contract doc §5a READ row): a
    #    STATE_QUESTION verdict returns None, landing the turn on the
    #    generic seam's already-adopted READ branch — that branch re-arms
    #    THIS offer silently and normal processing answers the question.
    #    Silent (not the standup_complete_todo visible form) because nothing
    #    can fire from the survived arm: a stale arm's worst case is a bound
    #    task and a fresh time question, one honest decline away from
    #    nothing. Checked BEFORE the pre-classifier release AND before the
    #    bind — contract axis (a): a question is a state query, never a task
    #    answer ("what do you mean?" used to bind as the task verbatim).
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        logger.info(
            "reminder_task_question_state_question_falls_through",
            session_id=session_id,
        )
        return None

    if verdict is AcceptanceVerdict.ACCEPT:
        # A bare "yes" (or an accept-led / crisp-confirm turn) doesn't name
        # a task — the honest re-ask, never a silent abandon (#1648
        # direction 2).
        rearmed = _rearm_task_question(intent_service, session_id, user_id, pending_offer)
        logger.info(
            "reminder_task_question_reasked",
            session_id=session_id,
            rearmed=rearmed,
        )
        return _task_reask("I still need to know what it's for.", rearmed)

    # #1886(b) — Arch's binding ruling, 2026-10-07 (mail
    # rule-arch-to-lead-cc-cxo-1886-b-router-decides-answer-vs-new-ask-confirm-fallback-one-helper-both-carriers-2026-10-07.md):
    # the stateless armed-turn router consult REPLACES both of this
    # carrier's own former off-intent layers — the unconditional
    # ``PreClassifier.pre_classify`` release (surface 1) and the #1899/#1920
    # ``read_op_claims_turn`` second oracle (READ-only + allowlisted
    # cross-family-write release, gated on the live-dispatch flag). Both
    # were ad hoc instances of the SAME decision Arch's ruling now names
    # generally ("is this reply the answer to my question, or a new
    # request?" is meaning, so it's the router's, D1) — "two copies of
    # 'release or bind' are how they drift" (Arch). ``read_op_claims_turn``
    # itself is NOT deleted (``first_contact.py``'s FTUX interview carrier
    # and ``reminder_clear.py``'s pick-target carrier still use it — out of
    # scope for #1886); only THIS call site is replaced.
    from services.intent_service.armed_turn_consult import (
        ArmedReplyOutcome,
        classify_armed_reply,
    )

    consult = await classify_armed_reply(
        text,
        user_id or offer_user,
        session_id=session_id,
        intent_service=intent_service,
    )
    if consult.outcome is ArmedReplyOutcome.RELEASE:
        logger.info(
            "reminder_task_question_command_released",
            session_id=session_id,
            claimed_action=consult.operation,
            confidence=consult.confidence,
        )
        # Issue 2771 (CXO's ruling A, mail 01MAFE260G1FAES4ZH898CSY9G): the person
        # asked for a reminder and then for something else, so the reply says the
        # reminder was not saved, in the time question's words. The same mark; one
        # function says it and returns before the release line, so no reply
        # carries both.
        from services.intent_service.released_question import note_reminder_not_saved

        note_reminder_not_saved()
        return None

    if consult.outcome is ArmedReplyOutcome.CONFIRM:
        # Below-threshold / router-down / no-key / quota. No existing
        # yes/no CONFIRM copy covers "save this as a reminder?" for this
        # carrier (CXO's copy was written for add_project only); per the
        # #1886(b) task brief, the degraded case falls back to this
        # carrier's own EXISTING CLARIFY idiom instead of inventing new
        # confirm copy — the SAME honest re-ask already used for the ACCEPT
        # verdict above. Nothing is written either way (ADR-078 D4).
        rearmed = _rearm_task_question(intent_service, session_id, user_id, pending_offer)
        logger.info(
            "reminder_task_question_confirm_fallback_reasked",
            session_id=session_id,
            claimed_action=consult.operation,
            confidence=consult.confidence,
            rearmed=rearmed,
        )
        return _task_reask("I still need to know what it's for.", rearmed)

    # BIND (consult.outcome is ArmedReplyOutcome.BIND) — the router
    # corroborates this isn't a command; proceed exactly as before #1886(b).
    # The turn IS the task. Answers often echo the ask's phrasing — strip a
    # leading "to "/"about " ("to buy milk" → "buy milk") — and may carry
    # their own time ("buy milk at 3pm tomorrow"), which is shed from the
    # saved text exactly as the primary extraction sheds it.
    task_text = re.sub(r"^(?:to|about)\s+", "", text, flags=re.IGNORECASE)

    if _is_pure_time_expression(task_text):
        # A pure-time answer to the TASK question ("at 3pm"): the task is
        # still missing — re-ask, never save a time expression AS the task.
        # Checked BEFORE the trailing strip: stripping a time-only answer
        # leaves a preposition residue ("at") that would bind as the task.
        rearmed = _rearm_task_question(intent_service, session_id, user_id, pending_offer)
        return _task_reask("that reads as a time, and I still need the task itself.", rearmed)

    answer_has_time = _has_time_signal(text)
    answer_dt = None
    answer_label = ""
    # #1572: both parse candidates (the answer's own time and the original
    # message's) bind on the USER'S clock when a tz is stored.
    from services.utils.user_timezone import get_user_timezone

    user_tz = await get_user_timezone(user_id or offer_user)
    if answer_has_time:
        answer_dt, answer_label = parse_reminder_time(text, user_timezone=user_tz)
    task_text = _strip_trailing_time_expressions(task_text)

    if not task_text or _is_pure_time_expression(task_text):
        # Belt for residues the pre-strip check can't see.
        rearmed = _rearm_task_question(intent_service, session_id, user_id, pending_offer)
        return _task_reask("that reads as a time, and I still need the task itself.", rearmed)

    # Time resolution: the answer's own time wins (freshest), then the
    # original message's (#1654's "already known (rare)" case) — each only
    # when an explicit signal is present (#1490 invariant: never the
    # parser's silent tomorrow-morning default). Explicit-but-unbindable
    # chains with an honest echo; no signal anywhere chains with the plain
    # ask.
    if answer_has_time:
        if answer_dt is None:
            return _chain_time_question(
                intent_service,
                session_id,
                user_id,
                task_text,
                detail=f'I couldn\'t work out the time from "{markdown_literal(label_as_written(answer_label))}".',
            )
        reminder_dt, time_label = answer_dt, answer_label
    elif original_message and _has_time_signal(original_message):
        orig_dt, orig_label = parse_reminder_time(original_message, user_timezone=user_tz)
        if orig_dt is None:
            return _chain_time_question(
                intent_service,
                session_id,
                user_id,
                task_text,
                detail=f'I couldn\'t work out the time from "{markdown_literal(label_as_written(orig_label))}".',
            )
        reminder_dt, time_label = orig_dt, orig_label
    else:
        return _chain_time_question(intent_service, session_id, user_id, task_text)

    # The REAL save — the same write the primary path performs.
    principal = user_id or offer_user
    try:
        user_uuid = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": ("I need you to be logged in to set reminders. " "Nothing has been saved."),
            "intent_data": {
                "category": "execution",
                "action": "create_reminder",
                "error_type": "AuthenticationRequired",
            },
        }
    try:
        todo = await intent_service.todo_handlers.todo_service.create_todo(
            user_id=user_uuid,
            text=task_text,
            priority="medium",
            reminder_date=reminder_dt,
            due_date=reminder_dt,
        )
    except Exception as e:  # silent-ok: #1654 — a failed write must surface as an HONEST failure (never a crash, never a success claim); logged ERROR + traceback
        logger.error(
            "reminder_task_question_save_failed",
            error=str(e),
            session_id=session_id,
            exc_info=True,
        )
        # Both task and time are known here — hold the flow at the #1648
        # time question (task stays bound), so the retry is one short
        # answer away instead of restarting the whole two-question flow.
        rearmed = _rearm_time_question(
            intent_service,
            session_id,
            user_id,
            build_reminder_time_offer(task_text, user_id),
        )
        return _time_reask(task_text, "I had trouble saving it just now.", rearmed)

    logger.info(
        "reminder_task_question_saved",
        todo_id=str(todo.id),
        reminder_date=str(reminder_dt),
        time_label=time_label,
        session_id=session_id,
    )
    return {
        "message": _reminder_saved_message(task_text, reminder_dt, time_label, user_tz=user_tz),
        "intent_data": {
            "category": "execution",
            "action": "create_reminder",
            "confidence": 1.0,
            "reminder_saved": True,
            # #2095: the ledger row (ADR-078 OQ-3 contract).
            "created_activity": {
                "action_type": "reminder_created",
                "target_ref": f"reminder:{todo.id}",
                "target_title": task_text,
            },
        },
    }


async def run_clarify_reminder_task_workflow(
    session_id: str,
    user_id=None,
    context=None,
):
    """Generic-accept landing for the task question (defense in depth — the
    kind-specific seam claims accepts itself, but a registered landing means
    a stray generic accept can never fall into _handle_unknown_intent and
    reach the floor): re-ask and re-arm. effect: READ (nothing written; the
    real write happens on an ANSWERED turn at the offer seam)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != REMINDER_TASK_QUESTION_KIND or intent_service is None:
        logger.error(
            "clarify_reminder_task_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    offer = {
        "workflow_type": CLARIFY_REMINDER_TASK_WORKFLOW,
        "pending_action": dict(payload),
        "decline_message": ("Okay — I haven't set a reminder. Nothing was saved."),
    }
    rearmed = _rearm_task_question(intent_service, session_id, user_id, offer)
    return _task_reask("I still need to know what it's for.", rearmed)
