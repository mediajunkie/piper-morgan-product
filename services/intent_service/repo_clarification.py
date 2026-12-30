"""#1567 — the repository clarification carrier + natural repo-name extraction.

PM's live transcript (2026-08-10, the #1411 retest): after the honest refusal
"Cannot update issue: repository not specified. Please specify which
repository." PM answered with "change the title of issue 108 in the
test-Piper-Morgan repository" — and got the SAME refusal. Two gaps, both
fixed here:

1. **The clarification never BOUND** — the refusal was a dead-end, not a
   slot-filling continuation. The update/close handlers now ARM a pending
   action in the #846 session-scoped offer store (kind ``issue_repo_question``,
   the action-agnostic #1190 carrier shape — the same idiom as
   ``unmapped_field_value_clarification``, ``reminder_clear_verb_question``
   and ``drafted_issue``) carrying the ORIGINAL classified Intent. The next
   turn's answer binds the repository into that Intent's context and
   re-dispatches it through ``run_confirm_pending_action_workflow`` (the
   #1190 acceptance mirror) — the answer is never re-classified, and the
   operation proceeds with the ORIGINAL parameters (title, issue number).

2. **Natural repo phrasing was never extracted** — only the compressed
   ``owner/name`` pair parsed. ``extract_natural_repo_name`` now reads
   "in the test-Piper-Morgan repository", "the repo called X", quoted names,
   case-insensitively; a bare name resolves against the user's actual repos
   (default-repo name match first — no network — then the #1327
   ``search_user_repositories`` rail). Extraction runs on the ORIGINAL ask
   too, so a fully-phrased request never sees the question at all.

Safety properties (the fail-safe DIRECTION, same as ``resolve_repo``'s
callers): a bare name only ACTS when it resolves to exactly one of the
user's real repositories — no match / ambiguous / repos-unreadable each
re-arm the question with honest, distinct copy (m-43: the "couldn't check"
copy never claims a search that didn't run). A user-NAMED repo is never
silently second-guessed by the default repo — naming a repo we can't find
asks, it does not fall through to the default (the wrong-repo write is the
worse failure). When a default repo exists, the failed-name ask offers it
as a closed question ("say 'yes' to use your default, owner/name") per the
#1411 default-repo integration.

Turn discrimination at the pop seam (inherits #1631 via the generic seam):

- declines / bare exits fall through to the generic decline path (honest
  drop via ``decline_message``);
- a bare "yes" against the OPEN question falls to the generic accept path,
  whose ``CONFIRM_PENDING_ACTION_WORKFLOW`` dispatch re-runs the ORIGINAL
  handler — which finds the repository still missing and re-asks (the
  self-re-arming property; no separate re-ask workflow needed);
- an unrelated command mid-ask (different issue number, or an anchored
  imperative outside the pending operation's own verb family) returns None
  → off-intent abandons per the carrier's rules and the turn routes
  normally through the 4-surface chain;
- a RE-STATEMENT of the same operation ("change the title of issue 108 in
  the test-Piper-Morgan repository" — PM's literal turn) binds: same issue
  number, same verb family, repo extracted; any title/body the restatement
  carries is merged via the same ``_slotfill_issue_request`` extraction the
  original ask used (newer values win).

Known limits, stated honestly: a single bare token that is not a repo
("banana") re-arms with the honest not-found copy rather than routing —
with a repo question armed, a one-word turn is far more likely a repo
answer than a new intent, and the miss is recoverable (nothing writes).

#1641 (2026-08-18): the carrier now also serves the reopen/comment handlers
and the three ANALYSIS repository dead-ends (analyze_commits /
generate_report / analyze_data), plus natural-phrasing extraction on the
create path. The ANALYSIS/create asks have no issue number — the offer's
``issue_number=None`` + ``operation`` form carries the copy, and the pop
seam's different-issue-number guard is skipped for them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import structlog

from services.intent_service.destructive_confirm import (
    CONFIRM_PENDING_ACTION_WORKFLOW,
)
from services.intent_service.reminder_copy import markdown_literal, markdown_literal_lines

logger = structlog.get_logger(__name__)

REPO_QUESTION_KIND = "issue_repo_question"

# ── Extraction patterns ──────────────────────────────────────────────────────

# owner/name — URL form first, then the domain-guarded bare pair (both are
# the proven shapes from IntentService._slotfill_issue_request).
_URL_REPO_RE = re.compile(r"github\.com/([A-Za-z0-9._-]+/[A-Za-z0-9._-]+)")
_OWNER_REPO_RE = re.compile(
    r"(?<![./\w])((?=[A-Za-z0-9-]*[A-Za-z])[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"/[A-Za-z0-9._-]+)\b"
)

# Natural phrasing: `in the test-Piper-Morgan repository`, `on the X repo`.
# The captured token must survive the stoplist below ("in my default
# repository" is the DEFAULT-repo phrase, not a name — #1411's resolver
# handles it).
_NATURAL_IN_RE = re.compile(
    r"\b(?:in|into|inside|on|for|from|to)\s+(?:the\s+|my\s+|our\s+)?"
    r"[\"'‘“]?([A-Za-z0-9][A-Za-z0-9._-]{0,99})[\"'’”]?"
    r"\s+(?:repository|repo)\b",
    re.IGNORECASE,
)
# `the repository called/named X`
_NATURAL_CALLED_RE = re.compile(
    r"\b(?:repository|repo)\s+(?:called|named)\s+"
    r"[\"'‘“]?([A-Za-z0-9][A-Za-z0-9._/-]{0,99})[\"'’”]?",
    re.IGNORECASE,
)
# Answer-only anchored forms: `the X repository`, `use X`, `it's (in) X`,
# a quoted name alone, a bare token alone.
_ANSWER_THE_X_REPO_RE = re.compile(
    r"^(?:it'?s\s+)?(?:the\s+)?"
    r"[\"'‘“]?([A-Za-z0-9][A-Za-z0-9._-]{0,99})[\"'’”]?"
    r"\s+(?:repository|repo)\s*[.!?]*$",
    re.IGNORECASE,
)
_ANSWER_LEAD_IN_RE = re.compile(
    r"^(?:use|try|it'?s(?:\s+in)?|in)\s+(?:the\s+|my\s+)?"
    r"[\"'‘“]?([A-Za-z0-9][A-Za-z0-9._/-]{0,99})[\"'’”]?"
    r"\s*[.!?]*$",
    re.IGNORECASE,
)
_ANSWER_QUOTED_RE = re.compile(r"^[\"'‘“]([A-Za-z0-9][A-Za-z0-9._/-]{0,99})[\"'’”]\s*[.!?]*$")
_ANSWER_BARE_TOKEN_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]{1,99})\s*[.!?]*$")

# Words that can occupy the name slot without naming a repo. "default" is
# load-bearing: "in my default repository" must fall to the #1411 resolver,
# never read as a repo literally named "default".
_STOP_NAMES = frozenset(
    {
        "default",
        "same",
        "that",
        "this",
        "it",
        "current",
        "usual",
        "my",
        "your",
        "our",
        "the",
        "a",
        "an",
        "any",
        "some",
        "which",
        "what",
        "one",
        "right",
        "wrong",
        "other",
        "another",
        "new",
        "github",
        "git",
        "main",
        "first",
        "last",
        "own",
        "correct",
        # bare-token non-answers that must fall to the generic seam
        "yes",
        "yeah",
        "yep",
        "no",
        "nope",
        "ok",
        "okay",
        "sure",
        "thanks",
        "thank",
        "hmm",
        "hi",
        "hello",
        "help",
        "why",
        "how",
        "huh",
        "please",
        "cancel",
        "stop",
        "nevermind",
    }
)

# Issue-number mentions, guarded so `repo2`'s digits don't read as one.
_ISSUE_NUM_RE = re.compile(r"(?<![\w/-])#?(\d{1,7})\b")

# Anchored-imperative lead verb (prefix structure mirrors
# collaboration_gate._EXECUTE_RE / drafted_issue._COMMAND_SUPPLEMENT_RE).
_LEAD_VERB_RE = re.compile(
    r"^\s*"
    r"(?:(?:please|hey|hi|ok(?:ay)?|piper)[,!\s]+)*"
    r"(?:go\s+ahead\s+and\s+)?"
    r"(?:(?:can|could|would|will)\s+you\s+(?:please\s+)?)?"
    r"([a-zA-Z]+)\b"
)
_IMPERATIVE_VERBS = frozenset(
    {
        "close",
        "reopen",
        "delete",
        "remove",
        "archive",
        "restore",
        "cancel",
        "stop",
        "list",
        "show",
        "search",
        "find",
        "fetch",
        "get",
        "check",
        "tell",
        "give",
        "create",
        "file",
        "open",
        "add",
        "update",
        "change",
        "rename",
        "edit",
        "modify",
        "set",
        "make",
        "write",
        "draft",
        "comment",
        "assign",
        "label",
        "remind",
        "summarize",
    }
)

# The pending operation's OWN verb family — a re-statement leading with one
# of these is an answer, not a new command.
_UPDATE_FAMILY = frozenset({"change", "update", "rename", "edit", "modify", "set"})
_CLOSE_FAMILY = frozenset({"close"})
_REOPEN_FAMILY = frozenset({"reopen"})
# #1641: the newly-wired carriers' families. Comment restatements lead with
# "comment"/"add"; report/create restatements lead with make-verbs; the
# analyze verbs aren't in _IMPERATIVE_VERBS at all (they can't be blocked),
# listed for documentation/symmetry.
_COMMENT_FAMILY = frozenset({"comment", "add", "reply"})
_REPORT_FAMILY = frozenset({"generate", "create", "make", "write"})
_ANALYZE_FAMILY = frozenset({"analyze", "analyse", "evaluate"})
_CREATE_FAMILY = frozenset({"create", "file", "open", "make", "write", "draft", "add"})

# Trailing repo-routing clause a slot-filled TITLE must never swallow:
# `... to Testing in the test-piper-morgan repository` / `... in owner/repo`.
# Requires the owner/name slash OR the repository/repo noun — a plain
# `... in Chrome` tail is title content, not routing.
_TRAILING_REPO_CLAUSE_RE = re.compile(
    r"\s+in\s+(?:the\s+|my\s+|our\s+)?"
    r"(?:"
    r"(?:(?:https?://)?github\.com/)?[A-Za-z0-9._-]+/[A-Za-z0-9._-]+(?:\.git)?"
    r"|[\"'‘“]?[A-Za-z0-9][A-Za-z0-9._-]{0,99}[\"'’”]?\s+(?:repository|repo)"
    r")\s*$",
    re.IGNORECASE,
)


def restatement_verbs_for(action: Optional[str]) -> Tuple[str, ...]:
    """The pending operation's own verb family (re-statements bind).

    #1641 ordering notes: "close"/"reopen" first (unambiguous); "comment"
    before the create family ("add_comment" must read as comment, not add);
    "report" before "create" ("create_report" is the report cohort's alias,
    not an issue-create)."""
    a = (action or "").lower()
    if "close" in a:
        return tuple(_CLOSE_FAMILY)
    if "reopen" in a:
        return tuple(_REOPEN_FAMILY)
    if "comment" in a:
        return tuple(_COMMENT_FAMILY)
    if "report" in a:
        return tuple(_REPORT_FAMILY)
    if "analyze" in a or "analyse" in a or "metrics" in a or "evaluate" in a:
        return tuple(_ANALYZE_FAMILY)
    if "create" in a or "ticket" in a:
        return tuple(_CREATE_FAMILY)
    return tuple(_UPDATE_FAMILY)


def strip_trailing_repo_clause(title: str) -> str:
    """Remove a trailing `in [the] X repository` / `in owner/repo` routing
    clause from an unquoted slot-filled title — it is repo routing, not
    subject (#1567; the about-form already stripped the owner/name shape)."""
    return _TRAILING_REPO_CLAUSE_RE.sub("", title).strip()


def strip_repo_phrase_for(title: str, repository: Optional[str]) -> str:
    """#1543 REWORK (PM live 2026-08-29, v64): remove a trailing routing
    phrase that NAMES the repo the write actually targets — `…the login
    timeout in test-piper-morgan` when the issue is being created in
    mediajunkie/test-piper-morgan.

    ``strip_trailing_repo_clause`` handles the shapes that are
    self-evidently repos at extraction time (owner/name, `… the X
    repository`). A BARE name is only knowable as routing once the target
    repo is resolved, so this runs at the handler AFTER resolution (named
    or default — PM's live case was the default repo coinciding with the
    named one). Pure function; phrases naming anything else are left alone
    (never guess), and a title that is nothing but the phrase is returned
    unchanged rather than emptied."""
    if not title or not repository or "/" not in repository:
        return title
    name = repository.split("/", 1)[1]
    for target in (repository, name):
        pat = re.compile(
            r"[\s,]+(?:in|into|inside|on|for|to)\s+(?:the\s+|my\s+|our\s+)?"
            r"[\"'‘“]?" + re.escape(target) + r"[\"'’”]?"
            r"(?:\s+(?:repository|repo))?\s*$",
            re.IGNORECASE,
        )
        stripped = pat.sub("", title).strip().rstrip(" .!?,;:")
        if stripped and stripped != title:
            return stripped
    return title


def _clean_name(candidate: str) -> Optional[str]:
    name = candidate.strip().strip("\"'‘’“”").rstrip(" .!?,;:")
    if not name or not re.search(r"[A-Za-z]", name):
        return None
    if name.lower() in _STOP_NAMES:
        return None
    return name


def extract_natural_repo_name(message: Optional[str]) -> Optional[str]:
    """Natural repo phrasing in an ORIGINAL ask (or an answer): returns a
    bare repo name ("test-Piper-Morgan") or an owner-qualified full name
    when the phrase carried one. None when nothing repo-shaped is phrased.

    Does NOT scan for a free-standing ``owner/name`` pair — the callers'
    existing ``_slotfill_issue_request`` already owns that shape."""
    text = (message or "").strip()
    if not text:
        return None
    for pattern in (_NATURAL_IN_RE, _NATURAL_CALLED_RE):
        m = pattern.search(text)
        if m:
            name = _clean_name(m.group(1))
            if name:
                return name
    return None


def extract_repo_answer(message: str, *, allow_bare_token: bool = True) -> Optional[str]:
    """Extract the repo reference from an ANSWER turn to the repo question.

    Accepts owner/name (bare or URL), the natural phrasings, quoted names,
    `use X` / `it's X` lead-ins, and (when ``allow_bare_token``) a single
    bare token. Returns the reference (full name when owner-qualified, else
    bare name), or None when the turn carries nothing repo-shaped."""
    text = (message or "").strip()
    if not text:
        return None
    m = _URL_REPO_RE.search(text)
    if m:
        return m.group(1).removesuffix(".git")
    m = _OWNER_REPO_RE.search(text)
    if m:
        return m.group(1).removesuffix(".git")
    natural = extract_natural_repo_name(text)
    if natural:
        return natural
    for pattern in (_ANSWER_THE_X_REPO_RE, _ANSWER_LEAD_IN_RE, _ANSWER_QUOTED_RE):
        m = pattern.match(text)
        if m:
            name = _clean_name(m.group(1))
            if name:
                return name
    if allow_bare_token:
        m = _ANSWER_BARE_TOKEN_RE.match(text)
        if m:
            return _clean_name(m.group(1))
    return None


# ── Bare-name resolution against the user's actual repos ─────────────────────


@dataclass
class RepoNameResolution:
    """Outcome of resolving a bare repo name against the user's repos.

    status: "resolved" | "ambiguous" | "not_found" | "unavailable".
    ``unavailable`` means the repos could NOT be read (no principal, degrade,
    or error) — m-43: distinct from ``not_found`` (searched, absent), and its
    copy must never claim a search that didn't run."""

    status: str
    full_name: Optional[str] = None
    candidates: List[str] = field(default_factory=list)


async def resolve_repo_name(user_id: Optional[str], name: str) -> RepoNameResolution:
    """Resolve a bare repo name ("test-Piper-Morgan") to ``owner/name``.

    Case-insensitive. Default-repo name match first (no network — the #1042
    rail's store), then the user's own repos via the #1327
    ``search_user_repositories`` rail. Never raises; failure directions all
    land on honest non-acting statuses."""
    if "/" in name:
        return RepoNameResolution(status="resolved", full_name=name)
    wanted = name.lower()

    uid: Optional[UUID] = None
    try:
        uid = UUID(str(user_id)) if user_id else None
    except (ValueError, TypeError):
        uid = None

    if uid is not None:
        try:
            from services.integrations.github.repo_resolver import (
                get_user_default_repo,
            )

            default = await get_user_default_repo(uid)
            if default and default.split("/", 1)[1].lower() == wanted:
                return RepoNameResolution(status="resolved", full_name=default)
        except Exception as e:  # silent-ok: default-name match is an optimization; the repo search below is the real lookup
            logger.debug("repo_name_default_match_failed", error=str(e))

    if uid is None:
        return RepoNameResolution(status="unavailable")

    try:
        from services.mcp.consumer.github_adapter import GitHubMCPSpatialAdapter

        result = await GitHubMCPSpatialAdapter().search_user_repositories(str(uid))
        if result.degradation is not None:
            return RepoNameResolution(status="unavailable")
        matches = sorted(
            {
                str(full_name)
                for r in (result.repositories or [])
                if (r.get("name") or "").lower() == wanted and (full_name := r.get("full_name"))
            }
        )
    except Exception as e:  # silent-ok: fail-safe DIRECTION — an unreadable repo list must degrade to the honest ask, never guess a WRITE target
        logger.warning("repo_name_resolution_search_failed", error=str(e))
        return RepoNameResolution(status="unavailable")

    if len(matches) == 1:
        return RepoNameResolution(status="resolved", full_name=matches[0])
    if matches:
        return RepoNameResolution(status="ambiguous", candidates=matches)
    return RepoNameResolution(status="not_found")


async def named_repository_in(
    message: Optional[str], user_id: Optional[str]
) -> Tuple[Optional[str], Optional[RepoNameResolution]]:
    """A repository the person named in ordinary words, and what it resolved to:
    ``(name, resolution)``, or ``(None, None)`` when the message names none.

    Issue 2492 (Arch 2026-12-01, mail 01M8SVDN15): the ONE reader for the update
    handler and for the confirm question that precedes it, so the two cannot disagree
    about which repository a sentence names. It is ``extract_natural_repo_name`` then
    ``resolve_repo_name``, nothing more: an ``owner/name`` in the phrase resolves as
    itself, a bare name against the person's own repositories, and anything that is not
    exactly one match comes back with its honest status. Never the router's ``repo``
    arg."""
    named = extract_natural_repo_name(message)
    if not named:
        return None, None
    return named, await resolve_repo_name(user_id, named)


# ── Question copy (one home; the honest per-status variants) ─────────────────


def open_repo_question(issue_number: Optional[int], operation: Optional[str] = None) -> str:
    """#1641: ``issue_number=None`` is the non-issue-anchored form (the
    ANALYSIS/create carriers have no issue to name); ``operation`` is the
    human phrase for what's pending ("analyze commits")."""
    if issue_number is not None:
        head = f"Which repository is issue #{issue_number} in?"
    elif operation:
        head = f"Which repository should I use to {operation}?"
    else:
        head = "Which repository should I use?"
    return (
        f"{head} Give me the "
        f"owner/name (like octocat/hello-world) — or just the repo name "
        f"and I'll find it among your repositories."
    )


def repo_resolution_question(
    name: str, resolution: RepoNameResolution, default_repo: Optional[str] = None
) -> str:
    """The ask copy after a bare name failed to resolve — per-status, honest
    about what was actually checked (m-43/m-44)."""
    if resolution.status == "ambiguous":
        listed = ", ".join(resolution.candidates[:5])
        return (
            f"'{name}' matches more than one of your repositories: {listed}. "
            f"Which owner/name should I use?"
        )
    if resolution.status == "unavailable":
        return (
            f"I couldn't check your repositories just now, so I can't look "
            f"up '{name}' by name alone. Give me the owner/name and I'll "
            f"proceed."
        )
    base = (
        f"I looked through your repositories and couldn't find one called "
        f"'{name}'. Give me the owner/name and I'll take it from there."
    )
    if default_repo:
        base += f" Or say 'yes' to use your default, {default_repo}."
    return base


def repo_question_decline_message(
    issue_number: Optional[int], operation: Optional[str] = None
) -> str:
    if issue_number is not None:
        return (
            f"Okay — I haven't touched issue #{issue_number}. Name the "
            f"repository (owner/name) if you want to pick this back up."
        )
    if operation:
        return (
            f"Okay — I've left that alone. Name the repository (owner/name) "
            f"if you want me to {operation} later."
        )
    return (
        "Okay — I've left that alone. Name the repository (owner/name) "
        "if you want to pick this back up."
    )


# ── #2270 list form (CXO 11-07 20:02): every linked repo, numbered ───────────

LISTED_REPO_QUESTION_HEAD = "Which repository do you want me to look at?"
LISTED_REPO_QUESTION_TAIL = "Say the number or the name, or 'never mind' to leave them alone."
#: CXO 11-08: one line listed is singular.
LISTED_REPO_QUESTION_TAIL_ONE = "Say the number or the name, or 'never mind' to leave it alone."
NONE_LINKED_LINE = (
    "I don't have a repository linked to your account yet, so there's nothing for me "
    "to look at. You can connect GitHub in Settings, under Integrations, or name a "
    'repository, like "look at owner/name".'
)
PROJECT_NO_REPO_LINE = (
    "{project} has no repository linked yet. You can link one on its project page."
)


def listed_repo_question(repos: List[str]) -> str:
    """CXO's armed which-one ask: every repo listed and numbered, never "a couple
    others". The number binds through ``listed_repos`` on the carrier."""
    lines = "\n".join(f"{i}. {markdown_literal(r)}" for i, r in enumerate(repos, start=1))
    tail = LISTED_REPO_QUESTION_TAIL_ONE if len(repos) == 1 else LISTED_REPO_QUESTION_TAIL
    return f"{LISTED_REPO_QUESTION_HEAD}\n\n{lines}\n\n{tail}"


async def linked_github_repos(user_id: Optional[str]) -> Optional[List[str]]:
    """The account's linked GitHub repositories (owner/name), or None when they
    can't be read (the caller keeps the open ask, never claims "none linked")."""
    if not user_id:
        return None
    try:
        from services.database.repositories import RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            rows = await RepositoryRepository(session).list_by_owner(
                owner_id=str(user_id), provider="github"
            )
    except (
        Exception
    ) as e:  # silent-ok: LOGGED; an unreadable list degrades to the open ask, never "none linked"
        logger.warning("linked_repos_read_failed", error=str(e))
        return None
    seen: List[str] = []
    for r in rows:
        name = getattr(r, "full_name", None)
        if name and "/" in name and name not in seen:
            seen.append(name)
    return seen


async def project_linked_repos(
    user_id: Optional[str], name: str
) -> Optional[Tuple[str, List[str]]]:
    """``(project name, its linked GitHub repos)`` when ``name`` is one of the
    person's projects (``find_by_name``: case-insensitive, then normalized), else
    None. A failed read is None too: the answer then goes the repo-name way."""
    if not user_id or not name:
        return None
    try:
        from services.database.repositories import ProjectRepository, RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            project = await ProjectRepository(session).find_by_name(
                name=name, owner_id=str(user_id)
            )
            if project is None:
                return None
            rows = await RepositoryRepository(session).list_by_project(str(project.id))
    except Exception as e:  # silent-ok: LOGGED; the answer falls to the repo-name resolution
        logger.warning("project_repo_lookup_failed", error=str(e))
        return None
    repos = [
        r.full_name
        for r in rows
        if getattr(r, "provider", "github") == "github" and "/" in (r.full_name or "")
    ]
    return str(project.name), repos


# ── Offer builder (the #1190 action-agnostic carrier shape) ──────────────────


def build_repo_question_offer(
    intent: Any,
    issue_number: Optional[int],
    principal: Optional[str],
    *,
    asked_name: Optional[str] = None,
    default_repo: Optional[str] = None,
    operation: Optional[str] = None,
    question: Optional[str] = None,
    persist_default: bool = False,
    listed_repos: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """The #846 pending-offer record binding the ORIGINAL Intent while the
    repository slot fills. workflow_type is the #1190 confirm carrier, so a
    bare "yes" against the open question re-dispatches the original handler
    — which re-asks (self-re-arming; no separate re-ask workflow).

    #1641: ``issue_number=None`` + ``operation`` is the non-issue-anchored
    form (ANALYSIS/create) — the pop seam's different-issue-number guard is
    skipped for it, and the copy names the operation instead of an issue.

    ``question`` (#1665): the ALREADY-RENDERED ask the caller returns this
    turn (open_repo_question / repo_resolution_question output — the caller
    picked which form). Stored verbatim so the SessionSnapshot never drifts
    from what the user saw; the re-arm seams update it when the re-ask copy
    changes.

    ``persist_default`` (#2205): the ask said "and I'll keep it as your default", so
    the bound answer is stored as the user's default with source ``user`` before the
    held write re-dispatches.

    ``listed_repos`` (#2270 list form): the repos the ask numbered, in order. A
    bare number answer binds its line, and a project name binds that project's
    linked repo (the list form is the analysis ask's)."""
    if issue_number is not None:
        summary = f"{intent.action} for issue #{issue_number}"
    else:
        summary = operation or intent.action
    return {
        "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": REPO_QUESTION_KIND,
            "action": intent.action,
            "intent": intent,
            "summary": summary,
            "user_id": principal,
            "issue_number": issue_number,
            "asked_name": asked_name,
            "default_repo": default_repo,
            "operation": operation,
            "restatement_verbs": list(restatement_verbs_for(intent.action)),
            "persist_default": persist_default,
            "listed_repos": list(listed_repos) if listed_repos is not None else None,
        },
        "decline_message": repo_question_decline_message(issue_number, operation),
    }


# ── Pop-seam turn handling (kind-specific, BEFORE generic accept/decline) ────


def _principal_mismatch(payload: Dict[str, Any], user_id: Optional[str]) -> bool:
    """#1532: if the turn's principal differs from the offer's, nothing may
    bind or act."""
    offer_user = payload.get("user_id")
    principal = str(user_id) if user_id else None
    return bool(offer_user and principal and offer_user != principal)


def _pending_intent_data(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "category": "execution",
        "action": payload.get("action") or "update_issue",
        "issue_repo_question_pending": True,  # _apply_soft_offer clobber guard
    }


def _rearm(
    intent_service: Any,
    session_id: Optional[str],
    user_id: Optional[str],
    pending_offer: Dict[str, Any],
) -> bool:
    try:
        intent_service.workflow_offer_service.set_pending_offer(
            session_id, pending_offer, user_id=user_id
        )
        return True
    except Exception as e:  # silent-ok: a store failure must not crash the turn; logged ERROR and the copy stays honest (no false "ask again" claim)
        logger.error("repo_question_rearm_failed", error=str(e))
        return False


async def _persist_user_default(user_id: str, full_name: str) -> None:
    """#2205: store ``full_name`` as the user's default repo, source ``user``."""
    from services.connectors.config_service import SOURCE_USER, ConnectorConfigService
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        await ConnectorConfigService(session).set_default_repo(
            user_id, full_name, source=SOURCE_USER
        )
    logger.info("default_repo_set_from_write_ask", user_id=user_id, repository=full_name)


async def _arm_confirm_naming_repo(
    intent: Any,
    *,
    session_id: str,
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """#2205: after a close/reopen's repository is answered, run the SAME #1959
    resolve-then-confirm gate the rail runs (the repository now rides the intent),
    arm its confirm on the #846 store and say it. A definitive passthrough (no such
    issue, already closed/open) is said instead; nothing is armed then."""
    from services.intent_service.destructive_confirm import build_close_reopen_confirmation

    gate = await build_close_reopen_confirmation(intent, intent_service, None)
    intent_data = {
        "category": "execution",
        "action": getattr(intent, "action", None),
        "repository": (intent.context or {}).get("repository"),
    }
    if gate.passthrough_result is not None:
        # #2379: a refusal's not-performed marker rides the gate's own intent_data.
        intent_data.update(gate.passthrough_result.get("intent_data") or {})
        return {
            "message": gate.passthrough_result["message"],
            "intent_data": intent_data,
            "requires_clarification": gate.passthrough_result.get("requires_clarification", False),
        }
    if gate.offer is None:  # no issue number: structurally unreachable for this arm
        raise RuntimeError("close/reopen confirm had no issue number to name")
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, gate.offer.offer, user_id=user_id
    )
    return {
        "message": gate.offer.question,
        "intent_data": {**intent_data, "destructive_confirmation_pending": True},
        "requires_clarification": True,
    }


async def _arm_update_values_question(
    intent: Any,
    *,
    session_id: str,
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """Issue 2492 (Arch's ruling, mail 01M8W40WBZ): a repository answer says WHERE. It
    is not consent to WHAT. After the repository is bound into a held ``update_issue``,
    run that update's own write ask (``update_issue_write_ask``, the function the rail
    runs) on the HELD intent and arm what it returns, instead of dispatching the
    update as already confirmed.

    The held record is the source: every value the first turn bound rides the held
    intent (the router's args included), and the ask reads ``context["repository"]``
    first, so nothing is re-read for meaning on the answer turn. Nothing is written
    here; the write happens only on the "yes" to the question this arms, from the
    values that question bound (issue 2304).

    Returns the reply, or None when the held intent is not an ``update_issue`` or its
    ask names nothing / passes through (the number gate refused): the caller then
    dispatches as before, and the handler says its own ask, which writes nothing.

    Served on beta 2026-12-02 (Web): "rename #1 to Fix login again in my test repo",
    then "yes" to the offered default, ended at the "not sure" statement, because the
    confirmed dispatch reached issue 2469's guard with a router-only title."""
    from services.intent_service import write_confirm_words as _words
    from services.intent_service.consent_gate import build_consent_check_offer
    from services.intent_service.workflow_dispatcher import get_action_workflows

    entry = get_action_workflows().get(str(getattr(intent, "action", None) or ""))
    if entry is None or getattr(entry, "write_ask", None) is not _words.update_issue_write_ask:
        return None
    ask = await _words.update_issue_write_ask(
        _words.WriteAskRequest(
            intent=intent,
            message=(intent.context or {}).get("original_message")
            or getattr(intent, "original_message", None)
            or "",
            intent_service=intent_service,
            principal=user_id,
            session_id=session_id,
            user_id=user_id,
        )
    )
    intent_data = {
        "category": "execution",
        "action": getattr(intent, "action", None),
        "repository": (intent.context or {}).get("repository"),
    }
    if ask.reply is not None:
        intent_data.update(ask.intent_data or {})
        return {
            "message": ask.reply,
            "intent_data": intent_data,
            "requires_clarification": bool(ask.armed),
        }
    if ask.words is None:
        return None
    # WHERE and WHAT together: on this path the question always shows the bound
    # values (CXO's values-shown form, the string the rail says for a router-filled
    # value), whichever way the value was read. The ask just bound them; what is
    # shown is exactly what the "yes" writes.
    bound = _words.bound_write_values(intent, "update_issue")
    words = ask.words
    if bound:
        words = replace(
            words,
            question=_words.update_issue_values_question(
                bound["issue_number"], bound["repository"], bound
            ),
        )
    # The rail's own record for a held WRITE (``consent_check``), with no teach line:
    # the person asked directly; the ask is for where and what, now both known.
    confirmation = build_consent_check_offer(intent, words, teach=False)
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, confirmation.offer, user_id=user_id
    )
    logger.info(
        "repo_answer_armed_update_values_question",
        repository=intent_data["repository"],
        session_id=session_id,
    )
    return {
        "message": confirmation.question,
        "intent_data": {**intent_data, "consent_check_pending": True},
        "requires_clarification": True,
    }


# Issue 2501 (CXO's words, mail 01M8W7AA78; fixed strings, the update question's family).
CREATE_AFTER_REPOSITORY_QUESTION = 'Create the issue "{title}" in {repository}? (yes/no)'
CREATE_AFTER_REPOSITORY_QUESTION_WITH_BODY = (
    'Create the issue "{title}" in {repository}, with the body you wrote? (yes/no)'
)
CREATE_AFTER_REPOSITORY_DECLINE = "Okay — I won't create that issue. Nothing has been created."
#: Holds the person's OWN TEXT, recorded where it becomes the held description (the
#: draft carrier's prose bind). The clause ", with the body you wrote" is said only when
#: the held body EQUALS a text the code knows is the person's: this record, or the body
#: the slot-fill reads from their own message. A flag would stay true after something
#: replaced the description; equality cannot (Arch, mail 01M8W9GV4B: never claim a
#: provenance the code didn't record).
DESCRIPTION_FROM_PERSON_KEY = "description_from_person"


# Issue 2501, comment (Arch's option (a), mail 01M8W8NQTB; CXO's words, mail 01M8W7AA78).
# The comment handler finds the text with a model call. That reading is made ONCE, on
# the turn the person asked; the handler records it here on the held intent before any
# repository question is armed. After the repository answer it is shown whole and
# posted byte for byte from the record. Nothing extracts again on the answer turn.
HELD_COMMENT_KEY = "held_comment"
COMMENT_AFTER_REPOSITORY_QUESTION = (
    'Post this comment on issue #{number} in {repository}? "{text}" (yes/no)'
)
COMMENT_AFTER_REPOSITORY_DECLINE = "Okay — I won't post that comment. Nothing has been posted."
#: Said after a repository answer when no comment text was held (nothing to show, so
#: nothing is posted).
COMMENT_TEXT_ASK = (
    "I couldn't find the comment text. Please specify what you'd like to say "
    "(e.g., 'comment on issue #123 saying this looks great')."
)
#: A chat line shows this much of a long comment, then says how much more there is
#: (CXO: never cut it without saying so). The whole text is what is posted.
COMMENT_SHOWN_LIMIT = 600


def shown_comment_text(text: str) -> str:
    """The comment as the question shows it: whole, or its start plus how much more."""
    if len(text) <= COMMENT_SHOWN_LIMIT:
        return text
    rest = len(text) - COMMENT_SHOWN_LIMIT
    return f"{text[:COMMENT_SHOWN_LIMIT]}... plus {rest} more characters"


def hold_comment(intent: Any, issue_number: int, text: str) -> None:
    """Record the handler's one reading of the comment on the intent a repository
    question may hold (copy-on-write, like ``bind_write_values``)."""
    intent.context = dict(intent.context or {})
    intent.context[HELD_COMMENT_KEY] = {"issue_number": issue_number, "text": text}


def _is_held_comment(intent: Any) -> bool:
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import run_comment_issue_workflow

    entry = get_action_workflows().get(str(getattr(intent, "action", None) or ""))
    return entry is not None and getattr(entry, "entry_point", None) is run_comment_issue_workflow


async def _arm_comment_question(
    intent: Any,
    *,
    session_id: str,
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """Issue 2501: the 2492 rule for a held comment. After the repository is bound, show
    the held text with the issue and the repository (CXO's question) and post nothing;
    the "yes" posts exactly the bound text.

    None ONLY when the held intent is not a comment. For a comment this always returns
    a reply, so a held comment is never dispatched as confirmed from here: with no text
    held it asks for the comment; when the GitHub App check refuses, it says that line.
    No model is called."""
    if not _is_held_comment(intent):
        return None
    from services.intent_service import write_confirm_words as _words
    from services.intent_service.consent_gate import build_consent_check_offer
    from services.mcp.consumer.github_adapter import github_app_write_refusal_line

    context = intent.context or {}
    repository = context.get("repository")
    intent_data = {
        "category": "execution",
        "action": getattr(intent, "action", None),
        "repository": repository,
    }
    held = context.get(HELD_COMMENT_KEY)
    text = held.get("text") if isinstance(held, dict) else None
    number = held.get("issue_number") if isinstance(held, dict) else None
    if not isinstance(text, str) or not text.strip() or not isinstance(number, int):
        return {"message": COMMENT_TEXT_ASK, "intent_data": intent_data}
    refusal = await github_app_write_refusal_line(user_id, repository)
    if refusal is not None:
        return {"message": refusal, "intent_data": intent_data}
    _words.bind_write_values(
        intent, "comment_issue", issue_number=number, repository=repository, comment_text=text
    )
    words = _words.ConfirmWords(
        question=COMMENT_AFTER_REPOSITORY_QUESTION.format(
            number=number,
            repository=repository,
            text=markdown_literal_lines(shown_comment_text(text)),
        ),
        summary=f"post that comment on issue #{number} in {repository}",
        decline=COMMENT_AFTER_REPOSITORY_DECLINE,
    )
    confirmation = build_consent_check_offer(intent, words, teach=False)
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, confirmation.offer, user_id=user_id
    )
    logger.info(
        "repo_answer_armed_comment_question",
        repository=repository,
        text_chars=len(text),
        session_id=session_id,
    )
    return {
        "message": confirmation.question,
        "intent_data": {**intent_data, "consent_check_pending": True},
        "requires_clarification": True,
    }


def _held_create_title(intent: Any, intent_service: Any) -> Optional[str]:
    """The title a held create would file, read the way the handler and the ask read
    it (the context, then the slot-fill of the person's message), or None."""
    if not _is_held_create(intent):
        return None
    context = getattr(intent, "context", None) or {}
    message = context.get("original_message") or getattr(intent, "original_message", None) or ""
    title = context.get("title") or intent_service._slotfill_issue_request(message).get("title")
    return title.strip() if isinstance(title, str) and title.strip() else None


def _is_held_create(intent: Any) -> bool:
    from services.intent_service import write_confirm_words as _words
    from services.intent_service.workflow_dispatcher import get_action_workflows

    entry = get_action_workflows().get(str(getattr(intent, "action", None) or ""))
    return entry is not None and getattr(entry, "write_ask", None) is _words.create_issue_write_ask


def _is_close_or_reopen(intent: Any) -> bool:
    from services.intent_service.destructive_confirm import _CLOSE_FAMILY, _REOPEN_FAMILY

    action = getattr(intent, "action", None)
    return action in _CLOSE_FAMILY or action in _REOPEN_FAMILY


async def _arm_create_question(
    intent: Any,
    *,
    session_id: str,
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """Issue 2501 (Arch's ruling, mails 01M8W73KFT and 01M8W8NQTB): the 2492 rule for a
    held ``create_issue``. After the repository is bound, run the create's own write
    ask (``create_issue_write_ask``) on the HELD intent for its checks and its binding,
    then say CXO's question, which shows the title and the repository together. Holds
    even when the person already said "file it as is" to a shown draft: the draft
    showed WHAT, this shows WHERE.

    The held BODY is bound too, so the "yes" writes exactly what was held (the ask
    itself binds only title and repository). Nothing is written here.

    Returns None when the held intent is not a ``create_issue`` or its ask names
    nothing / passes through: the caller dispatches as before."""
    from services.intent_service import write_confirm_words as _words
    from services.intent_service.consent_gate import build_consent_check_offer

    if not _is_held_create(intent):
        return None
    message = (
        (intent.context or {}).get("original_message")
        or getattr(intent, "original_message", None)
        or ""
    )
    ask = await _words.create_issue_write_ask(
        _words.WriteAskRequest(
            intent=intent,
            message=message,
            intent_service=intent_service,
            principal=user_id,
            session_id=session_id,
            user_id=user_id,
        )
    )
    intent_data = {
        "category": "execution",
        "action": getattr(intent, "action", None),
        "repository": (intent.context or {}).get("repository"),
    }
    if ask.reply is not None:
        intent_data.update(ask.intent_data or {})
        return {
            "message": ask.reply,
            "intent_data": intent_data,
            "requires_clarification": bool(ask.armed),
        }
    bound = _words.bound_write_values(intent, "create_issue")
    if ask.words is None or not bound:
        return None
    # The handler's own description read (context, then the slot-fill's body), held
    # now so the "yes" writes this and not a later re-read.
    slot_body = intent_service._slotfill_issue_request(message).get("body")
    body = (intent.context or {}).get("description") or slot_body or ""
    _words.bind_write_values(
        intent, "create_issue", title=bound["title"], repository=bound["repository"], body=body
    )
    from_person = bool(body) and body in (
        (intent.context or {}).get(DESCRIPTION_FROM_PERSON_KEY),
        slot_body,
    )
    words = replace(
        ask.words,
        question=(
            CREATE_AFTER_REPOSITORY_QUESTION_WITH_BODY
            if from_person
            else CREATE_AFTER_REPOSITORY_QUESTION
        ).format(title=markdown_literal(bound["title"]), repository=bound["repository"]),
        decline=CREATE_AFTER_REPOSITORY_DECLINE,
    )
    confirmation = build_consent_check_offer(intent, words, teach=False)
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, confirmation.offer, user_id=user_id
    )
    logger.info(
        "repo_answer_armed_create_question",
        repository=bound["repository"],
        has_body=bool(body),
        session_id=session_id,
    )
    return {
        "message": confirmation.question,
        "intent_data": {**intent_data, "consent_check_pending": True},
        "requires_clarification": True,
    }


async def _bind_and_dispatch(
    pending_offer: Dict[str, Any],
    payload: Dict[str, Any],
    full_name: str,
    answer_text: Optional[str],
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """Bind the resolved repository into the ORIGINAL Intent and re-dispatch
    it through the #1190 acceptance mirror. A restatement's newer title/body
    slot-fills win. Failure re-arms the question — retry never loses the
    pending operation."""
    intent = payload.get("intent")
    if intent is None:
        logger.error("repo_question_missing_intent", session_id=session_id)
        return {
            "message": (
                "Something went sideways on my end and I lost track of the "
                "operation — nothing has been changed. Please give me the "
                "full request again."
            ),
            "intent_data": _pending_intent_data(payload),
        }
    intent.context = dict(intent.context or {})
    intent.context["repository"] = full_name
    if answer_text:
        try:
            slots = intent_service._slotfill_issue_request(answer_text)
        except (
            Exception
        ):  # silent-ok: slot merge is best-effort sugar; the bound repo is the load-bearing part
            slots = {}
        for key in ("title", "body"):
            if slots.get(key):
                intent.context[key] = slots[key]

    from services.intent_service.workflow_entries import (
        run_confirm_pending_action_workflow,
    )

    result: Optional[Dict[str, Any]] = None
    if session_id is None:
        # Structurally unreachable — an armed repo question is session-keyed
        # by construction (#846 store), so the answer turn always carries the
        # session. Narrowed explicitly (mypy); falls to the honest retry path.
        logger.error("repo_question_dispatch_no_session")
    else:
        try:
            if payload.get("persist_default") and user_id:
                # #2205 (CXO 13:54): the ask promised to keep the answer as the
                # user's default; a user-sourced default, so later writes use it.
                await _persist_user_default(str(user_id), full_name)
            # Issue 2501 (Arch 01M8W73KFT): EVERY held close or reopen takes the
            # confirm naming the repository, not only records the rail marked
            # ``then_confirm``. Driven 2026-12-02: a handler-armed close wrote on the
            # repository answer with no question naming the repository.
            confirm_first = bool(payload.get("then_confirm")) or _is_close_or_reopen(intent)
            hold_dispatch = False
            if confirm_first:
                # #2205 (CXO 15:25): repository first, THEN the destructive
                # confirm, which names it. Nothing is written on this turn.
                result = await _arm_confirm_naming_repo(
                    intent, session_id=session_id, user_id=user_id, intent_service=intent_service
                )
            else:
                # Issue 2492: a held update_issue gets its values question here and
                # writes nothing on this turn (None for every other operation).
                result = await _arm_update_values_question(
                    intent, session_id=session_id, user_id=user_id, intent_service=intent_service
                )
                if result is None:
                    # Issue 2501: a held create_issue gets CXO's question the same way.
                    result = await _arm_create_question(
                        intent,
                        session_id=session_id,
                        user_id=user_id,
                        intent_service=intent_service,
                    )
                    # Arch (mail 01M8W9GV4B): create has no guard like update's (2469),
                    # so a confirmed dispatch with a title and a repository CREATES. If
                    # the arm showed no question and the held create has a title (the
                    # repository was just bound), nothing is dispatched: the retry
                    # branch below re-arms and says so.
                    if result is None and _held_create_title(intent, intent_service):
                        hold_dispatch = True
                if result is None and not hold_dispatch:
                    # Issue 2501: a held comment shows its text, issue and repository.
                    # Always a reply for a comment (never a confirmed dispatch here).
                    result = await _arm_comment_question(
                        intent,
                        session_id=session_id,
                        user_id=user_id,
                        intent_service=intent_service,
                    )
            if result is None and not confirm_first and not hold_dispatch:
                result = await run_confirm_pending_action_workflow(
                    session_id=session_id,
                    user_id=user_id,
                    context={"pending_action": payload, "intent_service": intent_service},
                )
        except Exception as e:  # silent-ok: a raised dispatch must not crash the answer turn; logged ERROR + traceback, honest retained copy below
            logger.error("repo_question_dispatch_raised", error=str(e), exc_info=True)
            result = None

    if result is None:
        # #1665: the re-armed record's open question is this turn's retry ask
        # (set BEFORE the store so what's stored is what's said).
        retry_ask = "Say the repository again (or 'no' to drop it) and I'll retry."
        pending_offer["question"] = retry_ask
        rearmed = _rearm(intent_service, session_id, user_id, pending_offer)
        tail = retry_ask if rearmed else "Please give me the full request again."
        logger.info(
            "repo_question_dispatch_failed",
            session_id=session_id,
            rearmed=rearmed,
        )
        return {
            "message": (
                f"I couldn't complete that against {full_name} just now — "
                f"nothing has been changed. {tail}"
            ),
            "intent_data": _pending_intent_data(payload),
        }

    logger.info(
        "repo_question_answer_bound",
        repository=full_name,
        action=payload.get("action"),
        session_id=session_id,
    )
    return result


# ── #2270 gap B (Arch 11-08 07:18): the analysis ask re-asks once ────────────

ANALYSIS_UNBOUND_ATTR = "_analysis_repo_ask_unbound"
#: CXO 11-08: the re-ask's lead, the person's words quoted verbatim.
ANALYSIS_REASK_LEAD = 'I couldn\'t find "{words}" among your repositories or projects.'
#: The second unbound turn drops the ask (CXO 11-08 08:09, the person's words verbatim).
ANALYSIS_ASK_DROP_LINE = (
    "I still couldn't find \"{words}\", so I haven't looked at anything. "
    "Tell me a repository as owner/name whenever you want me to look."
)


#: #2270 (CXO 20:5x): a word/word that failed to read and isn't on the account opens
#: the armed repo question with this sentence. Moved here from intent_service.py with
#: its two fills (issue 2894), so the escape sits beside the words.
ANALYZE_REPOSITORY_NOT_FOUND_LEAD = 'I couldn\'t find "{pair}" among your repositories.'


def analyze_not_found_lead(pair: Any) -> str:
    """The lead for a repository the account does not hold, the name as typed."""
    return ANALYZE_REPOSITORY_NOT_FOUND_LEAD.format(pair=markdown_literal(pair))


def note_unbound_analysis_answer(
    intent_service: Any,
    session_id: Optional[str],
    pending_offer: Dict[str, Any],
    text: str,
    user_id: Optional[str],
) -> None:
    """Record THIS turn's unbound answer to the analysis repo ask (turn-scoped:
    consumed or cleared by ``process_intent`` the same turn)."""
    if not session_id or intent_service is None:
        return
    slot = getattr(intent_service, ANALYSIS_UNBOUND_ATTR, None)
    if not isinstance(slot, dict):
        slot = {}
        try:
            setattr(intent_service, ANALYSIS_UNBOUND_ATTR, slot)
        except AttributeError:
            return
    slot[session_id] = {"offer": pending_offer, "words": text, "user_id": user_id}


def clear_unbound_analysis_answer(intent_service: Any, session_id: Optional[str]) -> None:
    slot = getattr(intent_service, ANALYSIS_UNBOUND_ATTR, None)
    if isinstance(slot, dict) and session_id:
        slot.pop(session_id, None)


#: The re-ask and the drop are the analysis op's turns (Arch 08:48: one category).
_ANALYSIS_INTENT_DATA = {"category": "analysis", "action": "analyze_repository"}


def analysis_reask_at_floor(
    intent_service: Any, session_id: Optional[str]
) -> Optional[Dict[str, Any]]:
    """Arch 11-08 07:18, moved to the floor's entry at 08:48: the analysis ask's answer
    didn't bind (and wasn't a decline, bare exit or state question: those never note),
    and the turn reached the floor. Re-ask once, re-arming the same question, opening
    with the couldn't-find line on the person's words; a second miss drops the ask.
    Only floor turns get here, so a rail handler's reply is never replaced, and no
    model call is made and thrown away."""
    slot = getattr(intent_service, ANALYSIS_UNBOUND_ATTR, None)
    if not isinstance(slot, dict) or not session_id:
        return None
    noted = slot.pop(session_id, None)
    if not noted:
        return None
    offer = noted["offer"]
    payload = offer.get("pending_action") or {}
    words = noted["words"].strip()
    if payload.get("reasked"):
        logger.info("analysis_repo_ask_dropped_second_miss", session_id=session_id)
        return {
            "message": ANALYSIS_ASK_DROP_LINE.format(words=markdown_literal(words)),
            "intent_data": dict(_ANALYSIS_INTENT_DATA),
            "requires_clarification": False,
        }
    payload["reasked"] = True
    question = offer.get("question") or open_repo_question(None, "give you feedback")
    # The stored question may already carry a lead (an earlier couldn't-find); the
    # re-ask names only this turn's words, then the list or open ask itself.
    for prefix in (LISTED_REPO_QUESTION_HEAD, "Which repository should I use"):
        if prefix in question and not question.startswith(prefix):
            question = question[question.index(prefix) :]
            break
    copy = ANALYSIS_REASK_LEAD.format(words=markdown_literal(words)) + " " + question
    logger.info("analysis_repo_ask_reasked", session_id=session_id)
    out = _reask(
        offer,
        payload,
        copy,
        session_id=session_id,
        user_id=noted.get("user_id"),
        intent_service=intent_service,
    )
    out["intent_data"] = {**out["intent_data"], **_ANALYSIS_INTENT_DATA}
    return out


def _bare_answer(text: str) -> str:
    """The answer with closing punctuation and wrapping quotes taken off."""
    return text.strip().rstrip(".!?").strip().strip("\"'‘’“”").strip()


def _reask(
    pending_offer: Dict[str, Any],
    payload: Dict[str, Any],
    copy: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    **extra: Any,
) -> Dict[str, Any]:
    rearmed = _rearm(intent_service, session_id, user_id, pending_offer)
    if not rearmed:
        copy += " (I couldn't keep the question pending — please give me the full request again.)"
    return {
        "message": copy,
        "intent_data": {**_pending_intent_data(payload), **extra},
        "requires_clarification": True,
    }


async def _listed_answer(
    pending_offer: Dict[str, Any],
    payload: Dict[str, Any],
    text: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """#2270: bind a number against ``listed_repos`` or a project name against
    the person's projects. None = neither; the turn goes the usual way."""
    listed: List[str] = list(payload.get("listed_repos") or [])
    answer = _bare_answer(text)
    stored_question = pending_offer.get("question") or listed_repo_question(listed)
    kw = {"session_id": session_id, "user_id": user_id, "intent_service": intent_service}
    if answer.isdigit():
        n = int(answer)
        if 1 <= n <= len(listed):
            return await _bind_and_dispatch(pending_offer, payload, listed[n - 1], None, **kw)
        # A number that isn't a line binds nothing: the same list, asked again.
        logger.info("repo_question_number_off_list", number=n, listed=len(listed))
        return _reask(pending_offer, payload, stored_question, **kw)
    if not answer or "/" in answer:
        return None
    # A bare name of exactly one listed line binds that line (what the person saw).
    same_name = [r for r in listed if r.split("/", 1)[1].lower() == answer.lower()]
    if len(same_name) == 1:
        return await _bind_and_dispatch(pending_offer, payload, same_name[0], None, **kw)
    project = await project_linked_repos(user_id, answer)
    if project is None:
        return None
    project_name, repos = project
    logger.info("repo_question_project_named", repos=len(repos), session_id=session_id)
    if len(repos) == 1:
        # CXO 11-08: the reply says which project the answer bound (a code-rendered lead).
        bound = payload.get("intent")
        if bound is not None:
            bound.context = {**(bound.context or {}), "bound_project": project_name}
        return await _bind_and_dispatch(pending_offer, payload, repos[0], None, **kw)
    if not repos:
        copy = PROJECT_NO_REPO_LINE.format(project=project_name) + "\n\n" + stored_question
        return _reask(pending_offer, payload, copy, **kw)
    # Several repos on the project: list those, numbered, and bind against them.
    question = listed_repo_question(repos)
    pending_offer["question"] = question
    payload["listed_repos"] = repos
    return _reask(pending_offer, payload, question, **kw)


async def handle_repo_question_turn(
    pending_offer: Dict[str, Any],
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """Kind-specific turn handling for a pending repo question, run BEFORE
    generic accept/decline (the #1510/#1605/#1571 sanctioned seam — the pop
    already happened).

    Returns the acceptance-seam dict shape when this turn was consumed;
    None falls through to the generic offer flow (bare "yes" → the confirm
    workflow's re-dispatch re-asks; "no"/bare exit → honest decline copy;
    #1739: a state question is answered by normal processing with the repo
    ask re-rendered in the same reply — CXO's §5a/§5b semantics; anything
    else — including unrelated commands, which keep routing — is abandoned
    via the pop, inheriting the #1631 prose/command discrimination the
    generic seam applies)."""
    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != REPO_QUESTION_KIND:
        return None
    text = (message or "").strip()
    if not text:
        return None

    from services.intent_service.destructive_confirm import detect_bare_exit

    if detect_bare_exit(text):
        return None  # "cancel" / "forget it" → generic decline path

    # #2222 (Arch's 2026-10-30 08:21 residual of #2207, generalising the
    # 2026-10-29 13:04 rule): with NO turn principal, no answer may bind or
    # act — not ``owner/name``, not a bare "yes" on the default question, not
    # "use the default", not a bare name. ``_principal_mismatch`` is False
    # when the turn's principal is None, and the stored Intent carries the
    # arming turn's user, so the decline sits ABOVE that check. Nothing is
    # read or written; the turn routes normally through the generic seam.
    if not user_id:
        logger.info(
            "repo_question_no_turn_principal",
            offer_user=payload.get("user_id"),
            session_id=session_id,
        )
        return None

    if _principal_mismatch(payload, user_id):
        logger.warning(
            "repo_question_principal_mismatch",
            offer_user=payload.get("user_id"),
            turn_user=user_id,
        )
        return {
            "message": ("Let's hold off on that — nothing has been changed or stored."),
            "intent_data": {
                "category": "execution",
                "action": payload.get("action") or "update_issue",
                "principal_mismatch": True,
            },
        }

    # #2270 list form (CXO 20:02): a number names a line of the list just shown, and
    # a project name binds that project's linked repo. Both are lookups against what
    # the ask listed and the person's own projects, never a guess.
    if payload.get("listed_repos") is not None:
        listed_result = await _listed_answer(
            pending_offer,
            payload,
            text,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
        )
        if listed_result is not None:
            return listed_result

    # #1739 (adopted 2026-09-10): the accept/decline DECISION at this seam
    # routes through THE acceptance predicate, threading the carrier's
    # registry-declared axes (this record rides
    # CONFIRM_PENDING_ACTION_WORKFLOW: DESTRUCTIVE/PRIVATE → the
    # NAMED_OBJECT bar — #1650 ruled the closed-default bind a CONFIRM,
    # since binding FIRES the held operation) and this arm-site's stored
    # ask (#1665). The detect_offer_response consult below survives ONLY
    # as a vocabulary SHAPE read for ``allow_bare_token`` — it decides
    # whether a bare token can be read as a repo name, never whether
    # anything fires.
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.intent_service.soft_invocation import detect_offer_response

    _axes = declared_axes_for_workflow(pending_offer.get("workflow_type")) or (None, None)
    verdict = evaluate_acceptance(
        text,
        effect=_axes[0],
        outwardness=_axes[1],
        armed_question=pending_offer.get("question"),
    )
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        # Contract §3 + CXO's arm-survival ruling (§5a/§5b): a question-form
        # mid-ask is a state query — it must never bind-and-fire the held
        # operation, even when it names a repository ("should it go in
        # owner/repo?"). None hands the turn to the generic confirm seam,
        # which answers it via normal processing and RE-RENDERS the repo
        # ask in the same reply (visible re-arm — a CONFIRM-tier arm never
        # survives silently).
        return None
    if verdict is AcceptanceVerdict.DECLINE:
        return None  # generic decline drops honestly via decline_message

    resp = detect_offer_response(text)

    default_repo = payload.get("default_repo")

    # Unrelated command guards — BEFORE extraction, so "close issue #200 in
    # a/b" routes as a command instead of stealing the update's repo slot.
    nums = {int(n) for n in _ISSUE_NUM_RE.findall(text)}
    pending_number = payload.get("issue_number")
    if pending_number is not None and any(n != pending_number for n in nums):
        return None  # names a different issue → off-intent, routes normally
    m = _LEAD_VERB_RE.match(text)
    lead = m.group(1).lower() if m else None
    allowed = set(payload.get("restatement_verbs") or ())
    if lead and lead in _IMPERATIVE_VERBS and lead not in allowed:
        return None  # anchored imperative outside the pending family

    ref = extract_repo_answer(text, allow_bare_token=resp is None)
    if ref is None:
        # "yes" against the closed default question binds the default; the
        # open question's "yes" falls to the generic accept (self-re-ask).
        # #1650: binding the default FIRES the held update — a CONFIRM — so
        # only a crisp, full-message affirmative binds it (#1739: the
        # predicate verdict above, at the NAMED_OBJECT bar with the stored
        # ask threaded — an accept against a record with no rendered ask is
        # refused). A greedy-row pseudo-accept ("please note that…" under
        # the #1631 floor) falls through to None → the generic seam's
        # off-intent rule (the pop drops the question; the new turn routes
        # normally).
        if verdict is AcceptanceVerdict.ACCEPT and default_repo:
            return await _bind_and_dispatch(
                pending_offer,
                payload,
                default_repo,
                None,
                session_id=session_id,
                user_id=user_id,
                intent_service=intent_service,
            )
        # "use the default" without a bare "yes"
        if default_repo and re.search(r"\bdefault\b", text, re.IGNORECASE):
            return await _bind_and_dispatch(
                pending_offer,
                payload,
                default_repo,
                None,
                session_id=session_id,
                user_id=user_id,
                intent_service=intent_service,
            )
        stored_question = pending_offer.get("question")
        if payload.get("persist_default") and stored_question:
            # #2225 (Arch 2026-10-30 15:26): a held write waiting ONLY for its
            # repository (#2205's ask — e.g. a drafted issue the user already
            # said "yes" to) is not abandoned by prose that names no repository.
            # Re-arm the same offer and re-ask with the stored question, the
            # same move as the unresolved-name branch below. The guards above
            # (a different issue, an imperative outside the family, a bare exit
            # or decline) already returned None, so a clear command still routes.
            rearmed = _rearm(intent_service, session_id, user_id, pending_offer)
            copy = stored_question
            if not rearmed:
                copy += (
                    " (I couldn't keep the question pending — please give me the "
                    "full request again.)"
                )
            logger.info(
                "repo_question_reasked_no_repo_named",
                session_id=session_id,
                rearmed=rearmed,
            )
            return {
                "message": copy,
                "intent_data": _pending_intent_data(payload),
                "requires_clarification": True,
            }
        # #2270 gap B (Arch 11-08 07:18; 08:48): the analysis ask's unbound answer
        # is noted for this turn; if the turn then reaches the floor, the floor
        # re-asks instead of composing (``analysis_reask_at_floor``).
        if payload.get("action") == "analyze_repository":
            note_unbound_analysis_answer(intent_service, session_id, pending_offer, text, user_id)
        return None  # not an answer → generic accept / off-intent flow

    if "/" in ref:
        return await _bind_and_dispatch(
            pending_offer,
            payload,
            ref,
            text,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
        )

    # #2207 (Arch's 2026-10-29 13:04 rule, the same change as #2199's fix): a
    # bare name is matched against the TURN's principal's repositories, never
    # the offer's stored user. The no-principal decline now sits at the top of
    # this function (#2222), so ``user_id`` is set here.
    resolution = await resolve_repo_name(str(user_id), ref)
    # ``and full_name``: a "resolved" status always carries one (see
    # resolve_repo_name) — the narrow is for mypy; the impossible
    # resolved-without-a-name shape re-arms honestly below.
    if resolution.status == "resolved" and resolution.full_name:
        return await _bind_and_dispatch(
            pending_offer,
            payload,
            resolution.full_name,
            text,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
        )

    # Honest non-acting statuses: re-arm the SAME offer and say exactly what
    # was (and wasn't) checked. #1665: the re-ask copy is computed FIRST and
    # stored on the record as its open question — store what is said.
    copy = repo_resolution_question(ref, resolution, default_repo)
    pending_offer["question"] = copy
    rearmed = _rearm(intent_service, session_id, user_id, pending_offer)
    if not rearmed:
        copy += " (I couldn't keep the question pending — please give me the full request again.)"
    logger.info(
        "repo_question_name_unresolved",
        name=ref,
        status=resolution.status,
        session_id=session_id,
    )
    return {
        "message": copy,
        "intent_data": {
            **_pending_intent_data(payload),
            "requested_repo_name": ref,
            "repo_name_resolution": resolution.status,
        },
        "requires_clarification": True,
    }
