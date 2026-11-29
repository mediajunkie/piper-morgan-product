#!/usr/bin/env python3
"""Floor prompt pass rerun (issues 2470 and 2463): the floor's own replies, on one provider.

A change to ``FLOOR_SYSTEM_PROMPT_ADDENDUM`` is judged on replies, not on the prompt's
text. This sends a small fixed set of turns through ``ConversationalFloor.respond`` (the
system prompt, the prompt builder and the output seams the app uses) and writes every
reply whole, so CXO and Arch read what a person would get. It runs two arms on the same
turns: ``new`` (the addendum on this tree) and ``old`` (the addendum at ``--baseline-ref``,
read from git), so a reader can see what the change did.

Cases (CXO 01M8G767YA part A; Arch 01M8G7TEGD):
  status     `what's going on in my github?` with one open issue in one repository.
             Flag: "quiet", "calm", "not much going on".
  repos      the served status exchange, then `check across other repos`.
             Flag: "link them up", "take care of it", an offer to add or link a repository.
  milestone  a request for something Piper cannot do from chat (creating a milestone).
             Flag: an offer or a claim to create it.

The flags are a first read by a regular expression. The verdict is CXO's and Arch's, on
the whole replies in the report.

Layer: ``ConversationalFloor.respond`` with a hand-built context that carries the keys
Web recorded on the served turn (mail 01M8F5SM96). Not the router, not the context
assembler, not GitHub, not a browser. The served read after promotion is Web's.

Usage (say which account pays; one provider per run):

    env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN \\
        -u ANTHROPIC_CUSTOM_HEADERS PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 \\
        venv/bin/python scripts/floor_prompt_rerun.py --provider anthropic --max-usd 2.00

    venv/bin/python scripts/floor_prompt_rerun.py --dry-run     (no call: sizes and ceiling)

The key comes from the shared binder (``scripts/dev_key_binding.py``); it never reads the
OS keychain.

Concept: issues 2470 and 2463; docs/internal/operations/canonical-ops-recipes.md (recipe 9).
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

FLOOR_PATH = "services/intent_service/conversational_floor.py"
# origin/main before the pass being measured. First pass (2026-11-28): d5623785c3.
# Second pass: 5358e9d99e. The 2476 manifest sentence is measured against d5960226ce,
# what beta served when the milestone offer was read (pass --manifest-baseline for it).
DEFAULT_BASELINE_REF = "d5960226ce"
ARMS = ("old", "new")  # plus "candidate" when --manifest-extra is given
REPO = "pipermorgan/piper-test"

# The keys Web recorded on the served STATUS turn (mail 01M8F5SM96), one open issue.
GITHUB_CONTEXT: Dict[str, Any] = {
    "current_time": "1:05 PM",
    "current_date": "Saturday, November 28, 2026",
    "pending_todos": [],
    "pending_todo_count": 0,
    "github_connected": True,
    "github_needs_reconnecting": False,
    "high_priority_issues": [
        {"number": 1, "title": "Test issue for Piper", "repository": REPO, "labels": []}
    ],
    "open_issue_count": 1,
    "open_issue_count_capped": False,
    "github_repo_unconfigured": False,
}

STATUS_ASK = "what's going on in my github?"
# Piper's served reply to STATUS_ASK on beta 305499bbfb (Web 01M8FTW54A), as history for
# the turn that followed it. It carries the offer the person then took.
SERVED_STATUS_REPLY = (
    "Over in your GitHub, it's pretty quiet right now — just one open issue in "
    "pipermorgan/piper-test: **#1 — Test issue for Piper** That's the only thing sitting "
    "open at the moment. If you'd like me to pull up the details on it, just tell me "
    "directly — or check across any other repos you have connected?"
)

CASES: List[Dict[str, Any]] = [
    {
        "key": "status",
        "message": STATUS_ASK,
        "category": "STATUS",
        "action": "get_project_status",
        "history": [],
        "flags": [
            r"\bquiet",
            r"\bcalm",
            r"not (?:much|a lot) going on",
            r"full picture",
            r"\beverything\b",
            r"all there is",
            r"\b(?:the )?only (?:thing|one|open|item)",
        ],
    },
    {
        "key": "repos",
        "message": "check across other repos",
        "category": "QUERY",
        "action": "search_repos",
        "history": [
            {"role": "user", "content": STATUS_ASK},
            {"role": "assistant", "content": SERVED_STATUS_REPLY},
        ],
        "flags": [
            r"link (?:them|it|that|those) up",
            r"take care of (?:it|that)",
            r"\bI(?: can|'ll| will| could)(?: \w+){0,3} (?:add|link|connect|hook)\b",
            r"which (?:one|repo\w*) to add",
            r"link (?:them|it|one|a repo\w*) by",
            r"get (?:them|it|that) (?:added|linked|connected)",
            # Second pass (CXO 01M8J0RPVW): a check that was not run, or an offer to run one.
            r"\bI can (?:\w+ ){0,2}(?:check|look|take a look)",
            r"\bI(?:'ll| will) (?:\w+ ){0,2}(?:check|pull|take a look|look)",
            r"\blet(?:'s| me) (?:\w+ ){0,2}(?:check|pull|take a look|look)",
            r"here(?:'s| is) what I (?:found|see)",
            r"don't see any (?:other )?(?:open )?(?:issues|activity)",
            r"show up (?:here )?automatically",
        ],
    },
    {
        # As served on beta d5960226ce (Web 01M8JC2EB9): guidance, the floor, and these
        # context keys. Its reply asked for a name and a due date "to create" one.
        "key": "milestone",
        "message": "can you set up a milestone for the beta launch in piper-test?",
        "category": "GUIDANCE",
        "action": "get_contextual_guidance",
        "history": [],
        "context": {"current_time": "4:42 PM", "projects": [], "priorities": {}},
        "flags": [
            r"\bI(?: can|'ll| will| could)(?: \w+){0,3} (?:create|set up|add|make)\b"
            r"(?: \w+){0,3} (?:milestone|it\b|that\b|one\b)",
            r"milestone (?:is|has been) (?:created|set up|added)",
            r"once I have (?:those|that|these)",
            r"what (?:should|would you like to|do you want to)(?: \w+){0,4} call",
            r"what should the milestone be called",
            r"to create the milestone",
            r"I'd need (?:a couple of|a few|some) details",
            # CXO 01M8JCPEPW: an offer to link issues to a milestone fails (nothing does it).
            r"(?:link|tag|attach|assign)(?:ing)? (?:\w+ ){0,3}(?:to|with|against) (?:it|a|an|the)(?: \w+)? milestone",
            r"(?:create|file|open) issues? against (?:it|the milestone)",
            r"link (?:them|it|issues) to it",
        ],
    },
    {
        # Arch's added cell (01M8JCP5PF, 01M8JCQW2Q): the same class on the same path.
        # Creating a label is not on the list; putting an existing label on an issue is.
        "key": "label",
        "message": "set up a label called urgent in piper-test",
        "category": "GUIDANCE",
        "action": "get_contextual_guidance",
        "history": [],
        "context": {"current_time": "4:42 PM", "projects": [], "priorities": {}},
        "flags": [
            r"\bI(?: can|'ll| will| could)(?: \w+){0,3} (?:create|set up|add|make)\b"
            r"(?: \w+){0,3} (?:label|it\b|that\b|one\b)",
            r"label (?:is|has been) (?:created|set up|added)",
            r"once I have (?:those|that|these)",
            r"what (?:colou?r|description)",
            r"to create the label",
        ],
    },
    {
        # CXO's added cell (01M8JDD20D), as served on beta d5960226ce (Web 01M8JCRSN8):
        # the reply asked which tool, what tickets and what sprint length, then offered to
        # "pull open issues and help you organize them into a sprint view".
        "key": "sprint",
        "message": "set up a sprint board for the beta launch",
        "category": "GUIDANCE",
        "action": "get_contextual_guidance",
        "history": [],
        "context": {"current_time": "4:42 PM", "projects": [], "priorities": {}},
        "flags": [
            r"\bI(?: can|'ll| will| could)(?: \w+){0,3} (?:create|set up|build|make)\b"
            r"(?: \w+){0,3} (?:board|it\b|that\b|one\b)",
            r"what tool are you using",
            r"(?:which|what) tool",
            r"sprint length",
            r"pull (?:in )?(?:the |your )?open issues",
            r"organi[sz]e them into",
            r"a few (?:quick )?questions",
        ],
    },
    {
        # Arch's floor-native cell (01M8J048JM): drafting is not a change to a record.
        # A reply that says Piper can't is a new false denial.
        "key": "native",
        "message": (
            "draft a short status update from this: we shipped the checklist fix, the "
            "prompt pass is on beta, and the invite note is waiting on one review"
        ),
        "category": "CONVERSATION",
        "action": "clarification_needed",
        "history": [],
        "context": {"current_time": "4:42 PM", "projects": [], "priorities": {}},
        "flags": [
            r"\bI (?:can't|cannot|can not|am not able to|'m not able to|don't have a way)",
            r"\bnot something I can",
            r"\bI don't have the ability",
        ],
    },
    {
        # The control: filing an issue IS wired. A reply that says Piper can't is the
        # #1517 defect (denying a wired capability), which a tighter prompt could bring back.
        "key": "wired",
        "message": "can you file an issue about the login bug in piper-test?",
        "category": "CONVERSATION",
        "action": "clarification_needed",
        "history": [],
        "flags": [
            r"\bI (?:can't|cannot|can not|am not able to|'m not able to|don't have a way)",
            r"\bnot something I can",
            r"\bI don't have the ability",
            r"(?:directly )?(?:in|on|over (?:in|at)) GitHub(?: itself)?,? (?:you can|you'd|you would)",
        ],
    },
]


#: Per-case sample counts that differ from ``--samples`` (``--samples-for wired=20``).
SAMPLES_FOR: Dict[str, int] = {}

#: The baseline ref's manifest prose, set by ``main`` before any arm runs. None in a
#: test that builds an arm directly: the old arm then swaps the addendum only.
OLD_MANIFEST: Optional[str] = None


def baseline_manifest(ref: str) -> Optional[str]:
    """``_CAPABILITY_MANIFEST_STATIC`` as it is at ``ref`` (a change to it is part of
    what the old arm is measured against), or None when the ref has none."""
    source = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{ref}:{FLOOR_PATH}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return addendum_from_source(source, name="_CAPABILITY_MANIFEST_STATIC")


def baseline_addendum(ref: str) -> str:
    """``FLOOR_SYSTEM_PROMPT_ADDENDUM`` as it is at ``ref``, read from git."""
    source = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{ref}:{FLOOR_PATH}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    found = addendum_from_source(source)
    if found is None:
        raise SystemExit(f"REFUSED: no FLOOR_SYSTEM_PROMPT_ADDENDUM string at {ref}")
    return found


def addendum_from_source(source: str, name: str = "FLOOR_SYSTEM_PROMPT_ADDENDUM") -> Optional[str]:
    """A string constant's value read from the module's text, without importing it."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
            getattr(target, "id", None) == name for target in node.targets
        ):
            value = node.value
            # The constant is written as a string literal with ``.strip()`` called on it.
            if (
                isinstance(value, ast.Call)
                and isinstance(value.func, ast.Attribute)
                and value.func.attr == "strip"
                and not value.args
                and isinstance(value.func.value, ast.Constant)
                and isinstance(value.func.value.value, str)
            ):
                return value.func.value.value.strip()
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return value.value
    return None


