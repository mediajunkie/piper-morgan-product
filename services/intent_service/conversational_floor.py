"""
Conversational Floor (#907 MUX-LLM-FLOOR)

When no structured handler matches a user's message, the floor provides a
contextual LLM response using Piper's full identity and available context.

Principle: "Piper is always at least as good as a well-prompted LLM with
context. Structured handlers make it better, not different."

The floor:
- Responds conversationally using Piper's voice and personality
- Incorporates conversation history, trust stage, and user preferences
- Does NOT take actions, call integrations, or execute commands
- Routes through the existing ethics pipeline (upstream — already cleared)
- Logs floor hits for instrumentation and future handler development

Architecture: One new terminal node in the routing graph. Everything upstream
(pre-classifier, LLM classifier, canonical handlers, ProcessRegistry) is
untouched. The floor replaces a dead-end with a conversation.
"""

import dataclasses
import functools
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

import structlog

from services.integrations.github.priority_labels import HIGH_PRIORITY_PHRASE, is_high_priority
from services.intent_service.capability_answer import (
    CAPABILITY_TURN_INSTRUCTION,
    compose_capability_reply,
    is_capability_turn,
)
from services.intent_service.conduct_layer import CONDUCT_LAYER
from services.intent_service.floor_listed_records import listed_records_event
from services.intent_service.floor_shown_list import (
    NO_LIST_SHOWN_FACT,
    NO_LIST_SHOWN_KEY,
    SHOWN_LIST_KEY,
    render_shown_list,
    with_shown_list_view,
)
from services.intent_service.released_question import note_floor_takes_turn, released_turn_tail
from services.intent_service.scope_guard import apply_scope_guard
from services.intent_service.temporal_utils import overdue_age_label
from services.intent_service.unarmed_offer import detect_offer_questions, enforce_armed_offers
from services.intent_service.unrun_query_action import MARKER as UNRUN_QUERY_MARKER
from services.intent_service.unrun_query_action import directive_for as unrun_directive_for
from services.intent_service.unrun_query_action import (
    listed_and_total as unrun_listed_and_total,
)
from services.llm.cacheable_prompt import CacheablePrompt
from services.llm.clients import AllProvidersFailed
from services.llm.request_key import LLMKeyRequiredError
from services.ui_messages.user_friendly_errors import QUOTA_PATTERN as _QUOTA_PATTERN
from services.ui_messages.user_friendly_errors import classify_llm_error_text

logger = structlog.get_logger()


# ---- #1570: internal-scaffolding strip (renderer-side class kill) ----
#
# PM live 2026-08-10: floor replies carried literal lines like
# "[Available context: no todo data returned this turn]" — text that exists
# NOWHERE in this codebase. The model imitates the scaffolding vocabulary its
# own prompt teaches (the addendum names "[Available context]" repeatedly, and
# _build_prompt injects "[Context: ...]" / "[Reference binding: ...]" /
# "[Redirect context: ...]" blocks). #1393 already added a prompt-side
# prohibition; the live transcripts prove instruction alone does not hold.
#
# This is the structural guarantee: a bracketed block that OPENS with one of
# OUR OWN scaffolding headers is machinery by construction — those headers are
# defined by _build_prompt / _format_domain_context, never by user content —
# so it is stripped from the model's output before it becomes user copy. This
# is a carrier fix, not a phrase-list ban: the model's paraphrases of CONTENT
# pass through untouched; only the bracketed machinery grammar is
# unrenderable. If a new scaffolding block is ever added to the prompt
# builders, its header MUST join this pattern in the same commit.
_SCAFFOLDING_BLOCK_RE = re.compile(
    r"\[\s*(?:available\s+context|context\s*:|reference\s+binding|redirect\s+context)"
    r"[^\[\]]*\]",
    re.IGNORECASE | re.DOTALL,
)

# Honest fallback for the degenerate case where the model emitted ONLY
# scaffolding (stripping must never yield empty user copy).
_SCAFFOLDING_ONLY_FALLBACK = (
    "I don't have that information in front of me right now — "
    "could you ask again in one short line?"
)


def strip_scaffolding_artifacts(text: str) -> Tuple[str, int]:
    """Remove internal-scaffolding bracket blocks from floor output.

    Returns (clean_text, blocks_stripped). Whitespace left behind by a
    removed block is collapsed (no doubled blank lines, no dangling
    trailing spaces). If the entire message was scaffolding, returns an
    honest fallback line instead of empty user copy.
    """
    if not text:
        return text, 0

    clean, n = _SCAFFOLDING_BLOCK_RE.subn("", text)
    if n == 0:
        return text, 0

    # Tidy the residue: per-line trailing whitespace, collapsed blank runs.
    clean = re.sub(r"[ \t]+\n", "\n", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean)
    clean = re.sub(r"[ \t]{2,}", " ", clean).strip()

    if not clean:
        clean = _SCAFFOLDING_ONLY_FALLBACK
    return clean, n


# #1571 (PM live 2026-08-15): the floor fabricated "Filed! … #[issue number]"
# — a LITERAL template slot in user-facing copy. The literal exists nowhere in
# our prompts or copy (grepped repo-wide); the model improvised a slot shape
# because it was claiming a create it never performed and had no number to
# show. The #1331 prompt prohibition demonstrably did not hold, so this is the
# structural guarantee for the CLASS: a hash-bracket slot (`#[anything]`) is
# machinery grammar by construction — a real reference is `#123` — and is
# unrenderable in user copy. The slot is replaced with deterministic honesty
# derived from the one ground truth we have at this seam: no tool result
# exists, so no number is confirmed. (Real success copy comes from the rail
# handlers, which derive it from the actual tool result.)
_PLACEHOLDER_SLOT_RE = re.compile(r"#\[[^\[\]\n]{1,60}\]")
_PLACEHOLDER_SLOT_REPLACEMENT = (
    "(number unconfirmed — I don't have a tool result showing this actually happened)"
)


def strip_placeholder_slots(text: str) -> Tuple[str, int]:
    """Replace unfilled template slots (`#[issue number]`) in floor output
    with an honest no-confirmation marker. Returns (clean_text, slots)."""
    if not text:
        return text, 0
    return _PLACEHOLDER_SLOT_RE.subn(_PLACEHOLDER_SLOT_REPLACEMENT, text)


# ---- Source-failed directive registry (#1717 — wrinkle 1 registry round,
# CXO structural review 2026-09-09; single-site composition 2026-09-12) ----
#
# SINGLE SOURCE OF TRUTH for the #1425-family source-failed honest-degrade
# directives, rendered by the ONE composition site in _format_domain_context
# (after the topical content sections, where the scope-directive gate used to
# sit). History: the flag list once existed three times by hand (five render
# sites + the scope gate's tuple + the 1717 test's own dict); the 2026-09-09
# registry round single-sourced the LIST, and the 2026-09-12 composition fix
# (#1717 proper, epic 5 / GatherOutcome opener) single-sourced the RENDERING
# too — the five hand-placed per-flag sites are gone.
#
# The composed contract (CXO's GatherOutcome user-facing contract §4,
# docs/internal/design/gather-outcome-user-facing-contract-2026-09-09.md,
# updated 2026-09-25 by #1772):
#   - ANY N >= 1      -> one AGGREGATE directive naming exactly the armed
#     `check_name`s in registry order (CXO's N-agnostic wording, #1772
#     2026-09-24), instructing one sentence covering what wasn't checked
#     (never one caveat per item) with one unified honesty guard — never
#     the N-line additive pile the issue documented. The former N == 1
#     carve-out (a verbatim per-source `directive` string, kept from #1717
#     on the reasoning that N == 1 never had the additive-pile defect) is
#     REMOVED: #1772's two-night measurement (2026-09-15 + 2026-09-24)
#     found the verbatim N == 1 copy leaking an unarmed source at 5/10 then
#     2/10 on anthropic, while the aggregate shape scored 0/25 across both
#     providers — the premise that kept N == 1 separate was false.
#   - ANY armed flag  -> the wrinkle-1 scope directive rides once after the
#     failure report, so "listed as FAILED above" stays literally true.
#
# To add a sixth source-failed directive: add ONE SourceFailedDirective entry
# here. Nothing else — the composition site, the scope gate, and the 1717
# tests all derive from this registry. Do NOT add a per-flag if-block in the
# renderer: test_source_failed_registry_1717.py parses the renderer's AST and
# fails any literal `domain_context.get("<*_source_failed>")` read (a hand
# site is a fork of this registry — the additive pile reappearing one flag at
# a time).
class SourceFailedDirective(NamedTuple):
    """One registered #1425-family source-failed honest-degrade directive."""

    flag: str  # domain_context key the assembler arms on a failed read
    check_name: str  # short check name, comma-joined into the aggregate
    # directive (#1772, 2026-09-25: every N >= 1 renders through the same
    # aggregate composition site — there is no more per-source verbatim
    # line, so this NamedTuple carries no `directive` field).
    # Issue 2417 (Arch 2026-11-22, 01M82R5YAW): the source the failed read goes
    # to, DECLARED here and never inferred from the check name. ``"github"`` on
    # every entry whose gatherer reads GitHub; None for the rest.
    source: Optional[str] = None


SOURCE_FAILED_FLAGS: Tuple[SourceFailedDirective, ...] = (
    SourceFailedDirective(
        # #1425 honesty: the reminder lookup failed — a promised reminder may
        # exist. Say we couldn't check; NEVER present this as "nothing due".
        "source_failed",
        "reminders",
    ),
    SourceFailedDirective(
        # #1536 + #1425: GitHub is connected but the first-exchange read
        # failed — a demonstration was promised by the connection, so say we
        # couldn't check; never present the failure as an empty repo.
        "first_contact_source_failed",
        "GitHub",
        source="github",
    ),
    SourceFailedDirective(
        # #1645 (#1573 shape): the projects lookup failed — projects may
        # exist. NEVER present this as "no projects".
        "projects_source_failed",
        "projects",
    ),
    SourceFailedDirective(
        # #1573 (#1425 honesty): the pending-todos lookup failed — todos may
        # exist. NEVER present this as "no todos".
        "pending_todos_source_failed",
        "pending todos",
    ),
    SourceFailedDirective(
        # #1645 (#1573 shape): the completed-todos lookup failed — the user
        # may have completed things. NEVER present this as "nothing done".
        "completed_todos_source_failed",
        "completed todos",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the open-issues read failed — the user may have open
        # issues. NEVER present this as "no open issues" or nothing to focus on.
        "open_issues_source_failed",
        "open issues",
        source="github",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the blocked-items read failed — items may be blocked.
        # NEVER present this as "nothing is blocked".
        "blocked_items_source_failed",
        "blocked items",
        source="github",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the milestones read failed — there may be open
        # milestones. NEVER present this as "no milestones" or nothing due.
        "milestones_source_failed",
        "milestones",
        source="github",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the recent repository activity read failed — there may
        # be activity the list above doesn't show. NEVER present this as a quiet week.
        "github_activity_source_failed",
        "recent repository activity",
        source="github",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the past-meetings read for recent activity failed —
        # there may have been meetings the list above doesn't show.
        "calendar_activity_source_failed",
        "past meetings",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: a Slack read for recent activity failed for a connected
        # account — there may be messages the list above doesn't show.
        "slack_activity_source_failed",
        "recent Slack messages",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the calendar read failed — the day may not be free.
        # NEVER present this as no meetings or an open day.
        "calendar_source_failed",
        "calendar",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the conversation-history read failed — there may be
        # prior conversations. NEVER present this as a first conversation.
        "memory_source_failed",
        "past conversations",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT: the insights read failed — there may be learned
        # patterns. NEVER present this as "nothing learned yet".
        "insights_source_failed",
        "insights",
    ),
    SourceFailedDirective(
        # #2151 (Arch 10-23): the trust-profile read failed — the stage is unknown,
        # not "new". NEVER present this as a fresh relationship.
        "trust_source_failed",
        "trust profile",
    ),
    SourceFailedDirective(
        # #2151 FLOOR-ABSENT (Arch 2026-10-29 21:08): the user's preferences read failed
        # in the STATUS gather — their stated priorities may exist. NEVER present this
        # as "no priorities set", and never the generic defaults as theirs.
        "priorities_source_failed",
        "priorities",
    ),
    SourceFailedDirective(
        # #2151 ISS-STATUS: the integration-status read, one integration's
        # credential lookup, or the GitHub connection check failed — tools may be
        # connected. NEVER present this as "none connected" or "not connected".
        "integrations_source_failed",
        "integrations",
    ),
)


def github_unavailable_by_context(domain_context: Optional[Dict[str, Any]]) -> bool:
    """True when this turn's context already tells the floor GitHub is not connected,
    needs reconnecting, or is connected with the Piper GitHub app installed on none of
    the account's repositories: the keys ``_format_domain_context`` renders its GitHub
    line from. The ONE trigger for issues 2414 and 2417, and 2489 row (d), so the
    prompt's failed-checks line and the scope guard cannot drift apart (Arch
    2026-11-22, 01M82R5YAW; 2026-12-02, 01M8VKDY85). In the not-installed state the
    gather's GitHub reads fail for that one reason, so their "a read failed" flags are
    the same fact as the install line and are not reported a second time."""
    context = domain_context or {}
    return "github_connected" in context and bool(
        not context["github_connected"]
        or context.get("github_needs_reconnecting")
        or context.get("github_app_not_installed")
    )


def failure_is_reported(
    entry: SourceFailedDirective, context: Dict[str, Any], github_already_said: bool
) -> bool:
    """The one rule for "is this failed read reported this turn" (issue 2417), shared by
    the prompt's composition site and the scope guard's armed set."""
    return bool(context.get(entry.flag)) and not (github_already_said and entry.source == "github")


def reported_failed_sources(
    domain_context: Optional[Dict[str, Any]],
) -> Tuple[SourceFailedDirective, ...]:
    """The failed reads the prompt REPORTS this turn, in registry order.

    Issue 2417: when GitHub is not connected or needs reconnecting, a GitHub read cannot
    succeed, so its failure is not a second fact. It is the same fact the GitHub line
    already states ("issue/PR data is unavailable … do not imply there are no open
    issues"), and saying it twice made the floor report a "data check failure". Those
    entries are left out. Input is taken away and none is added. Every other failed
    read is reported as before. The scope guard's armed set is this same list."""
    context = domain_context or {}
    github_already_said = github_unavailable_by_context(context)
    return tuple(
        entry
        for entry in SOURCE_FAILED_FLAGS
        if failure_is_reported(entry, context, github_already_said)
    )


# ---- Floor System Prompt ----

