"""Offer-shaped-question enforcement at the conversational floor's output seam (#1855).

**The contract (CXO, ratified by Arch 2026-09-23):** *the floor may SUGGEST an
action in the imperative, but may only ASK "want me to X?" when X is armed this
turn.* An unarmed offer-question is a contract violation, not a style choice.

**The defect this closes.** PM, 2026-09-23, twice: the floor composed
*"Want me to add 'One Job' with the Design-in-Product/one-job repo to your
projects now?"*, PM answered *"Yes, please."*, and nothing was armed — so the
bare affirmative had nothing to bind to and the honest no-result fallback fired.
The acceptance predicate's exactly-armed rule (``acceptance.py``, #1694 (b)) is
the CORRECT half: it refused to bind a "yes" to a guessed action. The *offer*
was the lie, and the fix belongs on the producer side.

**Where this sits.** ``TestUnarmedAskSiteRatchet`` (#1766) censuses
question-emitting sites STATICALLY and names its own boundary honestly:

    "...and above all LLM FREE TEXT — the conversational floor can generate a
    question in prose at runtime; no static census can see it. Those surfaces'
    ask-only-when-armed compliance is Present, not Enforced."

This module is the RUNTIME closure of exactly that named gap. It inherits that
ratchet's literal-scanning discipline deliberately: anchored openers, a
sentence-final ``?``, no clever NLP. Narrow by construction — a false negative
leaves today's status quo, a false positive mangles legitimate copy.

**Layer 1 (2026-09-23).** Detect and REWRITE: an offer-question the floor has
not armed becomes an imperative suggestion.

**Layer 2 (2026-09-24, Arch-approved — this module's ``arm`` outcome).** The
other half of CXO's sentence: the floor may ASK when X *is* armed this turn, so
where tier 1 genuinely BINDS a command the seam now ARMS it and lets the
question stand. The arming precondition is exactly tier 1's existing
round-trip: a catalogued action family, slots read out of the floor's OWN
sentence, and a composed imperative that parses back through the real
extractor. Anything less is still a suggestion. The arm lands in the #846
one-slot store as a ``confirm_pending_action`` record whose ``pending_action``
carries the COMMAND STRING (``kind`` = ``floor_bound_offer``) — on a crisp
accept the carrier re-runs that text through the ordinary rail, so the action
executes by exactly the path the user would have taken by typing it. No second
implementation of any action lives here.

⚠️ **Without an arming callback this module behaves as layer 1 did, exactly.**
The callback is the rollback switch: a door that does not pass one cannot arm.
"""

import re
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

import structlog

logger = structlog.get_logger()


# ---------------------------------------------------------------------------
# The detector
# ---------------------------------------------------------------------------

# The narrow, ratified family (design 2026-09-23; Arch: "narrow detector,
# anchored family"). Four openers, each anchored at a sentence START, each
# requiring a sentence-final "?". Neighbours OUTSIDE the family are deliberately
# NOT covered — notably "Do you want me to ...?" and mid-sentence offers. That
# under-coverage is the status quo, not a regression, and widening the family is
# a reviewed decision, not a patch.
_OFFER_OPENERS: Tuple[str, ...] = (
    r"do\s+you\s+want\s+me\s+to",  # fifth opener, Arch + CXO ratified 2026-09-23 evening
    r"want\s+me\s+to",
    r"would\s+you\s+like\s+me\s+to",
    r"should\s+i",
    r"shall\s+i",
)

# #2080 (2026-10-17): a short acknowledging lead before the opener ("Got it —
# want me to …?", "Sure, want me to …?", "Okay: want me to …?") is the same
# offer with a preamble. Served instance: the floor's "Got it — want me to
# create a project called Piper Morgan?" with nothing armed passed the seam
# because the opener was not sentence-initial. The lead is bounded (one to
# three words, then a dash, colon or comma) so a genuinely mid-sentence
# mention ("I can do that if you want me to…") still does not match.
_OFFER_LEAD = r"(?:[\w'’]+(?:\s+[\w'’]+){0,2}\s*[—–:,-]\s*)?"

# #2311 (Arch 11-06 16:10, approved in principle; PPM 16:24 build now): the floor's
# own narration before a dash, of any length, then an opener. Served: 'Deleting
# "urgent task" and "review prs" — want me to go ahead?' with nothing armed. A dash
# is an em or en dash (spaces optional) or a hyphen with spaces around it; a hyphen
# inside a word is not one. Lead's census (16:20): 19 new matches over 5,379 served
# questions, every one an unarmed floor offer. The short lead is the first branch and
# may match empty, so every sentence the #2080 form matched still matches there with
# ``wide_lead`` unset; the wide branch is reached only when no short-lead match exists.
# A sentence matched by it is never armed (condition 3) and is rewritten (CXO 16:45).
# Issue 2513 item 1 (Arch 2026-12-04, mails 01M90TS8ZA and 01M90VD6KC; census in
# dev/2026/12/04/2513-offer-seam-census/): two more shapes, both served that day after
# an unrelated turn had dropped a pending confirm.
#
# * A COMMA ends the long lead, as a dash does: 'Since you wanted "handle" to mean
#   marking it done, would you like me to mark "X" as done?'. Three new matches in the
#   census that this seam can reach, each an unarmed floor offer. Twelve more are one
#   armed, code-written handler question (reminder_clear's "Before I touch ... — when you
#   say 'clear' on a todo, do you want me to ...?"); the seam runs only inside the
#   floor's ``respond`` and never sees a handler reply (pinned by the call-site test).
#   Like the dash form it is never armed. Its lead goes with the offer, except on a
#   turn that failed a read, where it is kept as the dash lead is.
# * A short lead with NO punctuation: "Still want me to mark the vendor call done?",
#   "Or want me to just start with the quick wins?". One to three words, then the opener.
#   A sentence that opens an open question ("Which one should I delete?", "What would
#   you like me to post?") is NOT in the family: the detector skips it with the set
#   ``_is_open_question`` already uses, so there is no new word list. Three new matches
#   in the census, all unarmed floor offers; sixteen open questions left alone. It is
#   treated as the #2080 short lead is: the lead goes with the sentence.
_WIDE_OFFER_LEAD = r"(?P<wide_lead>.+?)(?:\s*[—–]\s*|\s+-\s+|,\s+)"
_BARE_OFFER_LEAD = r"(?P<bare_lead>[\w'’]+(?:\s+[\w'’]+){0,2}\s+)"

