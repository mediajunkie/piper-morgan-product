"""Unwired WRITE actions — honest-decline COPY (#1331 → #1333).

The bug (#1331, verified in UAT): a user asks Piper to perform a WRITE in chat
("add a milestone to my default repo"). The LLM classifier recognizes the action
(`create_milestone` — a free-form action; the canonical Verb enum has no CREATE
verb, so create-requests emit a free-form action name) but NO handler exists for it.
The action falls through to the conversational floor (the LLM), which — being a
helpful assistant — CONFABULATES a success message ("Milestone created ✓") while NO
GitHub write ever happens. That is a trust-property violation: Piper claims an
action that did not occur.

The fix (#1333, Arch-ruled 2026-06-30): the honest-decline is DERIVED at dispatch,
not enumerated here. Any unwired EXECUTION action reaches
`IntentService._handle_execution_intent`'s else-branch, which deterministically
honest-declines and NEVER routes to the floor. So this module is NO LONGER a
registration list — it provides only the curated decline COPY (the *wording*, not
the *trigger*). A novel unwired action declines automatically via the generic copy;
add an entry below only to give a specific action nicer wording. (History: #1331's
first fix WAS a hand-maintained `UNWIRED_WRITE_ACTIONS` list fanned onto the
action-dispatch rail via `_handle_unwired_write`; #1333 retired the list + handler +
registration as the drift surface Arch flagged.)

SCOPE DISCIPLINE — honest-decline FLOOR only, NO real writes. A curated per-action
decline names the capability, says it can't be done from chat, and points to the
GitHub alternative. It promises nothing: none of these is planned (issue 2488, PPM
2026-12-01), so no line says "yet", "on the way" or "for now". The GENERIC decline (#1730) does NOT assert absence — see the
comment on GENERIC_UNWIRED_WRITE_DECLINE below.
Real connector-backed writes are #1440 (RECONNECT R2; was #1322 Q3 — closed) (a separate later effort). When a real
handler ships for one of these actions (wired into `_handle_execution_intent` /
ActionMapper), it stops reaching the else-branch and behaves honestly on its own —
remove its curated copy here in that same change.

Copy rule: an action belongs in the curated map iff (a) the classifier can emit it and
(b) it has NO real handler / WorkflowEntry today. Actions that DO have real
handlers must NOT be listed here (they already behave honestly — they error on a
dead PAT rather than confabulate):
  - create_issue / create_ticket → `_handle_create_issue`
  - update_issue / update_ticket → `_handle_update_issue`
  - generate_report            → ANALYSIS cohort `_handle_generate_report`
  - close_issue / reopen_issue / comment_issue → #1124 WorkflowEntries
  - create_reminder → todo_handlers (elif chain)
  - create_todo → todo_handlers via its #1685 rail WorkflowEntry (WRITE,
    consent-evaluated; the elif was removed with the migration)
  - delete_todo → todo_handlers via its #1666 rail WorkflowEntry (DESTRUCTIVE,
    #1190-gated; the elif was removed with the migration)
  - complete_todo → todo_handlers via its #1595 Phase 3 rail WorkflowEntry
    (WRITE, consent-evaluated; the elif was removed with the migration)
"""

import re
from typing import Dict, List, Optional

import structlog

logger = structlog.get_logger(__name__)

# Per-action decline copy. Tone (per #1331): honest, brief, not over-apologetic,
# point to the alternative. NEVER fabricate success. The {object} the user wanted
# is named so the decline reads naturally, and the GitHub pointer says where it is
# done. Issue 2488 (CXO's words, 2026-12-01): no roadmap promise in any line.
#
# The verbs/objects below are the create-write family the classifier recognizes
# (the deleted PM-034 llm_classifier (git history, #1432) listed create_milestone explicitly; the create_* siblings
# are the same class of GitHub-object creation, all handler-less — confirmed: no
# `_handle_create_*` method exists and none are in ActionMapper). `update_status`
# is the one non-create entry: it was recognized there and has no
# handler, so it would confabulate too; covered defensively with a generic decline.
#: Issue 2650, CXO's words, whole (mail 01M9P9KRXN). One string for both names the
#: classifier gives the ask. Fixed copy: change it only on CXO's word.
DELETE_CONVERSATION_DECLINE = (
    "I can't delete a conversation from chat, and nothing was changed. To delete one, "
    "press the × beside its name in the list on the left. Piper asks before it deletes."
)