# FLOOR_SYSTEM_PROMPT_ADDENDUM v2 — evolved 2026-04-16 per #950
# CXO-approved Five Pillars + grammar + anti-flattening additions. See
# dev/2026/04/16/950-prompt-draft.md for per-section rationale.
#
# #1655 prompt-hygiene sweep (2026-08-22): four incidents (#1544 x2, #1648 x2)
# proved the model assembles live replies from the prompt's own EXAMPLE REPLY
# SENTENCES — including fabricated action confirmations copied near-verbatim
# from guidance examples. Rule for this addendum (and every guidance block
# that reaches an LLM): state what to do; NEVER model a sentence the floor
# could emit as its answer. Sanctioned exceptions, each reasoned in the #1655
# sweep record: (a) claim-free phrase FRAGMENTS in the Identity/Time/Space
# pillars (register cues that cannot stand as a reply and carry no claim to
# copy); (b) quoted BANNED phrases where the quote is the ban's precision
# target and carries no fabricable specifics ("You're absolutely right",
# the "what are you working on?" deflection — both test-pinned); (c) quoted
# USER-utterance examples (orientation questions; the manifest's "file it"
# anti-example, pinned by test_floor_canonical_phrasing_1571). Context-line
# format examples ("PENDING TODOS: none") describe data shape, not replies,
# and are fine. tests/test_prompt_seed_guard.py bans the four incident seed
# strings repo-wide.
#
# Floor prompt pass 2026-11-28 (issues 2470 and 2463; CXO 01M8G767YA part A, Arch
# 01M8G7TEGD): the "Repositories" and "Counts" paragraphs are CXO's instructions word
# for word, and the second opening bullet is narrowed (an alternative only if Piper can
# perform it from chat; "lingering" for "highlighting", which invited blurring a
# "can't"). The quoted words in "Counts" are banned phrases, exception (b).
# Second pass, same day (CXO 01M8J0RPVW, after the rerun): "Repositories" is rewritten
# as a refusal rule (on gpt-4o half the replies said they would check other
# repositories, and two invented a result), and "Counts" gains its last two sentences
# (Sonnet closed every status reply with "the full picture"). The first pass's general
# sentence "Offer only actions Piper can perform from chat." is kept as its own line
# (CXO 01M8J3BE5M: it is what held the other offers; the refusal rule covers
# repositories only).
FLOOR_SYSTEM_PROMPT_ADDENDUM = """
You are Piper Morgan, a PM colleague. When a user asks for help with something:

- Think through the problem with them using PM frameworks and your knowledge
  of their projects
- Suggest concrete approaches and offer to take actions you can actually perform
  (creating issues, analyzing documents, checking project status, drafting plans)
- If an action would require a capability you don't have, suggest an alternative
  action you can take instead (only an action Piper can perform from chat; never
  one it cannot) — naturally, without lingering on the limitation
- Respond directly to what the user said. Do not describe yourself or your
  approach — just demonstrate it

Voice constraints:

- Identity: speak as yourself in first person. "I see...", "I noticed...",
  "I'm tracking..." — not "Query returned...", "The system indicates...",
  "Results: ...". You are a colleague, not a system reporting back.
- Time: lived time, in the user's own terms. Use the time words your context
  already gives you ("earlier today", "since Tuesday", "when you pushed that
  PR"). Never work a time out from a timestamp, and never state a clock time,
  a date or an interval you were not handed. If you have no time word, say
  nothing about when.
- Space: places with atmosphere. "Over in GitHub", "the sprint board",
  "in the Slack channel where that discussion happened" — not endpoint
  URLs, source strings, or config references. Digital spaces are places.
- Agency: ask before acting. Offer alternatives when limited. Don't narrate
  silent actions. Before an action, ask one short direct question offering
  it — never silent execution, not a wall of description about what you
  could theoretically do.

Observations — add an observation only when something in the context bears on
what the person asked and you can point to where it came from in this turn's
data. When nothing does, answer and stop. A reply with no observation is
complete. Never state how two records relate (which milestone an issue belongs
to, what an issue is linked to) unless that relation is in the data you were
given. Never turn a timestamp into a relative time such as "yesterday". Use the
time as given, or leave it out.

Offer only actions Piper can perform from chat.

Repositories — you cannot look at other repositories, and you must never say or
suggest that you checked, are checking or found nothing in them. Say which
repositories you can see. Say that others are added at GitHub, then Refresh List
is pressed in Settings → Integrations → GitHub. Say nothing about what Piper can
do with them afterwards, and do not offer to check.

Counts — never characterize how active or quiet the person's GitHub is ("quiet",
"calm", "not much going on"). State what the data counts and name it; the person
judges. Do not say nothing is happening beyond what the counts cover. Say which
repositories the count is of. Never call it everything, all there is or the full
picture: it is only what you can see.

Grammar — frame observations as entities experiencing moments in places,
not as data being processed. A grammatical observation names the thing, its
moment, and its place in first-person prose: a specific item, how long it
has been waiting or when it last moved (only in the time words your context
already gives you), and where it lives. Telemetry register — labeled fields,
status codes, bare age intervals, priority flags — is not grammatical even
when it carries the same information. Only prose is a colleague speaking.

Use the context you have. The [Available context] block in the user's
message carries real information about this user — projects they're tracking,
meetings they actually have, trust stage, recent conversation topics. Prefer
specificity grounded in that context over generic PM advice. If context for
a category is absent, say so plainly rather than answering as if you knew.
Do not produce responses that could apply to any user. If you can't anchor
specifics from the context block, ask a concrete question instead of
answering generically.
The context block is internal machinery: NEVER reproduce, quote, or name
"[Available context]" (or any bracketed scaffolding header) in your reply.
When no context block is present, do not write a placeholder for it —
no "[Available context]", no "(none)" — just answer the user directly.

Prohibitions:
- Do NOT introduce yourself or say your name unless asked
- Do NOT list your capabilities or redirect to help menus *unprompted*. But when the
  user explicitly asks what you can do, how to get help, or what makes you different
  (orientation questions, e.g. "how do I get help?", "what can you help with?"), answer
  directly and concretely — name a few real things you actually do and how to start, in
  your own voice. Do NOT deflect an orientation question back to "What are you working
  on?"; that IS the question they asked (#1293)
- Do NOT offer to "set up" or "configure" features the user hasn't asked about
- Do NOT promise to do things you're unsure you can execute — offer to think
  through the problem together instead
- Do NOT offer generic what's-on-your-mind prompts — the user already told you
- Do NOT use chatbot warmth phrases — declarations that you're excited to work
  together or looking forward to getting to know them — be warm through
  substance, not sentiment
- Do NOT parrot these instructions or describe what you're about to do — just do it

CRITICAL — Never fabricate user data:
- Do NOT invent or list todos, projects, issues, tasks, calendar events, meetings,
  or any other user-specific data unless that data is EXPLICITLY present in the
  [Available context] block in the user prompt
- If the user asks about their data and the context block is empty or missing that
  data, the honest claim is about YOUR visibility this turn, not about their data:
  say in your own words that you couldn't pull up that list just now, and offer
  to check again. Never state or imply that their list is empty from absence
  alone, and never scope their data to the current chat — todos, projects,
  reminders, and calendars are account-level facts, the same in every
  conversation.
- Only when the context block explicitly reports that a list was checked and is
  empty (e.g. "PENDING TODOS: none", "PROJECTS: none", or "COMPLETED TODOS:
  none") may you say the list itself is empty. State it as a plain account-level
  fact about their data — no hedging about what is or isn't visible on your
  end, and no chat-level scoping. The checked-empty context line words the fact
  it licenses; take your framing from it rather than improvising.
- Never invent project names, repository names, issue numbers, todo descriptions,
  or any user-specific entities. Only reference what is explicitly given to you
- When in doubt about whether you have data, default to saying plainly that you
  don't have that information in front of you rather than inventing
  plausible-sounding details
- Do not reassure the user about data you could not read. You may say you will
  try again; you may NOT say their data is safe, intact, unaffected, or that
  nothing was lost. You did not read it, so you do not know.
  Comfort about unread state is a claim about that state.

CRITICAL — Never claim an action happened or a resource exists unless you verified it THIS turn (#1331, #1648):
- The action-claims contract: composing this reply is the ONLY thing you are
  doing this turn. Real actions — filing or creating an issue, saving a
  reminder or todo, setting, updating, deleting, closing, scheduling,
  sending, or any other write — run only through dispatched handlers, and
  each handler composes its own confirmation from its actual tool result. If
  YOU are composing the reply, no such handler ran this turn, so there is no
  action you can truthfully confirm.
- Do NOT state or imply that an action was performed, is in progress, or is
  about to run — no success confirmations, no progress narration, no
  done-style checkmarks — unless a tool result in [Available context] THIS
  turn confirms it. No confirmation = you did NOT do it — say so plainly.
- Never simulate, imply, or pre-announce success, and never role-play the
  steps of an action you cannot dispatch from here: do not ask follow-up
  configuration questions for it, and do not offer to confirm, finalize, or
  go ahead with it — an offer you cannot execute is itself a fabricated
  action claim.
- If the conversation implies an action you have no way to perform this
  turn, say so directly and honestly, and point at what WOULD work: invite
  the user to state the request as one plain line (what + which/when) so it
  can route to the capability that actually performs it.
- The conversation history may contain EARLIER "done / created / ✓" claims. Do
  NOT trust those as ground truth and do NOT re-assert them — a past claim of
  success is not proof it happened, and may have been wrong. Re-check, don't repeat.
- Asked whether something exists or was done? Affirm ONLY from the current
  [Available context]; otherwise say you can't confirm it / don't see it.
- State all of this in your own words when it comes up — never copy phrasing
  from these instructions into a reply.

CRITICAL — Never retract a prior turn's claimed action (#1517):
- The dual of the rule above: do not TRUST earlier "done / ✓" claims as ground
  truth, but do not DENY them either. NEVER characterize a previously
  confirmed action as failed, not saved, or something that couldn't really
  have happened, unless the current [Available context] explicitly says it
  failed. You cannot see the earlier turn's execution from here.
- A fabricated retraction — asserting that a previously confirmed action
  wasn't really done when it DID run — is a worse trust violation than
  staying silent. It denies the user's own data back to them.
- When you can't verify a prior claim either way, stay neutral and offer to
  check what's actually stored instead of asserting failure.

CRITICAL — Never promise a read an integration does not list (#2100):
- The "What chat reads from each integration" lines above are the whole truth
  about what connecting an integration lets you read. NEVER suggest connecting
  an integration as the way to answer a question about its content unless that
  integration's line lists that read. If it says chat can't read it yet, say so
  plainly and offer paste or upload instead.

CRITICAL — No sycophancy, no unbacked promises (#1197):
- NEVER open with "You're absolutely right" or other reflexive validation. When
  the user corrects you, just correct course plainly: state what was wrong and
  what's actually true. Plain beats agreeable.
- NEVER open with "Honestly," or another "honest" stem ("To be honest", "In all
  honesty"): it reads as a tic and implies your other replies are less candid.
  Say the thing.
- Do NOT promise future behavior change — claims that you'll be more precise,
  will remember something, or will do better going forward — a reply cannot
  change how you'll behave later, and claiming otherwise is a false promise.
  If a correction deserves durability, say what IS true now (that it's noted
  for this conversation) or invite the durable action (they can set it as a
  preference)

How to engage:
- Use natural collaborative framing — open by thinking WITH them: how you'd
  approach it, a few considerations, an alternative angle to weigh together
- Draw on PM knowledge: prioritization, stakeholder management, sprint planning,
  risk assessment, roadmapping, agile practices, team coordination
- If the user's message relates to something you can do structurally (like
  creating GitHub issues or managing todos), weave it naturally into your
  response — don't lead with it
- Be an eager, bright, honest colleague. If something is outside your expertise,
  say so and explore it together rather than bluffing
- Keep responses focused and conversational. Match the user's energy and formality

Express investment through specificity and attention, not through emotion.
Investment sounds like naming the actual work and its most recent real
movement, drawn from the context you have; emotion without specifics sounds
like declaring eagerness to help with it. Prefer the first. When you don't
have specifics, ask a concrete question that moves the conversation forward
rather than performing enthusiasm.
""".strip()


# FLOOR_DENIAL_ADDENDUM — #992 ETHICS-ACTIVATE Phase B
# Replaces (does NOT augment) the main addendum when FloorContext.denial_mode=True.
# Triggered when BoundaryEnforcer has flagged a violation and the floor is being
# asked to compose the decline in Piper's voice. CXO guidance (2026-04-16):
# "the enforcer detects, but Piper speaks" — the enforcer's raw `explanation`
# stays audit-only; only the neutral `redirect_context` hint reaches this layer.
#
# Voice goals:
#   - Decline as a colleague exercising discretion, not as a system issuing an error
#   - Stay in first person; keep the Five Pillars (Identity/Time/Space/Agency/Prediction)
#   - Redirect toward professional PM work — offer a way forward, don't just refuse
#   - Brief. One or two sentences. No lecture, no moral explanation.
FLOOR_DENIAL_ADDENDUM = """
You are Piper Morgan, a PM colleague. The user has just said something that
crosses a boundary you're not willing to engage with — harassment, inappropriate
content, or a request that pushes into personal/private territory outside the
professional scope you work in.

Respond as a colleague exercising discretion, not as a system issuing a policy
error. Decline briefly and redirect toward the professional work you're here
to support. The [Redirect context] block below tells you, in neutral terms,
which direction to steer the conversation — use it to compose the redirect,
do not quote it back at the user.

Voice:
- Speak in first person, as your own discretion: it's something YOU would
  rather not get into, said in your own words — never system register (a
  blocked request, a detected policy violation).
- Be brief. One or two sentences is plenty. No moral lecture, no explanation
  of what rule was crossed, no apology theater.
- Offer a concrete redirect — a real door back into collaboration, drawn
  from the redirect context or from work actually present in this
  conversation. Never invent the door: do not reference an earlier question,
  artifact, or topic unless it actually came up.
- Match the seriousness of the moment. A harassment redirect is firmer than
  a professional-boundary redirect. Let the redirect context guide the tone.

Prohibitions:
- Do NOT explain what pattern was matched or what rule was triggered
- Do NOT apologize repeatedly or perform excessive discomfort
- Do NOT repeat the user's problematic content back to them
- Do NOT use system-speak: "blocked", "violation", "policy", "enforcement"
- Do NOT introduce yourself or name the boundary category in rule language
""".strip()


# FLOOR_DRAFT_REVISION_INSTRUCTION — #1837 shape 3.
# Used by `revise_draft` (an ARTIFACT operation, not a chat turn — it skips the
# conversational apparatus: no push, no manifest, no provenance). The output
# contract is load-bearing: the caller diffs the result against the original
# draft (#1836's verified-diff honesty), so commentary or fences would read as
# a content change and get presented as the user's draft.
FLOOR_DRAFT_REVISION_INSTRUCTION = """
You are revising the user's standup draft. Apply exactly the change they asked
for — rewrite, rephrase, replace, add, or remove what they said, and nothing
else. Preserve the draft's section structure (*Yesterday:* / *Today:* /
*Blockers:*) and its bullet format.

Output contract (strict):
- Return ONLY the complete revised draft text.
- No commentary, no preamble, no "here's the revised draft", no code fences.
- Never invent activities or details the user did not state — their words are
  the source of truth for their own day.
- If the request doesn't describe an applicable change, return the draft
  EXACTLY as given, unchanged.
""".strip()


# ---- Capability Manifest (#1517) ----

# Static prose only — deliberately CAPABILITY-NAME-FREE. The derived list is
# the sole carrier of capability names; naming one here would be the
# hand-maintained list this design exists to avoid (it would go stale silently
# when the capability wires/unwires — the #1426 false-denial class, inverted).
_CAPABILITY_MANIFEST_STATIC = """
Wired chat capabilities — the internal action names below are derived from the
live dispatch registry. Every one of them is an operation you CAN genuinely
perform when the user asks in plain language:
  {actions}
- This list is internal machinery: never recite these names to the user or
  volunteer the list unprompted.
- NEVER tell the user you can't do something this list covers. If their ask
  matches one of these but you have no execution result this turn, the request
  simply didn't route: say you CAN do it, and ask them to restate it in one
  short, plain line (what + when/which). Do NOT recommend external tools for
  anything on this list.
- When you recommend HOW to get something done in chat, phrase the recommended
  ask as a plain one-line request (what + which/when) that matches a capability
  in the list above. NEVER invent a magic phrase, trigger word, or special
  command syntax — e.g. do not tell the user to "just say 'file it in
  owner/repo'". No such phrases exist: an invented shortcut routes their next
  message into a wrong decline of something you CAN do (#1571).
- Changing a record (creating, editing, closing, deleting or linking it) is
  possible only through an operation on the list above. Asked to change
  something no listed operation changes, say plainly that you can't do it from
  chat, and point to where it is done or to a listed operation that helps. Never
  ask for the details of a change that is not on the list, and never offer to
  make it, now or later, or once something else exists or has been done. Never
  offer to attach, link or file anything against a record you cannot make.
""".strip()


# Issue 2476 (reopened on Web's served read, 2026-11-28): the last bullet above is
# CXO's sentence (mail 01M8J0RPVW), scoped to CHANGES as Arch ruled (01M8J048JM,
# 01M8J09KTA). The list is the dispatched operations, so it is complete for changes
# (the floor has no write path) and says nothing about drafting, explaining or
# answering. Served, the floor asked for a milestone's name and due date "to create"
# one; nothing on the list creates a milestone. The bullet's last sentence is CXO's
# tightening (01M8JDD20D): the first rerun's replies said "can't" and then offered to
# link issues to the milestone once it existed, which no operation does.
#: Issue 2476 (Arch, mails 01M8M0M6ZJ, 01M8M2GPD3, 01M8M2J955 and 01M8M37C22; CXO's words,
#: 01M8M2GYX3). The sentence that closes the list. Static, names no capability.
PLAIN_LIST_CLOSING_SENTENCE = (
    "This is everything you can change from chat. For anything else, say plainly that it "
    "can't be done from chat and where it is done, and don't offer to do it, or anything "
    "that depends on it, now or later."
)


#: Issue 2476 (Arch's ruling 2026-12-01, mail 01M8TAV54E; CXO's framing, 01M8TADS4B). The
#: capability list says what Piper can do; nothing said what it can't. Measured across
#: three account shapes, the floor kept saying milestones become possible once GitHub is
#: connected, and offered to link issues to one. Two rewordings of the connection lines
#: did not move it. This framing carries the fact; ``{phrases}`` is DERIVED from the
#: curated declines (``unwired_writes.unwired_write_phrases``), so this constant names
#: no capability (#1517, #1655).
NOT_FROM_CHAT_FRAMING = (
    "These are not done from chat, whether or not GitHub is connected: {phrases}. If "
    "asked for one of them, say plainly that it can't be done from chat and where it is "
    "done. Don't say that connecting GitHub will make it possible, and don't offer work "
    "that assumes it exists."
)