# Issue 2729 (Arch 2026-12-20, mail 01MA9YR3CX4SN0SV9TF7R6TXXV; census in
# dev/2026/12/20/2729-offer-seam-census/): the sixth opener form, a CONFIRM. The floor
# states the person's wish back in the second person and asks it as a question: 'To
# confirm — you want to delete both "call mom" todos?' (served 12-20 after a delete
# pick had released, nothing armed). The sentence must START with the wish: bare, after
# "so", or after a lead of one to four words that ENDS in a dash, comma or colon. A lead
# that begins with "if" is a condition, not a confirm, and stays out; so the seam's own
# rewrite ("If you'd like me to X, just tell me directly — or Y?") and CXO's confirm
# rewrite below are never re-read. Census: 3 matches over 1,458 distinct served
# questions, each an unarmed floor confirm of a write; 0 counter-cases. A confirm is
# never armed (Arch's condition a) and is rewritten whole, lead included.
# It is one more branch of ``_OFFER_SENTENCE_RE`` (below), tried after the offer forms,
# so every sentence those matched still matches them.
_CONFIRM_OPENER = (
    r"(?P<confirm>(?:(?!if\b)[\w'’]+(?:\s+[\w'’]+){0,3}\s*[—–:,]\s+|(?:so|and\s+so),?\s+)?"
    r"you(?:\s+(?:still|really|just))?"
    r"(?:\s+want|['’]d\s+like|\s+would\s+like)\s+(?:me\s+)?to)"
)

_OFFER_SENTENCE_RE = re.compile(
    r"^(?:(?:"
    + _OFFER_LEAD
    + r"|"
    + _BARE_OFFER_LEAD
    + r"|"
    + _WIDE_OFFER_LEAD
    + r")(?:"
    + "|".join(_OFFER_OPENERS)
    + r")|"
    + _CONFIRM_OPENER
    + r")\s+(?P<predicate>\S.*?)\s*\?$",
    re.IGNORECASE | re.DOTALL,
)

# Leading decoration a sentence may carry in floor markdown (list bullet,
# emphasis). Stripped before the anchored match so "- Want me to ...?" is still
# read as sentence-initial. Mirrors the ask-census's trailing-closer strip.
_LEADING_DECORATION = " \t\n>-*•_`—–"


class OfferSentence(NamedTuple):
    """One detected offer-shaped question, with its span in the source text."""

    start: int
    end: int
    sentence: str  # the sentence verbatim, decoration stripped
    predicate: str  # what was offered, e.g. "add 'One Job' ... to your projects now"
    # #2311: matched only by the widened dash lead (never armed; rewritten whole).
    widened: bool = False
    lead: str = ""  # #2311: the text before the dash, for the widened form only
    # Issue 2513: the widened lead ended in a comma, not a dash. Such a lead is usually a
    # subordinate clause ("Since you wanted ...", "Once it's set up"), which cannot
    # stand as a sentence, so it goes with the offer unless the turn failed a read.
    comma_lead: bool = False
    # Issue 2729: a second-person confirm ("To confirm — you want to X?"). Never armed;
    # rewritten whole by :func:`rewrite_confirm_sentence`.
    confirm: bool = False


_CLOSING_QUOTES = "\"”'’"


def _split_sentences(text: str) -> List[Tuple[int, int]]:
    """Literal sentence spans: end at ``.``/``!``/``?``/newline.

    Scanning, not parsing. Returns (start, end) offsets into ``text`` covering
    everything (whitespace between sentences belongs to the following span's
    lead, which the caller strips).

    One refinement, itself literal: ``.``/``!``/``?`` only terminate when the
    next character is whitespace or end-of-text, so ``docs/README.md`` and
    ``v1.2`` do not saw a sentence in half mid-token.
    """
    spans: List[Tuple[int, int]] = []
    start = 0
    last = len(text) - 1
    for i, ch in enumerate(text):
        if ch == "\n" or (ch in ".!?" and (i == last or text[i + 1].isspace())):
            spans.append((start, i + 1))
            start = i + 1
            continue
        # #2311 follow-up (Arch 11-06 17:52): a period inside a closing quote ends the
        # sentence too ('… "review prs." Want me to go ahead?' on 34efff2af8).
        if (
            ch in _CLOSING_QUOTES
            and i > 0
            and text[i - 1] in ".!?"
            and (i == last or text[i + 1].isspace())
        ):
            spans.append((start, i + 1))
            start = i + 1
    if start < len(text):
        spans.append((start, len(text)))
    return spans


# Issue 2737 (CXO 01MAA9VSVH18EMYEQTQNN0FZSP; family ruled by Arch
# 01MAAABJQNM13D4DKSHC3T3HN7): a question that is a bare destructive command, written by
# the floor's model with nothing armed. Served 2026-12-20, twice, after "the first one"
# answered a grouped delete confirm: `Delete the first "call mom" (overdue, due
# 2026-12-19)?` and `To confirm — delete the first "web temp dup" todo?`; a yes to the
# second reached nothing. Census (dev/2026/12/20/2737-bare-destructive-question-census):
# 462 files, 38 verb-led questions, none of them the floor model's; 37 are code's own
# armed questions in handler replies, which never pass this seam, and by their words
# they cannot be told from the model's. Only the armed state separates them, and an
# armed turn passes this seam unchanged (``enforce_armed_offers``).
# Plain string tests, as issue 2732's are: no new pattern.
BARE_DESTRUCTIVE_VERBS = frozenset(
    {"delete", "remove", "clear", "complete", "archive", "cancel", "erase", "mark"}
)
# Longest first, so "just to confirm" is not read as "just …".
_BARE_DESTRUCTIVE_LEADS = ("just to confirm", "to confirm", "and", "ok", "so")
_BARE_DESTRUCTIVE_LEAD_PUNCTUATION = " \t—–-:,"
# What must follow the verb (Arch): a determiner, a quoted title or a number. Keeps an
# ordinary question that happens to open with one of the verbs ("Clear so far?",
# "Complete?") out of the family.
_BARE_DESTRUCTIVE_NEXT = frozenset(
    {"the", "your", "that", "this", "these", "those", "all", "one", "both"}
)
YES_NO_MARKER = "(yes/no)"
_OPENING_QUOTES = "\"'‘“"