#: Issue 2547, CXO's words, whole (mail 01M95WCCG48ET73BTMHB7J85HG, line 2). It never says
#: the limit was raised and never offers to raise it. No chat, MCP or model path writes
#: the limit (Arch's ruling 01M95W583A item 4); this is only what the person reads when
#: they ask. Fixed copy: change it only on CXO's word.
SPENDING_LIMIT_DECLINE = (
    "I can't change your spending limit from chat. "
    "You can change it yourself in Settings, under Spending limit."
)

UNWIRED_WRITE_DECLINES: Dict[str, str] = {
    "create_milestone": (
        "I can't create milestones from chat. "
        "You can add it directly in GitHub (Issues → Milestones → New milestone)."
    ),
    "create_release": (
        "I can't cut releases from chat. "
        "You can create the release directly in GitHub (Releases → Draft a new release)."
    ),
    "create_label": (
        "I can't create labels from chat. "
        "You can add it directly in GitHub (Issues → Labels → New label)."
    ),
    "create_branch": (
        "I can't create branches from chat. "
        "You can create the branch directly in GitHub or with `git`."
    ),
    "create_pull_request": (
        "I can't open pull requests from chat. "
        "You can open the PR directly in GitHub (Pull requests → New pull request)."
    ),
    "update_status": (
        "I can't update status from chat. " "You can make the change directly in GitHub."
    ),
    # Issue 2470 (CXO, 2026-11-27): the model offered "I can link them up" and taking the
    # offer got the generic "I didn't recognize that". Which repositories Piper reaches
    # is set at GitHub, on the Piper GitHub app's installation; chat has no handler.
    "add_github_repo": (
        "I can't add a repository from chat. Add it at GitHub (the Piper GitHub app's "
        "installed repositories), then press Refresh List in Settings → Integrations → "
        "GitHub."
    ),
    # Issue 2650 (CXO's sentence, mail 01M9P9KRXN; Arch's ruling C, mail 01M9PERK86). Asked to delete a conversation, the classifier names the ask
    # ``delete_conversation`` or, less often, ``delete_chat``. Both already reached the
    # generic decline, which is safe and points nowhere useful. These two keys give the
    # ask its own words. They add no handler, no catalog op and no capability: deleting
    # a conversation is done in the list on the left, where Piper asks first.
    "delete_conversation": DELETE_CONVERSATION_DECLINE,
    "delete_chat": DELETE_CONVERSATION_DECLINE,
    # Issue 2547 (Arch's lever, mails 01M98KBNTP529EAQN4QPAPJCDD and
    # 01MA8HRSR1S6Z7V64DSGRY2PNC). Asked to raise or set the spending limit, the
    # classifier gave five different names over three phrasings (read 12-07), so one
    # example in the classification prompt teaches this one name and this key gives it
    # CXO's line. It adds no handler, no catalog op and no capability.
    "change_spending_limit": SPENDING_LIMIT_DECLINE,
}

#: Declines whose place is not GitHub (Arch, mail 01M9PFJ0Y9).
#: Issue 2650: curated declines that are NOT named in the floor's "not done from chat"
#: line (``unwired_write_phrases``). That line is framed around GitHub ("whether or not
#: GitHub is connected", "don't say that connecting GitHub will make it possible"), and
#: it is part of the floor's system prompt, so a new phrase there is a prompt change
#: that needs its own measurement. These actions get their words here and leave the
#: floor's prompt exactly as it was; a test compares the two.
#: Issue 2547: the spending limit's place is Settings, so its key stays out too.
DECLINES_NOT_IN_FLOOR_LINE = frozenset(
    {"delete_conversation", "delete_chat", "change_spending_limit"}
)

_DECLINE_OPENING = "I can't "
_DECLINE_FROM_CHAT = " from chat"


def unwired_write_phrase(decline: str) -> Optional[str]:
    """The thing a curated decline says can't be done, in its own words: the text
    between "I can't " and " from chat" at its start ("create milestones"). None when
    the decline does not open that way. Plain string operations on OUR copy; it never
    reads a person's message."""
    if not isinstance(decline, str) or not decline.startswith(_DECLINE_OPENING):
        return None
    end = decline.find(_DECLINE_FROM_CHAT, len(_DECLINE_OPENING))
    if end == -1:
        return None
    phrase = decline[len(_DECLINE_OPENING) : end].strip()
    return phrase or None


