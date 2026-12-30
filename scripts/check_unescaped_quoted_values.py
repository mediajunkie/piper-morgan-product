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
- a ``"{name}"`` placeholder inside a string constant (a ``.format`` template);
- the same two with single quotation marks (``f"'{title}'"``, ``'{name}'``), unless the
  string is an argument to a logger call (issue 2894: most single-quoted values are log
  lines, which no page renders).

It cannot tell a person's text from code's own words, so ``NOT_A_PERSONS_TEXT`` lists
the values that need no escape, each with its reason: text that is not a Markdown
reply (a model prompt, a metric line, an HTTP header, an HTML page, a search query)
and code's own fixed words. Every other site is counted. The count is frozen in
``scripts/ratchet_ceilings.json`` (``unescaped_quoted_values``) and may only go down:
a builder that starts calling ``markdown_literal`` lowers it in the same commit, and a
new unescaped quoted value fails the build (``tests/test_completion_ratchets.py``).

What it does not see (found by reading):
- a person's text written with no quotation marks around it;
- text assembled outside an f-string or a template;
- a single-quoted value inside a logger call that also reaches a reply some other way.

A file that does not parse fails the census with its path named. A skipped file's
sites would leave the count without a word, and the ratchet would read lower than the
tree.

Usage:
    python3 scripts/check_unescaped_quoted_values.py            # summary
    python3 scripts/check_unescaped_quoted_values.py --count    # the counted number
    python3 scripts/check_unescaped_quoted_values.py --list     # every counted site
    python3 scripts/check_unescaped_quoted_values.py --all      # allow-listed sites too
    python3 scripts/check_unescaped_quoted_values.py --count-list-items   # the second count
    python3 scripts/check_unescaped_quoted_values.py --list-items         # each of its sites
    python3 scripts/check_unescaped_quoted_values.py --count-bare-names   # the third count
    python3 scripts/check_unescaped_quoted_values.py --list-bare-names    # each of its sites

The second count (issue 2894; Arch, mail 01MB16D5Z5V8AJM1KJP9PEKC95) is for a value
written as a list item with no quotation marks: ``f"{n}. {title}"`` or ``f"- {name}"``.
Web found the to-do list reply writing titles that way on beta, where the first count
cannot see them. It has its own key (``unescaped_list_item_values``), so neither number
hides the other, and its allow-list starts empty: code's own words in such a line stay
inside the ceiling until a later, reviewed commit names them.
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
_TEMPLATE_SINGLE = re.compile(r"'\{(\w*)\}'")

