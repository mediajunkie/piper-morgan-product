"""#2304: every write's yes/no names the thing it would change, in CXO's words.

CXO 11-06 11:28 (the body of #2304): the question says what "yes" does, with the
thing named, in the shape of the ordinary confirms. If the arguments cannot name
it, no write question is asked and nothing is armed; the reply is
``NOT_SURE_STATEMENT``. An op name is never shown to a person.

Arch 11-06 11:38: the per-op words live ON THE RAIL ENTRY
(``WorkflowEntry.write_ask``), and both askers read them: the #1509 consent check
(``consent_gate.build_consent_check_offer``) and the #1190 generic confirm
(``destructive_confirm.build_confirmation_offer``). ``resolve_write_ask`` is the one
reader; an entry with no ``write_ask``, or one whose args name nothing, gets the
statement. The DESTRUCTIVE entries with their own resolve-before-arming builders
(delete_todo, unlink_repo, close/reopen) keep them; the rail never asks those
entries here.

Each builder fills its line ONLY from what that op's own handler would act on:
the intent's context slots, the router's args read through the handler's own
arg reader, or the handler's own named resolver function. No new pattern is
written for a question. An op whose handler finds its target with an LLM call or
with a pattern written inline in the handler (update_document, comment_issue,
set_default_repo, set_timezone) has nothing the question can read before "yes",
so it gets the statement; its row is listed in #2304's report. link_repo's parse
was moved into one shared resolver (#2308), so it names the thing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict, Optional

import structlog
from sqlalchemy.exc import SQLAlchemyError

from services.intent_service.reminder_copy import markdown_literal

logger = structlog.get_logger(__name__)

# CXO 11-06 (verbatim). A statement: nothing is armed (the #1730 ratchet).
NOT_SURE_STATEMENT = (
    "I'm not sure what you want changed, so I haven't done anything. Tell me what to change."
)

# Issue 2797 part (b), CXO 2026-12-23 (mail 01MAJP7Q72T0JE0XPE44EFAE2B, verbatim): the
# router chose a reminder and the reminder's own extractor found no reminder text in
# the message (served: "tomorrow, add a to-do to buy milk" got NOT_SURE_STATEMENT). A
# statement; nothing is armed. It names the operation, says nothing was set, and
# offers both ways out. No code reads the person's words to choose it.
# Issue 2802 (CXO 2026-12-23, verbatim): a held reminder that has its text and no
# time asks for the time. The question is armed on the reminder's time carrier with
# consent still owed, so the answer is followed by the yes/no question, not a save.
REMINDER_TIME_BEFORE_CONSENT_QUESTION = (
    'What time should I remind you about "{text}"? '
    "For example: 'at 3pm tomorrow' or 'in 2 hours'."
)

REMINDER_NOT_NAMED_STATEMENT = (
    "I couldn't tell what the reminder should say, so I haven't set anything. "
    "Tell me what to remind you about, for example 'remind me to call the dentist "
    "tomorrow', or say 'add a to-do to …' if you meant a to-do."
)

# CXO 11-06 (2304 rulings memo, verbatim): the ops whose args can never name the
# thing before "yes" say how to go ahead. A statement; nothing is armed. Each example
# is a phrasing shown to serve as a direct request (#2304 report: corpus row + router
# route, surface-1 claim, or handler test); comment_issue's example was dropped for
# want of that evidence, so it keeps NOT_SURE_STATEMENT.
NOT_SURE_SAY_IT_DIRECTLY = (
    "I'm not sure exactly what you want changed, so I haven't done anything. "
    "Say it as a direct request, like {example}."
)
NOT_SURE_UPDATE_DOCUMENT = (
    "I'm not sure exactly what you want changed, so I haven't done anything. "
    "Say it as a direct request that names the document and the change."
)
DIRECT_REQUEST_EXAMPLES = {
    "set_default_repo": '"set my default repo to owner/name"',
    "set_timezone": '"set my timezone to America/Los_Angeles"',
    # link_repo's example was dropped (CXO 11-06, served-judged on 7ffd460640) until a
    # link phrasing serves; link_repo now names the thing when it can (#2308).
}

# CXO 11-06 11:28 (verbatim): add_project with no name. Armed through the #2080
# add-project name carrier (consent_owed), so the answer is bound as the name and
# the named turn arms the one "Add a project called …?" confirm. No write is armed.
ADD_PROJECT_NAME_QUESTION = (
    'What should I call the project? Say its name, for example "add project Mobile Redesign".'
)


@dataclass(frozen=True)
class ConfirmWords:
    """A filled question and its decline summary (``Okay — I won't {summary}. …``).
    ``decline`` (#2308): the op's own decline line in CXO's words, used verbatim by
    both askers in place of the generic summary sentence when set."""

    question: str
    summary: str
    decline: Optional[str] = None


@dataclass(frozen=True)
class WriteAskRequest:
    """What a builder may read. ``message`` is the text the rail's gates read (the
    sibling's own segment on the multi-intent path)."""

    intent: Any
    message: str
    intent_service: Any = None
    principal: Optional[str] = None
    session_id: Optional[str] = None
    user_id: Optional[str] = None


@dataclass(frozen=True)
class WriteAsk:
    """Exactly one of: ``words`` (arm this question through the caller's carrier);
    ``reply`` (say this; ``armed`` when the builder armed a carrier itself);
    ``passthrough`` (dispatch the op, which asks or declines on its own)."""

    words: Optional[ConfirmWords] = None
    reply: Optional[str] = None
    armed: bool = False
    intent_data: Optional[Dict[str, Any]] = None
    passthrough: bool = False


WriteAskBuilder = Callable[[WriteAskRequest], Awaitable[WriteAsk]]


async def resolve_write_ask(entry: Any, request: WriteAskRequest) -> WriteAsk:
    """The entry's ask, or the "not sure" statement when nothing is named."""
    builder = getattr(entry, "write_ask", None)
    ask = await builder(request) if builder is not None else WriteAsk()
    if ask.words is None and ask.reply is None and not ask.passthrough:
        logger.info("write_ask_names_nothing", action=getattr(request.intent, "action", None))
        return WriteAsk(reply=NOT_SURE_STATEMENT)
    return ask


def _original(intent: Any) -> str:
    return (
        (getattr(intent, "context", None) or {}).get("original_message")
        or getattr(intent, "original_message", None)
        or ""
    )


def _context(intent: Any) -> Dict[str, Any]:
    return getattr(intent, "context", None) or {}


def _text(value: Any) -> Optional[str]:
    if isinstance(value, str) and value.strip():
        return " ".join(value.split())
    return None


# ---------------------------------------------------------------------------
# Binding (Arch 11-06 13:23): what the question shows is what "yes" writes
# ---------------------------------------------------------------------------

# The armed record carries the original Intent (#1190); the values a builder named
# ride its context under this key, tagged with the op, and that op's handler writes
# them on the confirmed turn instead of extracting again (#1665: what was asked is
# what is stored, and what is stored is what is written).
WRITE_ASK_BOUND_KEY = "write_ask_bound"


def bind_write_values(intent: Any, op: str, **values: Any) -> None:
    """Bind the named values into the intent the offer will carry (copy-on-write)."""
    intent.context = dict(intent.context or {})
    intent.context[WRITE_ASK_BOUND_KEY] = {"op": op, **values}


def bound_write_values(intent: Any, op: str) -> Dict[str, Any]:
    """The values bound for ``op`` at ask time, or {} (never another op's)."""
    bound = (getattr(intent, "context", None) or {}).get(WRITE_ASK_BOUND_KEY)
    if isinstance(bound, dict) and bound.get("op") == op:
        return bound
    return {}


# ---------------------------------------------------------------------------
# The per-op builders (registered on the entries in workflow_entries.py)
# ---------------------------------------------------------------------------


async def create_todo_write_ask(request: WriteAskRequest) -> WriteAsk:
    """``Add "x" to your to-dos?`` from handle_create_todo's own resolver chain: the
    router's items / text (its honesty-guarded readers), else its extractor.
    Several router items have no CXO row, so they are not worded here.

    #2297 (CXO 11-06 11:14): when the router named a project, the question names
    the project the write would go to, resolved as the handler resolves it (one
    exact match among the person's own active projects), and binds its id. No
    match or several: ``passthrough``, so the op itself says the not-found line or
    asks the numbered pick; nothing is written by either."""
    from services.intent_service import todo_project_attach as _attach
    from services.intent_service.todo_handlers import TodoIntentHandlers

    intent = request.intent
    message = _original(intent)
    items = TodoIntentHandlers._router_todo_items(intent, message)
    if len(items) >= 2:
        return WriteAsk()
    # Issue 2524: this question shows a title and no date, so its yes writes no date.
    # ``consume_due=False`` keeps a due word in the title, as the person typed it.
    text = (items[0] if items else "") or TodoIntentHandlers._router_todo_text(
        intent, message, consume_due=False
    )
    handlers = getattr(request.intent_service, "todo_handlers", None)
    if not text and handlers is not None:
        text = TodoIntentHandlers._strip_leading_to(handlers._extract_todo_text(message))
    named = _text(text)
    if not named:
        return WriteAsk()
    if _attach.router_project_name(intent) is not None:
        resolution = None
        if request.principal:
            from services.intent_service.chat_helpers import _coerce_todo_principal

            todo_user = _coerce_todo_principal(request.principal)
            if todo_user:
                try:
                    resolution = await _attach.resolve(intent, todo_user)
                except (SQLAlchemyError, OSError):
                    # The op reads again and says the couldn't-check line itself.
                    return WriteAsk(passthrough=True)
        project = resolution.one if resolution is not None else None
        if project is None:
            return WriteAsk(passthrough=True)
        bind_write_values(
            intent, "create_todo", text=named, project_id=project.id, project_name=project.name
        )
        return WriteAsk(
            words=ConfirmWords(
                question=f'Add "{markdown_literal(named)}" to {markdown_literal(project.name)}? (yes/no)',
                summary=f'add "{named}" to {project.name}',
            )
        )
    dated = await _dated_create_todo_ask(request, handlers, items, message)
    if dated is not None:
        return dated
    bind_write_values(intent, "create_todo", text=named)
    return WriteAsk(
        words=ConfirmWords(
            question=f'Add "{markdown_literal(named)}" to your to-dos? (yes/no)',
            summary=f'add "{named}" to your to-dos',
        )
    )


async def _dated_create_todo_ask(
    request: WriteAskRequest, handlers: Any, items: Any, message: str
) -> Optional[WriteAsk]:
    """Issue 2797 (Arch 01MAJCRBZ0R6Y82DM16NTCY641, CXO 01MAJC8FBZ570MY692P03QEAFY):
    the question that shows the due date and binds it, or None for today's undated
    question.

    The date is decided ONCE, here, by the direct create's own decision
    (``_decide_create_due``, which asks ``services/todo/create_due.py``). When the
    router's words read, the title is the direct road's (due words consumed) and the
    bound ``due`` is that date value, so a yes stores what the question showed and
    reads nothing again. When it does not read, or the
    person cannot be resolved, or the zone lookup fails: None, and the undated
    question keeps the date word in the title, as issue 2524 rules."""
    from services.consciousness.todo_consciousness import due_words
    from services.intent_service.chat_helpers import _coerce_todo_principal
    from services.intent_service.todo_handlers import TodoIntentHandlers

    todo_user = _coerce_todo_principal(request.principal) if request.principal else None
    if handlers is None or todo_user is None:
        return None
    intent = request.intent
    from services.intent_service import todo_detail_read as _detail

    try:
        # Issue 2810: the consent question is the reader's second call site (the create
        # entry is the first). This turn asks and stores nothing; the yes never calls
        # it. None while the reader's switch is off.
        reader = await _detail.read_for_create(
            request.intent_service, intent, message, str(todo_user)
        )
        # Asked before anything is bound, so this is the words' own decision.
        decision = await handlers._decide_create_due(
            intent, message, todo_user, use_bound=False, reader=reader
        )
    except (SQLAlchemyError, OSError):
        return None
    due, this_year = decision.due, decision.this_year
    reader_title = handlers._reader_title(decision, reader)
    if reader_title is not None and due is None:
        # The reader's title with no date: today's undated question, with its title.
        shown = _text(reader_title) or ""
        bind_write_values(intent, "create_todo", text=shown)
        return WriteAsk(
            words=ConfirmWords(
                question=f'Add "{markdown_literal(shown)}" to your to-dos? (yes/no)',
                summary=f'add "{shown}" to your to-dos',
            )
        )
    if due is None:
        return None
    title = _text(
        reader_title
        if reader_title is not None
        else (items[0] if items else "")
        or TodoIntentHandlers._router_todo_text(intent, message, decision=decision)
    )
    if not title:
        return None
    bind_write_values(intent, "create_todo", text=title, due=due.isoformat(), this_year=this_year)
    return WriteAsk(
        words=ConfirmWords(
            question=(
                f'Add "{markdown_literal(title)}" to your to-dos, '
                f"{due_words(due, this_year, await handlers._person_today(todo_user, due))}? (yes/no)"
            ),
            summary=f'add "{title}" to your to-dos',
        )
    )


async def create_reminder_write_ask(request: WriteAskRequest) -> WriteAsk:
    """``Set a reminder "x" for {when}?`` from handle_create_reminder's own text
    extractor and time parser, on the person's clock as the handler reads it.
    No time said (the handler family's ``_has_time_signal``), or a time the parser
    can't bind: nothing named.

    Issue 2797 part (b): when the extractor finds no reminder text at all, the reply
    is ``REMINDER_NOT_NAMED_STATEMENT`` (CXO's words), whether or not a time was
    said. The text is read first so that case is told apart from a reminder with
    text and no time, which asks for the time (issue 2802)."""
    from services.intent_service.reminder_copy import unread_date_statement
    from services.intent_service.temporal_utils import parse_reminder_time, unread_when
    from services.intent_service.todo_handlers import _has_time_signal

    handlers = getattr(request.intent_service, "todo_handlers", None)
    message = _original(request.intent)
    if handlers is None or not message:
        return WriteAsk()
    text = _text(handlers._extract_reminder_text(message))
    if not text:
        return WriteAsk(reply=REMINDER_NOT_NAMED_STATEMENT)
    # Issue 2319: a written date the reader does not read ("on 12/30"). Asked before
    # the time question and before any time is bound: either would save a time under
    # a title that names another day.
    unread = unread_when(message)
    if unread is not None:
        return WriteAsk(reply=unread_date_statement(unread))
    if not _has_time_signal(message):
        return _ask_reminder_time_before_consent(request, text)
    user_tz = None
    if request.principal:
        try:
            from services.intent_service.chat_helpers import _coerce_todo_principal
            from services.utils.user_timezone import get_user_timezone

            todo_user = _coerce_todo_principal(request.principal)
            if todo_user is not None:
                user_tz = await get_user_timezone(todo_user)
        except Exception as e:  # silent-ok: logged; the label falls back to the server clock
            logger.warning("write_ask_reminder_timezone_failed", error=str(e))
    when_dt, when = parse_reminder_time(message, user_timezone=user_tz)
    if when_dt is None or not when:
        return WriteAsk()
    bind_write_values(
        request.intent, "create_reminder", text=text, when=when, when_at=when_dt.isoformat()
    )
    return WriteAsk(words=reminder_confirm_words(text, when))


def reminder_confirm_words(text: str, when: str, decline: Optional[str] = None) -> ConfirmWords:
    """The reminder's one yes/no question, for both places that ask it: here, when
    the message carried the time, and after the time answer on issue 2802's road."""
    return ConfirmWords(
        question=f'Set a reminder "{markdown_literal(text)}" for {when}? (yes/no)',
        summary=f'set a reminder "{text}" for {when}',
        decline=decline,
    )


def _ask_reminder_time_before_consent(request: WriteAskRequest, text: str) -> WriteAsk:
    """Issue 2802: a held reminder with its text and no time asks for the time, on
    the reminder's existing time carrier with ``consent_owed`` (Arch 2026-12-23,
    the #2082 pattern), so the time answer asks the yes/no question and never
    saves. Nowhere to bind the answer, or the carrier cannot be armed: the statement,
    nothing armed (a "what time?" with nothing holding the answer would send the
    answer on as a new message)."""
    from services.intent_service.todo_handlers import build_reminder_time_offer

    offers = getattr(request.intent_service, "workflow_offer_service", None)
    if offers is None or not request.session_id:
        return WriteAsk()
    question = REMINDER_TIME_BEFORE_CONSENT_QUESTION.format(text=markdown_literal(text))
    try:
        offers.set_pending_offer(
            request.session_id,
            build_reminder_time_offer(text, request.user_id, question=question, consent_owed=True),
            user_id=request.user_id,
        )
    except Exception as e:  # silent-ok: issue 2802 — a time question with no carrier is never asked; the statement is said instead; logged ERROR
        # The type, never the error's text: the failing call holds the person's words.
        logger.error(
            "reminder_time_before_consent_arm_failed",
            error_type=type(e).__name__,
            session_id=request.session_id,
        )
        return WriteAsk()
    logger.info("reminder_time_asked_before_consent", session_id=request.session_id)
    return WriteAsk(
        reply=question,
        armed=True,
        intent_data={
            "action": "create_reminder_needs_time",
            "reminder_time_question_pending": True,
            "consent_owed": True,
        },
    )


def _project_write_ask(operation: str, question: str, summary: str) -> WriteAskBuilder:
    """archive / restore: the existing wording (ADOPTED_WRITE_CONFIRM_QUESTIONS),
    named by ``display_name_for`` (#2070: the handler's own resolver)."""

    async def _ask(request: WriteAskRequest) -> WriteAsk:
        from services.intent_service.adopted_category_reads_only import display_name_for

        name = display_name_for(
            operation, _original(request.intent), _context(request.intent).get("inversion_args")
        )
        if not name:
            return WriteAsk()
        bind_write_values(request.intent, f"{operation}_project", name=name)
        return WriteAsk(
            words=ConfirmWords(
                question=question.format(name=markdown_literal(name)),
                summary=summary.format(name=name),
            )
        )

    _ask.__name__ = f"{operation}_project_write_ask"
    return _ask


archive_project_write_ask = _project_write_ask(
    "archive", 'Archive the project "{name}"? (yes/no)', 'archive the project "{name}"'
)
restore_project_write_ask = _project_write_ask(
    "restore", 'Restore the project "{name}"? (yes/no)', 'restore the project "{name}"'
)


async def add_project_write_ask(request: WriteAskRequest) -> WriteAsk:
    """``Add a project called "X"?`` named by the add handler's own resolver
    (``resolve_add_project_slots`` via ``display_name_for``, #2069). No name: CXO's
    name question, armed on the #2080 name carrier with ``consent_owed`` (#2082),
    so a "yes" can never run an add with no name."""
    from services.intent_service.adopted_category_reads_only import display_name_for

    intent = request.intent
    message = _original(intent) or request.message
    name = display_name_for("add", message, _context(intent).get("inversion_args"))
    if name:
        bind_write_values(intent, "add_project", name=name)
        return WriteAsk(
            words=ConfirmWords(
                question=f'Add a project called "{markdown_literal(name)}"? (yes/no)',
                summary=f'add a project called "{name}"',
            )
        )
    offers = getattr(request.intent_service, "workflow_offer_service", None)
    if offers is None or not request.session_id:
        return WriteAsk()  # nowhere to bind the answer: the statement, nothing armed
    from services.intent_service.add_project_clarify import build_add_project_name_offer

    offers.set_pending_offer(
        request.session_id,
        build_add_project_name_offer(
            message, request.user_id, question=ADD_PROJECT_NAME_QUESTION, consent_owed=True
        ),
        user_id=request.user_id,
    )
    logger.info("add_project_name_asked_before_consent", session_id=request.session_id)
    return WriteAsk(
        reply=ADD_PROJECT_NAME_QUESTION,
        armed=True,
        intent_data={
            "action": "add_project_needs_name",
            "add_project_name_question_pending": True,
            "consent_owed": True,
        },
    )


async def _app_not_on_repository(request: WriteAskRequest, repository: str) -> Optional[WriteAsk]:
    """#2379 (Arch 2026-11-15 15:49): on a GitHub App connection, a write aimed at a
    repository the App isn't installed on is answered here, in place of the confirm,
    so nobody says yes to a write GitHub will refuse. Nothing is armed or bound. None:
    offer the confirm."""
    from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed
    from services.mcp.consumer.github_adapter import github_app_write_refusal_line

    line = await github_app_write_refusal_line(request.user_id or request.principal, repository)
    if line is None:
        return None
    return WriteAsk(
        reply=line,
        intent_data={NOT_PERFORMED_KEY: NotPerformed.DEGRADED, "repository": repository},
    )


async def _needs_reconnect(
    request: WriteAskRequest, action: str, verb: str, repository: str
) -> Optional[WriteAsk]:
    """Issue 2702 (CXO, PPM and Arch 12-17): a GitHub connection KNOWN to need
    reconnecting (a stale grant; a cutover is one) is answered here, in place of the
    confirm, so nobody is asked to confirm and then told nothing can be saved. The
    reply is the write gate's own (issue 2701's helper). Nothing is armed or bound.
    None: offer the confirm. A check that breaks, an unreachable store and a
    never-connected account are None; the handler's gate answers those after "yes"."""
    from services.intent_service.handlers.github_reconnect import known_reconnect_reply
    from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed

    service = request.intent_service
    if service is None:
        return None
    result = await known_reconnect_reply(
        service, request.user_id or request.principal, action, verb
    )
    if result is None:
        return None
    return WriteAsk(
        reply=result.message,
        intent_data={NOT_PERFORMED_KEY: NotPerformed.DEGRADED, "repository": repository},
    )


#: Issue 2411 (CXO 11-22, 01M828X3K3; Arch 01M829EZE8). "add a task to …" can reach
#: ``create_issue`` when the router declines to choose and the classifier calls a task a
#: ticket (measured 11-22). Code never decides the person meant a todo, so both issue
#: replies say how to get one. The sentences key on the route (``create_issue``), not on
#: the person's words, and each is true whichever thing was meant.
ISSUE_ASK_TODO_HINT = (
    "If you meant a to-do for your list, say no and ask again with the word to-do."
)
ISSUE_TODO_HINT = 'If you meant a to-do, say "add a to-do: …" and I\'ll add it.'
ISSUE_NOT_WORKING_TODO_HINT = f"Nothing was added. {ISSUE_TODO_HINT}"


async def create_issue_write_ask(request: WriteAskRequest) -> WriteAsk:
    """``Create an issue titled "x" in owner/repo?`` from the handler's own slots:
    the intent's ``title`` / ``repository``, else ``_slotfill_issue_request``. A repo
    the handler would only find by lookup (the default) is not named here."""
    from services.intent.intent_service import IntentService

    intent = request.intent
    ctx = _context(intent)
    slots = IntentService._slotfill_issue_request(_original(intent))
    title = _text(ctx.get("title")) or _text(slots.get("title"))
    repository = _text(ctx.get("repository")) or _text(slots.get("repository"))
    if not title or not repository:
        return WriteAsk()
    from services.intent_service.repo_clarification import strip_repo_phrase_for

    # The handler's own last step on the title (#1543): a trailing phrase naming
    # the target repo is routing, not subject. Shown and bound after it.
    title = _text(strip_repo_phrase_for(title, repository))
    if not title:
        return WriteAsk()
    reconnect = await _needs_reconnect(request, "create_issue", "create that issue", repository)
    if reconnect is not None:
        return reconnect
    refused = await _app_not_on_repository(request, repository)
    if refused is not None:
        return refused
    bind_write_values(intent, "create_issue", title=title, repository=repository)
    return WriteAsk(
        words=ConfirmWords(
            question=(
                f'Create an issue titled "{markdown_literal(title)}" in {markdown_literal(repository)}? (yes/no) '
                f"{ISSUE_ASK_TODO_HINT}"
            ),
            summary=f'create an issue titled "{title}" in {repository}',
        )
    )


# update_issue's fields: the handler's own reads (context, then slot-fill), and how
# each is said.
_UPDATE_ISSUE_FIELDS = (
    ("title", "the title"),
    ("body", "the description"),
    ("state", "the state"),
    ("labels", "the labels"),
    ("assignees", "the assignees"),
)


# Issue 2469, Arch's condition 7 (mail 01M8G6HNZ3); the words are CXO's (mail
# 01M8G767YA part B). When the ROUTER filled any value, the question shows every value
# it will write, because "yes" writes what the person saw. Values the person typed in
# a form the handler reads itself keep the shorter question above.
_UPDATE_ISSUE_VALUE_NOUNS = {
    "title": "title",
    "body": "description",
    "state": "state",
    "labels": "labels",
    "assignees": "assignees",
}


def _shown_value(key: str, value: Any) -> str:
    """One field's value as the question shows it: whole, in quotes; never cut."""
    if key == "state":
        return str(value)
    items = value if isinstance(value, (list, tuple)) else [value]
    return ", ".join(f'"{markdown_literal(str(item))}"' for item in items)


def update_issue_values_question(number: Any, repository: str, values: Dict[str, Any]) -> str:
    """CXO's values-shown form. One field: ``Change the title of issue #7 in
    owner/repo to "Fix login"? (yes/no)``. Two or more: ``Change issue #7 in
    owner/repo: title to "Fix login"; labels to "bug", "ui"? (yes/no)``."""
    said = dict(_UPDATE_ISSUE_FIELDS)
    present = [key for key, _ in _UPDATE_ISSUE_FIELDS if values.get(key)]
    if len(present) == 1:
        key = present[0]
        return (
            f"Change {said[key]} of issue #{number} in {markdown_literal(repository)} "
            f"to {_shown_value(key, values[key])}? (yes/no)"
        )
    parts = []
    for key in present:
        noun = _UPDATE_ISSUE_VALUE_NOUNS[key]
        if key == "assignees" and isinstance(values[key], (list, tuple)) and len(values[key]) == 1:
            noun = "assignee"
        parts.append(f"{noun} to {_shown_value(key, values[key])}")
    return f"Change issue #{number} in {markdown_literal(repository)}: {'; '.join(parts)}? (yes/no)"


def _update_issue_read(intent: Any) -> tuple:
    """The update's slots, its five values and the keys the router filled: the ONE read
    behind the question below and behind ``update_issue_router_filled``."""
    from services.intent.intent_service import IntentService
    from services.intent_service.issue_write_gate import resolve_update_issue_values

    slots = IntentService._slotfill_issue_request(_original(intent))
    values, router_filled = resolve_update_issue_values(_context(intent), slots, _original(intent))
    return slots, values, router_filled


def update_issue_router_filled(intent: Any) -> bool:
    """Issue 2469 (Arch 2026-12-01): does this turn's update carry a value only the
    router filled? The rail entry declares this as ``router_filled_values``; the rail
    then asks before writing even on a direct request (condition 7: a router-filled
    value reaches a write only through a confirm that shows it)."""
    _slots, _values, router_filled = _update_issue_read(intent)
    return bool(router_filled)


async def update_issue_write_ask(request: WriteAskRequest) -> WriteAsk:
    """``Change {the field} of issue #N in owner/repo?`` from _handle_update_issue's
    own reads: the intent's slots, ``_slotfill_issue_request``, and the #1190 issue
    number parse the handlers share. No field said: nothing named. The number, the
    repo and every field's value are bound; the handler writes exactly those."""
    from services.intent_service.issue_write_gate import (
        gate_issue_write,
        issue_number_arg,
        typed_issue_number,
        update_field_values,
    )

    intent = request.intent
    ctx = _context(intent)
    # Issue 2469: the one read the handler shares (context, slot-fill, then the
    # router's args), and which keys the router filled.
    slots, values, router_filled = _update_issue_read(intent)
    # Issue 2460 (as amended): every field value this update would write (title,
    # body, labels, assignees) decides which marked numbers count (the handler's
    # own rule, the same slots).
    field_values = update_field_values(
        title=values["title"],
        body=values["body"],
        labels=values["labels"],
        assignees=values["assignees"],
    )
    free_text = bool(field_values)
    # 2459: the one normaliser for the issue key (``issue_number`` / ``issue``).
    number = issue_number_arg(ctx) or typed_issue_number(
        _original(intent), has_free_text_field=free_text, field_values=field_values
    )
    repository = (
        _text(ctx.get("repository")) or _text(ctx.get("repo")) or _text(slots.get("repository"))
    )
    # 2459 (Arch's gate), before anything is bound or armed. A refused number passes
    # through to the handler, whose same gate says its ask (the named ask when a
    # single shown issue is the only candidate). With no number typed, the created
    # head is the number when it is the referent; with nothing at all, the statement
    # below, as before. Nothing is armed on a refusal.
    _service = request.intent_service
    _gate = await gate_issue_write(
        intent,
        number,
        has_free_text_field=free_text,
        field_values=field_values,
        source_created_head=free_text,
        repository=repository,
        user_id=request.user_id or request.principal,
        session_id=request.session_id,
        created_head=getattr(_service, "_issue_referent_from_ledger", None),
        stamp=False,
    )
    if _gate.accepted:
        number = number or _gate.number
        repository = repository or _text(_gate.repository)
    elif number or _gate.shown is not None or _gate.reason == "several_typed":
        return WriteAsk(passthrough=True)
    fields = [said for key, said in _UPDATE_ISSUE_FIELDS if values[key]]
    if number and fields and not repository:
        # Issue 2469 (served on beta 2026-12-01: "rename #1 to Fix login again" in a
        # fresh chat): the turn names no repository and nothing was shown. The handler
        # takes the person's own designated default there (2205: a write goes only to
        # a default the USER chose), so the question names that same repository. With
        # none designated, stand aside: the handler asks which repository, keeps the
        # answer and re-dispatches. The router's own ``repo`` arg is never read.
        #
        # Issue 2492 (Arch 2026-12-01, mail 01M8SVDN15): first, a repository the person
        # named in ordinary words ("in the piper-test repo"), read by the ONE function
        # the handler reads it with. Resolved: the question names it. Named and not
        # resolved to exactly one: stand aside, and the handler asks its own repository
        # question about that name. A named repository is never second-guessed by the
        # default (the wrong-repository write is the worse failure).
        from services.integrations.github.repo_resolver import get_user_write_target
        from services.intent_service.repo_clarification import named_repository_in

        _named, _resolution = await named_repository_in(
            _original(intent), request.user_id or request.principal
        )
        if _named:
            if _resolution is None or _resolution.status != "resolved":
                return WriteAsk(passthrough=True)
            repository = _text(_resolution.full_name)
        if not repository:
            repository = _text(await get_user_write_target(request.user_id or request.principal))
        if not repository:
            return WriteAsk(passthrough=True)
    if not number or not repository or not fields:
        return WriteAsk()
    reconnect = await _needs_reconnect(request, "update_issue", "update that issue", repository)
    if reconnect is not None:
        return reconnect
    refused = await _app_not_on_repository(request, repository)
    if refused is not None:
        return refused
    bind_write_values(intent, "update_issue", issue_number=number, repository=repository, **values)
    changed = " and ".join(fields)
    question = f"Change {changed} of issue #{number} in {markdown_literal(repository)}? (yes/no)"
    if router_filled:
        # The bound values are exactly the ones shown (condition 7).
        question = update_issue_values_question(number, repository, values)
    return WriteAsk(
        words=ConfirmWords(
            question=question,
            summary=f"change {changed} of issue #{number} in {repository}",
        )
    )


def _statement_write_ask(op: str, line: str) -> WriteAskBuilder:
    """An op whose handler finds its target with an LLM call or an inline parse:
    nothing can be named before "yes", so it says ``line`` and arms nothing."""

    async def _ask(request: WriteAskRequest) -> WriteAsk:
        return WriteAsk(reply=line)

    _ask.__name__ = f"{op}_write_ask"
    return _ask


update_document_write_ask = _statement_write_ask("update_document", NOT_SURE_UPDATE_DOCUMENT)
set_default_repo_write_ask = _statement_write_ask(
    "set_default_repo",
    NOT_SURE_SAY_IT_DIRECTLY.format(example=DIRECT_REQUEST_EXAMPLES["set_default_repo"]),
)
set_timezone_write_ask = _statement_write_ask(
    "set_timezone",
    NOT_SURE_SAY_IT_DIRECTLY.format(example=DIRECT_REQUEST_EXAMPLES["set_timezone"]),
)


def link_repo_confirm_words(repo_name: str, project_name: str) -> ConfirmWords:
    """CXO 11-06 15:58, final 16:33 (verbatim): ``Link {owner/name} to {project}?
    (yes/no)``, and its decline ``Okay, I won't link … Nothing has been changed.``"""
    return ConfirmWords(
        question=f"Link {markdown_literal(repo_name)} to {markdown_literal(project_name)}? (yes/no)",
        summary=f"link {repo_name} to {project_name}",
        decline=f"Okay, I won't link {markdown_literal(repo_name)} to {markdown_literal(project_name)}. Nothing has been changed.",
    )


async def link_repo_write_ask(request: WriteAskRequest) -> WriteAsk:
    """#2308's link_repo slice (Arch 11-06 15:59 (4)(b); CXO 15:58): resolve with the
    handler's own parse (``canonical_handlers.resolve_link_repo_request``) and its own
    project lookup (a read), then: both found, the bound yes/no; the project found
    and no repo, CXO's which-repository question ARMED on its own carrier; a named
    project that doesn't exist, the handler's not-found line; otherwise (neither,
    or a repo with no project) the not-sure line. Nothing is written before "yes"."""
    from services.intent_service import link_repo_ask as _lra
    from services.intent_service.canonical_handlers import resolve_link_repo_request

    intent = request.intent
    message = _original(intent) or request.message
    repo_name, project_name = resolve_link_repo_request(message)
    owner = request.user_id or request.principal
    if not project_name or not owner:
        return WriteAsk(reply=NOT_SURE_STATEMENT)
    project = await _lra.find_link_project(project_name, str(owner))
    if project is None:
        return WriteAsk(
            reply=_lra.PROJECT_NOT_FOUND_LINE.format(name=markdown_literal(project_name))
        )
    name = str(project.name)
    if repo_name:
        bind_write_values(
            intent, "link_repo", repo_name=repo_name, project_name=name, project_id=str(project.id)
        )
        return WriteAsk(words=link_repo_confirm_words(repo_name, name))
    asked = _lra.arm_which_repository(
        getattr(request.intent_service, "workflow_offer_service", None),
        request.session_id,
        str(owner),
        project,
        message,
    )
    if asked is None:
        return WriteAsk(reply=NOT_SURE_STATEMENT)  # nowhere to bind the answer: not asked
    return WriteAsk(
        reply=asked,
        armed=True,
        intent_data={"action": "link_repo_needs_repository", _lra.REPOSITORY_PENDING_FLAG: True},
    )