def unwired_write_phrases() -> List[str]:
    """One phrase per curated decline, in the map's order: what Piper recognises and
    does not do from chat (issue 2476; Arch 2026-12-01, mail 01M8TAV54E; the phrase
    source is CXO's, mail 01M8TADS4B). The floor's capability manifest lists these so
    it has the fact, and stops saying that connecting GitHub makes them possible.

    The decline strings are the one source: no second list to drift. A decline that
    does not open "I can't … from chat" is left out and logged, so a copy edit can
    never raise inside the system prompt's assembly; a unit pin fails on it by name."""
    phrases: List[str] = []
    for action, decline in UNWIRED_WRITE_DECLINES.items():
        if action in DECLINES_NOT_IN_FLOOR_LINE:
            continue  # issue 2650: its words are for the reply, not for the floor's prompt
        phrase = unwired_write_phrase(decline)
        if phrase is None:
            logger.warning("unwired_write_decline_without_phrase", action=action)
            continue
        phrases.append(phrase)
    return phrases


# #1333 (Arch-ruled 2026-06-30): the former `UNWIRED_WRITE_ACTIONS` frozenset (which the
# rail fanned per-action honest-degrade entries over) is RETIRED. The decline-set is no
# longer enumerated here — it's DERIVED at dispatch: any unwired EXECUTION action reaches
# `IntentService._handle_execution_intent`'s else-branch, which deterministically declines
# (never routes to the floor). This module now provides only the curated decline COPY
# (override map below) — the *copy*, not the *trigger*. A novel unwired action declines
# automatically (via the generic copy) without being listed; add an entry here only to
# give a specific action nicer wording.

# Generic decline for any unwired write that lacks bespoke copy (defensive — the
# handler should always find per-action copy above, but never confabulate even if
# the set grows without copy being added).
#
# #1730 (CXO copy, 2026-09-08): the generic must NOT assert absence. It fires for
# ANY unmapped emission — including one where the CLASSIFIER misread a request for
# a capability that IS wired. The system knows "I have no mapping for this
# emission"; the old copy published "that capability doesn't exist yet" — two
# different claims, and the second is the one the user acts on (PM hit a false
# denial for a shipped capability). The per-action map above is the opposite
# case: for a mapped action we genuinely KNOW it's unwired, so its definite
# copy stays. Only the generic speaks in uncertainty ("I didn't recognize…",
# "may have misread") and offers the recovery affordance (the echo — see
# generic_unwired_write_decline()).
# #1426 (census D3, preserved verbatim in intent): the old second sentence —
# "make the change directly in the relevant tool (e.g. GitHub)" — MISDIRECTED
# for every non-GitHub-object request (connect-integrations, api-keys, lists…),
# where the relevant surface is Piper's own Settings/pages. Name both surfaces,
# presume neither.
_GENERIC_DECLINE_RECOGNITION = (
    "I didn't recognize that as something I can do from chat — I may have "
    "misread the ask rather than being unable to do it."
)
_GENERIC_DECLINE_RECOVERY = (
    "If I misread it, try saying it another way. If not, it may already be "
    "doable in Piper's own pages (Settings, Documents, Lists) or in the "
    "underlying tool (e.g. GitHub)."
)
GENERIC_UNWIRED_WRITE_DECLINE = f"{_GENERIC_DECLINE_RECOGNITION} {_GENERIC_DECLINE_RECOVERY}"

