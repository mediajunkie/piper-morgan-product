"""GitHub helpers that more than one GitHub handlers module reads (issue 2580, step 3).

Arch's sorting note (issue comment 7841696996) puts a helper here when the issue handlers, the list
handlers and the chat module all read it. Moved out of ``services/intent/intent_service.py``
without a change to any body: each function here was an ``IntentService`` method, and the method is
now a one-line delegator that passes itself as ``svc``. A helper reads from ``svc`` only what the
method read from ``self``, and its readers still reach it through the method.
The exception is a module-level function of the chat module (``_is_pr_item``,
``_unapplied_sentences``, ``_router_unapplied_keys``): it moves here whole, with no delegator, and
its importers import it from here. A constant such a helper reads stays defined in the chat module
and is imported from there (Arch 01MA66178C0RHDM05JVEFN1VT4, the ``handlers/calendar.py`` shape).

For a test: the names imported below are bound here at import. To replace one for these helpers,
patch it on this module (``services.intent_service.handlers.github_common``), not on the chat
module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, List, Optional
from uuid import UUID

from services.domain.models import Intent
from services.intent.intent_service import (
    _GATE_FAILED_STALE_BY_ACTION,
    _GITHUB_WRITE_GATE_ACTIONS,
    _LIST_RAIL_SATISFIED_KEYS,
    _MAX_LIST_QUALIFIER_CHARS,
    _UNAPPLIED_UNNAMED,
    LIST_REPO_UNRESOLVED_LINE,
    LIST_UNAPPLIED_LINE,
    LIST_UNAPPLIED_PART_LINE,
    IntentProcessingResult,
)
from services.intent_service.not_performed import (
    NOT_PERFORMED_KEY,
    NotPerformed,
    mark_not_performed,
)
from services.intent_service.reminder_copy import markdown_literal
from services.shared_types import IntentCategory

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


def _github_list_read_failed(
    svc: "IntentService", rf, action: str, noun: str
) -> "IntentProcessingResult":
    """#1524: a GitHub list read that did not happen, said as that, never as "none".

    ``no_repository`` gets the REPO_UNRESOLVED words as an imperative, not a
    question: an unarmed question site is refused by the #1730 Gap-2 ratchet
    (the #2113 precedent). Anything else names the repo when known and says the
    read failed (the #2119 sentence, scoped to the list asked for)."""
    from services.mcp.consumer.connector import DegradationReason

    if rf.reason is DegradationReason.REPO_UNRESOLVED:
        message = (
            "I couldn't tell which repository you mean. Name one (e.g. `owner/name`), "
            "link a repo to your project, or set a default repo."
        )
    elif rf.reason is None and rf.detail == "no_credential":
        # #2151 (Arch 10-24 07:55): no_credential now means never connected.
        message = (
            "GitHub isn't connected yet. Connect it in Settings → Integrations, "
            f"and I can list its {noun}."
        )
    else:  # issue 2681: a stale grant gets the reconnect line, as on every GitHub ask
        message = rf.reconnect_line() or (
            f"I couldn't read {rf.repo or 'the repository'} with this account's GitHub "
            f"connection, so I can't list its {noun} yet."
        )
    svc.logger.warning(
        "github_list_read_failed", action=action, reason=rf.reason_code, detail=rf.detail
    )
    return IntentProcessingResult(
        success=False,
        message=message,
        intent_data={
            "category": "query",
            "action": action,
            "context": {"read_failed": rf.reason_code, "detail": rf.detail},
            # #2280: never connected is NOT_CONNECTED. Every other branch (repo
            # unresolved, a read that failed) is a connector degrade, so DEGRADED
            # (Arch 2026-11-05 13:15). An unmarked False is a real handler failure.
            NOT_PERFORMED_KEY: (
                NotPerformed.NOT_CONNECTED
                if rf.reason is None and rf.detail == "no_credential"
                else NotPerformed.DEGRADED
            ),
        },
    )


def _is_pr_item(item: Dict[str, Any]) -> bool:
    """A mixed open-issues item is a PR. #2151: ``list_github_issues_direct`` and the
    spatial read set ``is_pull_request``; a raw API item carries ``pull_request``.
    Filtering on ``pull_request`` alone made the native path see zero PRs."""
    return bool(item.get("is_pull_request") or item.get("pull_request"))


def _detect_unmapped_status_value(message: str) -> Optional[str]:
    """#1411 (PM live 2026-08-13, mechanism 2): extract the target VALUE of a
    status/state update ("change the status of issue #108 to Done" → "Done").

    Returns the value string only when the message has the update-verb +
    status/state-field + "to <value>" shape; None otherwise. A trailing
    "in <repo words>" clause is repo routing, not part of the value (PM's
    "to Done in my default repository" phrasing). The caller decides what
    the value MAPS to — this is extraction only.
    """
    import re as _re

    if not message:
        return None
    m = _re.search(
        r"\b(?:change|update|set|edit|modify|move)\b[^\n]*?"
        r"\bthe\s+(?:status|state)\b[^\n]*?\bto\s+(.+)$",
        message,
        _re.IGNORECASE,
    )
    if not m:
        return None
    value = _re.sub(r"\s+in\s+.+$", "", m.group(1).strip(), flags=_re.IGNORECASE)
    value = value.strip().strip("\"'‘’“”").rstrip(" .!?,;:")
    return value or None


async def _resolve_default_repository(
    svc: "IntentService", user_id: Optional[str]
) -> Optional[str]:
    """#1411 (PM live 2026-08-13, mechanism 1): the update slot-fill's
    default-repo consult — the SAME resolve_repo rail first_contact.py and
    the #1590 read-time recovery use (explicit arg → user default → env →
    #1590 recovery). Returns "owner/name" or None; never raises (an error
    here degrades to the honest "which repo?" ask, same fail-safe
    direction as first_contact)."""
    from services.integrations.github.repo_resolver import (
        UnresolvedRepoError,
        resolve_repo,
    )

    try:
        uid = UUID(str(user_id)) if user_id else None
    except (ValueError, TypeError):
        uid = None
    try:
        resolved = await resolve_repo(user_id=uid)
    except UnresolvedRepoError:
        return None
    except Exception as e:  # silent-ok: fail-safe DIRECTION — a resolver error degrades to the honest repository ask, never fabricates a target repo for a WRITE
        svc.logger.warning(
            "update_issue_default_repo_resolution_failed",
            user_id=user_id,
            error=str(e),
        )
        return None
    return resolved.full_name


async def _ask_for_repository(
    svc: "IntentService",
    intent: Intent,
    issue_number: Optional[int],
    session_id: Optional[str],
    user_id: Optional[str],
    *,
    asked_name: Optional[str] = None,
    resolution=None,
    operation: Optional[str] = None,
    question_override: Optional[str] = None,
    persist_default: bool = False,
    listed_repos: Optional[List[str]] = None,
) -> Optional[IntentProcessingResult]:
    """#1567: ARM the repo-question carrier and return the ask, or None
    when there is no session to bind the answer to (callers fall through
    to the honest refusal — never a dangling question, the same guard as
    ``_offer_status_close_clarification``).

    ``asked_name``/``resolution`` carry a bare repo name the USER phrased
    that failed to resolve — the copy then says exactly what was checked
    (m-43), and if a default repo exists the ask becomes the closed
    "say 'yes' to use your default, owner/name" form (#1411 default-repo
    integration). The offer rides the #1190 action-agnostic carrier
    (kind ``issue_repo_question``): the next turn's repo answer binds at
    the pop seam and re-dispatches the ORIGINAL intent; bare "yes" on the
    open form re-dispatches too — landing back here, which re-asks
    (self-re-arming).

    #1641: ``issue_number=None`` + ``operation`` ("analyze commits") is
    the non-issue-anchored form for the ANALYSIS/create carriers."""
    if not session_id:
        return None
    from services.intent_service.repo_clarification import (
        build_repo_question_offer,
        open_repo_question,
        repo_resolution_question,
    )

    default_repo = None
    if asked_name:
        # Offer the default as the closed-question fallback ONLY when the
        # user's own named repo failed to resolve (a plain missing-repo
        # ask means default resolution already failed — nothing to offer).
        try:
            from services.integrations.github.repo_resolver import (
                get_user_default_repo,
            )

            default_repo = await get_user_default_repo(UUID(str(user_id))) if user_id else None
        except (
            Exception
        ) as e:  # silent-ok: the default is optional ask sugar; the open form works without it
            svc.logger.debug("repo_question_default_lookup_failed", error=str(e))
            default_repo = None

    if question_override:
        question = question_override  # #2205: CXO's write-target ask
    elif asked_name and resolution is not None:
        question = repo_resolution_question(asked_name, resolution, default_repo)
    else:
        question = open_repo_question(issue_number, operation)

    offer = build_repo_question_offer(
        intent,
        issue_number,
        str(user_id) if user_id else None,
        asked_name=asked_name,
        default_repo=default_repo,
        operation=operation,
        # #1665: the exact ask rendered below — open or closed-default
        # form, whichever this turn chose — stored verbatim.
        question=question,
        persist_default=persist_default,
        listed_repos=listed_repos,
    )
    svc.workflow_offer_service.set_pending_offer(session_id, offer, user_id=user_id)
    svc.logger.info(
        "issue_repo_question_offered",
        issue_number=issue_number,
        action=intent.action,
        asked_name=asked_name,
        has_default=bool(default_repo),
        session_id=session_id,
    )
    return IntentProcessingResult(
        success=True,
        message=question,
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "issue_repo_question_pending": True,
            "issue_number": issue_number,
        },
        workflow_id=None,
        requires_clarification=True,
    )


def _offer_status_close_clarification(
    svc: "IntentService",
    intent: Intent,
    original_message: str,
    issue_number: int,
    session_id: Optional[str],
    user_id: Optional[str],
) -> Optional[IntentProcessingResult]:
    """#1411 / PM's clarify-first ruling (decisions.log 2026-08-13 ~14:1x):
    an unmapped field VALUE over a WRITE operation ASKS instead of erroring.

    "change the status of issue #108 to Done" carries a field the parser
    can't map (GitHub issues have only open/closed) and a value ("Done")
    whose plausible meaning is DESTRUCTIVE (close). Per the ruling this is
    the #1510 rail's low-confidence read-back applied to VERB/value
    interpretation, effect-weighted (#1557): the candidate mapping's
    EffectClass is DESTRUCTIVE, so ``consent_gate.decide_verb_interpretation``
    yields READ_BACK in every meta mode below the auto-apply bar — the ask
    IS the fix, never a silent synonym mapping (the decree PM rejected).

    The ask rides the EXISTING #1190 pending_action carrier (kind
    distinguishes it); "yes" dispatches close_issue through the SAME
    confirm_pending_action path #1190 uses (PM live-verified end-to-end
    2026-08-13), with the ``destructive_confirmed`` marker so it executes
    in one turn — this ask already named the close explicitly. "no"/bare
    exit cancels honestly; off-intent abandons via the pop.

    Returns the ask result, or None → the caller falls through to the
    honest "no fields" error (value absent, not close-shaped, or no
    session to bind the answer to).
    """
    if not session_id:
        return None
    value = svc._detect_unmapped_status_value(original_message)
    if not value or value.lower() not in svc._CLOSE_SHAPED_STATUS_VALUES:
        return None

    from services.intent_service.consent_gate import decide_verb_interpretation
    from services.intent_service.destructive_confirm import (
        CONFIRM_PENDING_ACTION_WORKFLOW,
    )
    from services.intent_service.verified_inference import VerificationDecision
    from services.shared_types import EffectClass

    # Effect-weighted gate (one scoring system): a close-shaped status
    # value is a plausible-but-unverified mapping (0.7 — between the
    # suggestion floor and the auto-apply bar) onto a DESTRUCTIVE
    # operation → READ_BACK regardless of meta mode (#1190's principle:
    # process steering never lowers a destructive ask).
    decision = decide_verb_interpretation(0.7, EffectClass.DESTRUCTIVE)
    if decision is not VerificationDecision.READ_BACK:
        return None

    close_context: dict = {"original_message": original_message}
    if user_id:
        close_context["user_id"] = str(user_id)
    close_intent = Intent(
        category=IntentCategory.QUERY,
        action="close_issue",
        original_message=original_message,
        confidence=intent.confidence,
        context=close_context,
    )
    summary = f"close issue #{issue_number}"
    question = f"By '{markdown_literal(value)}' do you mean close issue #{issue_number}? (yes/no)"
    svc.workflow_offer_service.set_pending_offer(
        session_id,
        {
            "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
            # #1665: the rendered ask rides the record — the same string
            # returned as this turn's message (built once, above).
            "question": question,
            "pending_action": {
                # ``kind`` distinguishes this ask from a #1190 destructive
                # confirmation / #1509 consent check in the seam's logs;
                # the acceptance path ignores it (carrier contract:
                # action + intent + summary, #1190's, unchanged).
                "kind": "unmapped_field_value_clarification",
                "action": "close_issue",
                "intent": close_intent,
                "summary": summary,
            },
            "decline_message": (
                f"Okay — I haven't changed issue #{issue_number}. You can "
                "name a field to update (title, body, labels, assignees), "
                f"or say 'close issue #{issue_number}' if that's what you "
                "meant."
            ),
        },
        user_id=user_id,
    )
    svc.logger.info(
        "unmapped_status_value_clarification_offered",
        issue_number=issue_number,
        value=value,
        session_id=session_id,
    )
    return IntentProcessingResult(
        success=True,
        message=question,
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "unmapped_field_clarification_pending": True,
            "unmapped_value": value,
        },
        workflow_id=None,
        requires_clarification=True,
    )