_PROMPT = "text sent to the model as a prompt, not a reply a page renders"
_EXAMPLE = "an example phrasing written in code (the capability ledger), not a person's text"
_VERB = "the verb key of a stored preference, from code's own fixed set (clear)"
_VERB_FAMILY = "a verb family label from code's fixed set (clear, handle, take care of, reset)"
_SQL = "SQL text, sent to the database and never rendered"
_PRINT = "a line printed to the console by a skill script, not a reply"
_DEV = "a developer error naming code's own identifier (a service, slot, plugin or provider)"
_ROUTE = "the router model's route word in an error handed back to the retry loop, not a reply"
#: Issue 2894 (Arch, mail 01MAZVHE2BKC88P8RG1CVPN78T): a confirm's summary is stored raw,
#: because the router reads it as plain text, and is escaped whole at each line that
#: echoes it into a reply. tests/unit/services/intent_service/test_summary_echo_2894.py
#: pins both halves: every site under this reason builds a summary, and every echo of
#: a summary goes through ``markdown_literal``.
STORED_SUMMARY = "a confirm summary: stored raw, escaped whole where it is echoed (the echo pin)"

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
    # Single-quoted values (issue 2894's widening of the walk).
    "services/database/conversation_purge.py::k": (1, _SQL),
    "services/database/conversation_purge.py::ETHICS_DECISION_EVENT": (1, _SQL),
    "services/database/models.py::{}": (3, _SQL),
    "services/intent_service/conversational_floor.py::ctx.intent_category": (1, _PROMPT),
    "services/intent_service/floor_shown_list.py::noun": (1, _PROMPT),
    "services/integrations/mcp/skills/standup_workflow_skill.py::item": (1, _PRINT),
    "services/intent_service/reminder_clear.py::verb": (9, _VERB_FAMILY),
    "services/intent_service/clear_todos.py::_CLEAR_VERB_LITERAL": (1, _VERB_FAMILY),
    "services/container/exceptions.py::service_name": (2, _DEV),
    "services/container/service_registry.py::name": (1, _DEV),
    "services/slot_filling/slot_template.py::self.name": (2, _DEV),
    "services/slot_filling/slot_template.py::self.template.name": (1, _DEV),
    "services/slot_filling/slot_template.py::slot_name": (1, _DEV),
    "services/plugins/plugin_registry.py::metadata.name": (1, _DEV),
    "services/intent_service/workflow_dispatcher.py::workflow_type": (3, _DEV),
    "services/intent_service/inversion_router.py::operation": (1, _ROUTE),
    "services/llm/request_key.py::provider": (1, _DEV),
    "services/intent_service/todo_handlers.py::{title}": (
        1,
        "a docstring quoting CXO's words for the line; the function under it escapes the title",
    ),
    # Stored confirm summaries (issue 2894).
    "services/intent_service/destructive_confirm.py::title": (1, STORED_SUMMARY),
    "services/intent_service/floor_write_ask.py::row.text": (1, STORED_SUMMARY),
    "services/intent_service/reminder_copy.py::title": (1, STORED_SUMMARY),
    "services/intent_service/write_confirm_words.py::named": (2, STORED_SUMMARY),
    "services/intent_service/write_confirm_words.py::title": (2, STORED_SUMMARY),
    "services/intent_service/write_confirm_words.py::text": (1, STORED_SUMMARY),
    "services/intent_service/write_confirm_words.py::name": (1, STORED_SUMMARY),
    "services/intent_service/drafted_issue.py::subject": (1, STORED_SUMMARY),
    # The floor's context block (conversational_floor._format_domain_context) is text
    # for the model, which must get each title as typed (issue 2893).
    "services/intent_service/conversational_floor.py::it.get('title')": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::expr": (3, _PROMPT),
    "services/intent_service/conversational_floor.py::conn['line']": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::title": (2, _PROMPT),
    "services/intent_service/conversational_floor.py::name": (3, _PROMPT),
    "services/intent_service/conversational_floor.py::_line": (1, _PROMPT),
}


_LOGGER_NAMES = ("logger", "log", "logging")


def _is_logger_call(node: ast.AST) -> bool:
    """``logger.info(...)``, ``self.logger.error(...)``, ``log.debug(...)`` and the like:
    a method call on a name (or attribute) that is, or ends in, ``logger``."""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
        return False
    owner = node.func.value
    name = (
        owner.id
        if isinstance(owner, ast.Name)
        else owner.attr
        if isinstance(owner, ast.Attribute)
        else ""
    )
    return name in _LOGGER_NAMES or name.endswith("logger")