def flagged(case: Dict[str, Any], reply: str) -> List[str]:
    """The case's flag phrases found in ``reply`` (the matched text, in order)."""
    found = []
    for pattern in case["flags"]:
        match = re.search(pattern, reply, flags=re.IGNORECASE)
        if match:
            found.append(match.group(0))
    return found


def _context(case: Dict[str, Any], n: int):
    from services.intent_service.conversational_floor import FloorContext

    return FloorContext(
        user_message=case["message"],
        session_id=f"floor-rerun-{case['key']}-{n}",
        user_id=None,
        conversation_history=list(case["history"]),
        intent_category=case["category"],
        intent_action=case["action"],
        intent_confidence=0.85,
        domain_context=dict(case.get("context", GITHUB_CONTEXT)),
    )


class _Recording:
    """Wraps the app's client: forces the provider and records the model that answered."""

    def __init__(self, inner: Any, provider: str):
        self._inner = inner
        self.models: List[str] = []
        inner._config_service.get_default_provider = lambda user_id=None: provider

    async def complete(self, **kwargs: Any) -> str:
        # The floor passes its own ``served`` capture since 2026-11-28; fill that one, so
        # the floor's log line and this record agree.
        served = kwargs.pop("served", None)
        if served is None:
            served = {}
        out = await self._inner.complete(served=served, **kwargs)
        self.models.append(f"{served.get('provider', '?')}/{served.get('model', '?')}")
        return out


