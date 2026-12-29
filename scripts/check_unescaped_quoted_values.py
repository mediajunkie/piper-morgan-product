#!/usr/bin/env python3
"""Issue 2886: count the values a string writes between quotation marks without the
Markdown escape.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

A reply that names a person's own text ("Delete the to-do "{title}"?") puts that text
under the chat page's Markdown renderer. ``reminder_copy.markdown_literal`` is the one
function that prepares such text. This census walks the syntax tree of every Python
file under ``services/`` and ``web/`` and lists each value written between two
quotation marks that does not go through it:

- an f-string value with a quotation mark on both sides: ``f'"{title}"'``;
- a ``"{name}"`` placeholder inside a string constant (a ``.format`` template).

It cannot tell a person's text from code's own words, so ``NOT_A_PERSONS_TEXT`` lists
the values that need no escape, each with its reason: text that is not a Markdown
reply (a model prompt, a metric line, an HTTP header, an HTML page, a search query)
and code's own fixed words. Every other site is counted. The count is frozen in
``scripts/ratchet_ceilings.json`` (``unescaped_quoted_values``) and may only go down:
a builder that starts calling ``markdown_literal`` lowers it in the same commit, and a
new unescaped quoted value fails the build (``tests/test_completion_ratchets.py``).

What it does not see (found by reading until the walk is widened):
- a value between single quotation marks. There are some in replies today, for example
  a project name written as ``'{project.name}'`` in ``canonical_handlers.py``. Widening
  the walk to ``'…'`` is the first step of issue 2894 (Arch, mail
  01MAZNAQMFKNGTDVV1MZEFMABQ): it must leave out arguments to ``logger.*`` calls, which
  are most of the single-quoted values, then re-freeze, then lower the count;
- a person's text written with no quotation marks around it;
- text assembled outside an f-string or a template.

A file that does not parse fails the census with its path named. A skipped file's
sites would leave the count without a word, and the ratchet would read lower than the
tree.

Usage:
    python3 scripts/check_unescaped_quoted_values.py            # summary
    python3 scripts/check_unescaped_quoted_values.py --count    # the counted number
    python3 scripts/check_unescaped_quoted_values.py --list     # every counted site
    python3 scripts/check_unescaped_quoted_values.py --all      # allow-listed sites too
"""

from __future__ import annotations

import ast
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
ROOTS = ("services", "web")
ESCAPE = "markdown_literal("
_TEMPLATE = re.compile(r'"\{(\w*)\}"')

_PROMPT = "text sent to the model as a prompt, not a reply a page renders"
_EXAMPLE = "an example phrasing written in code (the capability ledger), not a person's text"
_VERB = "the verb key of a stored preference, from code's own fixed set (clear)"

#: ``path::expression`` -> (sites, why the value needs no Markdown escape). An entry
#: that no longer matches a live site fails the test, so the list cannot go stale.
NOT_A_PERSONS_TEXT: Dict[str, Tuple[int, str]] = {
    "services/domain/work_item_extractor.py::prompt": (1, _PROMPT),
    "services/infrastructure/monitoring/ethics_metrics.py::violation_type": (
        1,
        "a label value in a metrics line, read by a metrics scraper",
    ),
    "services/infrastructure/monitoring/ethics_metrics.py::decision_type": (
        1,
        "a label value in a metrics line, read by a metrics scraper",
    ),
    "services/intent_service/classifier.py::continuation_hint": (1, _PROMPT),
    "services/intent_service/unrun_query_action.py::NO_LIST_LINE": (1, _PROMPT),
    "services/intent_service/unrun_query_action.py::SCOPED_ASK_LINE": (2, _PROMPT),
    "services/intent_service/unrun_query_action.py::{line}": (1, _PROMPT),
    "services/mcp/consumer/github_adapter.py::title": (
        1,
        "a GitHub search query string, sent to GitHub and never rendered",
    ),
    "services/slot_filling/slot_extractor.py::slot.name": (1, _PROMPT),
    "services/slot_filling/slot_extractor.py::value": (1, _PROMPT),
    "services/slot_filling/slot_extractor.py::message": (1, _PROMPT),
    "services/slot_filling/slot_extractor.py::template.display_name": (1, _PROMPT),
    "web/api/routes/artifacts.py::filename": (
        1,
        "a Content-Disposition header value, not Markdown",
    ),
    "web/api/routes/files.py::file.filename": (
        1,
        "a Content-Disposition header value, not Markdown",
    ),
    "web/routers/mcp_oauth.py::{action}": (
        1,
        "an attribute in the consent page's own HTML, not Markdown",
    ),
    "web/routers/mcp_oauth.py::html.escape(name)": (
        1,
        "an HTML attribute, escaped for HTML by html.escape; not Markdown",
    ),
    "web/routers/mcp_oauth.py::html.escape(value)": (
        1,
        "an HTML attribute, escaped for HTML by html.escape; not Markdown",
    ),
    "services/intent_service/capability_legibility.py::utterance": (1, _EXAMPLE),
    "services/intent_service/chat_pointers.py::utterance": (1, _EXAMPLE),
    "services/intent_service/capability_plain_lines.py::op.example": (1, _EXAMPLE),
    "services/intent_service/inversion_router.py::op.example": (1, _EXAMPLE),
    "services/intent_service/preference_change.py::{verb}": (7, _VERB),
    "services/intent_service/preference_change.py::k[len(CLEAR_KEY_PREFIX):]": (1, _VERB),
}