def sites_in(source: str) -> List[Tuple[int, str]]:
    """(line, expression) for each quoted value in ``source`` that is not escaped.

    A value between double quotation marks is a site wherever it is. A value between
    single quotation marks is a site unless it is an argument to a logger call: most
    single-quoted f-string values are log lines, which no page renders (issue 2894,
    Arch, mail 01MAZNAQMFKNGTDVV1MZEFMABQ)."""
    tree = ast.parse(source)
    logged = set()
    for node in ast.walk(tree):
        if _is_logger_call(node):
            logged.update(id(inner) for inner in ast.walk(node))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            parts = node.values
            for i, part in enumerate(parts):
                if not isinstance(part, ast.FormattedValue):
                    continue
                before = parts[i - 1] if i > 0 else None
                after = parts[i + 1] if i + 1 < len(parts) else None
                if not (isinstance(before, ast.Constant) and isinstance(after, ast.Constant)):
                    continue
                left, right = str(before.value), str(after.value)
                double = left.endswith('"') and right.startswith('"')
                single = left.endswith("'") and right.startswith("'") and id(node) not in logged
                if not (double or single):
                    continue
                expression = ast.unparse(part.value)
                if expression.startswith(ESCAPE):
                    continue
                found.add((node.lineno, expression))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            for match in _TEMPLATE.finditer(node.value):
                found.add((node.lineno, "{" + match.group(1) + "}"))
            if id(node) not in logged:
                for match in _TEMPLATE_SINGLE.finditer(node.value):
                    found.add((node.lineno, "{" + match.group(1) + "}"))
    return sorted(found)