# ---------------------------------------------------------------------------
# #1730 — the echo ("What I heard was: …"), the recovery affordance.
#
# A user who sees what we heard can correct a misclassification in one turn;
# without it they can only rephrase blind. Two safety constraints (CXO's build
# constraints + the render-path facts):
#
# CAP: a pasted-in paragraph would swamp the reply, so the echo is truncated at
# _ECHO_MAX_CHARS with an honest ellipsis ("…" replaces the terminal period —
# never a full stop pretending completeness).
#
# ESCAPE — layers named (render-path facts as of #1730's design; since then
# #1732 added a DOMPurify sanitizer at the render chokepoint and vendored a
# pinned marked — this escaping predates that and stays as server-side
# defense-in-depth — and #1740 deleted the unserved root-twin copy this
# comment originally cited): the chat frontend renders bot messages as
# MARKDOWN (web/assets/bot-message-renderer.js: marked.parse() →
# element.innerHTML; same path in web/static/js/chat.js history render). At
# #1730 time there was ALSO no server-side
# escaping on this reply path (the #1578/#1581 XSS fixes covered the todos/files
# TEMPLATE surfaces, not chat). So a verbatim echo would (a) hand user-typed
# raw HTML to innerHTML and (b) re-parse the user's words as markdown — the
# #1729 concern; CXO: "rendered as the user's words, not re-parsed". Two-part
# fix, one per layer:
#   HTML layer: entity-escape & < > — no raw tag can reach innerHTML. This
#   holds even in the renderer's DEGRADED fallback (typeof marked ===
#   "undefined" → raw content into innerHTML), where backslash-escapes alone
#   would not stop a tag from parsing.
#   Markdown layer: backslash-escape the remaining ASCII punctuation (the
#   CommonMark escapable set). marked renders each char LITERALLY — `\*`/`\_`/
#   backticks don't restyle, and escaped `.`/`:` defeat GFM autolinks. (`;` is
#   left alone so the entities survive; it has no markdown meaning.)
# Whitespace runs (incl. newlines) collapse to single spaces so the echo can't
# open block-level structure mid-sentence.
# ---------------------------------------------------------------------------

_ECHO_MAX_CHARS = 200

# ASCII punctuation (the CommonMark escapable set !-/ :-@ [-` {-~) MINUS the
# four handled at the HTML layer or needed by its entities: & ; < >.
_MD_ESCAPABLE_RE = re.compile(r"([!-%'-/:=?-@\[-`{-~])")


def _escape_echo(text: str) -> str:
    """Escape user text for the chat reply surface — see the layer notes above."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return _MD_ESCAPABLE_RE.sub(r"\\\1", text)


def _echo_sentence(original_message: str) -> str:
    """Build the 'What I heard was: …' sentence, or "" when there's nothing to echo."""
    heard = re.sub(r"\s+", " ", original_message or "").strip()
    if not heard:
        return ""
    if len(heard) > _ECHO_MAX_CHARS:
        heard = heard[:_ECHO_MAX_CHARS].rstrip()
        terminal = "…"  # honest ellipsis: the echo is truncated
    else:
        terminal = "."
    return f'What I heard was: "{_escape_echo(heard)}{terminal}"'


def generic_unwired_write_decline(original_message: Optional[str] = None) -> str:
    """The #1730 generic decline, with the echo inserted after the first sentence
    when the user's message is available (CXO's copy, verbatim)."""
    echo = _echo_sentence(original_message or "")
    if not echo:
        return GENERIC_UNWIRED_WRITE_DECLINE
    return f"{_GENERIC_DECLINE_RECOGNITION} {echo} {_GENERIC_DECLINE_RECOVERY}"


# ---------------------------------------------------------------------------
# #1571 — nearest-wired-capability hint for the files-family decline shape.
#
# Incident (PM live, 2026-08-10): the LLM floor taught PM to "just say 'file it
# in [owner/repo]' and I'll create it". That phrase misclassified into a
# files-family action; the generic decline above replied "I can't do that from
# chat yet" — a FALSE denial as experienced, because create_issue IS wired and
# PM had used it minutes earlier. The decline was honest about the
# misclassified action but useless about the obvious intent.
#
# The hint: when declining a files-family WRITE whose ask looks issue-like,
# append ONE sentence offering the working create-issue form. Trust properties
# preserved (#1231/#1333): honest-gap (the decline stands), actionable (the
# hint IS the next action), once-per-response (one sentence on the one decline
# this response carries), and deterministic template — NEVER an LLM call.
#
# Derive-don't-hand-write (the MAX_INFERENCE_SITES=0 spirit): the action
# phrase is derived from workflow_dispatcher.wired_chat_actions() — the same
# registry the #1517 capability manifest reads. If the create-issue capability
# ever unwires or renames, _wired_issue_create_phrase() returns None and the
# hint vanishes rather than teaching a dead form (the false-affirmation dual
# of the #1426 false-denial class).
# ---------------------------------------------------------------------------