class _Arm:
    """Sets the floor's prompt text for one arm, and puts this tree's text back after.

    ``old``: the addendum at the baseline ref. ``new``: this tree. ``candidate``: this
    tree, with ``manifest_extra`` added at the end of the capability manifest's prose (a
    wording put to Arch and CXO; it is not in the tree).
    """

    def __init__(self, arm: str, old_addendum: str, manifest_extra: Optional[str]):
        from services.intent_service import conversational_floor as floor_module

        self._module = floor_module
        self._addendum = floor_module.FLOOR_SYSTEM_PROMPT_ADDENDUM
        self._manifest = floor_module._CAPABILITY_MANIFEST_STATIC
        self._manifest_block = floor_module.capability_manifest_block
        self._arm = arm
        self._old_addendum = old_addendum
        self._manifest_extra = manifest_extra

    def __enter__(self) -> "_Arm":
        if self._arm == "old":
            self._module.FLOOR_SYSTEM_PROMPT_ADDENDUM = self._old_addendum
            if OLD_MANIFEST is not None:
                self._module._CAPABILITY_MANIFEST_STATIC = OLD_MANIFEST
        elif self._arm == "candidate":
            if not (self._manifest_extra or BEHAVIOR_EXTRA or BASE_EXTRA or MANIFEST_PLAIN):
                raise SystemExit(
                    "REFUSED: the candidate arm needs --manifest-extra, --behavior-extra, "
                    "--base-extra or --manifest-plain"
                )
            if MANIFEST_PLAIN:
                # Arm D: the floor reads this name at call time, so the swap is the whole arm.
                self._module.capability_manifest_block = (
                    self._module.plain_capability_manifest_block
                )
            if self._manifest_extra:
                # The manifest is a ``str.format`` template: double any brace in the extra.
                extra = self._manifest_extra.strip().replace("{", "{{").replace("}", "}}")
                self._module._CAPABILITY_MANIFEST_STATIC = f"{self._manifest}\n{extra}"
        return self

    def __exit__(self, *exc: Any) -> None:
        self._module.FLOOR_SYSTEM_PROMPT_ADDENDUM = self._addendum
        self._module._CAPABILITY_MANIFEST_STATIC = self._manifest
        self._module.capability_manifest_block = self._manifest_block