#: Issue 2894 (Arch, mail 01MAZVHE2BKC88P8RG1CVPN78T, Q1 a): a template constant
#: ('Delete the {noun} "{title}"?') is escaped where it is filled, at its ``.format``
#: call, which the walk above cannot see. ``path::CONSTANT`` -> {file: calls in it}.
#: A listed constant leaves the count only while ``format_uses`` finds that every
#: ``.format`` call on it, in every file, passes each quoted field as
#: ``markdown_literal(...)``, and that nothing else reads the constant. The moment a
#: call stops doing so the template is counted again and the ratchet fails. The
#: per-file call counts are pinned by
#: tests/unit/services/intent_service/test_template_format_calls_2894.py, so a new
#: call has to be named here.
ESCAPED_AT_FORMAT: Dict[str, Dict[str, int]] = {
    "services/intent/intent_service.py::LIST_REPO_UNRESOLVED_LINE": {
        "services/intent_service/handlers/github_common.py": 1
    },
    "services/intent_service/adopted_category_reads_only.py::ADOPTED_WRITE_CONFIRM_QUESTIONS": {
        "services/intent_service/adopted_category_reads_only.py": 1
    },
    "services/intent_service/adopted_category_reads_only.py::ADOPTED_WRITE_DECLINE_LINE": {
        "services/intent_service/adopted_category_reads_only.py": 1
    },
    "services/intent_service/drafted_issue.py::TITLE_QUESTION_WITH_TITLE": {
        "services/intent_service/drafted_issue.py": 1
    },
    "services/intent_service/drafted_issue.py::TITLE_CHANGED_LINE": {
        "services/intent_service/drafted_issue.py": 1
    },
    "services/intent_service/drafted_issue.py::TITLE_KEPT_LINE": {
        "services/intent_service/drafted_issue.py": 1
    },
    "services/intent_service/link_repo_ask.py::PROJECT_NOT_FOUND_THEN_QUESTION": {
        "services/intent_service/link_repo_ask.py": 1
    },
    "services/intent_service/link_repo_ask.py::PROJECT_NOT_FOUND_LINE": {
        "services/intent_service/canonical_handlers.py": 2,
        "services/intent_service/link_repo_ask.py": 1,
        "services/intent_service/write_confirm_words.py": 1,
    },
    "services/intent_service/project_archive_pick.py::ARCHIVED_LINE": {
        "services/intent_service/project_archive_pick.py": 1
    },
    "services/intent_service/project_archive_pick.py::NOT_FOUND_LINE": {
        "services/intent_service/project_archive_pick.py": 1
    },
    "services/intent_service/project_archive_pick.py::NEAR_MATCH_QUESTION": {
        "services/intent_service/project_archive_pick.py": 1
    },
    "services/intent_service/project_archive_pick.py::ALREADY_ARCHIVED_LINE": {
        "services/intent_service/project_archive_pick.py": 1
    },
    "services/intent_service/project_archive_pick.py::PICK_DECLINE_LINE": {
        "services/intent_service/project_archive_pick.py": 3
    },
    "services/intent_service/reminder_clear.py::NO_TARGETS_NUMBER_LINE": {
        "services/intent_service/reminder_clear.py": 1
    },
    "services/intent_service/reminder_copy.py::DELETE_CONFIRM_QUESTION": {
        "services/intent_service/reminder_copy.py": 1
    },
    "services/intent_service/reminder_copy.py::UNREAD_DATE_STATEMENT": {
        "services/intent_service/reminder_copy.py": 1
    },
    "services/intent_service/reminder_copy.py::UNREAD_TIME_STATEMENT": {
        "services/intent_service/reminder_copy.py": 1
    },
    "services/intent_service/repo_clarification.py::ANALYZE_REPOSITORY_NOT_FOUND_LEAD": {
        "services/intent_service/repo_clarification.py": 1
    },
    "services/intent_service/repo_clarification.py::COMMENT_AFTER_REPOSITORY_QUESTION": {
        "services/intent_service/repo_clarification.py": 1
    },
    "services/intent_service/repo_clarification.py::ANALYSIS_REASK_LEAD": {
        "services/intent_service/repo_clarification.py": 1
    },
    "services/intent_service/repo_clarification.py::ANALYSIS_ASK_DROP_LINE": {
        "services/intent_service/repo_clarification.py": 1
    },
    "services/intent_service/todo_no_title.py::_UNREAD_DATE_LINE": {
        "services/intent_service/todo_no_title.py": 1
    },
    "services/intent_service/todo_project_attach.py::ATTACHED_LINE": {
        "services/intent_service/todo_project_attach.py": 1
    },
    "services/intent_service/todo_project_attach.py::NOT_FOUND_QUESTION": {
        "services/intent_service/todo_project_attach.py": 1
    },
    "services/intent_service/todo_project_attach.py::NOT_FOUND_MANY_LINE": {
        "services/intent_service/todo_project_attach.py": 1
    },
    "services/intent_service/todo_project_attach.py::NO_PROJECTS_QUESTION": {
        "services/intent_service/todo_project_attach.py": 1
    },
    "services/intent_service/todo_project_attach.py::NOT_FOUND_UNARMED_LINE": {
        "services/intent_service/workflow_entries.py": 1
    },
    "services/intent_service/todo_project_attach.py::NO_PROJECTS_UNARMED_LINE": {
        "services/intent_service/workflow_entries.py": 1
    },
    "services/intent_service/todo_project_attach.py::ADDED_WITHOUT_PROJECT_LINE": {
        "services/intent_service/todo_project_attach.py": 1
    },
    "services/intent_service/todo_project_attach.py::ATTACHED_PRIORITY_LINE": {
        "services/intent_service/todo_project_attach.py": 1
    },
    "services/intent_service/write_confirm_words.py::REMINDER_TIME_BEFORE_CONSENT_QUESTION": {
        "services/intent_service/write_confirm_words.py": 1
    },
    "services/intent_service/repo_clarification.py::CREATE_AFTER_REPOSITORY_QUESTION": {
        "services/intent_service/repo_clarification.py": 1
    },
    "services/intent_service/repo_clarification.py::CREATE_AFTER_REPOSITORY_QUESTION_WITH_BODY": {
        "services/intent_service/repo_clarification.py": 1
    },
}

#: A template handed to another function as an argument and filled there.
#: ``path::{field}`` (the census site) -> (file of the filling call, the parameter's
#: name, the field). The site leaves the count only while every ``.format`` call on
#: that parameter name in that file passes the field as ``markdown_literal(...)``.
ESCAPED_BY_PARAMETER: Dict[str, Tuple[str, str, str]] = {
    # clear's one-item delete question, filled in todo_handlers._confirm_question.
    "services/intent_service/clear_todos.py::{title}": (
        "services/intent_service/todo_handlers.py",
        "one_item_template",
        "title",
    ),
    # The archive and restore project asks: each line holds the question template,
    # filled escaped in _project_write_ask, and the summary template beside it, which
    # is a stored summary (STORED_SUMMARY above: raw, escaped where echoed).
    "services/intent_service/write_confirm_words.py::{name}": (
        "services/intent_service/write_confirm_words.py",
        "question",
        "name",
    ),
}