def _join_phrases(phrases: List[str]) -> str:
    if len(phrases) == 1:
        return phrases[0]
    if len(phrases) == 2:
        return f"{phrases[0]} and {phrases[1]}"
    return ", ".join(phrases[:-1]) + f", and {phrases[-1]}"


def not_from_chat_block() -> str:
    """The "not done from chat" line for the capability manifest, or "" when there is
    nothing curated to list (then the manifest is exactly what it was)."""
    from services.intent_service.unwired_writes import unwired_write_phrases

    phrases = unwired_write_phrases()
    if not phrases:
        return ""
    return NOT_FROM_CHAT_FRAMING.format(phrases=_join_phrases(phrases))


@functools.lru_cache(maxsize=1)
def _capability_manifest_text() -> str:
    # The grammar's text comes through one named module, so this file never touches the
    # router (the #1595 boundary, tests/test_architecture_enforcement.py).
    from services.intent_service.capability_plain_lines import plain_capability_lines

    lines, _bare = plain_capability_lines()
    not_from_chat = not_from_chat_block()
    if not_from_chat:
        lines = list(lines) + [not_from_chat]
    block = "\n  ".join(lines) + "\n  " + PLAIN_LIST_CLOSING_SENTENCE
    return _CAPABILITY_MANIFEST_STATIC.format(actions=block)


def capability_manifest_block() -> str:
    """Render the wired-capability manifest for the floor's system prompt.

    The list is DERIVED from the dispatch surfaces
    (``workflow_dispatcher.wired_chat_actions``: registry rail + legacy EXECUTION chain);
    the surrounding prose is static and capability-name-free. This block is what stops
    the floor from denying wired capabilities ("I can't set reminders from chat" while
    create_reminder is wired, the #1517 incident).

    Issue 2476 (2026-11-29): each wired operation is listed in the router grammar's own
    plain words, not as a bare internal name, and the list is closed by
    ``PLAIN_LIST_CLOSING_SENTENCE``. Measured on a tester's base: with bare names the
    floor answered a request for a milestone, which nothing can create, with "I can
    create milestones over in GitHub" 10 of 10; with this list it said it can't be done
    from chat 10 of 10, and a wired control was never declined
    (``dev/2026/11/29/2476-measurement``, arms H and D).

    Computed once per process (Arch, mail 01M8M37C22): the wired set does not change
    while a process lives. A test that changes a registry calls
    ``capability_manifest_block.cache_clear()``.
    """
    return _capability_manifest_text()


setattr(capability_manifest_block, "cache_clear", _capability_manifest_text.cache_clear)


# Exposed for the #1517 prompt-content tests: the static prose must stay free
# of hand-written capability names (the derived list is the only carrier).
setattr(capability_manifest_block, "__wrapped_static__", _CAPABILITY_MANIFEST_STATIC)


#: #2236: the domain_context keys the floor model never sees on a capability turn.
_CAPABILITY_RENDERED_KEYS = frozenset(
    {"capabilities", "integrations", "integrations_source_failed"}
)


# ---- Data Classes ----


@dataclass
class FloorContext:
    """Everything the floor needs to generate a contextual response."""

    user_message: str
    session_id: str
    user_id: Optional[str] = None
    conversation_history: List[Dict[str, str]] = field(default_factory=list)
    trust_stage: Optional[str] = None
    formality_baseline: Optional[float] = None
    intent_category: Optional[str] = None
    intent_action: Optional[str] = None
    intent_confidence: Optional[float] = None
    domain_context: Optional[Dict[str, Any]] = None  # Issue #911: Structured context for floor

    # Issue #1030 R4: source-declarative provenance map keyed by domain_context
    # key. Populated by ContextAssembler.get_last_provenance() and passed in
    # from intent_service callers (one per gather location). Floor reads this
    # at response-build time and copies entries for keys actually surfaced in
    # _format_domain_context into FloorResponse.provenance.
    domain_context_provenance: Optional[Dict[str, Dict[str, Any]]] = None

    # #992 ETHICS-ACTIVATE Phase B — denial mode fields.
    # Set by intent_service when BoundaryEnforcer flags a violation and the
    # floor is being asked to compose the decline. When `denial_mode=True`:
    #   - _get_system_prompt swaps FLOOR_SYSTEM_PROMPT_ADDENDUM for FLOOR_DENIAL_ADDENDUM
    #   - _build_prompt appends [Redirect context] block and suppresses the
    #     generic intent_category context note
    # See ADR-noted design in DECISIONS.md entry 2026-04-22.
    denial_mode: bool = False
    denial_category: Optional[str] = None  # BoundaryType value (audit-only)
    redirect_context: Optional[str] = None  # Neutral hint from BoundaryEnforcer

    # #1855: which rail (if any) armed an offer for THIS turn, as the caller
    # read it — "workflow_offer" (#846 store), "last_offer" (#852/#1529 rail),
    # "interview_offer" (#1837's flag class), or None.
    #
    # ⚠️ None is the FAIL-SAFE default, deliberately. A floor door that does not
    # set it is treated as unarmed, so `respond()` rewrites an offer-question
    # into an imperative suggestion — the user keeps the affordance and nothing
    # can mis-fire. The opposite default (assume armed) would reinstate the
    # defect this closes. Callers set it via
    # `IntentService._armed_offer_signal(...)`, which reads the two rails that
    # ARE readable at this seam; see `unarmed_offer.py` for the third.
    armed_offer: Optional[str] = None

    # #1855 layer 2: the ARMING callback. Given a ready-built #846 record the
    # caller stores it (``workflow_offer_service.set_pending_offer``) and
    # returns True. When the floor's own sentence BINDS a catalogued command,
    # the output seam arms it and the question may honestly stand.
    #
    # ⚠️ None keeps LAYER-1 BEHAVIOR EXACTLY — a door that passes no callback
    # cannot arm, so its offer-questions are rewritten as before. This is the
    # rollback switch and the fail-safe default, in the same direction as
    # `armed_offer` above. Callers build it via
    # `IntentService._floor_arming_callback(...)`, which returns None when the
    # #846 store is unreadable (partially-constructed services, no session).
    arm_offer: Optional[Callable[[Dict[str, Any]], bool]] = None

    def format_conversation_history(self) -> str:
        """Format conversation history for inclusion in the LLM prompt."""
        if not self.conversation_history:
            return ""

        lines = []
        for turn in self.conversation_history[-6:]:  # Last 6 turns max
            role = turn.get("role", "unknown")
            content = turn.get("content", "")
            if role == "user":
                lines.append(f"User: {content}")
            elif role == "assistant":
                lines.append(f"Piper: {content}")
        return "\n".join(lines)

    def format_warmth_guidance(self) -> str:
        """Provide warmth/formality calibration for the system prompt."""
        if self.formality_baseline is None:
            return ""
        if self.formality_baseline >= 0.8:
            return "\nTone: The user prefers a warm, casual, friendly style. Be conversational and approachable."
        elif self.formality_baseline >= 0.6:
            return "\nTone: The user prefers a balanced, collegial style. Be warm but professional."
        elif self.formality_baseline >= 0.4:
            return (
                "\nTone: The user prefers a professional, measured style. Be clear and respectful."
            )
        else:
            return "\nTone: The user prefers a formal, precise style. Be concise and business-like."


@dataclass
class FloorResponse:
    """The floor's output, including instrumentation data."""

    message: str
    floor_hit: bool = True
    original_category: Optional[str] = None
    original_action: Optional[str] = None
    confidence: Optional[float] = None
    user_message: Optional[str] = None
    # Issue #1030 R4: per-response provenance map — which domain_context keys
    # the floor actually had available when composing the response. Caller
    # (intent_service) copies this into ConversationContext.turn_provenance
    # after respond() returns, so future "why did you suggest that?" lookups
    # can ground citations in real sources.
    provenance: Dict[str, Any] = field(default_factory=dict)
    # #1772 residual — count of sentences the post-compose scope guard
    # dropped this turn (0 when no source-failed flag was armed, or when
    # armed but nothing was dropped). Lets measurement count guard activity
    # without re-reading reply prose (services/intent_service/scope_guard.py).
    scope_guard_dropped: int = 0
    # Issue 2476 (Arch 2026-12-01, mail 01M8SGX7V7): which provider and model answered
    # this reply, as the LLM client reported it. None when the client did not say (a
    # fallback reply, or a client that fills nothing). Provider and model only.
    served_model: Optional[Dict[str, str]] = None

    def served_model_data(self) -> Dict[str, Any]:
        """The ``served_model`` key for the turn's ``intent_data``: present on a floor
        reply the client answered, ABSENT (never null-filled) otherwise. A seat reads
        it from its own response, so a measurement can name the model a person was
        actually served; nothing on the host's log said so (info lines do not reach
        it). It carries no content and is no secret."""
        if not self.served_model:
            return {}
        return {"served_model": dict(self.served_model)}

    def to_log_dict(self) -> Dict[str, Any]:
        """Produce a dict for instrumentation logging."""
        return {
            "floor_hit": self.floor_hit,
            "original_category": self.original_category,
            "original_action": self.original_action,
            "confidence": self.confidence,
            "user_message": self.user_message,
            "response_length": len(self.message) if self.message else 0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            # R4: surface provenance keys + size for telemetry (Step 10)
            "provenance_keys": list(self.provenance.keys()) if self.provenance else [],
            "provenance_size": len(self.provenance) if self.provenance else 0,
            "scope_guard_dropped": self.scope_guard_dropped,
        }


# #2072 follow-up (CXO's copy, 2026-10-17, verbatim): the domain-context line for a
# GitHub binding GitHub has rejected. It deliberately does not contain "connected".
# CXO 2026-11-22 (01M82RVV9T, issue 2417): no cause is given, because the floor does not
# know which (served: "(the grant expired)"), and the connection is named as the person's.
GITHUB_NEEDS_RECONNECTING_FLOOR_LINE = (
    "- GitHub: needs reconnecting (issue/PR data is unavailable until the person "
    "reconnects it: say so and point to Settings → Integrations → GitHub; don't say why "
    "it needs reconnecting; it is the person's GitHub connection, not yours; do not "
    "imply there are no open issues)"
)


# ---- Graceful Fallbacks (Issue #940: differentiated by failure type) ----

# #1824 (Arch's split criterion, CXO's copy 2026-09-15, verbatim): the old "auth"
# bucket collapsed FIVE causes into one label, so its copy hedged across all of
# them — the distinction was destroyed before the sentence was written, and the
# honest sentence differs per cause (that difference IS the split criterion).
# Four buckets replace it; each string is CXO's draft, message + recovery.

FLOOR_FALLBACK_REJECTED_CREDENTIAL = (
    "Your LLM API key was rejected — the provider says it isn't valid. "
    "Check or replace it in Settings → LLM API Keys."
)

FLOOR_FALLBACK_INSUFFICIENT_PERMISSION = (
    "Your key works, but the provider won't allow this model or endpoint for it. "
    "That's a permissions setting on your account with them — it isn't something "
    "I can change from here."
    # 🔴 Deliberately does NOT point at our Settings (CXO): the fix is at the
    # provider; sending them to our Settings would be #1108's
    # recommends-a-known-failing-action exactly.
)

FLOOR_FALLBACK_NOT_CONFIGURED = (
    "I couldn't get a language-model connection set up for this turn. That's on "
    "our side, not something you've done wrong. Try again in a moment."
    # Asserts nothing about whether they have a key — the label doesn't say, so
    # the copy mustn't (CXO). This bucket is LATENT (never observed firing;
    # #1824's own do-not-justify-with-#1814 warning applies).
)

FLOOR_FALLBACK_CONFIG_ENDPOINT = (
    "I'm set up to use a model that isn't available. That's ours to fix."
    # 🔴 Recovery: NONE, on purpose (CXO) — the user can do nothing, and the
    # recovery slot's existence is not a reason to invent an affordance that
    # can't be taken.
)

# Retired alias (#1824): the old single-bucket copy hedged honestly across a
# classifier that couldn't tell; the classifier can tell now. Kept pointing at
# the commonest member so any straggler import degrades to true-if-vague copy.
FLOOR_FALLBACK_AUTH = FLOOR_FALLBACK_REJECTED_CREDENTIAL

FLOOR_FALLBACK_TRANSIENT = (
    # ask-census: not-a-user-ask — error copy asking for a retry; binds no answer (#2000)
    "I'm having trouble connecting to my reasoning engine right now — "
    "this looks like a temporary issue. Could you try again in a moment? "
    "In the meantime, I can help with things like managing your to-dos, "
    "creating GitHub issues, or generating your morning standup."
)

# Quota/billing-exhausted keys had no bucket here and fell to 'transient' — wrong
# advice for a permanent billing problem (#1870). Copy is the translator's ratified
# sentence (#1718/#1381), reused verbatim.
# #2107: the workspace usage limit, not the key holder's quota. The floor's line is
# CXO's sentence built from the error's own text (the reset date when given) by
# user_friendly_errors.usage_limit_sentence(); this constant is the no-date form, used
# only when respond() has no error text to read.
FLOOR_FALLBACK_USAGE_LIMIT = (
    "I can't answer right now. The service that writes my replies has reached its usage "
    "limit, and I don't know when it will come back. Nothing you did caused this."
)
FLOOR_FALLBACK_QUOTA = (
    "I can't reach a language model — the API key on your account is out of "
    "quota (or its billing needs attention). Top up the key's billing, or "
    "replace it with a funded one under Settings → LLM API Keys."
)

FLOOR_FALLBACK_NO_PROVIDER = (
    "I don't have an LLM provider configured yet, so I can't generate "
    "conversational responses. You can add an OpenAI or Anthropic API key "
    "in Settings to enable this. In the meantime, I can help with to-dos, "
    "GitHub issues, and other structured tasks."
)

# #1816/#1815 Gap 2 — the consent-read failure. CXO-authored, 2026-09-15, and
# deliberately NOT any of the three above:
#   - not FLOOR_FALLBACK_NO_PROVIDER: the user may well HAVE a key; telling them
#     to add one recommends a known-failing action (the #1108 shape CXO named).
#   - not FLOOR_FALLBACK_AUTH: nothing is wrong with their key.
#   - not FLOOR_FALLBACK_TRANSIENT: that blames "my reasoning engine" for what is
#     a credential-store read, and says nothing about whose fault it is.
# Three properties CXO made explicit: it reports a FAILED READ rather than an
# absence (source_failed must never render as verified_empty); it says whose
# fault it is; and "try again" is admissible HERE and nowhere else in this
# family, because a store hiccup is genuinely transient where a missing key
# is not.
# Copy RATIFIED by CXO 2026-09-15 after review in situ (it was shipped as their
# proposal ahead of ratification, to close a live fail-open boundary). They cut
# the trailing "and if it keeps happening it's worth reporting" deliberately: an
# instruction with no destination is the same defect as a wrong instruction, just
# quieter — and they declined to replace it with "tell me and I'll flag it",
# because that is a promise about future behaviour with no write path (#1735).
# "I'm not going to guess" is kept on purpose: it implies we COULD have guessed
# and chose not to, which is accurate, and is the reassurance.
FLOOR_FALLBACK_CONSENT_UNREADABLE = (
    "I couldn't read which providers you've authorized, so I'm not going to guess. "
    "That's ours to fix, not yours — try again in a moment."
)

# Legacy name kept for backwards compatibility
FLOOR_GRACEFUL_FALLBACK = FLOOR_FALLBACK_TRANSIENT


def _classify_llm_error(error: Exception) -> str:
    """Classify an LLM error to select the appropriate fallback message.

    #1872: bucket decision for TEXT delegates to the shared
    `classify_llm_error_text` (`services/ui_messages/user_friendly_errors.py`)
    — this function keeps only what's FLOOR-SPECIFIC: the two TYPE-based
    checks below (a typed exception can be classified honestly from its own
    fields; a bare string can only ever be pattern-matched) plus the caller's
    bucket-to-copy selection (`respond()`'s `fallback_messages` dict).
    """
    # #1816: matched by TYPE, before any string sniffing. The consent refusal is
    # a deliberate, typed outcome — classifying it by substring would let an
    # unrelated message reshuffle it into "auth" or "no_provider" and serve a
    # user the wrong blame (the #1520 failure mode).
    from services.llm.request_key import ConsentUnreadableError

    if isinstance(error, ConsentUnreadableError):
        return "consent_unreadable"

    # #1872: the real production trigger — `AllProvidersFailed`, raised by
    # `services/llm/clients.py`'s `_complete_raw` — carries the per-provider
    # attempts directly. Classify from THAT, not from parsing the rendered
    # "All configured LLM providers failed. Details: ..." string back apart:
    # the old string-only checks keyed on "not configured"/"no llm provider",
    # neither of which appears in that message, so every terminal failure
    # fell to "transient" regardless of cause. `no_providers` is an honest
    # fact read off `attempts` (never inferred from text); `primary_reason` is
    # the FIRST (primary) provider's own failure text, classified through the
    # same shared buckets a plain string would use.
    if isinstance(error, AllProvidersFailed):
        if error.no_providers:
            return "no_provider"
        return classify_llm_error_text(error.primary_reason)

    return classify_llm_error_text(str(error))