def sites_in(source: str) -> List[Tuple[int, str]]:
    """(line, expression) for each quoted value in ``source`` that is not escaped."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.JoinedStr):
            parts = node.values
            for i, part in enumerate(parts):
                if not isinstance(part, ast.FormattedValue):
                    continue
                before = parts[i - 1] if i > 0 else None
                after = parts[i + 1] if i + 1 < len(parts) else None
                if not (isinstance(before, ast.Constant) and isinstance(after, ast.Constant)):
                    continue
                if not (str(before.value).endswith('"') and str(after.value).startswith('"')):
                    continue
                expression = ast.unparse(part.value)
                if expression.startswith(ESCAPE):
                    continue
                found.add((node.lineno, expression))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            for match in _TEMPLATE.finditer(node.value):
                found.add((node.lineno, "{" + match.group(1) + "}"))
    return sorted(found)


class UnparsedFiles(Exception):
    """One or more files under the roots did not parse, so the count is not known."""


def census(repo_root: Path = REPO_ROOT) -> List[Tuple[str, int, str]]:
    """Every site under the roots: (path, line, expression). Raises ``UnparsedFiles``,
    naming each path, if any file does not parse: nothing is skipped."""
    rows: List[Tuple[str, int, str]] = []
    unparsed: List[str] = []
    for root in ROOTS:
        for path in sorted((repo_root / root).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(repo_root).as_posix()
            try:
                found = sites_in(path.read_text(encoding="utf-8"))
            except SyntaxError as exc:
                unparsed.append(f"{rel} (line {exc.lineno})")
                continue
            rows.extend((rel, line, expression) for line, expression in found)
    if unparsed:
        raise UnparsedFiles(
            "the census cannot count files that do not parse: " + ", ".join(unparsed)
        )
    return rows


def split(rows: List[Tuple[str, int, str]]) -> Tuple[List[Tuple[str, int, str]], Counter]:
    """(counted sites, live sites per allow-list key)."""
    counted = []
    allowed: Counter = Counter()
    for rel, line, expression in rows:
        key = f"{rel}::{expression}"
        if key in NOT_A_PERSONS_TEXT:
            allowed[key] += 1
        else:
            counted.append((rel, line, expression))
    return counted, allowed


def main(argv: List[str]) -> int:
    rows = census()
    counted, allowed = split(rows)
    if "--count" in argv:
        print(len(counted))
        return 0
    if "--list" in argv or "--all" in argv:
        for rel, line, expression in counted:
            print(f"{rel}:{line}: {expression}")
        if "--all" in argv:
            for rel, line, expression in rows:
                key = f"{rel}::{expression}"
                if key in NOT_A_PERSONS_TEXT:
                    print(f"{rel}:{line}: {expression}  [allowed: {NOT_A_PERSONS_TEXT[key][1]}]")
    files = len({rel for rel, _line, _expression in counted})
    print(
        f"unescaped quoted values: {len(counted)} counted in {files} files; "
        f"{sum(allowed.values())} allow-listed under {len(NOT_A_PERSONS_TEXT)} keys; "
        f"{len(rows)} sites in all under {', '.join(ROOTS)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