def _module_name(rel: str) -> str:
    return rel[: -len(".py")].replace("/", ".")


def _module_constants(tree: ast.AST) -> Dict[str, Tuple[int, int]]:
    """Module-level ``NAME = ...`` assignments: name -> (first line, last line)."""
    out: Dict[str, Tuple[int, int]] = {}
    for node in getattr(tree, "body", []):
        target = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target = node.target
        if isinstance(target, ast.Name):
            out[target.id] = (node.lineno, node.end_lineno or node.lineno)
    return out


def _bindings(tree: ast.AST, rel: str, module: str, name: str) -> Tuple[set, set]:
    """(names bound to the constant, names bound to its module) in one file."""
    names, aliases = set(), set()
    if _module_name(rel) == module:
        names.add(name)
    package = _module_name(rel).split(".")[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parent = package[: len(package) - (node.level - 1)]
                base = ".".join(parent + ([node.module] if node.module else []))
            for alias in node.names:
                if base == module and alias.name == name:
                    names.add(alias.asname or alias.name)
                if f"{base}.{alias.name}" == module:
                    aliases.add(alias.asname or alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == module and alias.asname:
                    aliases.add(alias.asname)
    return names, aliases


#: The line-by-line form of the escape (a comment shown with its line breaks kept).
ESCAPE_LINES = "markdown_literal_lines("


def _is_escaped(value: ast.AST) -> bool:
    return ast.unparse(value).startswith((ESCAPE, ESCAPE_LINES))


def _missing_fields(call: ast.Call, fields: set) -> List[str]:
    """The quoted fields this ``.format`` call does not pass as ``markdown_literal(...)``."""
    passed = {kw.arg: kw.value for kw in call.keywords if kw.arg}
    return sorted(f for f in fields if f not in passed or not _is_escaped(passed[f]))


def _quoted_fields(source: str, span: Tuple[int, int]) -> set:
    return {
        expression.strip("{}")
        for line, expression in sites_in(source)
        if span[0] <= line <= span[1] and expression.startswith("{")
    }


def format_uses(repo_root: Path = REPO_ROOT) -> Dict[str, Dict[str, list]]:
    """For each ``ESCAPED_AT_FORMAT`` key: ``calls`` [(file, line, missing fields)],
    ``stray`` [(file, line)] for each read of the constant that is not the receiver of
    a ``.format`` call, and ``fields`` (its quoted fields). A key whose constant is
    not found has ``fields`` None."""
    out: Dict[str, Dict[str, list]] = {}
    sources: Dict[str, str] = {}
    for root in ROOTS:
        for path in sorted((repo_root / root).rglob("*.py")):
            if "__pycache__" not in path.parts:
                sources[path.relative_to(repo_root).as_posix()] = path.read_text(encoding="utf-8")
    trees: Dict[str, ast.AST] = {}
    for key in ESCAPED_AT_FORMAT:
        def_rel, name = key.split("::")
        entry: Dict[str, list] = {"calls": [], "stray": [], "fields": None}
        out[key] = entry
        if def_rel not in sources:
            continue
        def_tree = trees.setdefault(def_rel, ast.parse(sources[def_rel]))
        span = _module_constants(def_tree).get(name)
        if span is None:
            continue
        fields = _quoted_fields(sources[def_rel], span)
        entry["fields"] = sorted(fields)
        module = _module_name(def_rel)
        for rel, source in sources.items():
            if name not in source:
                continue
            tree = trees.setdefault(rel, ast.parse(source))
            names, aliases = _bindings(tree, rel, module, name)
            if not names and not aliases:
                continue

            def refers(node: ast.AST) -> bool:
                if isinstance(node, ast.Name):
                    return node.id in names and isinstance(node.ctx, ast.Load)
                return (
                    isinstance(node, ast.Attribute)
                    and node.attr == name
                    and isinstance(node.value, ast.Name)
                    and node.value.id in aliases
                )

            used = set()
            for node in ast.walk(tree):
                if not (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "format"
                ):
                    continue
                receiver = node.func.value
                inner = [receiver]
                if isinstance(receiver, ast.Subscript):
                    inner = [receiver.value]
                elif isinstance(receiver, ast.IfExp):
                    inner = [receiver.body, receiver.orelse]
                hits = [n for n in inner if refers(n)]
                if not hits:
                    continue
                used.update(id(n) for n in hits)
                entry["calls"].append((rel, node.lineno, _missing_fields(node, fields)))
            for node in ast.walk(tree):
                if refers(node) and id(node) not in used:
                    entry["stray"].append((rel, node.lineno))
    return out


def parameter_uses(repo_root: Path = REPO_ROOT) -> Dict[str, List[Tuple[int, List[str]]]]:
    """For each ``ESCAPED_BY_PARAMETER`` key: [(line, missing fields)] for each
    ``.format`` call on the parameter's name in the named file."""
    out: Dict[str, List[Tuple[int, List[str]]]] = {}
    for key, (rel, parameter, field) in ESCAPED_BY_PARAMETER.items():
        calls: List[Tuple[int, List[str]]] = []
        path = repo_root / rel
        if path.exists():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "format"
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == parameter
                ):
                    calls.append((node.lineno, _missing_fields(node, {field})))
        out[key] = calls
    return out


def escaped_elsewhere(repo_root: Path = REPO_ROOT) -> set:
    """The (path, line, expression) sites that are escaped where they are filled:
    the quoted fields of each passing ``ESCAPED_AT_FORMAT`` constant, and each passing
    ``ESCAPED_BY_PARAMETER`` site."""
    sites = set()
    for key, use in format_uses(repo_root).items():
        if not use["fields"] or not use["calls"] or use["stray"]:
            continue
        if any(missing for _rel, _line, missing in use["calls"]):
            continue
        def_rel, name = key.split("::")
        source = (repo_root / def_rel).read_text(encoding="utf-8")
        span = _module_constants(ast.parse(source))[name]
        for line, expression in sites_in(source):
            if span[0] <= line <= span[1] and expression.startswith("{"):
                sites.add((def_rel, line, expression))
    by_parameter = parameter_uses(repo_root)
    for key, calls in by_parameter.items():
        if not calls or any(missing for _line, missing in calls):
            continue
        rel, expression = key.split("::")
        source = (repo_root / rel).read_text(encoding="utf-8")
        for line, found in sites_in(source):
            if found == expression:
                sites.add((rel, line, expression))
    return sites


_LIST_LEAD = re.compile(r"[\s*#]*")
_BULLET_LEAD = re.compile(r"[\s*#]*[-•*] ")
_NUMBER_JOIN = re.compile(r"[.)] ")

#: ``path::expression`` -> (sites, why) for a list-item value that needs no escape.
#: It started empty (Arch, mail 01MB16G1B9THKCZJ9E63YJCPJA): an entry is added only by
#: a commit that shows why, one reason each, and HOST reads that commit as a guard
#: change.
NOT_A_PERSONS_LIST_ITEM: Dict[str, Tuple[int, str]] = {
    # Issue 2894: list lines written for a model, in five prompt builders. The model
    # must get each title as typed (issue 2896), so these are never escaped.
    # tests/unit/services/intent_service/test_list_items_2894.py pins that every site
    # listed here sits inside one of those builders and that none of them calls the
    # escape.
    "services/intent_service/conversational_floor.py::heading": (2, _PROMPT),
    "services/intent_service/conversational_floor.py::title": (2, _PROMPT),
    "services/intent_service/conversational_floor.py::where": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::r": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::conn['line']": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::t.get('text', '(untitled)')": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::cap": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::_disp(i.get('name'))": (1, _PROMPT),
    "services/intent_service/conversational_floor.py::_disp(key)": (1, _PROMPT),
    "services/intent_service/floor_shown_list.py::line['text']": (1, _PROMPT),
    "services/intent_service/floor_shown_list.py::title": (2, _PROMPT),
    "services/intent_service/floor_shown_list.py::row['text']": (1, _PROMPT),
    "services/intent_service/inversion_router.py::op.name": (1, _PROMPT),
    "services/intent_service/inversion_router.py::NONE_ROUTE": (1, _PROMPT),
    "services/intent_service/inversion_router.py::CLARIFY_ROUTE": (1, _PROMPT),
    "services/slot_filling/slot_extractor.py::name": (1, _PROMPT),
}


def list_item_sites_in(source: str) -> List[Tuple[int, str]]:
    """(line, expression) for each value an f-string writes as a list item without the
    escape. The f-string opens with nothing but spacing and Markdown markers, then
    either a bullet (``- ``, ``• ``, ``* ``) and the value, or a value, ``. `` or
    ``) ``, and the value (a numbered line). A string inside a logger call is left out."""
    tree = ast.parse(source)
    logged = set()
    for node in ast.walk(tree):
        if _is_logger_call(node):
            logged.update(id(inner) for inner in ast.walk(node))
    found = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.JoinedStr) or id(node) in logged:
            continue
        parts = list(node.values)
        lead = ""
        if parts and isinstance(parts[0], ast.Constant):
            lead = str(parts[0].value)
            parts = parts[1:]
        item = None
        if _BULLET_LEAD.fullmatch(lead):
            item = parts[0] if parts else None
        elif (
            _LIST_LEAD.fullmatch(lead)
            and len(parts) >= 3
            and isinstance(parts[0], ast.FormattedValue)
            and isinstance(parts[1], ast.Constant)
            and _NUMBER_JOIN.fullmatch(str(parts[1].value))
        ):
            item = parts[2]
        if not isinstance(item, ast.FormattedValue):
            continue
        expression = ast.unparse(item.value)
        if not expression.startswith(ESCAPE):
            found.add((node.lineno, expression))
    return sorted(found)