def bare_destructive_predicate(sentence: str) -> Optional[str]:
    """Issue 2737: the command inside a bare destructive question, or None.

    ``sentence`` is one sentence with its leading decoration already stripped. It is in
    the family when it ends in ``?`` and, after at most two of the leads ("to confirm",
    "just to confirm", "so", "and", "ok", each with or without a dash, colon or comma),
    its first word is one of ``BARE_DESTRUCTIVE_VERBS`` and its second is a determiner,
    opens a quoted title, or starts with a digit. Returns the words from the verb on,
    without the question mark."""
    body = (sentence or "").strip().rstrip("*_`").rstrip()
    if not body.endswith("?"):
        return None
    body = body[:-1].rstrip()
    for _ in range(2):
        low = body.lower()
        for lead in _BARE_DESTRUCTIVE_LEADS:
            if low.startswith(lead) and len(low) > len(lead) and not low[len(lead)].isalnum():
                body = body[len(lead) :].lstrip(_BARE_DESTRUCTIVE_LEAD_PUNCTUATION)
                break
        else:
            break
    words = body.split()
    if len(words) < 2 or words[0].lower() not in BARE_DESTRUCTIVE_VERBS:
        return None
    following = words[1]
    if (
        following.lower().strip(".,;:") in _BARE_DESTRUCTIVE_NEXT
        or following[0] in _OPENING_QUOTES
        or following[0].isdigit()
    ):
        return body
    return None


def detect_offer_questions(text: str) -> List[OfferSentence]:
    """Find every offer-shaped question in ``text``.

    Narrow by construction: the opener must start the sentence and the sentence
    must end in ``?``. Imperative suggestions ("Say: add project X") and non-offer
    questions ("What's the repo?") do not match.
    """
    if not text or "?" not in text:
        return []

    found: List[OfferSentence] = []
    for start, end in _split_sentences(text):
        raw = text[start:end]
        lead = len(raw) - len(raw.lstrip(_LEADING_DECORATION))
        candidate = raw[lead:].strip()
        if not candidate:
            continue
        match = _OFFER_SENTENCE_RE.match(candidate)
        if not match:
            # Issue 2737: a bare destructive command asked as a question is a confirm
            # too ("Delete the first "call mom" …?"). Never armed; rewritten whole.
            bare = bare_destructive_predicate(candidate)
            if bare is not None:
                abs_start = start + lead
                abs_end = abs_start + len(candidate)
                # The model can copy code's "(yes/no)" after its own question. With
                # nothing armed that marker invites the same dead yes; it goes with
                # the question.
                after = text[abs_end:]
                marker = after.lstrip(" ")
                if marker.lower().startswith(YES_NO_MARKER):
                    abs_end += len(after) - len(marker) + len(YES_NO_MARKER)
                found.append(
                    OfferSentence(
                        start=abs_start,
                        end=abs_end,
                        sentence=candidate,
                        predicate=bare,
                        confirm=True,
                    )
                )
            continue
        if match.group("confirm") is not None:
            # Issue 2729: a second-person confirm; an open question is not one.
            if not _is_open_question(candidate):
                abs_start = start + lead
                found.append(
                    OfferSentence(
                        start=abs_start,
                        end=abs_start + len(candidate),
                        sentence=candidate,
                        predicate=match.group("predicate").strip(),
                        confirm=True,
                    )
                )
            continue
        if match.group("bare_lead") is not None and _is_open_question(candidate):
            # Issue 2513: "Which one should I delete?" asks something in its own right.
            continue
        widened = match.group("wide_lead") is not None
        offer_lead = match.group("wide_lead").strip() if widened else ""
        comma_lead = widened and candidate[match.end("wide_lead") :].lstrip().startswith(",")
        # Map the stripped candidate back onto the source text.
        abs_start = start + lead
        abs_end = abs_start + len(candidate)
        found.append(
            OfferSentence(
                start=abs_start,
                end=abs_end,
                sentence=candidate,
                predicate=match.group("predicate").strip(),
                widened=widened,
                lead=offer_lead,
                comma_lead=comma_lead,
            )
        )
    return found


# ---------------------------------------------------------------------------
# The rewrite
# ---------------------------------------------------------------------------

# The one-line imperative a user can satisfy in a single message. Kept BYTE-FOR-
# BYTE identical to CanonicalHandlers._ADD_PROJECT_IMPERATIVE (#1856); the copy
# lives in two places rather than importing the 5k-line handler module at floor
# response time, and `test_floor_unarmed_offer_seam_1855.py` asserts the two are
# equal so drift is loud rather than silent. Square brackets, not angle brackets
# (#1738: the web render swallows `<name>` as an unknown tag).
ADD_PROJECT_IMPERATIVE = "add project [name] with repo [owner/repo]"

# An owner/name repository token, as the app's own suggested phrasing prints it.
_REPO_TOKEN_RE = re.compile(r"\b(?P<repo>[\w.-]+/[\w.-]+)\b")

# A quoted span — the only name shape read out of the floor's own prose. If the
# model did not quote the name, no name is bound and the rewrite degrades to the
# bracket template rather than guessing which words were the name.
_QUOTED_NAME_RE = re.compile(r"['\"‘“](?P<name>[^'\"’”\n]{1,80})['\"’”]")
# #2080: the floor also names the project without quotes, "a project called
# Piper Morgan" / "named Atlas"; the name runs to the end of the predicate or
# to a clause break. Read over the FLOOR'S OWN sentence only (see the binder).
_CALLED_NAME_RE = re.compile(
    r"\b(?:called|named)\s+(?P<name>[^,;:?\n]{1,80}?)(?=\s+(?:with|using|and|for|now|in)\b|\s*$)",
    re.IGNORECASE,
)

# Vocabulary that marks the predicate as an add-a-project offer.
_ADD_VERB_RE = re.compile(r"\b(?:add|create|set\s+up|start)\b", re.IGNORECASE)
_PROJECT_NOUN_RE = re.compile(r"\bprojects?\b", re.IGNORECASE)