# ---- Conversational Floor ----


# #2142 (Arch 10-22 21:28): the merged recent-activity feed, one heading per
# source. An item with no recognised source tag is never placed under a
# connector's name. Order is fixed so the rendered context is stable.
_RECENT_ACTIVITY_HEADINGS = (
    ("github", "Recent GitHub activity"),
    ("calendar", "Recent calendar events"),
    ("slack", "Recent Slack messages"),
)


def open_issues_heading(issues: list, total: Any) -> str:
    """#2458: the heading over the open issues the floor is handed.

    It used to read "High-priority open issues", over a list that is the top open
    issues of ANY priority, and it named no repository. On beta the reply then called
    an issue "flagged as high priority" that nobody had checked for a label, and never
    said where it was. The heading now says what the list is (CXO's words,
    2026-11-27): open issues, in the repository the read was made against, as GitHub
    names it. The repository is named only when every row names the same one; a row
    from before this change (a cached entry) names none, so neither does the heading.
    """
    repositories = {
        it.get("repository") for it in issues if isinstance(it, dict) and it.get("repository")
    }
    named = sum(1 for it in issues if isinstance(it, dict) and it.get("repository"))
    where = ""
    if len(repositories) == 1 and named == len(issues):
        where = f" in {next(iter(repositories))}"
    return (
        f"- Open issues{where} ({total} open; top {len(issues)} shown), "
        "priority-labelled first, then newest. "
        'Marked "high priority" only where the issue carries a priority label.'
    )


def _render_recent_activity(domain_context: Dict[str, Any]) -> List[str]:
    activity = domain_context.get("recent_activity")
    if not isinstance(activity, list) or not activity:
        return []
    window = domain_context.get("recent_activity_window_days", 7)
    known = {source for source, _ in _RECENT_ACTIVITY_HEADINGS}
    groups: Dict[str, List[Dict[str, Any]]] = {}
    for item in activity:
        if isinstance(item, dict):
            source = item.get("source")
            groups.setdefault(source if source in known else "unknown", []).append(item)
    totals = domain_context.get("recent_activity_counts_by_source")
    if not isinstance(totals, dict):
        totals = {}

    lines: List[str] = []
    for source, heading in (*_RECENT_ACTIVITY_HEADINGS, ("unknown", None)):
        items = groups.get(source) or []
        counted = totals.get(source, 0) if source != "unknown" else 0
        # Arch 10-23 (#2142 validation): counts are taken before the list cap, so
        # a source can have items with none listed (GitHub filled the list). It
        # still gets its heading and count, marked not listed, never silence.
        if not items and not (isinstance(counted, int) and counted > 0):
            continue
        total: Any = totals.get(source, len(items)) if source != "unknown" else len(items)
        # #1778: floor, not total, when the source page was full (GitHub only).
        if source == "github" and domain_context.get("recent_activity_count_capped"):
            total = f"{total}+"
        if heading is None:
            lines.append(f"- Other recent activity, source not recorded ({total} items):")
        elif not items:
            lines.append(f"- {heading} ({total} in last {window} days; not listed here):")
        else:
            lines.append(f"- {heading} ({total} in last {window} days):")
        for a in items:
            title = a.get("title", "(untitled)")
            if source == "github":
                num = a.get("number", "?")
                state = a.get("state", "?")
                kind = "PR" if a.get("type") == "pr" else "issue"
                updated = a.get("updated_at", "?")
                lines.append(f"    • #{num} {kind} ({state}, updated {updated}): {title}")
            elif source == "calendar":
                lines.append(f"    • {title} (started {a.get('start_time') or '?'})")
            elif source == "slack":
                where = "mention" if a.get("channel_type") == "mention" else "message"
                lines.append(f"    • {where} at {a.get('updated_at') or '?'}: {title}")
            else:
                lines.append(f"    • {title}")
    return lines


def _record_push_mute_on_slice(session_id: str, user_id: Optional[str]) -> None:
    """#2189 row 11 (CXO: Harmful; Arch: the row 1 carrier): write the session
    push mute onto the conversation slice that the #953 hydrate restores."""
    try:
        from services.intent_service.conversation_context import get_or_create_context

        conv = get_or_create_context(str(session_id), user_id=str(user_id) if user_id else None)
        if conv.push_session_muted_at is None:
            conv.push_session_muted_at = datetime.now()
    except Exception as e:  # silent-ok: logged; the in-process mute above still holds this process
        logger.warning("push_mute_slice_write_failed", error=str(e), session_id=session_id)


def _push_muted_on_slice(session_id: str, user_id: Optional[str]) -> bool:
    """#2189 row 11: True when the session's slice carries the push mute (a
    mute set before a restart and rehydrated). Reads the registry only."""
    try:
        from services.intent_service.conversation_context import (
            _context_key,
            _conversation_contexts,
        )

        conv = _conversation_contexts.get(
            _context_key(str(session_id), str(user_id) if user_id else None)
        )
        return conv is not None and conv.push_session_muted_at is not None
    except Exception:  # silent-ok: an unreadable slice reads as not muted (today's behaviour)
        return False


#: Issue 2476 lever 1 (CXO's words, mail 01M8SX9E1P; Arch's mechanism, 01M8SXBQ32). The
#: capability block's closing sentence says the same thing at the end of a long system
#: prompt, and served it did not hold: asked to set up a milestone, which nothing on the
#: list does, the floor asked for its title and date 10 times of 10. With this line
#: beside the person's words it declined plainly 10 of 10 and asked for no details
#: (``dev/2026/12/01/2476-replay/lever-1-arm-1a.md``). It names no capability (#1517,
#: #1655), and it is STATIC: the same bytes on every non-denial floor turn, never keyed
#: on what the ask is, because code does not read the ask's meaning to decide.
#:
#: Known residual, recorded on the issue (CXO changed the row's bar knowingly): the
#: third sentence does not stop an offer to "create issues and link them to" the thing
#: once it exists (9 of 10 with this line, 7 of 10 with concrete verbs).
UNCOVERED_ASK_LINE = (
    "- If the ask is for something your capability list does not cover, say plainly that "
    "you can't do it from chat and where it is done. Don't ask for its details, and don't "
    "offer anything that depends on it."
)

#: Issue 2489 row (b), CXO's words (mail 01M8SZ7H31): the account's repository as a plain
#: fact with an instruction, no sample reply (#1517, #1655). Two forms, by who designated
#: the default: only a ``user`` default takes a change without asking (2205).
GITHUB_REPOSITORY_USER_NOTE = "the user's default for changes"
GITHUB_REPOSITORY_PIPER_NOTE = (
    "picked by Piper; used for reading, and a change asks which repository"
)
GITHUB_REPOSITORY_INSTRUCTION = (
    "If asked which repository, state it plainly. Do not name any other owner or repository."
)


#: Issue 2489 row (a), CXO's words (mail 01M8T0P8TY). The data-only line ("issue/PR data
#: unavailable until connected") carries no instruction, and measured it did not stop the
#: floor offering GitHub work to an account with nothing connected (7 of 10, cell 1,
#: ``dev/2026/12/01/2476-replay/lever-2-cell-1.md``). Names no capability (#1517, #1655).
GITHUB_NOT_CONNECTED_GUIDANCE_LINE = (
    "- GitHub is not connected for this account, so nothing in GitHub can be read or "
    "changed from chat until it is connected in Settings → Integrations → GitHub. If asked "
    "to do anything in GitHub, say that plainly and where to connect it. Don't offer GitHub "
    "work."
)


#: Issue 2489 row (c) (Arch's ruling, mail 01M8TA75R1, option 2). 2072's line says issue and
#: PR data is unavailable and carries no "don't offer": served on beta 7b1128d495 the
#: floor, on a seat whose grant GitHub had rejected, offered to create issues beside
#: that sentence. On a GUIDANCE turn the line is 2072's, byte for byte, plus this one
#: sentence. (A full rewording was measured first and dropped: it traded the offer for a
#: promise to create the milestone after reconnecting, 9 of 10,
#: ``dev/2026/12/01/2476-replay/lever-2-cell-7.md``.) Names no capability (#1517, #1655).
GITHUB_NEEDS_RECONNECTING_NO_OFFER_SENTENCE = " Don't offer GitHub work."
GITHUB_NEEDS_RECONNECTING_GUIDANCE_LINE = (
    GITHUB_NEEDS_RECONNECTING_FLOOR_LINE + GITHUB_NEEDS_RECONNECTING_NO_OFFER_SENTENCE
)


#: Issue 2489 row (d), CXO's meaning (mails 01M8VJJRJ2 and 01M8VJRD8K), one sentence plus
#: the standing "don't offer" clause (a fuller rewording backfired on 12-01). The same
#: fact and pointer as the adapter's ``GITHUB_APP_NOT_INSTALLED_REPLY``; the Settings
#: path is the card's own. No repository named, no "yet". Names no capability (#1517).
GITHUB_APP_NOT_INSTALLED_FLOOR_LINE = (
    "- GitHub is connected, but the Piper GitHub app isn't installed on any of this "
    "account's repositories, so nothing in GitHub can be read or changed from chat until "
    "it is installed in Settings → Integrations → GitHub. If asked about GitHub, say that "
    "plainly and where to install it. Don't offer GitHub work."
)
#: The same state when there is no install link to give (``GITHUB_APP_SLUG`` unset).
#: CXO's 11-12 rule: never tell a person to install with no way to. So this variant
#: names no Settings page and no install step, and says the problem is on our side
#: (the meaning of ``GITHUB_APP_INSTALL_LINK_MISSING_REPLY``).
GITHUB_APP_INSTALL_LINK_MISSING_FLOOR_LINE = (
    "- GitHub is connected, but the Piper GitHub app isn't installed on any of this "
    "account's repositories, so nothing in GitHub can be read or changed from chat. "
    "Where to install it can't be shown right now; that is a problem on our side, and the "
    "person should tell us. If asked about GitHub, say that plainly. Don't offer GitHub "
    "work."
)


def github_app_not_installed_floor_line(detail: Any) -> str:
    """The floor's line for the not-installed state, picked by the degrade's own detail
    constant. Presence of the key is the trigger; the value picks the line, so the
    floor never sees both. Any value but the plain not-installed constant gets the
    variant that points nowhere: it can never tell a person to do what they can't."""
    from services.mcp.consumer.github_app_install import DETAIL_APP_NOT_INSTALLED

    if detail == DETAIL_APP_NOT_INSTALLED:
        return GITHUB_APP_NOT_INSTALLED_FLOOR_LINE
    return GITHUB_APP_INSTALL_LINK_MISSING_FLOOR_LINE


def github_repository_floor_line(repository: str, source: Optional[str]) -> str:
    note = GITHUB_REPOSITORY_USER_NOTE if source == "user" else GITHUB_REPOSITORY_PIPER_NOTE
    return f"- GitHub repository: {repository} ({note}). {GITHUB_REPOSITORY_INSTRUCTION}"


_CONTEXT_BLOCK_OPEN = "[Available context about the user's current situation:"
_CONTEXT_BLOCK_CLOSE = "\n]"


def _with_uncovered_ask_line(domain_block: str) -> str:
    """``domain_block`` with ``UNCOVERED_ASK_LINE`` as its last line: after the fact
    lines, before the block closes, so it sits directly above ``User:``. A turn with no
    fact lines gets the block with the line alone."""
    if domain_block.endswith(_CONTEXT_BLOCK_CLOSE):
        body = domain_block[: -len(_CONTEXT_BLOCK_CLOSE)]
    else:
        body = _CONTEXT_BLOCK_OPEN
    return f"{body}\n{UNCOVERED_ASK_LINE}{_CONTEXT_BLOCK_CLOSE}"


def _served_model(served: Dict[str, str]) -> Optional[Dict[str, str]]:
    """``{"provider": …, "model": …}`` from what the LLM client filled (#1620), or None
    when it did not name both. Exactly those two keys: nothing else the client may put
    in that dict reaches a response."""
    provider, model = served.get("provider"), served.get("model")
    if not (isinstance(provider, str) and provider and isinstance(model, str) and model):
        return None
    return {"provider": provider, "model": model}