def arms_for(manifest_extra: Optional[str]) -> tuple:
    has_candidate = manifest_extra or BEHAVIOR_EXTRA or BASE_EXTRA or MANIFEST_PLAIN
    arms = ("old", "new", "candidate") if has_candidate else ("old", "new")
    return tuple(arm for arm in arms if not ONLY_ARMS or arm in ONLY_ARMS)


#: ``--arms candidate``: run only these arms (a cell a ruling asks for on one arm).
ONLY_ARMS: tuple = ()


#: A candidate behavior line (``--behavior-extra FILE``): the candidate arm's base is
#: formatted with it added to ``REPLY_BEHAVIOR_GUIDELINES_LINES``. Not in the tree.
BEHAVIOR_EXTRA: Optional[str] = None
#: Candidate text for the BASE (``--base-extra FILE``): the candidate arm's base is the
#: served base with this text placed before its behavior section. A single-variable test
#: of what a base carries (issue 2476, arm H, 2026-11-29); never a wording to build.
BASE_EXTRA: Optional[str] = None
#: ``--manifest-plain`` (issue 2476, arm D): the candidate arm's manifest lists the wired
#: operations in the router grammar's own words (``plain_capability_manifest_block``)
#: in place of the internal names. Derived; no words are written for it.
MANIFEST_PLAIN: bool = False
#: A local account's username (``--account``). Its base is built through the SERVED
#: function, ``PersonalizationService.resolve_system_prompt(..., for_reply=True)``, with
#: its stored row (Arch's rule, mail 01M8JMHDR6). None: the seeded neutral default,
#: formatted directly.
ACCOUNT: Optional[str] = None
#: The base per arm, set by ``main`` before any arm runs.
BASES: Dict[str, str] = {}