def _bind_add_project_command(predicate: str) -> Optional[str]:
    """Compose the routable one-liner for an add-a-project offer, or None.

    ⚠️ Read over the FLOOR'S OWN composed sentence, never over a user utterance —
    this is not interpretation-layer extraction and adds no user-facing phrasing
    coverage. Two anchored captures (a quoted name, an ``owner/name`` token) and
    a hard round-trip gate.

    The round-trip gate is what keeps this from recommending a known-failing
    action (the #1108 shape): whatever command we are about to suggest is fed
    back through #1856's REAL ``extract_add_project_slots`` and must parse to the
    same slots. If it does not — or the extractor is unavailable — we return None
    and the caller falls back to the bracket template, which the app already
    suggests verbatim.
    """
    if not (_ADD_VERB_RE.search(predicate) and _PROJECT_NOUN_RE.search(predicate)):
        return None

    name_match = _QUOTED_NAME_RE.search(predicate) or _CALLED_NAME_RE.search(predicate)
    if not name_match:
        return None
    name = name_match.group("name").strip()
    if not name:
        return None

    repo_match = _REPO_TOKEN_RE.search(predicate)
    repo = repo_match.group("repo") if repo_match else None

    try:
        from services.onboarding.portfolio_service import (
            extract_add_project_slots,
            is_plausible_project_name,
        )
    except ImportError:  # pragma: no cover - degrade to the bracket template
        return None

    if not is_plausible_project_name(name):
        return None

    command = f"add project {name}"
    if repo:
        command = f"{command} with repo {repo}"

    # Round-trip: the suggestion must parse back to exactly what we bound.
    slots = extract_add_project_slots(command)
    if slots.get("name") != name or slots.get("repo") != repo:
        return None
    return command


def _is_add_project_family(predicate: str) -> bool:
    """Family membership for the add-a-project catalogue entry.

    Separate from the binder's slot work: family membership decides tier 2 vs
    tier 3, slot binding decides tier 1 vs tier 2 (and, in layer 2, arm vs
    rewrite).
    """
    return bool(_ADD_VERB_RE.search(predicate) and _PROJECT_NOUN_RE.search(predicate))


class CommandFamily(NamedTuple):
    """One catalogued action the floor may name — and, on a bind, ARM.

    ``name`` is both the family's identity in tests/logs and the rail action
    recorded on the armed ``pending_action``. ⚠️ **Joining this catalogue has
    three requirements, all testable** (#1855 layer 2): a real extractor the
    composed command round-trips through, a rail path that executes from the
    COMMAND TEXT alone (the carrier re-runs the string; it cannot hand a
    handler a pre-resolved Intent), and a round-trip test in
    ``test_floor_armed_offer_layer2_1855.py`` — whose denominator pin asserts
    this catalogue is exactly the tested set.

    ⚠️ **Non-destructive families only.** The carrier's re-run classifies the
    command afresh, so the ``destructive_confirmed`` marker (#1190) cannot ride
    it — a family whose handler needs that marker to avoid asking its own
    second confirmation must not be catalogued until arming carries an Intent.
    An explicit imperative is EXECUTE framing at the #1509 consent gate, which
    is why a non-destructive WRITE like add-project executes in one turn.
    """

    name: str
    matches: Callable[[str], bool]
    bind: Callable[[str], Optional[str]]
    template: str


# The catalogue of offers whose action the floor CAN name as a routable command
# — and, when the slots bind, ARM. One entry today (add-project, PM's live
# case). Growth is the only extension point, and it is ratchet-shaped: see
# CommandFamily's three requirements.
COMMAND_FAMILIES: Tuple[CommandFamily, ...] = (
    CommandFamily(
        name="add_project",
        matches=_is_add_project_family,
        bind=_bind_add_project_command,
        template=ADD_PROJECT_IMPERATIVE,
    ),
)


def bind_catalogued_command(predicate: str) -> Optional[Tuple[CommandFamily, str]]:
    """The tier-1 bind, exposed: (family, command) or None.

    This IS the arming precondition — the seam arms exactly when this returns a
    pair. Nothing is guessed: the family must match, the slots must come out of
    the floor's own sentence, and the composed command must round-trip through
    the family's real extractor.
    """
    for family in COMMAND_FAMILIES:
        if not family.matches(predicate):
            continue
        command = family.bind(predicate)
        if command:
            return family, command
        return None  # family matched, slots did not bind → tier 2, never an arm
    return None


# Tier 3 (Arch, mails 01M8M0M6ZJ and 01M8M0P561, 2026-11-29; CXO 01M8M0KK9Q): an
# offer in no catalogued family is REMOVED, and the rest of the reply stands. Until
# then tier 3 wrote "If you'd like me to {predicate}, ask me in your next message.",
# which repeats the model's predicate as something Piper would do. Measured on a
# tester's base, a reply that offered to create a label (which nothing can do) came
# out of this seam as that invitation, 10 of 10. The seam cannot tell a wired action
# from an unwired one (that would be reading free text into an action, which code may
# not do here), so what it writes has to be true for any predicate: it writes nothing.
#
# Only when the offer question was the whole reply does one fixed sentence stand in,
# so a reply is never empty. It names no action, claims no ability and invites no ask.
# CXO's words (mail 01M8M17ZZ8): the reply was only a question, so nothing was done,
# and an offer just vanished; this says the one fact the person may wonder about.
OFFER_ONLY_STAND_IN = "I haven't changed anything."

#: Issue 2495 (CXO's words, mail 01M8TCARZG; Arch's ruling, 01M8TCRES3). When the seam's
#: whole output is the stand-in (every sentence of the reply was an unarmed offer), the
#: person asked for something and got one true sentence that says nothing about what to
#: do next. This fixed sentence follows it then, and only then. It reads no meaning,
#: names no action and offers nothing; it invites the person to say it again, which is
#: what an ask that did not route needs. A reply with any other text left is unchanged.
STAND_IN_ALONE_SECOND_SENTENCE = "Tell me again what you'd like done."

#: Issue 2495 (CXO's closed list, mail 01M8SYK0VE; accepted by Arch, 01M8SYM4VH). When
#: the seam has just taken a question out, a sentence directly after it that opens with
#: one of these answers a question nobody asked any more ("… I haven't changed anything.
#: If so, what's the target date …", served on beta 12c1e91542). That sentence is removed
#: too. Closed list, start of the very next sentence only, removal only: the seam may
#: only shrink (ADR-080) and reads no meaning. Adding an opener is a reviewed change.
ORPHAN_FOLLOW_ON_OPENERS = (
    "If so,",
    "If yes,",
    "If not,",
    "In that case,",
    "If you do,",
    "If that works,",
)