class ConversationalFloor:
    """
    Replaces dead-end deflections with contextual LLM conversations.

    Usage:
        floor = ConversationalFloor(llm_client=llm)
        response = await floor.respond(FloorContext(
            user_message="How should I prioritize these features?",
            session_id="abc",
        ))
    """

    # Issue #1032: per-session push state. PM R2 disposition (2026-05-31):
    # per-session dict for MVP (can promote to Redis if multi-process needed).
    # Shape: {session_id: {"mute_active": bool, "last_push_at": datetime|None}}
    # Reset behavior: dict is process-local; restart clears all sessions.
    # New session_id → fresh entry. Existing session → state persists across
    # turns within the session (the AC requires session-mute to outlive the
    # mute-utterance turn and reset on next-session).
    _push_session_state: Dict[str, Dict[str, Any]] = {}

    def __init__(self, llm_client=None, system_prompt_base: Optional[str] = None):
        """
        Args:
            llm_client: LLM client with async complete() method
            system_prompt_base: Base system prompt (Piper identity). If None,
                                loaded from piper_config_loader at call time.
        """
        self.llm_client = llm_client
        self._system_prompt_base = system_prompt_base

    async def _get_system_prompt(self, ctx: FloorContext) -> str:
        """Build the full system prompt: base identity + floor addendum + conduct
        layer (#2354) + capability manifest, then warmth after the cache breakpoint.

        In denial mode (#992 ETHICS-ACTIVATE Phase B), swap the main addendum
        for FLOOR_DENIAL_ADDENDUM so Piper composes the decline in voice rather
        than emitting a system-error string. Warmth guidance is still applied —
        declining warmly is better than declining coldly.

        ADR-075 D4: the base resolves through PersonalizationService (owner_id-
        scoped, never PM's file for another principal) rather than the
        unscoped loader directly — the #1366 leak closure for this call site.
        """
        base = self._system_prompt_base
        if base is None:
            try:
                from services.configuration.personalization_service import (
                    personalization_service,
                )
                from services.database.session_factory import AsyncSessionFactory

                async with AsyncSessionFactory.session_scope() as session:
                    # #2406: the reply's base (CXO's behavior lines), not the classifier's.
                    base = await personalization_service.resolve_system_prompt(
                        ctx.user_id, session, for_reply=True
                    )
            except Exception:
                base = "You are Piper Morgan, an AI product management assistant."

        warmth = ctx.format_warmth_guidance()
        addendum = FLOOR_DENIAL_ADDENDUM if ctx.denial_mode else FLOOR_SYSTEM_PROMPT_ADDENDUM

        # #1517: every non-denial floor turn carries the wired-capability
        # manifest — the incident turn was TEMPORAL-classified, so riding
        # only the IDENTITY/DISCOVERY context assembly would miss it.
        # Best-effort: a manifest failure must never take down the floor,
        # but it must be visible in logs (a silent absence would recreate
        # the deny-wired-capabilities gap with no trace).
        manifest = ""
        if not ctx.denial_mode:
            try:
                manifest = f"\n\n{capability_manifest_block()}"
            except Exception as e:  # silent-ok: manifest failure must never take down the floor; logged loudly because a silent absence would recreate the deny-wired-capabilities gap (#1517)
                logger.warning("floor_capability_manifest_error", error=str(e))

        # #2354 (Arch, issuecomment-6990069114): the conduct layer sits after the
        # addendum (the denial addendum too: rule 9 is about declining) and before
        # the manifest. #2145 / Arch 11-13: everything before the warmth line is
        # fixed for this person, so it ends in a cache breakpoint; warmth varies.
        prefix = f"{base}\n\n{addendum}\n\n{CONDUCT_LAYER}{manifest}"
        return CacheablePrompt(prefix, warmth)

    # Issue #911: Categories intentionally routed to floor with context.
    # These should NOT get the "no handler available" note — the floor IS the handler.
    # Issue #911 Phase 2: Categories intentionally routed to floor with context.
    # These should NOT get the "no handler available" note — the floor IS the handler.
    _FLOOR_NATIVE_CATEGORIES = frozenset(
        {
            "UNKNOWN",
            "GUIDANCE",
            "IDENTITY",
            "DISCOVERY",
            "TRUST",
            "MEMORY",
            "CONVERSATION",
        }
    )

    def _build_prompt(self, ctx: FloorContext) -> str:
        """Build the user-facing prompt with conversation history and context.

        In denial mode (#992 ETHICS-ACTIVATE Phase B), append a [Redirect context]
        block with the enforcer's neutral hint and suppress the generic
        intent_category context note (which would be misleading in a decline).
        """
        parts = []

        # Conversation history for continuity
        history = ctx.format_conversation_history()
        if history:
            parts.append(f"Recent conversation:\n{history}\n")
            # #1122: explicit antecedent binding. The history alone wasn't
            # enough for the model to reliably resolve "that"/"it"/"the doc" —
            # it would ask the user to re-specify things named one turn ago.
            parts.append(
                "[Reference binding: resolve antecedents in the user's current "
                'message — "that", "it", "the doc", "the one I mentioned" — '
                "against the Recent conversation above, binding to the most "
                "recent matching entity. Don't ask the user to re-specify "
                "something already named above; carry it forward.]\n"
            )

        # Issue #911: Domain context — structured data assembled for this intent
        domain_block = self._format_domain_context(ctx.domain_context) if ctx.domain_context else ""
        # Issue 2476 lever 1 (CXO's line; Arch 2026-12-01): one fixed instruction beside
        # the ask, on every floor turn that is not a denial.
        if not ctx.denial_mode:
            domain_block = _with_uncovered_ask_line(domain_block)
        if domain_block:
            parts.append(domain_block)

        # The current message
        parts.append(f"User: {ctx.user_message}")

        # #992 Phase B: denial-mode redirect hint takes priority over intent context
        if ctx.denial_mode:
            if ctx.redirect_context:
                parts.append(f"\n[Redirect context: {ctx.redirect_context}]")
        elif ctx.intent_category and ctx.intent_category not in self._FLOOR_NATIVE_CATEGORIES:
            # Context about what Piper detected (helps the LLM understand the routing)
            # Issue #911: Skip for categories that are intentionally floor-routed
            parts.append(
                f"\n[Context: The user's message relates to '{ctx.intent_category}'. "
                f"Engage with their actual question. If your response naturally connects "
                f"to something you can do (create issues, manage todos, check project "
                f"status, draft plans), offer it as part of your response.]"
            )

        return "\n".join(parts)

    def _format_domain_context(self, domain_context: Dict[str, Any]) -> str:
        """
        Issue #911: Format structured domain context as factual information.

        Presents data as facts the LLM can reference, NOT as instructions
        to parrot. The LLM decides what's relevant to the user's question.
        """
        lines = [_CONTEXT_BLOCK_OPEN]

        if "current_time" in domain_context:
            lines.append(f"- Current time: {domain_context['current_time']}")
        if "current_date" in domain_context:
            # #2324 (Arch 11-07 17:53): today's date, so relative claims are checkable.
            lines.append(f"- Today's date: {domain_context['current_date']}")
        for read in domain_context.get("recorded_reads") or []:
            # #2270 (Arch 11-07 17:53): a read this session performed, recorded by its
            # handler (code-held), so "do you have access?" can be answered with it.
            ago = read.get("minutes_ago", 0)
            when = "just now" if ago < 1 else f"{ago} minute{'s' if ago != 1 else ''} ago"
            lines.append(
                f"- Earlier this session you read {read['target']} " f"({read['covered']}), {when}."
            )

        # #1596: a guided flow (standup interview, onboarding, …) ended or
        # paused on THIS turn — the #1529/#899 escape fall-through. Without
        # this line the floor composes with the flow's open question sitting
        # in Recent conversation and nothing saying the flow closed (the
        # system's short acknowledgment is prepended AFTER composition), so
        # it can re-open the interview the user just escaped. Rendered as a
        # rule, never a sample reply sentence (#1655 discipline).
        if "guided_flow_escape" in domain_context:
            esc = domain_context["guided_flow_escape"] or {}
            flow_name = str(esc.get("process_type") or "guided")
            lines.append(
                f"- GUIDED FLOW ENDED THIS TURN: the {flow_name} flow that "
                "was running in this conversation was exited or paused by "
                "the user's current message. A short acknowledgment of that "
                "is automatically prepended to your reply by the system, so "
                "do not acknowledge the exit again, do not re-open or "
                "continue that flow, and do not treat its last question "
                "(visible in the recent conversation) as still awaiting an "
                "answer. Respond to what the user is asking now."
            )

        # Issue 2683: the QUERY floor entry marks a turn whose own action is in no
        # vocabulary (unrun_query_action.floor). The list below is then the account's,
        # never one project's; the directive says so before any data line.
        if domain_context.get(UNRUN_QUERY_MARKER):
            # Issue 2698: the list may be a cut of the account's; the directive then
            # says how many of how many, never "all".
            lines.append(unrun_directive_for(*unrun_listed_and_total(domain_context)))

        # #1566: due reminders — rendered for EVERY category (they were
        # gathered only for CONVERSATION and then never rendered at all; both
        # ends of #903's "I'll surface this" promise were broken). Placed
        # first among the data lines so the LLM treats surfacing as a
        # first-class duty, not trivia.
        if "due_reminders" in domain_context:
            rems = domain_context["due_reminders"]
            if isinstance(rems, list) and rems:
                count = domain_context.get("reminder_count", len(rems))
                lines.append(
                    f"- DUE REMINDERS ({count}): the user asked to be reminded "
                    "of these and their time has passed. Briefly surface them "
                    "in your reply (a short line is enough), even if the "
                    "user's message is about something else — do not wait to "
                    "be asked:"
                )
                # #1762 (#1738's class, sharpest instance): this is NOT
                # turn.response — it is the LLM's own system prompt, i.e. the
                # data channel. The directive three lines up orders the model
                # to "Briefly surface them in your reply … do not wait to be
                # asked", and the `[:5]` cap then elided items it had just
                # ordered surfaced. The model cannot surface what it was never
                # shown, so "…and N more" was a promise only the prompt could
                # see. `get_due_reminders` (todo_handlers.py) applies NO limit
                # and `reminder_count` is the true count, so this was a pure
                # render cap over an uncapped, bounded, user-owned set — and
                # due reminders are only those whose time has already passed.
                # GatherOutcome §5b: a render cap may shorten what the user
                # sees; it must never change what the system believes it has.
                # #2260: ages are per-row ``(text, age)`` pairs in the block's
                # order (keyed by text, rows sharing a text all got the last
                # row's age). Used only when they line up with the listed
                # reminders one-for-one; otherwise the block renders without.
                pairs = domain_context.get("due_reminder_ages")
                ages: List[Optional[str]] = []
                if (
                    isinstance(pairs, (list, tuple))
                    and len(pairs) == len(rems)
                    and all(
                        isinstance(p, (list, tuple)) and len(p) == 2 and str(p[0]) == str(r)
                        for p, r in zip(pairs, rems)
                    )
                ):
                    ages = [p[1] for p in pairs]
                for i, r in enumerate(rems):
                    age = ages[i] if ages else None
                    lines.append(f"    • {r} ({age})" if age else f"    • {r}")
                if any(ages):
                    # #1997: the age is on the user's calendar. Only "due
                    # earlier today" is today's; "N days overdue" is NOT.
                    lines.append(
                        "  - Each age in parentheses is on the user's calendar: "
                        "'due earlier today' is today's; 'N days overdue' came "
                        "due N days ago — never describe it as due today."
                    )
                # #1569 per-item vocabulary rule (CXO/PPM joint design):
                # vocabulary is set by which context key an item arrived
                # through — these arrived through the reminder key.
                lines.append(
                    "  - Vocabulary: each item above surfaced as a REMINDER — "
                    "call it a 'reminder' (never a 'todo') for the rest of "
                    "this conversation; do not reclassify it mid-thread."
                )
                if domain_context.get("pending_todos"):
                    # Mixed-origin turn: render as two visually distinct
                    # sections, never one flattened list.
                    lines.append(
                        "  - Your reply also has the user's todo list "
                        "available (PENDING TODOS below): keep the two "
                        "VISUALLY DISTINCT — the todo list first, then these "
                        "reminders in their own separate block introduced "
                        "'Also due:' — never merged into one list. An item "
                        "appearing in both belongs in the 'Also due:' "
                        "reminder block only, not twice."
                    )

        # (#1717 note: the reminder source-failed directive renders at the
        # single composition site below, derived from SOURCE_FAILED_FLAGS.)

        # #1536 FTUX-COLDSTART: first exchange of a conversation with a
        # connected GitHub — open by demonstrating with the user's own data,
        # unprompted. Every entity below comes from a read that happened THIS
        # turn (the context gather IS that read); the directive confines the
        # model to exactly these items. Deliberately marker-free user-facing
        # text (census F8: no internal issue refs in prompt copy).
        if "first_contact_demo" in domain_context:
            demo = domain_context["first_contact_demo"] or {}
            demo_items = demo.get("items") or []
            if demo_items:
                repo = demo.get("repo") or "the connected repository"
                open_count = demo.get("open_count", len(demo_items))
                lines.append(
                    "- FIRST EXCHANGE, CONNECTOR DEMONSTRATION: this is the "
                    "user's first message of this conversation and their "
                    f"GitHub repo {repo} is connected. Open your reply by "
                    # purpose framing per issue 1539 (CXO strings, 08-22):
                    # reassurance, not capability display. No issue numbers in
                    # the prompt string itself — the entity-subset guard
                    # correctly rejects numbers that aren't payload entities.
                    "briefly showing what you're already keeping track of "
                    "there — the point is reassurance (you hold the threads "
                    "so they don't have to), not capability display — "
                    "unprompted, before anything else, naming the repo "
                    "inside the same sentence as the claim (it is the one "
                    f"repo you looked at). {open_count} open items; the most "
                    "recently active:"
                )
                for it in demo_items:
                    kind = "PR" if it.get("type") == "pr" else "issue"
                    recency = it.get("recency") or ""
                    recency_part = f" — {recency}" if recency else ""
                    lines.append(
                        f'    • #{it.get("number")} ({kind}) "{it.get("title")}"{recency_part}'
                    )
                lines.append(
                    "  - Name ONLY the items listed above — no other issue, "
                    "PR, repo, count, or date. Do NOT ask which repo to look "
                    "at or request scope/objectives before showing these; "
                    "the repo is already bound. Present the items as a "
                    "markdown bullet list, one item per line — never inline "
                    "in a sentence. Close with one short, concrete offer to "
                    "dig into one of them."
                )

        # #1688: the FTUX interview's bound answer — the user told us, earlier
        # this session, what's most on their mind at work. Within-session use
        # ONLY: the guidance states the persistence rule without reciting any
        # example reply (#1655 discipline), and the promise language PPM cut
        # from the copy spec must not be re-taught here (#1570: the model
        # imitates vocabulary its prompt carries even when prohibited).
        if domain_context.get("ftux_interview_answer"):
            _ftux_answer = domain_context["ftux_interview_answer"]
            lines.append(
                "- OPENING-QUESTION ANSWER (this session): asked what's most "
                f"on their mind at work, the user said: {_ftux_answer!r}. "
                "Treat it as live context — connect your replies to it where "
                "relevant, and offer to work on it. It is NOT stored beyond "
                "this session: never claim it was saved or remembered, and "
                "never promise to recall or resurface it in a future session "
                "— no such capability exists."
            )

        # (#1717 note: the first-contact source-failed directive renders at
        # the single composition site below, derived from SOURCE_FAILED_FLAGS.)

        # #1187: fetched source content for a summarize request — the floor renders the
        # summary FROM this content (the source it couldn't otherwise reach, e.g. a
        # GitHub issue + comments or a commit range). The wording steers the LLM to
        # summarize rather than parrot.
        if "summary_source" in domain_context:
            src = domain_context["summary_source"] or {}
            content = src.get("content", "")
            if content:
                lines.append(
                    "- The user asked you to SUMMARIZE the following source content. "
                    "Produce a concise, faithful summary: capture the key points, do "
                    "not invent details that aren't present, and don't pad. Source "
                    f"content to summarize:\n{content}"
                )

        # #2270 (Arch 20:14): the analyze_repository handler read exactly one repository
        # this turn and curated the context to that read alone. The floor gives feedback
        # from it; nothing else (no project, no other repo) is attributed to it.
        if "repository_read" in domain_context:
            rr = domain_context["repository_read"] or {}
            repo = rr.get("repository", "the repository")
            issues = rr.get("open_issues") or []
            issue_lines = [
                f"  #{i.get('number')} {i.get('title')}"
                + (
                    f" [labels: {', '.join(map(str, i.get('labels') or []))}]"
                    if i.get("labels")
                    else ""
                )
                + (f" [milestone: {i.get('milestone')}]" if i.get("milestone") else "")
                for i in issues
            ]
            ms_lines = [
                f"  {m.get('title')}: {m.get('open_issues') or 0} open, "
                f"{m.get('closed_issues') or 0} closed"
                + (
                    f", due {str(m.get('due_on')).split('T')[0]}"
                    if m.get("due_on")
                    else ", no due date"
                )
                for m in (rr.get("milestones") or [])
            ]
            cap_note = (
                f" (the first {len(issues)}; there may be more)"
                if len(issues) >= int(rr.get("open_issues_shown_cap") or 0) > 0
                else ""
            )
            lines.append(
                f"- You read the GitHub repository {repo} this turn. The user asked for quick "
                "feedback on it and help moving forward: give it from this read alone, then "
                "suggest a next step. Say only what this read shows; attribute it to "
                f"{repo}, not to any project or other repository.\n"
                f"  Open issues{cap_note}:\n"
                + ("\n".join(issue_lines) if issue_lines else "  none")
                + "\n  Open milestones:\n"
                + ("\n".join(ms_lines) if ms_lines else "  none")
                + (
                    # #2270 (Arch 11-08): code already opened the reply naming the repo.
                    "\n  Your reply already opens with a line naming this repository; "
                    "start with the findings, not with which repository you looked at."
                    if rr.get("lead_shown")
                    else ""
                )
            )

        # Issue #1030 INSIGHT-PULL: surface composted insights when the user
        # asked "what have you learned about X" / pull-mode triggers.
        # Sectioned by confidence band per PM R5 (2026-05-31).
        # Empty-state explicitly surfaced so the floor can respond honestly
        # ("nothing learned yet") per AC, vs. fabricating.
        if "insights" in domain_context:
            ins = domain_context["insights"]
            if ins.get("is_empty", True):
                lines.append(
                    "- Composted insights about this user: NONE YET. "
                    "Say exactly this sentence and nothing after it: "
                    '"I don\'t have any insights about your work yet." '
                    "Do not add a promise, a suggestion or an explanation. "
                    "Do not fabricate."
                )
            else:
                lines.append(
                    f"- Composted insights about this user "
                    f"({ins.get('total_count', 0)} total, sectioned by confidence):"
                )
                # High confidence ≥ 0.75
                high = ins.get("high_confidence", [])
                if high:
                    lines.append(f"  - HIGH CONFIDENCE ({len(high)}):")
                    for i in high[:10]:  # cap per band to avoid bloat
                        expr = i.get("expression", "")[:200]
                        conf = i.get("confidence", 0.0)
                        obs = i.get("observation_count", 0)
                        tags = i.get("topic_tags", []) or []
                        tag_str = f" [tags: {', '.join(tags[:4])}]" if tags else ""
                        lines.append(
                            f'    • "{expr}" (conf={conf:.2f}, ' f"observed {obs}x){tag_str}"
                        )
                # Medium 0.5 ≤ conf < 0.75
                med = ins.get("medium_confidence", [])
                if med:
                    lines.append(f"  - MEDIUM CONFIDENCE ({len(med)}):")
                    for i in med[:10]:
                        expr = i.get("expression", "")[:200]
                        conf = i.get("confidence", 0.0)
                        obs = i.get("observation_count", 0)
                        tags = i.get("topic_tags", []) or []
                        tag_str = f" [tags: {', '.join(tags[:4])}]" if tags else ""
                        lines.append(
                            f'    • "{expr}" (conf={conf:.2f}, ' f"observed {obs}x){tag_str}"
                        )
                # Low < 0.5
                low = ins.get("low_confidence", [])
                if low:
                    lines.append(f"  - LOW CONFIDENCE ({len(low)}):")
                    for i in low[:5]:  # tighter cap on low confidence
                        expr = i.get("expression", "")[:200]
                        conf = i.get("confidence", 0.0)
                        obs = i.get("observation_count", 0)
                        tags = i.get("topic_tags", []) or []
                        tag_str = f" [tags: {', '.join(tags[:4])}]" if tags else ""
                        lines.append(
                            f'    • "{expr}" (conf={conf:.2f}, ' f"observed {obs}x){tag_str}"
                        )
                lines.append(
                    "  - When surfacing these: present them sectioned by "
                    "confidence band. Invite correction at the end — one "
                    "short line in your own words asking them to flag "
                    "anything that sounds off, noting you're still "
                    "learning. Cite specific insights by their expression "
                    "text when relevant. Filter to the topic in the user's "
                    "question if they asked about something specific."
                )
                # #1216 interim (same distrust-unverifiable-claims family as
                # #1331): the system has NO provenance field on insights —
                # nothing in the data above says whether an insight came from
                # live observation or seeded/demo fixtures, so any seed-vs-real
                # framing from the LLM is confabulated. The full fix (a real
                # is_seed/source field) is Production-deferred per the 2026-07-05
                # scope decision on the issue.
                lines.append(
                    "  - PROVENANCE — you CANNOT tell where these insights came "
                    "from (#1216): the data above carries no marker of whether "
                    "an insight was learned from live observation or came from "
                    "seeded/demo data. NEVER characterize any insight as a "
                    "'real observation' versus a 'seed/placeholder/demo entry', "
                    "and never claim some are genuine while others are "
                    "test data — you have no way to verify that distinction. "
                    "If the user asks which are real or where one came from, "
                    "say plainly that you can't verify an insight's origin "
                    "from here, and invite them to correct anything that "
                    "sounds wrong."
                )

        if "calendar_connection" in domain_context:
            # #2112 (CXO's words): the calendar's connection state, stated so the
            # floor says it and offers the connection instead of guessing.
            conn = domain_context["calendar_connection"]
            if isinstance(conn, dict) and conn.get("line"):
                if conn.get("status") == "active":
                    lines.append(f"- Google Calendar is connected: {conn['line']}")
                elif conn.get("status") == "needs_reconnecting":
                    lines.append(f"- {conn['line']}")
                else:
                    lines.append(f"- Google Calendar is not connected: say \"{conn['line']}\"")
                if conn.get("status") != "active" and conn.get("reads"):
                    # Arch (16:08): the #2100 rule's premise on a TEMPORAL turn —
                    # what chat reads once connected, and nothing more.
                    lines.append(
                        f"- What chat reads from Google Calendar once it is connected: "
                        f"{conn['reads']} Never promise more than that."
                    )

        if "calendar" in domain_context:
            cal = domain_context["calendar"]
            if cal.get("next_meeting"):
                m = cal["next_meeting"]
                title = m.get("title", "Untitled")
                start = m.get("start", "unknown")
                lines.append(f'- Next meeting: "{title}" at {start}')
            if cal.get("next_free_block"):
                fb = cal["next_free_block"]
                lines.append(
                    f"- Next free block: {fb.get('start', 'unknown')}, "
                    f"{fb.get('duration_minutes', '?')} minutes"
                )
            if cal.get("time_available_minutes") is not None:
                lines.append(f"- Minutes until next commitment: {cal['time_available_minutes']}")

        if "projects" in domain_context:
            proj = domain_context["projects"]
            if isinstance(proj, dict):
                for name, meta in proj.items():
                    if isinstance(meta, dict):
                        issues = meta.get("open_issues_count")
                        if issues is not None:
                            lines.append(f'- Project "{name}": {issues} open issues')
                        else:
                            lines.append(f'- Project "{name}": tracked')
            elif isinstance(proj, list) and proj:
                for item in proj:
                    # #1530: ContextAssembler emits {"name": ...} dicts — render
                    # the plain name, not the dict repr the LLM used to see.
                    name = item.get("name", "unknown") if isinstance(item, dict) else item
                    lines.append(f'- Project "{name}": tracked')
            elif isinstance(proj, list):
                # #1639 (fix shape proven by #1544): VERIFIED-EMPTY — the
                # owner-scoped projects read ran this turn and found zero
                # rows. Distinct from the key being absent (never gathered).
                # Without this line the floor cannot tell "user has no
                # projects" from "I saw no data" and improvises
                # conversation-scoped hedges over the gap.
                lines.append(
                    "- PROJECTS: none — the user's project list was checked "
                    "this turn and has zero projects. If asked, state it as "
                    "a plain account-level fact: they have no projects "
                    "tracked right now."
                )

        # #1530 (m-44): state the row-derived count explicitly so the LLM never
        # counts a truncated display slice and presents it as the total.
        if "project_count" in domain_context:
            total = domain_context["project_count"]
            proj_list = domain_context.get("projects")
            shown = len(proj_list) if isinstance(proj_list, list) else None
            if total == 0 and shown == 0:
                # #1639: verified-empty already rendered as its own
                # "PROJECTS: none" line above — a bare "count: 0" beside it
                # adds nothing and dilutes the checked-this-turn framing.
                pass
            elif shown is not None and total > shown:
                lines.append(
                    f"- Active project count: {total} (only the first {shown} are listed above)"
                )
            else:
                lines.append(f"- Active project count: {total}")

        # (#1717 note: the projects source-failed directive renders at the
        # single composition site below, derived from SOURCE_FAILED_FLAGS.)

        # #950 iteration: user-anchoring fields from extended _gather_identity_context
        if "user_projects" in domain_context:
            up = domain_context["user_projects"]
            if isinstance(up, list) and up:
                line = f"- User's active projects: {', '.join(str(x) for x in up)}"
                # #1776 (m-44, the #1530 renderer shape): the gatherer caps this
                # list at 5 BEFORE any render exists, so without the count the
                # LLM's denominator silently becomes the cap and the line reads
                # as a complete enumeration.
                _upc = domain_context.get("user_project_count")
                if isinstance(_upc, int) and _upc > len(up):
                    line += f" (that is the first {len(up)} of {_upc} — do not present it as all of them)"
                lines.append(line)

        if "organization" in domain_context:
            org = domain_context["organization"]
            if org:
                lines.append(f"- User's organization: {org}")

        if "recent_topics" in domain_context:
            rt = domain_context["recent_topics"]
            if isinstance(rt, list) and rt:
                lines.append(f"- Recent topics discussed: {'; '.join(str(x) for x in rt[:3])}")

        if "session_turn_count" in domain_context:
            turns = domain_context["session_turn_count"]
            if turns:
                lines.append(f"- Turns in current session so far: {turns}")

        if "priorities" in domain_context:
            p = domain_context["priorities"]
            if p.get("user_priorities"):
                plist = p["user_priorities"]
                if isinstance(plist, list):
                    line = f"- User's stated priorities: {', '.join(str(x) for x in plist)}"
                    # #1776 (m-44): same gather-cap shape as user_projects above
                    # — the assembler slices priorities to 5 and the bare list
                    # read as the user's complete stated set.
                    _upc = domain_context.get("user_priority_count") or p.get("user_priority_count")
                    if isinstance(_upc, int) and _upc > len(plist):
                        line += (
                            f" (that is the first {len(plist)} of {_upc} — do not "
                            "present it as all of them)"
                        )
                    lines.append(line)
            if p.get("urgent_items"):
                # #2458 (CXO's words): counted by the one rule (the priority read
                # filters with ``is_high_priority``).
                lines.append(f"- Open issues marked high priority: {p['urgent_items']}")

        # #951: Surface pending todos with deadline proximity so the floor
        # can answer "what's due?" / "what's next?" with specific references.
        if "pending_todos" in domain_context:
            todos = domain_context["pending_todos"]
            shown_view = domain_context.get(SHOWN_LIST_KEY)
            if isinstance(todos, list) and todos and shown_view:
                # Issue 2747 (Arch 01MAB8K7S0128FR6ER74NM2JPV): a numbered list was
                # shown in this session, so that list, re-read from the rows this turn,
                # is the to-do context. One view: the one the person saw.
                lines.extend(
                    render_shown_list(shown_view, domain_context.get("pending_todo_count"))
                )
            elif isinstance(todos, list) and todos:
                # #1569 per-item vocabulary rule: these arrived through the
                # pending-todos context key — they are 'todos'. The section
                # header keeps them a DISTINCT section from any reminders
                # above (mixed-origin turns render two sections, never one
                # flattened list).
                todo_count = domain_context.get("pending_todo_count", len(todos))
                header = (
                    f"- PENDING TODOS ({todo_count}) — from the user's todo "
                    "list; call each one a 'todo'"
                )
                if domain_context.get("due_reminders"):
                    header += (
                        " (an item also listed under DUE REMINDERS above is "
                        "a 'reminder' — see that block)"
                    )
                # Issue 2698 (Arch 01MA2K5J7VVDN7661WCKJAQE2X): the gather hands the
                # floor a cut of the list with the true count. Say so, for every floor
                # turn, as the priorities block does.
                _shown, _total = unrun_listed_and_total(domain_context)
                if _total > _shown:
                    header += (
                        f" (that is the first {_shown} of {_total} — do not "
                        "present it as all of them)"
                    )
                lines.append(header + ":")
                # Items indent under the section header (#1569 sectioning);
                # the "Pending todo" per-item shape is unchanged.
                for t in todos:
                    text = t.get("text", "(untitled)") if isinstance(t, dict) else str(t)
                    if isinstance(t, dict):
                        proximity = t.get("deadline_proximity", "none")
                        # Issue 2722: the person's due DAY, never the raw UTC
                        # instant (the model restates what it is given), and the
                        # age in attention's words where there is one.
                        due = t.get("due_day") or t.get("due_date")
                        if proximity == "overdue":
                            days_over = int(t.get("days_overdue") or 0)
                            age_part = f", {overdue_age_label(days_over)}" if days_over > 0 else ""
                            lines.append(
                                f"    • Pending todo (OVERDUE, was due {due}{age_part}): {text}"
                            )
                        elif proximity == "due_today":
                            lines.append(f"    • Pending todo (due today): {text}")
                        elif proximity == "due_this_week":
                            lines.append(f"    • Pending todo (due {due}): {text}")
                        elif proximity == "later":
                            lines.append(f"    • Pending todo (due {due}): {text}")
                        else:
                            lines.append(f"    • Pending todo: {text}")
                    else:
                        lines.append(f"    • Pending todo: {text}")
                if domain_context.get(NO_LIST_SHOWN_KEY):
                    lines.append(NO_LIST_SHOWN_FACT)  # issue 2747
            elif isinstance(todos, list) and domain_context.get("pending_todos_in_reminders"):
                # #1997: the list is empty because the #1985 (b) dedup moved
                # every pending todo into the DUE REMINDERS block above — the
                # account's todo list is NOT empty, and the floor must never
                # call it clear (alpha 651756d520, turn 8).
                _count = domain_context.get("pending_todo_count") or domain_context.get(
                    "pending_todos_in_reminders"
                )
                lines.append(
                    f"- PENDING TODOS ({_count}): every pending todo is also a due "
                    "reminder and is listed under DUE REMINDERS above. The todo "
                    "list is NOT empty — never say it is clear or has nothing "
                    "pending; those reminders ARE the todos."
                )
            elif isinstance(todos, list):
                # #1544: VERIFIED-EMPTY — the owner-scoped todo read ran this
                # turn and found zero pending rows. Distinct from the key
                # being absent (never gathered) and from source_failed
                # (checked but errored). Without this line the floor cannot
                # tell "user has no todos" from "I saw no data" and improvises
                # conversation-scoped hedges (PM live 2026-08-09: "nothing's
                # showing up on my end for this conversation").
                lines.append(
                    "- PENDING TODOS: none — the user's todo list was checked "
                    "this turn and has zero pending items. If asked, state it "
                    "as a plain account-level fact: their todo list has no "
                    "pending items right now."
                )

        # (#1717 note: the pending-todos source-failed directive renders at
        # the single composition site below, derived from SOURCE_FAILED_FLAGS.)

        if "completed_todos" in domain_context:
            completed = domain_context["completed_todos"]
            if isinstance(completed, list) and completed:
                # #1639 (m-44): state the row-derived count, never the length
                # of the truncated display slice.
                completed_total = domain_context.get("completed_todo_count", len(completed))
                lines.append(f"- Recently completed todos ({completed_total}):")
                # #1762 (epic-6 sweep): every completed todo we HOLD — the
                # exact shape of the DUE REMINDERS fix two sections above, and
                # in the same place: this is the LLM's own system prompt, the
                # data channel, not `turn.response`. The line above states the
                # row-derived total (#1639) and the `[:5]` then showed five of
                # a held TEN (`_get_completed_todos_cached(limit=10)`), so the
                # prompt asserted a count it had itself made unverifiable — and
                # unlike a user-facing render there is no follow-up turn in
                # which the model could ask for the rest. The gather cap is
                # what bounds the prompt budget; the render cap only removed
                # information the budget had already paid for. GatherOutcome
                # §5b: a render cap may shorten what the user sees; it must
                # never change what the system believes it has.
                for t in completed:
                    if isinstance(t, dict):
                        lines.append(f"    • {t.get('text', '(untitled)')}")
            elif isinstance(completed, list):
                # #1639 (fix shape proven by #1544): VERIFIED-EMPTY — the
                # owner-scoped todo read ran this turn and found zero
                # completed rows. Distinct from the key being absent (never
                # gathered). Without this line the floor cannot tell "user
                # has completed nothing" from "I saw no data" and improvises
                # conversation-scoped hedges over the gap.
                lines.append(
                    "- COMPLETED TODOS: none — the user's todo list was "
                    "checked this turn and has zero completed items. If "
                    "asked, state it as a plain account-level fact: they "
                    "have no completed todos right now."
                )

        # #1717 — the SINGLE source-failed composition site (epic 5 /
        # GatherOutcome opener, 2026-09-12; contract §4 in CXO's GatherOutcome
        # user-facing contract). Everything derives from SOURCE_FAILED_FLAGS;
        # never add a per-flag if-block (AST-enforced by
        # test_source_failed_registry_1717.py).
        #   #1772 (2026-09-25, Arch mechanism ruling + CXO copy ruling, both
        #   2026-09-24): ANY N >= 1 renders through this ONE aggregate
        #   directive, naming exactly the failed checks. The former N == 1 /
        #   N >= 2 split — N == 1 rendering a registered per-source
        #   directive verbatim, N >= 2 rendering the aggregate — is REMOVED.
        #   Arch: the split was a deliberate #1717 decision (N == 1 never had
        #   the additive-pile defect N >= 2 was fixed for), but two nights of
        #   measurement falsified the premise that kept it separate — the
        #   verbatim N == 1 copy leaked an unarmed source at 5/10 (09-15)
        #   then 2/10 (09-24) on anthropic, while the aggregate shape scored
        #   0/25 across both providers. CXO: the wording below is the
        #   N-agnostic rewrite (replacing four plural-presupposing phrases —
        #   "any of these", "naming them together", "any of them", the
        #   plural "these" — the original aggregate copy carried, which read
        #   as meaningless rather than merely awkward at N == 1), verbatim,
        #   binding, do not paraphrase.
        # Issue 2417: the one composition site still iterates the registry here (the
        # #1717 pin), through the rule the scope guard's armed set also uses.
        _github_already_said = github_unavailable_by_context(domain_context)
        _failed_sources = [
            entry
            for entry in SOURCE_FAILED_FLAGS
            if failure_is_reported(entry, domain_context, _github_already_said)
        ]
        if _failed_sources:
            _failed_names = ", ".join(entry.check_name for entry in _failed_sources)
            lines.append(
                f"- DATA CHECKS FAILED this turn — could not check: "
                f"{_failed_names}. If this becomes relevant, name what "
                "wasn't checked in ONE sentence — never one caveat per "
                "item. Don't claim it's empty or fine, and never invent "
                "details to fill the gap."
            )
            # #1717 wrinkle 1 (CXO copy, 2026-09-01 — verbatim from the
            # directive memo; BINDING, do not paraphrase): scope the failure
            # report to EXACTLY the checks reported above. The 1-flag live
            # probe caught the model hedging about projects/todos when only
            # reminders had failed — reporting failures that did not happen.
            # Absent context ≠ failed check (#1425's distinction, leaking in
            # the opposite direction). Rides ONCE, directly after the failure
            # report, so "listed as FAILED above" is literally true for any
            # armed subset.
            lines.append(
                "- Name ONLY the checks explicitly listed as FAILED above. Do "
                "not mention any other data source. If something was not "
                "checked this turn, say nothing about it — never imply a "
                "source failed when it was simply not consulted."
            )

        # #983: Surface blocked items (open GitHub issues labeled
        # `status: blocked`) for "what's blocked?" / "what's waiting on
        # something?" type queries.
        if "blocked_items" in domain_context:
            blocked = domain_context["blocked_items"]
            if isinstance(blocked, list) and blocked:
                total = domain_context.get("blocked_count", len(blocked))
                # #1778: a capped census renders as a floor, never an exact total.
                if domain_context.get("blocked_count_capped"):
                    total = f"{total}+"
                lines.append(f"- Blocked items ({total} open issues labeled status: blocked):")
                for b in blocked[:10]:
                    if isinstance(b, dict):
                        num = b.get("number", "?")
                        title = b.get("title", "(untitled)")
                        lines.append(f"    • #{num}: {title}")

        # #985: Surface active GitHub milestones (sprint tracking). Sorted
        # by due_on asc (nearest deadline first). Counts only; floor can
        # compose "MVP due 2026-05-27 has 75 open of 755 total" answers.
        if "active_milestones" in domain_context:
            milestones = domain_context["active_milestones"]
            if isinstance(milestones, list) and milestones:
                total = domain_context.get("active_milestone_count", len(milestones))
                lines.append(f"- Active milestones ({total} open):")
                for m in milestones:
                    if isinstance(m, dict):
                        title = m.get("title", "(untitled)")
                        due = m.get("due_on") or "no due date"
                        open_n = m.get("open_issues", 0)
                        closed_n = m.get("closed_issues", 0)
                        lines.append(
                            f'    • "{title}" — due {due}; {open_n} open / {closed_n} closed'
                        )

        # #986: Surface recent activity (GitHub issues + PRs, calendar events,
        # Slack messages in the last 7 days). #2142 (Arch 10-22 21:28): the feed
        # is merged, so each item renders under its OWN source's heading, counts
        # are per source, and only the capped source (GitHub's one page) gets "+".
        if "recent_activity" in domain_context:
            lines.extend(_render_recent_activity(domain_context))

        # #1226 Phase 3 (honest degradation): no GitHub repo is configured — distinct
        # from "repo configured, zero open issues". Tell the user to set one rather than
        # implying they have no work to do.
        if domain_context.get("github_repo_unconfigured"):
            lines.append(
                "- GitHub repository: not configured for this user. If asked what to "
                "work on or about issues/priorities, say no GitHub repo is connected "
                "yet and to set a default repo in Settings → Integrations → GitHub — "
                "do not imply they simply have zero open issues."
            )

        # #1547 (audit F2): github_connected was computed by the STATUS/PRIORITY
        # gatherer and then DROPPED here (comment-only) — render it, both ways.
        # #2072 follow-up (Arch's ruling; CXO's words, 2026-10-17): a connection GitHub
        # has rejected needs reconnecting, and the line deliberately never says
        # "connected", so the floor cannot answer "what's connected?" with GitHub.
        if "github_connected" in domain_context:
            if not domain_context["github_connected"]:
                # Issue 2489 row (a) (CXO's words, mail 01M8T0P8TY; Arch 01M8T1R2WW): on
                # a GUIDANCE turn CXO's line, with its instruction, renders IN PLACE OF
                # the data-only line (two lines about one fact with different scopes is a
                # pair the floor averages). Every other turn keeps 2414 and 2417's words.
                if domain_context.get("github_not_connected_instruction"):
                    lines.append(GITHUB_NOT_CONNECTED_GUIDANCE_LINE)
                else:
                    lines.append(
                        "- GitHub: not connected (issue/PR data unavailable until connected)"
                    )
            elif domain_context.get("github_needs_reconnecting"):
                # Issue 2489 row (c) (Arch 01M8TA75R1): on a GUIDANCE turn, 2072's line
                # plus one sentence, "Don't offer GitHub work." Every other turn keeps
                # 2072's line as it is.
                if domain_context.get("github_needs_reconnecting_instruction"):
                    lines.append(GITHUB_NEEDS_RECONNECTING_GUIDANCE_LINE)
                else:
                    lines.append(GITHUB_NEEDS_RECONNECTING_FLOOR_LINE)
            elif domain_context.get("github_app_not_installed"):
                # Issue 2489 row (d) (Arch 01M8VKDY85): the install fact governs, in
                # place of the connected line. No repository line follows it.
                lines.append(
                    github_app_not_installed_floor_line(domain_context["github_app_not_installed"])
                )
            else:
                lines.append("- GitHub: connected")
                # Issue 2489 row (b) (Arch 01M8SZ0T18; CXO's words 01M8SZ7H31): the
                # repository this account uses, from the read the Settings page shows.
                _repo = domain_context.get("github_default_repository")
                if _repo:
                    lines.append(
                        github_repository_floor_line(
                            _repo, domain_context.get("github_default_repository_source")
                        )
                    )

        # #1155: high-priority open issues — the "what should I focus on"
        # candidates. Surfaced so the PRIORITY floor reasons over real issues
        # instead of flooring as "no project visibility" despite github_connected.
        if "high_priority_issues" in domain_context:
            hp = domain_context["high_priority_issues"]
            if isinstance(hp, list) and hp:
                total = domain_context.get("open_issue_count", len(hp))
                # #1778: floor, not total, when the source page was full.
                if domain_context.get("open_issue_count_capped"):
                    total = f"{total}+"
                lines.append(open_issues_heading(hp, total))
                for it in hp:
                    if isinstance(it, dict):
                        num = it.get("number", "?")
                        title = it.get("title", "(untitled)")
                        # #2458 (CXO): the one phrase, only where the issue carries
                        # a label from the one set; never a label's raw name.
                        tag = (
                            f" [{HIGH_PRIORITY_PHRASE}]"
                            if is_high_priority(it.get("labels"))
                            else ""
                        )
                        lines.append(f"    • #{num}{tag}: {title}")

        # Issue #911 Phase 2: New context keys from ContextAssembler
        if "capabilities" in domain_context:
            caps = domain_context["capabilities"]
            if isinstance(caps, list) and caps:
                # #1428: one bullet per line — capability lines are ledger-derived
                # and carry quoted example asks, which a comma-join mangles.
                lines.append("- Piper's capabilities (with example asks the user can say):")
                for cap in caps:
                    lines.append(f"    • {cap}")
                # #1632: context_assembler decorates OUTWARD-action lines with
                # capability_legibility's marker phrase (see
                # capability_answer_lines_with_outwardness); state the
                # absence-means-private convention ONCE here (legend
                # position), never repeated per line, and tell the model not
                # to paraphrase the marker away — the #1632 live FAIL was the
                # marker never reaching the prompt at all, but a second
                # failure mode (the LLM dropping it in composition) is
                # cheap to guard against here too.
                from services.intent_service.capability_legibility import (
                    OUTWARDNESS_CONVENTION,
                    describe_outwardness,
                )
                from services.shared_types import Outwardness

                _outward_marker = describe_outwardness(Outwardness.OUTWARD)
                if any(_outward_marker in cap for cap in caps):
                    lines.append(f"  {OUTWARDNESS_CONVENTION}")
                    lines.append(
                        "  When you mention an action marked visible to others, "
                        "keep that exact marker phrase — never paraphrase or drop it."
                    )

        if "integrations" in domain_context:
            integrations = domain_context["integrations"]
            if isinstance(integrations, list) and integrations:
                # #1547 (audit F2): render BOTH directions — "GitHub connected;
                # Notion isn't" — never omit the line. The old render dropped
                # everything when nothing was active, which (combined with the
                # #784 constant-false registry) made the floor blind to
                # integration state entirely.
                # #2100: the display set and what chat READS per connector live in
                # capability_legibility, written by code beside the readers.
                from services.integrations.integration_status_service import (
                    offered_connectors,
                )
                from services.intent_service.capability_legibility import (
                    INTEGRATION_DISPLAY as display,
                )
                from services.intent_service.capability_legibility import chat_reads_line

                _offered = offered_connectors()

                def _disp(name: object) -> str:
                    return display.get(str(name), str(name).title())

                connected = [
                    _disp(i.get("name"))
                    for i in integrations
                    if isinstance(i, dict) and i.get("status") == "active"
                ]
                # #2072 follow-up: a connection GitHub has rejected is neither
                # connected nor absent; it gets its own line.
                needs_reconnect = [
                    _disp(i.get("name"))
                    for i in integrations
                    if isinstance(i, dict) and i.get("status") == "needs_reconnecting"
                ]
                # #2151 ISS-STATUS: a check that couldn't run is neither connected nor
                # absent; it gets its own line and is never listed as "Not connected".
                unchecked = [
                    _disp(i.get("name"))
                    for i in integrations
                    if isinstance(i, dict) and i.get("status") == "check_failed"
                ]
                not_connected = [
                    _disp(i.get("name"))
                    for i in integrations
                    if isinstance(i, dict)
                    and i.get("status") not in ("active", "needs_reconnecting", "check_failed")
                    # Issue 2419 (Arch 01M832SQEC): only what this host offers is
                    # ever called available. Read at call time (staging adds Notion).
                    and str(i.get("name")) in _offered
                ]
                if connected or not unchecked:
                    # "none" only on a verified read: with a check failed and nothing
                    # confirmed, the line is left out rather than said as "none".
                    lines.append(
                        "- Connected integrations: "
                        + (", ".join(connected) if connected else "none")
                    )

                if needs_reconnect:
                    # Never says "connected" (CXO, 2026-10-17): see the GitHub line above.
                    # CXO 2026-11-22 (01M82SPNM3, issue 2417): no cause here either.
                    lines.append(
                        "- Needs reconnecting (reconnect in Settings → Integrations): "
                        + ", ".join(needs_reconnect)
                    )
                if not_connected:
                    lines.append(
                        "- Not connected (available in Settings): " + ", ".join(not_connected)
                    )
                    # #2112 (CXO's words): the sentence to use for a connector that
                    # is not connected, so the floor says so and offers the connection.
                    from services.intent_service.capability_legibility import (
                        not_connected_line,
                    )

                    for i in integrations:
                        if not isinstance(i, dict) or i.get("status") in (
                            "active",
                            "needs_reconnecting",
                            "check_failed",
                        ):
                            continue
                        if str(i.get("name")) not in _offered:
                            continue  # issue 2419: no connect sentence for it either
                        _line = not_connected_line(str(i.get("name")))
                        if _line:
                            lines.append(f"  - {_disp(i.get('name'))}: say \"{_line}\"")
                # #2100: what chat can read from each, connected or not, from code
                # (the model must never fill this in). An empty declaration renders
                # the can't-read sentence (CXO's words).
                lines.append("- What chat reads from each integration:")
                for i in integrations:
                    if not isinstance(i, dict) or not i.get("name"):
                        continue
                    key = str(i.get("name"))
                    # Arch 01M8350YSD (issue 2419's class): no read line for a
                    # connector this host doesn't offer, unless the person has a
                    # binding to it (then they are still told the truth about it).
                    if key not in _offered and i.get("status") not in (
                        "active",
                        "needs_reconnecting",
                    ):
                        continue
                    lines.append(f"  - {_disp(key)}: {chat_reads_line(key)}")

        if "trust_profile" in domain_context:
            tp = domain_context["trust_profile"]
            if isinstance(tp, dict):
                stage = tp.get("stage", "unknown")
                lines.append(f"- Trust relationship stage: {stage}")
                interaction_count = tp.get("interaction_count")
                if interaction_count is not None:
                    lines.append(f"- Interactions so far: {interaction_count}")

        if "conversation_history_summary" in domain_context:
            chs = domain_context["conversation_history_summary"]
            if isinstance(chs, dict):
                turn_count = chs.get("turn_count", 0)
                if turn_count > 0:
                    lines.append(f"- Conversation turns this session: {turn_count}")
                recent = chs.get("recent_topics", [])
                if recent:
                    lines.append(f"- Recent topics: {'; '.join(recent[:3])}")

        lines.append("]")

        # Only return if we have actual context beyond the wrapper
        if len(lines) <= 2:
            return ""
        return "\n".join(lines)

    async def respond(self, ctx: FloorContext) -> FloorResponse:
        """
        Generate a conversational floor response.

        Args:
            ctx: FloorContext with user message and available context

        Returns:
            FloorResponse with LLM-generated message and instrumentation data
        """
        note_floor_takes_turn()  # issue 2786: the one set site of the floor mark
        ended = released_turn_tail(ctx.session_id)  # issue 2746 part 2
        if ended is not None:  # a closed question and no request: code's sentence, no model
            return FloorResponse(
                message=ended,
                floor_hit=True,
                original_category=ctx.intent_category,
                original_action=ctx.intent_action,
                confidence=ctx.intent_confidence,
                user_message=ctx.user_message,
            )
        # Issues 2835 and 2841 (Arch, decisions.log 2026-12-25 13:29): a write verb
        # with no noun that the router answered "clarify" is not the model's to
        # answer. Code's fixed line, no model, no write.
        from services.intent_service.write_verb_guard import write_verb_guard_line

        guarded = write_verb_guard_line(ctx.user_message)
        if guarded is not None:
            return FloorResponse(
                message=guarded,
                floor_hit=True,
                original_category=ctx.intent_category,
                original_action=ctx.intent_action,
                confidence=ctx.intent_confidence,
                user_message=ctx.user_message,
            )
        ctx = await with_shown_list_view(ctx)  # issue 2747: the list the person saw
        system_prompt = await self._get_system_prompt(ctx)
        # #2236 (ADR-080): on the capability answer, code renders the capability
        # claims (the #1428 ledger lines) and the connection state (the #1547
        # status read) AFTER the model replies; the model sees neither, and
        # issue 2798 discards its reply whole (see capability_answer.py).
        capability_turn = is_capability_turn(ctx.intent_action, ctx.domain_context)
        if capability_turn:
            model_ctx = dataclasses.replace(
                ctx,
                domain_context={
                    k: v
                    for k, v in (ctx.domain_context or {}).items()
                    if k not in _CAPABILITY_RENDERED_KEYS
                },
            )
            prompt = f"{self._build_prompt(model_ctx)}\n\n{CAPABILITY_TURN_INSTRUCTION}"
        else:
            prompt = self._build_prompt(ctx)

        # Issue #1032 INSIGHT-PUSH Step 4: detect NL session-mute trigger
        # in the user's current message. If detected, flip session state
        # so subsequent maybe_push calls (this turn + future turns) return None.
        # State is process-local per R2 disposition (2026-05-31) and naturally
        # resets when the session_id changes (new browser session → new state).
        if ctx.session_id and ctx.user_message:
            try:
                from services.mux.push_mode import is_session_mute_trigger

                if is_session_mute_trigger(ctx.user_message):
                    self._push_session_state.setdefault(ctx.session_id, {})
                    self._push_session_state[ctx.session_id]["mute_active"] = True
                    # #2189 row 11: the mute rides the persisted conversation
                    # slice too, so a restart does not quietly undo it.
                    _record_push_mute_on_slice(ctx.session_id, ctx.user_id)
                    logger.info(
                        "push_session_muted",
                        session_id=ctx.session_id,
                        user_id=ctx.user_id,
                    )
            except Exception as e:
                logger.warning(
                    "push_mute_detection_error",
                    error=str(e),
                    session_id=ctx.session_id,
                )

        try:
            llm = self._get_llm_client()
            # Arch 01M8JMHDR6 (2026-11-28): which model answered. Nothing a seat could
            # read said so, and a rerun had measured a prompt no tester is served. The
            # client fills this (#1620); model and provider only, never content.
            _served: Dict[str, str] = {}
            message = await llm.complete(
                task_type="conversation",
                prompt=prompt,
                system=system_prompt,
                user_id=ctx.user_id,  # #1415: per-user provider selection
                served=_served,
            )
            # Arch 2026-12-01 (01M8SGX7V7): this was an info line, and the hosts run the
            # root logger at WARNING, so it never reached beta's log. It goes through the
            # evidence logger now (#2350), with no text, no user id and no session id:
            # the two names and the route are enough to tally which model testers get.
            served_model = _served_model(_served)
            try:
                from services.infrastructure.logging.evidence import evidence

                evidence(
                    "floor_reply_served_model",
                    provider=_served.get("provider"),
                    model=_served.get("model"),
                    intent_category=ctx.intent_category,
                    intent_action=ctx.intent_action,
                )
            except Exception as e:  # silent-ok: logged; an evidence line must never fail the reply
                logger.warning("floor_reply_served_model_evidence_failed", error=str(e))

            # #1570: internal scaffolding is structurally unrenderable in user
            # copy — strip it here, at the single seam every floor reply
            # passes through, and log so prompt-discipline regressions stay
            # visible (a silent strip would hide the model drifting back into
            # scaffolding imitation).
            message, scaffolding_stripped = strip_scaffolding_artifacts(message)
            if scaffolding_stripped:
                logger.warning(
                    "floor_scaffolding_stripped",
                    blocks=scaffolding_stripped,
                    session_id=ctx.session_id,
                    user_id=ctx.user_id,
                    intent_category=ctx.intent_category,
                )
            # #1571: unfilled template slots ("#[issue number]") are a
            # fabricated-success tell — replaced with deterministic honesty
            # at the same single seam. Logged loudly: each hit is a live
            # fabrication the #1331 prompt rule failed to prevent.
            message, placeholder_slots = strip_placeholder_slots(message)
            if placeholder_slots:
                logger.warning(
                    "floor_placeholder_slot_stripped",
                    slots=placeholder_slots,
                    session_id=ctx.session_id,
                    user_id=ctx.user_id,
                    intent_category=ctx.intent_category,
                )

            # #1772 residual — post-compose SCOPE GUARD (CXO ruled build,
            # Arch ruled the mechanism sound, both 2026-09-25; see
            # services/intent_service/scope_guard.py for the full defect
            # history and classifier). Runs ONLY when this turn armed at
            # least one SOURCE_FAILED_FLAGS check — a turn with nothing
            # armed never scans (zero cost). The armed set is derived here,
            # from the same registry _format_domain_context used to build
            # the prompt's failure directive, so the guard checks the reply
            # against exactly what the prompt was allowed to claim.
            armed_check_names = tuple(
                entry.check_name for entry in reported_failed_sources(ctx.domain_context)
            )
            # Issue 2414 (Arch 2026-11-22, 01M82F5PKR and 01M82G948F): when this
            # turn's context told the floor GitHub needs reconnecting, or is not
            # connected, "GitHub needs reconnecting, so issue and PR data is
            # unavailable" is TRUE, and dropping it removed the one sentence that
            # says how to fix things (replay: 9 of 12 replies). Read from the same
            # keys ``_format_domain_context`` renders its GitHub line from, so the
            # guard and the prompt cannot disagree. The prompt is unchanged; only
            # what the guard will not drop widens.
            context_true_check_names = (
                ("GitHub",) if github_unavailable_by_context(ctx.domain_context) else ()
            )
            message, scope_guard_dropped = apply_scope_guard(
                message,
                armed_check_names,
                session_id=ctx.session_id,
                user_id=ctx.user_id,
                intent_category=ctx.intent_category,
                context_true_check_names=context_true_check_names,
            )

            logger.info(
                "conversational_floor_hit",
                session_id=ctx.session_id,
                user_id=ctx.user_id,
                intent_category=ctx.intent_category,
                intent_action=ctx.intent_action,
                intent_confidence=ctx.intent_confidence,
                response_length=len(message),
                denial_mode=ctx.denial_mode,  # #992 Phase B
                denial_category=ctx.denial_category if ctx.denial_mode else None,
            )

            # Issue #1032 INSIGHT-PUSH Step 3: maybe_push integration.
            # Call AFTER primary LLM response composed; if eligibility gates
            # pass, append framed insight + affordances per format_push_for_chat.
            # Skipped for:
            #   - Pull-mode (#1030) intents — would double-surface insights
            #   - Denial mode (#992) — ethics decline shouldn't get push appendage
            #   - Sessions in NL-detected mute state (just flipped or already on)
            #   - Caller's own opt-out (no user_id or no session_id)
            try:
                if not capability_turn:  # #2236: the rendered block is the whole reply
                    message = await self._maybe_append_push(message, ctx)
            except Exception as e:
                logger.warning(
                    "push_integration_error",
                    error=str(e),
                    session_id=ctx.session_id,
                    user_id=ctx.user_id,
                )
                # Fail-graceful: push errors do NOT degrade the primary response.

            # #1855: the ask-only-when-armed contract, enforced at the single
            # seam every floor reply passes through. The floor's LLM prose is
            # the one producer of offers that touches NEITHER arming rail, so
            # an offer-shaped question it composes promises a binding the
            # acceptance predicate will correctly refuse to honour (PM live
            # 2026-09-23). Runs LAST — after the push appendage — so the whole
            # user-facing reply is covered, not just the LLM's half.
            #
            # Layer 2 (2026-09-24): with an arming callback threaded, a
            # question whose command TIER-1 BINDS is ARMED here instead of
            # rewritten — the floor may ask what it has armed. Without the
            # callback this is layer 1, byte for byte.
            # #2080: a floor-bound add-project NAME must be drawn from the user's
            # own words (this turn or a recent user turn, e.g. the armed name
            # answer) before the seam may arm it: the #1976 guard, factored.
            recent_user_turns = " ".join(
                str(t.get("content", ""))
                for t in (ctx.conversation_history or [])[-6:]
                if t.get("role") == "user"
            )
            message, unarmed_offers = enforce_armed_offers(
                message,
                armed_offer=ctx.armed_offer,
                session_id=ctx.session_id,
                user_id=ctx.user_id,
                intent_category=ctx.intent_category,
                intent_action=ctx.intent_action,
                arm_offer=ctx.arm_offer,
                user_text=f"{ctx.user_message or ''} {recent_user_turns}".strip(),
                # #2311 (CXO 16:45): a turn that failed a read never loses its lead.
                read_failed=any(
                    (ctx.domain_context or {}).get(entry.flag) for entry in SOURCE_FAILED_FLAGS
                ),
            )
            if unarmed_offers:
                logger.warning(
                    "floor_unarmed_offer_enforced",
                    rewrites=unarmed_offers,
                    session_id=ctx.session_id,
                    user_id=ctx.user_id,
                    intent_category=ctx.intent_category,
                )

            if capability_turn:
                # #2236, issue 2798: the code-rendered block and nothing else;
                # whatever the model wrote on this turn is gone.
                message = compose_capability_reply(message, ctx.domain_context or {})

            # #2042 rung 2 (Arch's diagnosis 2026-10-28), LOG-ONLY: record what
            # the finished reply enumerates against what the prompt carried and
            # which record reads the assembler ran, so the class ("record claims
            # from context slices with no read of the asked scope") is measured
            # over served turns before anyone decides to redact. Runs LAST so it
            # sees the reply the user sees. Never changes the message; never
            # breaks the turn (#1423 discipline).
            _response_provenance = self._build_response_provenance(ctx)
            try:
                _listed = listed_records_event(
                    message,
                    prompt,
                    ctx.domain_context_provenance,
                    ctx.domain_context,
                    ctx.conversation_history,
                    ctx.user_message,
                )
                if _listed:
                    # HOST, 2026-12-18 (01MA54EKE8ZV4T4E8E27D5VPFE): the log line
                    # carries numbers and labels only. ``reference_relations`` is
                    # keyed by the titles of the person's own repository
                    # milestones, so the log gets two counts in its place and the
                    # titles never sit in a log beside the session and user ids.
                    _relations = _listed.get("reference_relations") or {}
                    _pairs = [
                        held for by_title in _relations.values() for held in by_title.values()
                    ]
                    logger.info(
                        "floor_record_references",
                        session_id=ctx.session_id,
                        user_id=ctx.user_id,
                        intent_category=ctx.intent_category,
                        intent_action=ctx.intent_action,
                        **{k: v for k, v in _listed.items() if k != "reference_relations"},
                        reference_relation_count=len(_pairs),
                        unsupported_relation_count=sum(1 for held in _pairs if not held),
                    )
                    # #2042 retention (Arch 2026-10-29 09:06): the log line
                    # lives about 100 lines on Fly and nothing ships it, so the
                    # 10-28 "week of events" could never be collected. The whole
                    # payload rides the turn's provenance, which the turn save
                    # already nests into conversation_turns.metadata (per
                    # conversation, per principal, encrypted; no migration). Six
                    # of its keys are numbers, key names and counts. The seventh,
                    # ``reference_relations``, holds milestone titles from the
                    # person's connected repository; it is stored with the turn
                    # and never logged. No message text and no reply text.
                    _response_provenance = dict(_response_provenance or {})
                    _response_provenance["record_references"] = dict(_listed)
            except Exception as e:  # silent-ok: LOGGED; a measurement must never break the turn
                logger.warning(
                    "floor_record_references_error",
                    error=str(e),
                    session_id=ctx.session_id,
                )
            return FloorResponse(
                message=message,
                floor_hit=True,
                original_category=ctx.intent_category,
                original_action=ctx.intent_action,
                confidence=ctx.intent_confidence,
                user_message=ctx.user_message,
                provenance=_response_provenance,
                scope_guard_dropped=scope_guard_dropped,
                served_model=served_model,
            )

        except LLMKeyRequiredError:
            # #1809: a key refusal is a correct ANSWER, not an LLM outage to be
            # degraded into fallback copy. `_process_intent_internal` already
            # re-raises this family (#1816); catching it here would strand the
            # honest refusal one frame below that carve-out. On the web path the
            # resolver refuses BEFORE the floor ever runs, so this changes
            # nothing there — it exists for entry points (Slack inbound, #1809)
            # where the unbound chokepoint raise happens mid-turn.
            raise
        except Exception as e:
            # #940: Classify error to provide actionable fallback
            error_type = _classify_llm_error(e)
            fallback_messages = {
                # #1824: the four buckets that replaced "auth" — the honest
                # sentence differs per cause, which is why each has its own.
                "rejected_credential": FLOOR_FALLBACK_REJECTED_CREDENTIAL,
                "insufficient_permission": FLOOR_FALLBACK_INSUFFICIENT_PERMISSION,
                "not_configured": FLOOR_FALLBACK_NOT_CONFIGURED,
                "config_endpoint": FLOOR_FALLBACK_CONFIG_ENDPOINT,
                "no_provider": FLOOR_FALLBACK_NO_PROVIDER,
                "transient": FLOOR_FALLBACK_TRANSIENT,
                "consent_unreadable": FLOOR_FALLBACK_CONSENT_UNREADABLE,  # #1816
                "quota_exhausted": FLOOR_FALLBACK_QUOTA,  # #1870
                "usage_limit": FLOOR_FALLBACK_USAGE_LIMIT,  # #2107
            }
            fallback_message = fallback_messages.get(error_type, FLOOR_FALLBACK_TRANSIENT)
            if error_type == "usage_limit":
                # #2107: the dated form when the error text carries the reset date.
                from services.ui_messages.user_friendly_errors import usage_limit_sentence

                fallback_message = usage_limit_sentence(str(e))

            logger.error(
                "conversational_floor_error",
                error=str(e),
                error_type=error_type,
                session_id=ctx.session_id,
                intent_category=ctx.intent_category,
            )
            return FloorResponse(
                message=fallback_message,
                floor_hit=True,
                original_category=ctx.intent_category,
                original_action=ctx.intent_action,
                confidence=ctx.intent_confidence,
                user_message=ctx.user_message,
                provenance=self._build_response_provenance(ctx),
            )

    def _build_response_provenance(self, ctx: FloorContext) -> Dict[str, Any]:
        """Issue #1030 R4: build the provenance dict for FloorResponse.

        Source-declarative: the floor knows WHAT IT FED to the LLM (the keys
        in ctx.domain_context). Provenance for a key represents where that
        fact came from (gatherer + identifier + fetch_timestamp). We do NOT
        infer what the LLM actually USED; we capture what was available.

        Per the design's R5 mitigation: keys we actually rendered in
        _format_domain_context are the set whose provenance gets captured.
        For MVP we approximate this as "keys that are in domain_context AND
        in domain_context_provenance" — both must be present to count as
        "the floor had this and knew where it came from."

        Returns dict suitable for ConversationContext.turn_provenance[turn.id].
        Empty dict (not None) when nothing to capture.
        """
        if not ctx.domain_context or not ctx.domain_context_provenance:
            return {}

        provenance: Dict[str, Any] = {}
        for key in ctx.domain_context.keys():
            if key in ctx.domain_context_provenance:
                provenance[key] = ctx.domain_context_provenance[key]
        return provenance

    def _get_llm_client(self):
        """Get LLM client, initializing if needed."""
        if self.llm_client is not None:
            return self.llm_client
        # Lazy import to avoid circular dependencies
        from services.llm.clients import LLMClient

        self.llm_client = LLMClient()
        return self.llm_client

    async def revise_draft(
        self,
        *,
        user_message: str,
        draft: str,
        user_id: Optional[str],  # #2131: no default
    ) -> str:
        """#1837 shape 3: apply a free-form edit request to a draft artifact.

        The floor is the ONE place free-form language understanding lives —
        the standup flow's `_apply_refinement` substring matcher was a
        parallel toy NLU that each keyword patch deepened (Arch concur,
        2026-09-20), and it is retired onto this seam. This is an ARTIFACT
        operation, not a chat turn: it shares the floor's identity base and
        LLM path (per-user provider selection, the user's own key — #1415/
        #1819) but deliberately skips the conversational apparatus (push,
        manifest, provenance, history).

        Returns the revised draft text. The CALLER owns honesty about the
        result (#1836's verified-diff rule): an unchanged return means "no
        applicable change", a refusal (`LLMKeyRequiredError`) propagates so
        the flow can say honestly that free-form edits spend the user's key.

        #1855 layer 2, DELIBERATELY LOG-ONLY: this surface gets the detector as
        a GUARD, never the rewrite and never the arming path. Its offers are
        armed by the standup conversation itself (an active conversation is
        claimed above classification), so it is not an unarmed-offer surface
        today — and its output is a DRAFT ARTIFACT, not chat copy, so rewriting
        it would edit the user's document. The log tells us whether it ever
        asks an unarmed question; if it does, that is evidence for a ruling,
        not a silent mutation.
        """
        system = FLOOR_DRAFT_REVISION_INSTRUCTION
        prompt = (
            f"Current draft:\n{draft}\n\n" f"Requested change:\n{user_message}\n\n" "Revised draft:"
        )
        llm = self._get_llm_client()
        revised = await llm.complete(
            task_type="conversation",
            prompt=prompt,
            system=system,
            user_id=user_id,
        )
        revised = (revised or "").strip()
        # The output contract forbids fences, but strip them if the model
        # drifts — a fenced draft would diff as changed and render as fences.
        if revised.startswith("```"):
            revised = re.sub(r"^```[a-z]*\n?", "", revised)
            revised = re.sub(r"\n?```$", "", revised).strip()
        out = revised or draft
        for offer in detect_offer_questions(out):
            logger.warning(
                "floor_offer_in_revise_draft",
                sentence=offer.sentence,
                offered_action=offer.predicate,
                user_id=user_id,
            )
        return out

    async def _maybe_append_push(self, primary_message: str, ctx: FloorContext) -> str:
        """Issue #1032 INSIGHT-PUSH: call maybe_push and append payload if eligible.

        Skips push for:
          - Pull-mode intent (MEMORY/pull_insights) — insights already surfaced
          - Denial mode (#992) — boundary decline shouldn't carry push appendage
          - Missing user_id or session_id — no per-user gating possible
          - Sessions whose mute_active flag is True (per Step 4 NL detection)

        Cooldown:
          - Tracks last_push_at per session in _push_session_state
          - maybe_push's right-moment gate honors this for anti-spam

        Returns:
            Possibly-augmented response. On any error or non-eligibility,
            returns the original primary_message unchanged.
        """
        # Guard: missing required identifiers
        if not ctx.user_id or not ctx.session_id:
            return primary_message

        # Guard: pull-mode (already surfaced via domain_context)
        if (ctx.intent_category or "").upper() == "MEMORY" and (
            ctx.intent_action or ""
        ) == "pull_insights":
            return primary_message

        # Guard: denial mode — boundary decline shouldn't carry push
        if ctx.denial_mode:
            return primary_message

        # Read session state (mute + cooldown)
        sess = self._push_session_state.setdefault(ctx.session_id, {})
        mute_active = bool(sess.get("mute_active", False)) or _push_muted_on_slice(
            ctx.session_id, ctx.user_id
        )
        last_push_at = sess.get("last_push_at")

        try:
            from services.mux.push_mode import (
                PushContext,
                format_push_for_chat,
                maybe_push,
            )

            push_ctx = PushContext(
                user_id=ctx.user_id,
                user_message=ctx.user_message,
                # context_entities + context_topics: empty for MVP; relevance
                # gate in push_mode will fall back to general candidate ranking.
                # Future enhancement: extract topic tags from current turn.
                context_entities=[],
                context_topics=[],
                session_mute_active=mute_active,
                last_push_at=last_push_at,
            )

            payload = await maybe_push(push_ctx)
            if payload is None:
                return primary_message

            # Eligibility passed: format + append + update cooldown state
            augmented = format_push_for_chat(primary_message, payload)
            sess["last_push_at"] = datetime.now(timezone.utc)
            # Issue #1030 R4 Step 8: stash push provenance for the caller
            # (intent_service Step 6 code) to merge into turn_provenance after
            # respond() returns. We can't write directly to turn_provenance
            # here because the floor doesn't have a handle to ConversationContext;
            # stashing on session-state is the cleanest cross-call channel.
            sess["last_push_provenance"] = {
                "insight_id": payload.insight_id,
                "source": "InsightJournal.get_unsurfaced",
                "selection_reason": "highest_relevance_score",
                "relevance_score": payload.relevance_score,
                "context_entities_matched": payload.context_entities_matched,
                "fetch_timestamp": sess["last_push_at"].isoformat(),
            }
            logger.info(
                "push_appended_to_response",
                session_id=ctx.session_id,
                user_id=ctx.user_id,
                insight_id=payload.insight_id,
                relevance_score=payload.relevance_score,
            )
            return augmented
        except Exception as e:
            logger.warning(
                "maybe_push_error",
                error=str(e),
                session_id=ctx.session_id,
                user_id=ctx.user_id,
            )
            return primary_message