def _unapplied_sentences(unhonoured: List[str], repo_unresolved: Optional[str]) -> str:
    """#2186 (CXO): the sentence(s) naming what the read could not apply, or ''."""
    parts: List[str] = []
    named = [q for q in unhonoured if q != _UNAPPLIED_UNNAMED]
    if named:
        joined = " and ".join(named)
        pronoun = "them" if len(named) > 1 else "it"
        parts.append(LIST_UNAPPLIED_LINE.format(qualifiers=joined, pronoun=pronoun))
    if len(named) < len(unhonoured):
        # Something was asked that neither a word nor a value can name honestly.
        parts.append(LIST_UNAPPLIED_PART_LINE)
    if repo_unresolved:
        parts.append(LIST_REPO_UNRESOLVED_LINE.format(name=markdown_literal(repo_unresolved)))
    return " ".join(parts)


def _router_unapplied_keys(intent, applied: "frozenset[str]") -> List[str]:
    """#2186 Open 1: every ``inversion_args`` key a list read did NOT apply, named.

    ``applied`` is the set of keys the handler consumes (the issues read:
    milestone, label, state, repo, count, limit; the PR read today: none).
    Rail-satisfied keys (sort, order) are skipped. The user's own phrase is
    quoted when every word of the value occurs in their message (the #1976
    guard); otherwise the entry is the unnamed sentinel and the sentence says
    "part of that" (CXO 12:34: a field name is never the user's word, and an
    LLM-written value never reaches the user). Nothing is dropped without a word.
    """
    args = (intent.context or {}).get("inversion_args")
    if not isinstance(args, dict):
        return []
    from services.onboarding.portfolio_service import user_said_every_word

    message = getattr(intent, "original_message", None) or (intent.context or {}).get(
        "original_message"
    )
    named: List[str] = []
    for key in args:
        if not isinstance(key, str) or key in applied or key in _LIST_RAIL_SATISFIED_KEYS:
            continue
        raw = args.get(key)
        if key == "state" and isinstance(raw, str) and raw.strip().lower() == "open":
            # Arch 15:29 10-28: both rails read open items; "open" is satisfied,
            # not unapplied (else the PR rail would say it couldn't apply "open").
            continue
        shown = None
        if isinstance(raw, str) and raw and len(raw) <= _MAX_LIST_QUALIFIER_CHARS:
            # CXO 12:34: the user's phrase, quoted; the router's field name is
            # never user-facing. A value the user did not say is not quoted either.
            shown = user_said_every_word(raw, message)
        named.append(f'"{markdown_literal(shown)}"' if shown else _UNAPPLIED_UNNAMED)
    return named