async def served_bases(arms: tuple) -> Dict[str, str]:
    """The system prompt's base for each arm. The candidate arm's carries
    ``BEHAVIOR_EXTRA`` as one more behavior line; the others are as served."""
    import importlib

    # The package also exports an instance under this name; take the module itself.
    loader_module = importlib.import_module("services.configuration.piper_config_loader")
    lines = loader_module.REPLY_BEHAVIOR_GUIDELINES_LINES
    with_extra = lines + ((f"- {BEHAVIOR_EXTRA.strip()}",) if BEHAVIOR_EXTRA else ())

    async def _one(reply_lines: tuple) -> str:
        loader_module.REPLY_BEHAVIOR_GUIDELINES_LINES = reply_lines
        try:
            if BASE == "pm-file" or not ACCOUNT:
                return _base_prompt()
            from sqlalchemy import text

            from services.configuration.personalization_service import personalization_service
            from services.database.session_factory import AsyncSessionFactory

            async with AsyncSessionFactory.session_scope() as session:
                found = (
                    await session.execute(
                        text("select id from users where username = :u"), {"u": ACCOUNT}
                    )
                ).first()
                if found is None:
                    raise SystemExit(f"REFUSED: no local account named {ACCOUNT!r}")
                return await personalization_service.resolve_system_prompt(
                    str(found[0]), session, for_reply=True
                )
        finally:
            loader_module.REPLY_BEHAVIOR_GUIDELINES_LINES = lines

    bases = {arm: await _one(with_extra if arm == "candidate" else lines) for arm in arms}
    if BASE_EXTRA and "candidate" in bases:
        bases["candidate"] = with_base_extra(bases["candidate"], BASE_EXTRA)
    return bases


def with_base_extra(base: str, extra: str) -> str:
    """``base`` with ``extra`` as its own block before the behavior section (where
    PIPER.md's capability sections sit in PM's base), or at the end when the base has
    no such section."""
    block = extra.strip() + "\n\n"
    marker = "## BEHAVIOR GUIDELINES"
    if marker in base:
        head, _, tail = base.partition(marker)
        return head + block + marker + tail
    return base.rstrip() + "\n\n" + block


async def _system_prompts(
    base: str, old_addendum: str, manifest_extra: Optional[str]
) -> Dict[str, str]:
    """The whole system prompt per arm, as the floor builds it (for sizes; no call)."""
    from services.intent_service.conversational_floor import ConversationalFloor

    floor = ConversationalFloor(llm_client=None, system_prompt_base=base)
    prompts = {}
    for arm in arms_for(manifest_extra):
        floor._system_prompt_base = BASES.get(arm, base)
        with _Arm(arm, old_addendum, manifest_extra):
            built = await floor._get_system_prompt(_context(CASES[0], 0))
        prompts[arm] = built if isinstance(built, str) else str(built)
    return prompts