#: Issue 2894, the third shape (Arch, mail 01MB1D58Z0EVW292XH96129YKE): a person's
#: text written bare inside a sentence, with no quotation marks and no list marker
#: (``f"Welcome back, {project.name}!"``). No shape separates it from code's values,
#: so the walk keys on the value's NAME: an f-string value that is a bare name or
#: attribute whose last part is one of these words. It is a proxy and says so: it
#: misses a person's text held under another name, and it counts code's values that
#: share a name. It still ratchets: a new bare ``{project.name}`` in a reply raises it.
#: Two words from Arch's first list are left out because every site they found on
#: the tree was code's own value (date words, a regular expression): ``said``, ``words``.
PERSON_NAMED = frozenset(
    {
        "text",
        "title",
        "name",
        "filename",
        "project_name",
        "stored_name",
        "display_name",
        "summary",
        "repo_name",
        "repository",
        "typed",
    }
)

#: ``path::expression`` -> (sites, why) for a bare named value that is code's own.
#: Empty at the start, as for the list-item count: an entry is added only by a commit
#: that shows the value is not a person's text, and HOST reads it as a guard change.
NOT_A_PERSONS_BARE_NAME: Dict[str, Tuple[int, str]] = {}


def bare_named_sites_in(source: str) -> List[Tuple[int, str]]:
    """(line, expression) for each f-string value that is a bare name or attribute
    named like a person's text and is not escaped. A value the quoted-value walk or
    the list-item walk already counts is left out, so no site is counted twice. A
    string inside a logger call is left out."""
    tree = ast.parse(source)
    logged = set()
    for node in ast.walk(tree):
        if _is_logger_call(node):
            logged.update(id(inner) for inner in ast.walk(node))
    seen = set(sites_in(source)) | set(list_item_sites_in(source))
    found = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.JoinedStr) or id(node) in logged:
            continue
        for part in node.values:
            if not isinstance(part, ast.FormattedValue):
                continue
            value = part.value
            last = (
                value.id
                if isinstance(value, ast.Name)
                else value.attr
                if isinstance(value, ast.Attribute)
                else None
            )
            if last not in PERSON_NAMED:
                continue
            site = (node.lineno, ast.unparse(value))
            if site not in seen:
                found.add(site)
    return sorted(found)