def rewrite_offer_sentence(predicate: str) -> str:
    """Turn an offered action into an imperative suggestion, never a yes/no ask.

    Three tiers, most specific first:

    1. **Bound command** — the action maps to a routable one-liner whose slots we
       found in the floor's own sentence AND which round-trips through the real
       extractor: ``To do that, say: add project One Job with repo owner/name.``
    2. **Bracket template** — the action family is recognised but the slots are
       not bound: ``To do that, say: add project [name] with repo [owner/repo].``
       The user keeps the affordance and the phrasing is one the app already
       teaches.
    3. **Remove** — the action is not in the catalog. Returns the empty string: the
       offer sentence is dropped and nothing is written in its place. ``enforce_armed_offers``
       puts ``OFFER_ONLY_STAND_IN`` in only when that leaves the reply empty. One
       exception: a bare predicate ("go ahead", "do that") gets ``OFFER_ONLY_STAND_IN``,
       the same fixed sentence, which holds no part of any predicate.

    Tiers 1 and 2 always return a sentence. Tier 3 returns none, by ruling (the 09-23
    "never a bare deletion" is relaxed for it by CXO, mail 01M8M0KK9Q).
    """
    for family in COMMAND_FAMILIES:
        if not family.matches(predicate):
            continue
        bound = family.bind(predicate)
        return f"To do that, say: {bound or family.template}."
    if is_shape_two_predicate(predicate):
        # "Want me to go ahead?" / "…do that?" comes after the model's own account of an
        # action ("Completing todo #1."). Removing the question alone would leave that
        # account standing as if it were happening, so the true correction is written:
        # CXO's one constant (Arch, mails 01M8M1WWEX and 01M8M1YXV3). It holds no part of
        # any predicate and invites nothing ("create it?" is shape two as well, so a
        # sentence that asked for a direct request would invite the very thing).
        return OFFER_ONLY_STAND_IN
    return ""


# ---------------------------------------------------------------------------
# The arm (#1855 layer 2)
# ---------------------------------------------------------------------------

# The offer KIND this module's armed records carry. Declared here, beside the
# binder that produces it, the way every other kind is declared in its own home
# module (CONSENT_CHECK_KIND, DRAFTED_ISSUE_KIND, REMINDER_TIME_QUESTION_KIND…).
# ``destructive_confirm._CONFIRM_KINDS`` carries the literal (its home module
# imports THIS one's siblings, so importing back would be circular) and the
# layer-2 suite pins the two against each other.
FLOOR_BOUND_OFFER_KIND = "floor_bound_offer"

# ⚠️ COPY SURFACE, CXO-owned. Ruled 2026-09-24 (acceptance contract §3, the
# quotability test): the rendered ask must state the same named parameters that
# compose the stored command, explicitly enough that a user reading only the
# question could reconstruct what they are confirming. The seam therefore
# REPLACES the model's offer sentence with this form before arming, so what the
# user read and what is bound cannot drift. One placeholder: ``{command}``.
# The property, not this string, is the rule — a second family gets whatever
# form states ITS parameters. Setting this to None restores the model's own
# wording (layer-1 behavior for the question text; arming unchanged).
ARMED_QUESTION_FORM: Optional[str] = "Want me to {command}? Say yes, or tell me otherwise."


def build_floor_bound_offer_record(
    *, command: str, question: str, action: str, user_id: Optional[Any] = None
) -> Dict[str, Any]:
    """The #846 record an armed floor offer stores (the #1190 carrier's shape).

    ``question`` is the RENDERED ask — the sentence the user is reading this
    turn. It rides under the key ``question`` because that is the key the
    acceptance seam actually threads into ``evaluate_acceptance`` as
    ``armed_question`` (#1665); ``offer_message``/``ask_rendered`` mirror it
    under the design's own names so the record reads as the design describes
    it. At the NAMED_OBJECT tier an accept against a record with no rendered
    ask is REFUSED (Arch condition (a)) — this record can never be that record.

    ``user_id`` (#2223): the arming turn's principal, recorded so the pop seam
    acts on the offer only under that principal (None on an anonymous arm).
    """
    from services.intent_service.destructive_confirm import (
        CONFIRM_PENDING_ACTION_WORKFLOW,
    )

    return {
        "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
        # #1665: the ALREADY-RENDERED ask, verbatim, stored at arm time.
        "question": question,
        "offer_message": question,
        "ask_rendered": True,
        "pending_action": {
            "kind": FLOOR_BOUND_OFFER_KIND,
            # The BINDING is the command string, not a parsed guess: the
            # carrier re-runs it through the ordinary rail on accept.
            "command": command,
            "action": action,
            "summary": command,
            # #2223: only when there is one, so an anonymous arm keeps the
            # carrier shape it always had.
            **({"user_id": str(user_id)} if user_id else {}),
        },
        "decline_message": (f"No problem — I haven't done it. When you want it, say: {command}."),
    }


def _bound_name_was_said(family: "CommandFamily", command: str, user_text: Optional[str]) -> bool:
    """#2080 (Arch's pre-landing condition, 2026-10-17): a name bound from the
    FLOOR'S OWN sentence is model output. Before it is armed (and, on a yes,
    written), every word of it must occur in the user's text, the same #1976
    guard the router's args pass (``user_said_every_word``, factored, not
    copied). No user text available means no arm: fail closed to the rewrite."""
    if family.name != "add_project":
        return True
    try:
        from services.onboarding.portfolio_service import (
            extract_add_project_slots,
            user_said_every_word,
        )
    except ImportError:  # pragma: no cover - degrade to the rewrite
        return False
    name = (extract_add_project_slots(command) or {}).get("name")
    if not name:
        return False
    return user_said_every_word(name, user_text) is not None


def _try_arm(
    text: str,
    offer: OfferSentence,
    arm_offer: Callable[[Dict[str, Any]], bool],
    *,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    intent_category: Optional[str] = None,
    intent_action: Optional[str] = None,
    user_text: Optional[str] = None,
) -> Optional[str]:
    """Arm this offer and return the text to render, or None to fall through.

    None means "not armable" and the caller rewrites — the fail-safe direction
    in every failure mode there is: no bind, a callback that refuses, a
    callback that raises, a bound name the user never said (#2080). An offer
    we could not arm must never be left standing as a question, because that
    is precisely the defect #1855 closes.
    """
    bound = bind_catalogued_command(offer.predicate)
    if bound is None:
        return None
    family, command = bound
    if not _bound_name_was_said(family, command, user_text):
        logger.info(
            "floor_offer_name_not_said_by_user",
            command=command,
            session_id=session_id,
            user_id=user_id,
        )
        return None

    sentence = offer.sentence
    out = text
    if ARMED_QUESTION_FORM:
        sentence = ARMED_QUESTION_FORM.format(command=command)
        out = text[: offer.start] + sentence + text[offer.end :]

    record = build_floor_bound_offer_record(
        command=command, question=sentence, action=family.name, user_id=user_id
    )
    try:
        armed = arm_offer(record)
    except Exception as exc:  # silent-ok: LOGGED, and it degrades to the rewrite — an arming store that raises must not cost the user their reply, and the fallback is the fail-safe direction (no question stands)
        logger.warning(
            "floor_offer_arm_failed",
            error=str(exc),
            command=command,
            session_id=session_id,
            user_id=user_id,
        )
        return None
    if not armed:
        logger.warning(
            "floor_offer_arm_refused",
            command=command,
            session_id=session_id,
            user_id=user_id,
        )
        return None

    logger.info(
        "floor_offer_armed",
        command=command,
        family=family.name,
        question=sentence,
        normalized=bool(ARMED_QUESTION_FORM),
        session_id=session_id,
        user_id=user_id,
        intent_category=intent_category,
        intent_action=intent_action,
    )
    return out