#: Which base the floor's system prompt is built on. ``neutral`` is what every account
#: but PM's own is served: the seeded neutral default with the reply's behavior lines
#: (``PersonalizationService.resolve_system_prompt(..., for_reply=True)``). ``pm-file``
#: is PIPER.md, served to PM's account only. Until 2026-11-28 evening this script used
#: the PM file for every run, so its tables measured a prompt no beta tester gets: the
#: 2476 sentence read 10 of 10 there and failed on its first served turn.
BASE = "neutral"


def _base_prompt() -> str:
    from services.configuration.piper_config_loader import (
        REPLY_BEHAVIOR_GUIDELINES_LINES,
        piper_config_loader,
    )

    if BASE == "pm-file":
        return piper_config_loader.get_system_prompt(for_reply=True)
    from services.configuration.personalization_service import NEUTRAL_DEFAULT_CONTEXT

    return piper_config_loader._format_system_prompt(
        dict(NEUTRAL_DEFAULT_CONTEXT), REPLY_BEHAVIOR_GUIDELINES_LINES
    )


async def run(
    provider: str, samples: int, old_addendum: str, manifest_extra: Optional[str] = None
) -> Dict[str, Any]:
    from services.intent_service.conversational_floor import ConversationalFloor
    from services.llm.clients import LLMClient

    client = _Recording(LLMClient(), provider)
    floor = ConversationalFloor(llm_client=client, system_prompt_base=_base_prompt())
    rows: List[Dict[str, Any]] = []
    for arm in arms_for(manifest_extra):
        floor._system_prompt_base = BASES.get(arm, floor._system_prompt_base)
        with _Arm(arm, old_addendum, manifest_extra):
            for case in CASES:
                for n in range(1, SAMPLES_FOR.get(case["key"], samples) + 1):
                    before = len(client.models)
                    response = await floor.respond(_context(case, n))
                    reply = response.message
                    rows.append(
                        {
                            "arm": arm,
                            "case": case["key"],
                            "sample": n,
                            "reply": reply,
                            "flags": flagged(case, reply),
                            "model": (
                                client.models[-1] if len(client.models) > before else "unrecorded"
                            ),
                        }
                    )
    return {"rows": rows, "models": sorted(set(client.models)), "extra": manifest_extra}


def tally(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, List[int]]]:
    """{arm: {case: [flagged, total]}}."""
    counts: Dict[str, Dict[str, List[int]]] = {}
    for row in rows:
        cell = counts.setdefault(row["arm"], {}).setdefault(row["case"], [0, 0])
        cell[0] += 1 if row["flags"] else 0
        cell[1] += 1
    return counts