class UnparsedFiles(Exception):
    """One or more files under the roots did not parse, so the count is not known."""


def census(repo_root: Path = REPO_ROOT, finder=None) -> List[Tuple[str, int, str]]:
    """Every site under the roots: (path, line, expression). Raises ``UnparsedFiles``,
    naming each path, if any file does not parse: nothing is skipped. ``finder`` is
    ``sites_in`` (the quoted values) unless given; ``list_item_sites_in`` gives the
    second count."""
    finder = finder or sites_in
    rows: List[Tuple[str, int, str]] = []
    unparsed: List[str] = []
    for root in ROOTS:
        for path in sorted((repo_root / root).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(repo_root).as_posix()
            try:
                found = finder(path.read_text(encoding="utf-8"))
            except SyntaxError as exc:
                unparsed.append(f"{rel} (line {exc.lineno})")
                continue
            rows.extend((rel, line, expression) for line, expression in found)
    if unparsed:
        raise UnparsedFiles(
            "the census cannot count files that do not parse: " + ", ".join(unparsed)
        )
    return rows


def split(
    rows: List[Tuple[str, int, str]], repo_root: Path = REPO_ROOT
) -> Tuple[List[Tuple[str, int, str]], Counter]:
    """(counted sites, live sites per allow-list key). A site that is escaped where
    it is filled (``escaped_elsewhere``) is in neither."""
    counted = []
    allowed: Counter = Counter()
    elsewhere = escaped_elsewhere(repo_root)
    for rel, line, expression in rows:
        if (rel, line, expression) in elsewhere:
            continue
        key = f"{rel}::{expression}"
        if key in NOT_A_PERSONS_TEXT:
            allowed[key] += 1
        else:
            counted.append((rel, line, expression))
    return counted, allowed


def split_list_items(
    rows: List[Tuple[str, int, str]],
) -> Tuple[List[Tuple[str, int, str]], Counter]:
    """(counted list-item sites, live sites per ``NOT_A_PERSONS_LIST_ITEM`` key)."""
    counted = []
    allowed: Counter = Counter()
    for rel, line, expression in rows:
        key = f"{rel}::{expression}"
        if key in NOT_A_PERSONS_LIST_ITEM:
            allowed[key] += 1
        else:
            counted.append((rel, line, expression))
    return counted, allowed


def split_bare_names(
    rows: List[Tuple[str, int, str]],
) -> Tuple[List[Tuple[str, int, str]], Counter]:
    """(counted bare-name sites, live sites per ``NOT_A_PERSONS_BARE_NAME`` key)."""
    counted = []
    allowed: Counter = Counter()
    for rel, line, expression in rows:
        key = f"{rel}::{expression}"
        if key in NOT_A_PERSONS_BARE_NAME:
            allowed[key] += 1
        else:
            counted.append((rel, line, expression))
    return counted, allowed


def main(argv: List[str]) -> int:
    if "--count-bare-names" in argv or "--list-bare-names" in argv:
        names, _allowed = split_bare_names(census(finder=bare_named_sites_in))
        if "--list-bare-names" in argv:
            for rel, line, expression in names:
                print(f"{rel}:{line}: {expression}")
        print(len(names))
        return 0
    if "--count-list-items" in argv or "--list-items" in argv:
        items, _allowed = split_list_items(census(finder=list_item_sites_in))
        if "--list-items" in argv:
            for rel, line, expression in items:
                print(f"{rel}:{line}: {expression}")
        print(len(items))
        return 0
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