# #2311 (CXO 16:21 and 16:45; Arch 16:22 and 16:41): copy choice only, never what is
# armed or done. Shape 2 is a predicate with no object of its own: a bare one, or one
# whose only object is that / it / this (optionally "up" and/or "now"). Once the lead is
# dropped, such a pronoun points at nothing. Everything else is shape 1, which keeps the
# lead as its own sentence and replaces only the offer.
BARE_OFFER_PREDICATES = frozenset(
    {"go ahead", "go on", "go for it", "proceed", "do it", "do that", "do this"}
)
_PRONOUN_OBJECTS = frozenset({"that", "it", "this"})


def is_shape_two_predicate(predicate: str) -> bool:
    """#2311: a bare predicate, or one verb whose only object is that / it / this,
    optionally followed by "up" and/or "now" (Arch 16:41)."""
    words = predicate.lower().rstrip(" .!").split()
    if " ".join(words) in BARE_OFFER_PREDICATES:
        return True
    if len(words) < 2 or not words[0].isalpha() or words[1] not in _PRONOUN_OBJECTS:
        return False
    tail = words[2:]
    return tail in ([], ["up"], ["now"], ["up", "now"])


def rewrite_widened_offer(offer: OfferSentence, *, read_failed: bool = False) -> str:
    """#2311: the widened (dash-lead) form. Since issue 2476 (Arch, mails 01M8M1WWEX and
    01M8M1YXV3, 2026-11-29; CXO: "keep the lead, drop the rest") it follows tier 3's
    rule and never restates the predicate:

    * a catalogued predicate: the lead, then the tier-1 or tier-2 text;
    * an uncatalogued predicate: the lead alone, and after it ``OFFER_ONLY_STAND_IN``
      when the predicate is bare (shape two), because then the lead is the model's
      account of an action nobody is taking;
    * no lead and uncatalogued: nothing (the caller puts the stand-in in only when the
      reply is left empty).

    KNOWN RESIDUAL, left on purpose: a narrating lead with a FULL predicate ("Deleting X
    — want me to delete X?") keeps its narration with no correction. Telling a narration
    from a true report means reading meaning, which this seam must not do.

    ``read_failed``: a dash lead is always kept, so a true failure report in it can
    never be dropped. A comma lead (issue 2513) is kept only when ``read_failed`` is
    true; otherwise it goes with the offer.
    """
    lead = offer.lead.rstrip(" .,:;")
    tail = rewrite_offer_sentence(offer.predicate)
    if offer.comma_lead and not read_failed:
        # Issue 2513: a comma lead is a clause of the offer's own sentence ("Since you
        # wanted ..., would you like me to ...?"). Kept alone it is a fragment, and it
        # can state as fact what the model only supposed. It goes with the offer. On a
        # turn that failed a read the lead stays, as #2311 ruled: it may be the report.
        return tail
    if not lead:
        return tail
    return f"{lead}. {tail}" if tail else f"{lead}."


# Issue 2729, CXO's words (mail 01MA9YR2SB424Q72DHK305N2QF): what a confirm is rewritten
# to. Neither form asks anything, and neither says anything was or will be done.
CONFIRM_REWRITE_PLAIN = "If you want that, say it as a plain command."
CONFIRM_REWRITE_EXAMPLE = "If you want that, say it as a command, like '{verb} {title}'."
# The verbs CXO named for the example form, read as the predicate's first word.
_CONFIRM_EXAMPLE_VERBS = frozenset({"delete", "complete", "clear"})
# A predicate about several items gets no example: "delete both ..." would meet the
# delete cap (issue 2019), and a wrong example is worse than none (CXO).
_CONFIRM_SEVERAL_WORDS = frozenset({"both", "all", "every", "each", "these", "those"})


def rewrite_confirm_sentence(predicate: str) -> str:
    """Issue 2729: the fixed sentence a second-person confirm is rewritten to.

    The example form only when the predicate opens with delete, complete or clear,
    carries exactly ONE quoted title, and names no several-items word; the verb and
    the title are the sentence's own. Otherwise the plain form."""
    words = [w.strip(".,!?;:()\"'‘’“”").lower() for w in predicate.split()]
    quoted = [m.group("name").strip() for m in _QUOTED_NAME_RE.finditer(predicate)]
    if (
        words
        and words[0] in _CONFIRM_EXAMPLE_VERBS
        and len(quoted) == 1
        and quoted[0]
        and not (set(words) & _CONFIRM_SEVERAL_WORDS)
    ):
        return CONFIRM_REWRITE_EXAMPLE.format(verb=words[0], title=quoted[0])
    return CONFIRM_REWRITE_PLAIN


# The first word of a clause that asks something in its own right ("is there
# something specific …?", "what would you rather …?"). A tail that starts with any
# other word continues the offer's verb ("check across other repos?").
_QUESTION_STARTS = frozenset(
    {
        "is", "are", "was", "were", "do", "does", "did", "would", "should", "could",
        "can", "will", "have", "has", "what", "which", "who", "where", "when", "how", "why",
    }
)  # fmt: skip


def _is_open_question(clause: str) -> bool:
    words = clause.strip().lower().split()
    return bool(words) and words[0].strip("\"'“‘") in _QUESTION_STARTS