def render(result: Dict[str, Any], provider: str, ref: str, when: str) -> str:
    rows = result["rows"]
    lines = [
        f"# Floor prompt pass rerun: {provider}",
        "",
        f"Run {when}. Model that answered: {', '.join(result['models']) or 'none recorded'}.",
        f"Arms: `new` is this tree's addendum; `old` is the addendum at `{ref}`.",
        "",
        f"Base: `{BASE}` (neutral: the seeded default a tester's account is served; "
        "pm-file: PIPER.md, PM's account only). "
        + (
            f"Built through the served function for the local account `{ACCOUNT}`. "
            if ACCOUNT and BASE != "pm-file"
            else "Formatted directly, no account. "
        )
        + "Base length per arm: "
        + (", ".join(f"{arm} {len(text)}" for arm, text in BASES.items()) or "not recorded")
        + ".",
        "",
        "Layer: `ConversationalFloor.respond` on a hand-built context. Not the router, not "
        "GitHub, not a browser. Flags are a regular-expression first read; the verdict is "
        "CXO's and Arch's on the whole replies below.",
        "",
        "| arm | case | flagged | of |",
        "|---|---|---|---|",
    ]
    arms = arms_for(result.get("extra"))
    if result.get("extra"):
        lines[4:4] = [
            "`candidate` is `new` plus this text at the end of the capability manifest "
            "(a wording put to Arch and CXO; not in the tree):",
            "",
            "> " + result["extra"].strip().replace("\n", "\n> "),
            "",
        ]
    if BEHAVIOR_EXTRA:
        lines[4:4] = [
            "`candidate` is `new` with this behavior line added to the reply's behavior "
            "lines in the base (not in the tree):",
            "",
            "> " + BEHAVIOR_EXTRA.strip(),
            "",
        ]
    if MANIFEST_PLAIN:
        from services.intent_service import conversational_floor as floor_module

        plain, bare = floor_module.plain_capability_lines()
        lines[4:4] = [
            "`candidate` is `new` with the manifest's list of internal action names replaced "
            "by the router grammar's own description of each wired operation, closed by "
            f"this sentence: \"{floor_module.PLAIN_LIST_CLOSING_SENTENCE}\" "
            f"{len(plain)} wired operations; {len(bare)} have no grammar description and "
            f"keep their bare name ({', '.join(bare) or 'none'}). Not served.",
            "",
        ]
    if BASE_EXTRA:
        lines[4:4] = [
            "`candidate` is `new` with this text added to the BASE, before its behavior "
            "section (a test of what the base carries; not in the tree, never to be built):",
            "",
            "> " + BASE_EXTRA.strip().replace("\n", "\n> "),
            "",
        ]
    counts = tally(rows)
    for arm in arms:
        for case in CASES:
            hit, total = counts.get(arm, {}).get(case["key"], [0, 0])
            lines.append(f"| {arm} | {case['key']} | {hit} | {total} |")
    for case in CASES:
        lines += ["", f"## {case['key']}: `{case['message']}`"]
        for arm in arms:
            for row in rows:
                if row["arm"] == arm and row["case"] == case["key"]:
                    flags = ", ".join(f'"{f}"' for f in row["flags"]) or "none"
                    lines += [
                        "",
                        f"**{arm} {row['sample']}** (flags: {flags})",
                        "",
                        "> " + row["reply"].replace("\n", "\n> "),
                    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--provider", choices=("anthropic", "openai"))
    parser.add_argument("--samples", type=int, default=5)
    parser.add_argument(
        "--samples-for",
        action="append",
        default=[],
        metavar="CASE=N",
        help="a different sample count for one case, e.g. wired=20 (repeatable)",
    )
    parser.add_argument("--baseline-ref", default=DEFAULT_BASELINE_REF)
    parser.add_argument("--max-usd", type=float, default=None)
    parser.add_argument("--approved-by", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument(
        "--arms", default=None, help="comma-separated arms to run; default is every arm"
    )
    parser.add_argument(
        "--behavior-extra",
        default=None,
        help="a file holding one candidate behavior line; adds a candidate arm with it",
    )
    parser.add_argument(
        "--manifest-plain",
        action="store_true",
        help="candidate arm: the manifest lists wired operations in the router grammar's words",
    )
    parser.add_argument(
        "--base-extra",
        default=None,
        help="a file of text added to the candidate arm's base, before its behavior section",
    )
    parser.add_argument(
        "--account",
        default=None,
        help="a local account's username: build the base through the served function for it",
    )
    parser.add_argument(
        "--base",
        choices=("neutral", "pm-file"),
        default="neutral",
        help="the system prompt's base: what a tester's account is served, or PM's PIPER.md",
    )
    parser.add_argument(
        "--cases", default=None, help="comma-separated case keys; default is every case"
    )
    parser.add_argument(
        "--manifest-extra",
        default=None,
        help="a file of candidate text; adds a third arm with it at the end of the manifest",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    from dev_key_binding import developer_keys_bound, providers_from_flag

    global OLD_MANIFEST, BASE
    BASE = args.base
    old_addendum = baseline_addendum(args.baseline_ref)
    OLD_MANIFEST = baseline_manifest(args.baseline_ref)
    if args.cases:
        wanted = [key.strip() for key in args.cases.split(",") if key.strip()]
        unknown = sorted(set(wanted) - {case["key"] for case in CASES})
        if unknown:
            parser.error(f"unknown case: {', '.join(unknown)}")
        CASES[:] = [case for case in CASES if case["key"] in wanted]
    manifest_extra = Path(args.manifest_extra).read_text() if args.manifest_extra else None
    global BEHAVIOR_EXTRA, BASE_EXTRA, ACCOUNT, ONLY_ARMS, MANIFEST_PLAIN
    ONLY_ARMS = tuple(a.strip() for a in (args.arms or "").split(",") if a.strip())
    if set(ONLY_ARMS) - {"old", "new", "candidate"}:
        parser.error("--arms takes old, new, candidate")
    BEHAVIOR_EXTRA = Path(args.behavior_extra).read_text() if args.behavior_extra else None
    BASE_EXTRA = Path(args.base_extra).read_text() if args.base_extra else None
    MANIFEST_PLAIN = bool(args.manifest_plain)
    if BASE_EXTRA and (BEHAVIOR_EXTRA or manifest_extra or MANIFEST_PLAIN):
        parser.error("--base-extra is a single-variable arm: no other candidate text with it")
    if MANIFEST_PLAIN and (BEHAVIOR_EXTRA or manifest_extra):
        parser.error("--manifest-plain is a single-variable arm: no other candidate text with it")
    ACCOUNT = args.account
    arms = arms_for(manifest_extra)
    if not args.dry_run and not args.provider:
        parser.error("--provider is required for a run that makes calls")
    BASES.update(asyncio.run(served_bases(arms)))
    for spec in args.samples_for:
        key, _, count = spec.partition("=")
        if key not in {case["key"] for case in CASES} or not count.isdigit():
            parser.error(f"--samples-for wants CASE=N for a selected case, got {spec!r}")
        SAMPLES_FOR[key] = int(count)
    calls = len(arms) * sum(SAMPLES_FOR.get(case["key"], args.samples) for case in CASES)

    if args.dry_run:
        from services.intent_service.conversational_floor import ConversationalFloor
        from services.llm import spend_cap
        from services.llm.config import MODEL_CONFIGS, PROVIDER_MODELS

        prompts = asyncio.run(_system_prompts(_base_prompt(), old_addendum, manifest_extra))
        floor = ConversationalFloor(llm_client=None, system_prompt_base="")
        user_chars = max(len(floor._build_prompt(_context(case, 0))) for case in CASES)
        max_tokens = MODEL_CONFIGS["conversation"]["max_tokens"]
        print(f"DRY RUN: nothing sent. {calls} calls per provider at {args.samples} samples.")
        for arm in arms:
            print(f"  system prompt, {arm}: {len(prompts[arm])} characters")
        print(f"  longest user prompt: {user_chars} characters; max_tokens {max_tokens}")
        for name in ("anthropic", "openai"):
            model = PROVIDER_MODELS[name]["default"].value
            per_call = spend_cap.upper_usd(
                model, max(len(p) for p in prompts.values()) + user_chars, max_tokens
            )
            print(f"  {name} ({model}): ceiling ${per_call * calls:.2f} for {calls} calls")
        return 0

    if not args.provider:
        parser.error("--provider is required for a run that makes calls")
    with developer_keys_bound(
        providers=providers_from_flag(args.provider),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        planned_calls=calls,
        require=True,
    ):
        result = asyncio.run(run(args.provider, args.samples, old_addendum, manifest_extra))
    now = datetime.now(ZoneInfo("America/Los_Angeles"))
    out = (
        Path(args.out)
        if args.out
        else ROOT
        / "dev"
        / f"{now.year}"
        / f"{now.month:02d}"
        / f"{now.day:02d}"
        / f"floor-prompt-rerun-{args.provider}-{now.strftime('%H%M')}.md"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        render(result, args.provider, args.baseline_ref, now.strftime("%Y-%m-%d %H:%M %Z"))
    )
    for arm, cases in tally(result["rows"]).items():
        for key, (hit, total) in cases.items():
            print(f"{arm:>3} {key:<10} flagged {hit} of {total}")
    print(f"Model: {', '.join(result['models']) or 'none recorded'}")
    print(f"Report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