async def _resolve_router_bare_repo(
    svc: "IntentService", user_id: Optional[str], name: str
) -> Optional[str]:
    """#2186: the router named a repo without its owner (``piper-morgan-product``).
    Search needs ``owner/name``. Resolve through the same lookup #1944 uses
    (``_bare_repo_hits``: registry, default repo, connected account); exactly one
    hit applies, anything else is None and the handler names the repo as a
    qualifier it could not apply (several hits would need the user's word)."""
    if not user_id or not name:
        return None
    try:
        hits = await svc._bare_repo_hits(user_id, name)
    except Exception as e:  # silent-ok: logged; the handler names the unapplied repo
        svc.logger.warning("bare_repo_resolve_failed", error=str(e))
        return None
    if hits and len(hits) == 1:
        return hits[0]
    return None


async def _user_default_repo_or_none(svc: "IntentService", user_id: Optional[str]) -> Optional[str]:
    """#2194: the user's default repo (the user-scoped store, no env fallback)
    for a milestone header whose items named no repository; None on any miss."""
    if not user_id:
        return None
    try:
        from services.integrations.github.repo_resolver import get_user_default_repo

        repo = await get_user_default_repo(UUID(str(user_id)))
    except Exception as e:  # silent-ok: logged; the header then omits the repo
        svc.logger.warning("issue_header_default_repo_failed", error=str(e))
        return None
    return repo if isinstance(repo, str) and "/" in repo else None