def _rewrite_preserving_open_question(offer: OfferSentence, *, read_failed: bool = False) -> str:
    """#1901 (CXO ruled 2026-09-28, split-and-preserve): a compound
    ``Want me to X, or is there Y…?`` is ONE sentence with one terminal
    ``?``, so the anchored capture hands the whole tail over as the
    predicate. Only the clause before a literal ``, or `` is the yes/no offer
    #1855 exists to defuse; the open-ended alternative after it was never an
    offer and must survive untouched — it is the model's own question, so
    its text (question mark included) is sliced verbatim from the original
    sentence rather than re-composed here. The offer clause goes through the
    tiers, loses the template's terminal period (it collides with "or"
    mid-sentence), and is rejoined with ``— or``. Letting the whole sentence
    through instead would reopen the dead-end-"yes" hole for every offer
    phrased this way.
    """
    if offer.confirm:
        return rewrite_confirm_sentence(offer.predicate)  # issue 2729: CXO's fixed words
    if offer.widened:
        return rewrite_widened_offer(offer, read_failed=read_failed)
    head, sep, _ = offer.predicate.partition(", or ")
    if not sep:
        return rewrite_offer_sentence(offer.predicate)
    tail_start = offer.sentence.find(", or ")
    if tail_start < 0:  # predicate/sentence drift — never mangle, fall back to the whole rewrite
        return rewrite_offer_sentence(offer.predicate)
    open_question = offer.sentence[tail_start + len(", or ") :].strip()
    if not _is_open_question(open_question):
        # CXO, mail 01M8J0RPVW (2026-11-28; Arch 01M8J1EQB0: the seam only removes): a
        # tail that carries on the offer ("…, or check across other repos?") is a
        # second offer that nothing arms. Served, it came out as "…just tell me
        # directly — or check across other repos?". It is dropped with the question;
        # only a question the model asked in its own right survives (#1901).
        return rewrite_offer_sentence(head)
    rewritten = rewrite_offer_sentence(head).rstrip(".")
    if not rewritten:
        # Tier 3 removed the offer clause; the model's own question stands by itself.
        return open_question[:1].upper() + open_question[1:]
    return f"{rewritten} — or {open_question}"


def _splice(text: str, start: int, end: int, replacement: str) -> str:
    """Put ``replacement`` where ``text[start:end]`` was. An empty replacement (tier 3)
    removes the sentence and the one run of spaces that followed it, so the sentences
    either side keep a single separator and a paragraph break stays a paragraph break."""
    if replacement:
        return text[:start] + replacement + text[end:]
    before, after = text[:start], text[end:]
    after = after.lstrip(" \t")
    if before.endswith((" ", "\t")) and (not after or after.startswith("\n")):
        before = before.rstrip(" \t")
    return before + after


def _has_words(text: str) -> bool:
    return any(ch.isalnum() for ch in text)


def _drop_orphan_follow_on(text: str, at: int) -> Tuple[str, Optional[str]]:
    """Issue 2495: ``at`` is where a question the seam just took out ended (after any
    stand-in written in its place). If the very next sentence opens with one of
    ``ORPHAN_FOLLOW_ON_OPENERS``, remove it. Returns the text and the removed sentence
    (None when nothing was removed). "The very next sentence" is the first one with any
    text in it, across spaces or a line break; nothing after it is looked at."""
    rest = text[at:]
    for start, end in _split_sentences(rest):
        span = rest[start:end]
        sentence = span.lstrip()
        if not sentence.strip():
            continue  # only whitespace (a line break): not a sentence yet
        if not sentence.startswith(ORPHAN_FOLLOW_ON_OPENERS):
            return text, None
        lead = len(span) - len(sentence)
        out = _splice(text, at + start + lead, at + end, "")
        if not out[at:].strip():
            out = out[:at] + out[at:].strip()  # nothing left after it: no trailing blank lines
        return out, sentence.strip()
    return text, None


#: Issue 2732 (CXO's ruling, mail 01MAA0CZ3C96SSQET9EJM8BM4P; Arch's mechanism, mails
#: 01MAA0MX5C4BSPTAH811ETMYKW and 01MAA1GZK36MKCFNZWWS50589V): after the seam, a reply
#: with nothing armed holds no sentence that invites a yes. Served 2026-11-06: 'Just to
#: confirm — you want to complete "review prs"? (…) Say yes and I'll send that through.'
#: The question is rewritten (issue 2729) and this statement is REMOVED, never reworded.
#: An anchored family: the STATEMENT (ends in "." or "!") starts with one of these,
#: optionally after "and" or "so" and an optional "just". A mid-sentence "…, say the word
#: and I'll …" is outside it. Census, dev/2026/12/20/2732-yes-invite-census/: 4 distinct
#: family sentences in 462 files; 3 are unarmed model sentences, 1 is the armed unlink
#: confirm's own line, which code writes in a handler reply this seam never sees. Plain
#: string tests on the MODEL'S sentence, not the person's message, and no new pattern.
YES_INVITE_OPENERS = ("say yes", "reply yes", "say the word")
_YES_INVITE_LEADS = ("and", "so")


def is_yes_invite(sentence: str) -> bool:
    """Issue 2732: ``sentence`` is a statement that opens by inviting a yes."""
    # Closing quotes, a bracket and markdown emphasis may follow the full stop.
    s = sentence.strip().rstrip(_CLOSING_QUOTES + ")*_`").rstrip()
    if not s or s[-1] not in ".!":
        return False
    words = s.lower().split()
    if words and words[0].rstrip(",") in _YES_INVITE_LEADS:
        words = words[1:]
    if words and words[0] == "just":
        words = words[1:]
    head = " ".join(words)
    for opener in YES_INVITE_OPENERS:
        if head.startswith(opener):
            rest = head[len(opener) :]
            if not rest or not (rest[0].isalnum() or rest[0] == "_"):
                return True
    return False


def _drop_yes_invites(text: str) -> Tuple[str, List[str]]:
    """Issue 2732: remove every yes-invite statement from ``text``. Removal only: no
    word is written in its place. Returns the text and the removed sentences, in order."""
    removed: List[str] = []
    out = text
    for start, end in reversed(_split_sentences(text)):
        raw = text[start:end]
        lead = len(raw) - len(raw.lstrip(_LEADING_DECORATION))
        candidate = raw[lead:].strip()
        if not candidate or not is_yes_invite(candidate):
            continue
        abs_start = start + lead
        out = _splice(out, abs_start, abs_start + len(candidate), "")
        removed.append(candidate)
    if removed:
        out = out.rstrip()
    removed.reverse()
    return out, removed