# Token sets, not substrings: "profile" must not read as files-family, and
# "issued" must not read as issue-like.
_FILES_FAMILY_TOKENS = frozenset({"file", "files"})
_ISSUE_LIKE_TOKENS = frozenset({"issue", "issues", "bug", "bugs", "ticket", "tickets"})

# owner/repo pair — the incident shape ("file it in mediajunkie/piper-morgan-product").
# Same guards as intent_service._slotfill_issue_request's bare-pair pattern:
# not preceded by ./ or a word char (excludes URLs matching as pair + domains),
# owner must contain a letter (excludes fractions/dates like "1/2").
_REPO_PAIR_RE = re.compile(
    r"(?<![./\w])(?=[A-Za-z0-9-]*[A-Za-z])[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"/[A-Za-z0-9._-]+\b"
)


def _wired_issue_create_phrase() -> Optional[str]:
    """Derive the plain-language create-issue phrase from the wired registry.

    Looks for a wired action whose tokens are exactly a create-verb plus
    issue-noun (today: ``create_issue``) and renders it mechanically
    ("create an issue"). Returns None when no such action is wired — the
    caller then offers no hint (never teach a dead form).
    """
    from services.intent_service.workflow_dispatcher import wired_chat_actions

    for action in wired_chat_actions():
        tokens = action.lower().split("_")
        if tokens[0] == "create" and set(tokens[1:]) <= _ISSUE_LIKE_TOKENS and tokens[1:]:
            noun = " ".join(tokens[1:])
            article = "an" if noun[0] in "aeiou" else "a"
            return f"{tokens[0]} {article} {noun}"
    return None


def _issue_like_files_family_hint(action: str, original_message: Optional[str]) -> str:
    """Return the one-sentence create-issue hint, or "" when out of scope.

    Scope: files-family action (a "file"/"files" token in the action name)
    AND an issue-like ask — issue/bug/ticket wording in the action or message,
    or the incident shape (a file-verb action aimed at an owner/repo pair).
    """
    action_tokens = set((action or "").lower().split("_"))
    if not action_tokens & _FILES_FAMILY_TOKENS:
        return ""

    msg = original_message or ""
    issue_like = bool(
        action_tokens & _ISSUE_LIKE_TOKENS
        or re.search(r"\b(?:issue|bug|ticket)s?\b", msg, re.IGNORECASE)
        or _REPO_PAIR_RE.search(msg)
    )
    if not issue_like:
        return ""

    phrase = _wired_issue_create_phrase()
    if phrase is None:
        return ""
    return (
        f" If you're trying to get an issue filed, that part works today — "
        f"say \"{phrase} in owner/repo titled '…'\" and I'll take it from there."
    )


def get_unwired_write_decline(action: str, original_message: Optional[str] = None) -> str:
    """Return the honest-decline message for an unwired write action.

    Falls back to the generic decline if the action has no bespoke copy — so the
    handler NEVER confabulates success even for an action added to the set without
    its own message.

    #1571: for a files-family decline whose ask looks issue-like, appends a
    one-sentence nearest-wired-capability hint (the working create-issue form,
    derived from the wired registry). Deterministic template; no LLM call.
    ``original_message`` is optional — the pre-#1571 single-arg call shape
    behaves exactly as before.

    #1730: the GENERIC path (no bespoke copy) speaks in uncertainty rather than
    asserting absence, and echoes the user's message (capped + markdown-escaped)
    as the recovery affordance when ``original_message`` is available. Curated
    per-action copy is untouched — for a mapped action we genuinely know it's
    unwired, so its definite wording is honest.
    """
    curated = UNWIRED_WRITE_DECLINES.get(action)
    if curated is None:
        # Issues 2835 and 2841 (Arch, decisions.log 2026-12-25 13:29): the generic
        # decline is one of the two places no handler owns the turn. A write verb with
        # no noun that the router answered "clarify" gets CXO's fixed line here, whole.
        # A curated per-action decline still wins.
        from services.intent_service.write_verb_guard import write_verb_guard_line

        guarded = write_verb_guard_line(original_message)
        if guarded is not None:
            return guarded
    decline = curated if curated is not None else generic_unwired_write_decline(original_message)
    return decline + _issue_like_files_family_hint(action, original_message)