def _github_gate_failed(
    svc: "IntentService", rf, action: str, verb: str
) -> "IntentProcessingResult":
    """#2151 (Arch 10-24 16:49): ``is_available()`` raised, so the credential check
    itself failed (a stale or misconfigured connection, or a store that didn't
    answer). Said as that, never as "GitHub isn't connected"."""
    from services.mcp.consumer.connector import DegradationReason

    if rf.reason is DegradationReason.STALE_TOKEN:
        # CXO 10-24 17:39: "isn't working anymore" is true for expired, revoked and stale.
        # Issue 2437 (Arch 09:05): close and reopen say the same fact as the
        # close/reopen gate, so they return its constants; every other action keeps
        # the line built from its verb, unchanged.
        message = rf.gate_stale_line(verb, _GATE_FAILED_STALE_BY_ACTION.get(action))
        if action == "create_issue":
            # Issue 2411 (CXO 11-22): this reply can answer "add a task to …".
            from services.intent_service.write_confirm_words import (
                ISSUE_NOT_WORKING_TODO_HINT,
            )

            message = f"{message} {ISSUE_NOT_WORKING_TODO_HINT}"
    else:
        # CXO 10-24 17:39: the house tail; a write gate also says nothing was changed,
        # which holds because every gate runs before any write starts.
        changed = " Nothing was changed." if action in _GITHUB_WRITE_GATE_ACTIONS else ""
        message = (
            f"I couldn't check your GitHub connection just now, so I can't {verb} yet."
            f"{changed} Try again in a moment; if it keeps failing, tell us."
        )
        if action == "create_issue":
            # Issue 2411 (CXO 11-22, 01M82HRJC4): the same last sentence here.
            from services.intent_service.write_confirm_words import ISSUE_TODO_HINT

            message = f"{message} {ISSUE_TODO_HINT}"
    svc.logger.warning("github_gate_failed", action=action, reason=rf.reason_code, detail=rf.detail)
    return IntentProcessingResult(
        success=False,
        message=message,
        # Issue 2437 (Arch 09:06): a degrade under 2188, so it carries the
        # not-performed marker. Not said-instead: it was already success=False.
        intent_data=mark_not_performed(
            {
                "category": "query",
                "action": action,
                "context": {"read_failed": rf.reason_code, "detail": rf.detail},
            },
            NotPerformed.DEGRADED,
        ),
    )