def _remove_unarmed_yes_invites(
    text: str,
    count: int,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_category: Optional[str],
    intent_action: Optional[str],
) -> Tuple[str, int]:
    """Issue 2732, the seam's second step, reached only with nothing armed. Each removed
    sentence is logged with its words, for the corpus lane. A reply the removal leaves
    with no words becomes CXO's plain sentence alone (Arch's ruling)."""
    out, removed = _drop_yes_invites(text)
    for sentence in removed:
        logger.warning(
            "floor_unarmed_yes_invite_removed",
            removed_sentence=sentence,
            session_id=session_id,
            user_id=user_id,
            intent_category=intent_category,
            intent_action=intent_action,
        )
    if removed and not _has_words(out):
        out = CONFIRM_REWRITE_PLAIN
    return out, count + len(removed)


def enforce_armed_offers(
    text: str,
    *,
    armed_offer: Optional[str] = None,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
    intent_category: Optional[str] = None,
    intent_action: Optional[str] = None,
    arm_offer: Optional[Callable[[Dict[str, Any]], bool]] = None,
    user_text: Optional[str] = None,
    read_failed: bool = False,
) -> Tuple[str, int]:
    """Enforce ask-only-when-armed in ``text``; return (text, rewrites).

    ``read_failed`` (#2311): this turn armed a source-failed flag, so a widened
    offer's lead may be the true failure report and is never dropped.

    ``user_text`` (#2080): the user's own words this turn (the caller may join
    recent user turns), which a floor-bound add-project NAME must be drawn from
    before it can be armed. None fails closed: the offer is rewritten.

    ``armed_offer`` is the NAME of the rail that armed an offer for this turn
    (``"workflow_offer"`` / ``"last_offer"`` / ``"interview_offer"``), or None
    when nothing is armed as far as the seam can tell. When something IS armed
    the text passes through byte-for-byte: handlers' own armed offers (standup
    interview invitation, reminder clarify) are the reason the parameter exists.

    None is the FAIL-SAFE default on purpose. A door that cannot prove an arm
    degrades a question into an imperative suggestion — the user can still act,
    and nothing can mis-fire. The opposite default would reinstate the defect.

    ``arm_offer`` is the layer-2 ARMING CALLBACK (#1855 layer 2): given a
    ready-built #846 record it stores it and returns True. Passing None keeps
    LAYER-1 BEHAVIOR EXACTLY — that is the rollback switch, and the fail-safe
    default. Three outcomes now, in order:

    * **pass** — something is already armed this turn (``armed_offer``), or no
      offer-shaped question is present.
    * **arm** — a callback is present, exactly one offer-question is present,
      and tier 1 BINDS its command (catalogued family + slots from the floor's
      own sentence + round-trip through the real extractor). The question
      stands (optionally normalized to ``ARMED_QUESTION_FORM``), the record is
      armed, ``floor_offer_armed`` is logged, and the count is 0 — an armed
      question is not a rewrite. The seam does NOT re-scan its own armed
      question: an armed offer-question is the legitimate form.
    * **rewrite** — everything else, layer 1 unchanged.

    ⚠️ The arm is deliberately limited to a SINGLE detected offer. Two
    questions in one reply would make "which one did yes bind to?" ambiguous,
    and the #846 store holds one slot — so a multi-offer reply is rewritten
    rather than half-armed.

    Every rewrite is logged with the ORIGINAL sentence so #1595's corpus lane
    sees each instance rather than the rewrite silently absorbing the evidence
    of how often the floor does this (Arch, ratifying: "the correct
    default-to-corpus move").
    """
    if not text:
        return text, 0

    offers = detect_offer_questions(text)
    if not offers and not armed_offer:
        # Issue 2732: no offer question, nothing armed. A yes-invite still has no target.
        return _remove_unarmed_yes_invites(
            text,
            0,
            session_id=session_id,
            user_id=user_id,
            intent_category=intent_category,
            intent_action=intent_action,
        )
    if not offers:
        return text, 0

    if (
        not armed_offer
        and arm_offer is not None
        and len(offers) == 1
        and not offers[0].widened
        and not offers[0].confirm  # issue 2729: a confirm is never armed
    ):
        armed_text = _try_arm(
            text,
            offers[0],
            arm_offer,
            session_id=session_id,
            user_id=user_id,
            intent_category=intent_category,
            intent_action=intent_action,
            user_text=user_text,
        )
        if armed_text is not None:
            return armed_text, 0

    if armed_offer:
        logger.info(
            "floor_offer_question_armed",
            armed_offer=armed_offer,
            offers=len(offers),
            session_id=session_id,
            user_id=user_id,
            intent_category=intent_category,
        )
        return text, 0

    out = text
    # Right to left so earlier spans keep their offsets.
    for offer in reversed(offers):
        replacement = _rewrite_preserving_open_question(offer, read_failed=read_failed)
        out = _splice(out, offer.start, offer.end, replacement)
        orphan = None
        if replacement in ("", OFFER_ONLY_STAND_IN):
            # The question is gone (tier 3, or the stand-in in its place): a follow-on
            # that answered it goes too (issue 2495).
            out, orphan = _drop_orphan_follow_on(out, offer.start + len(replacement))
            if orphan is not None:
                logger.warning(
                    "floor_orphan_follow_on_removed",
                    removed_sentence=orphan,
                    session_id=session_id,
                    user_id=user_id,
                    intent_category=intent_category,
                )
        logger.warning(
            "floor_unarmed_offer_rewritten",
            original_sentence=offer.sentence,
            offered_action=offer.predicate,
            rewritten_sentence=replacement,
            session_id=session_id,
            user_id=user_id,
            intent_category=intent_category,
            intent_action=intent_action,
        )
    # Issue 2732: nothing is armed on this path (an armed turn and a turn the seam armed
    # both returned above), so a statement that invites a yes goes too.
    out, count = _remove_unarmed_yes_invites(
        out,
        len(offers),
        session_id=session_id,
        user_id=user_id,
        intent_category=intent_category,
        intent_action=intent_action,
    )
    if not _has_words(out):
        # Every sentence of the reply was an unarmed offer in no catalogued family.
        out = OFFER_ONLY_STAND_IN
    if out.strip() == OFFER_ONLY_STAND_IN:
        # Issue 2495: the stand-in alone gets CXO's second fixed sentence.
        out = f"{OFFER_ONLY_STAND_IN} {STAND_IN_ALONE_SECOND_SENTENCE}"
    return out, count
