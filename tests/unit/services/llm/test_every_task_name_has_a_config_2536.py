"""Issue 2536: every task name the app passes to the LLM client has a model config.

Found 2026-12-05 while pricing issue 2534: ``summarize`` and six other task names had no
entry in ``MODEL_CONFIGS``, so ``resolve_model`` sent them to ``reasoning``, the heavy
tier. On Anthropic every document summary ran on ``claude-opus-4-8``, on the person's own
key. The 1829 test could not see it: it enumerates the table's own names, never the names
callers pass.

Arch's ruling (2026-12-05): the seven go on the default tier; an unknown name falls back
to the default tier and still logs; and this census closes the blind spot. It reads every
``task_type=`` keyword in ``services/`` and ``web/`` whose value can be resolved without
running anything (a string literal, a ``TaskType`` member, or a module-level string
constant in the same file) and requires each to be a key of ``MODEL_CONFIGS``.

LAYER: source (an AST walk) and ``resolve_model`` called directly. No model call.
DENOMINATOR: printed by the census test; a ``task_type=`` whose value is a parameter or
an expression is counted and listed as unresolved, never assumed covered.
"""

import ast
from pathlib import Path

import pytest
import structlog

from services.llm.config import (
    MODEL_CONFIGS,
    PROVIDER_MODELS,
    UNKNOWN_TASK_CONFIG,
    LLMProvider,
    resolve_model,
    task_config_for,
)
from services.shared_types import TaskType

ROOT = Path(__file__).resolve().parents[4]
SEVEN = (
    "summarize",
    "question_answering",
    "document_comparison",
    "conversational_reference",
    "relationship_analysis",
    "work_item_extraction",
    "general",
)


def _module_string_constants(tree: ast.Module) -> dict:
    out = {}
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        for target in targets:
            if (
                isinstance(target, ast.Name)
                and isinstance(value, ast.Constant)
                and isinstance(value.value, str)
            ):
                out[target.id] = value.value
    return out


def _resolve(value: ast.expr, constants: dict):
    """The task name this expression denotes, or None when it cannot be known statically."""
    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        return value.value
    if isinstance(value, ast.Attribute) and value.attr == "value":
        value = value.value  # TaskType.X.value -> TaskType.X
    if (
        isinstance(value, ast.Attribute)
        and isinstance(value.value, ast.Name)
        and value.value.id == "TaskType"
    ):
        return TaskType[value.attr].value
    if isinstance(value, ast.Name) and value.id in constants:
        return constants[value.id]
    return None


def census():
    """(resolved, unresolved): task name -> files, and the sites that could not be read."""
    resolved, unresolved = {}, []
    for top in ("services", "web"):
        for path in sorted((ROOT / top).rglob("*.py")):
            rel = str(path.relative_to(ROOT))
            if "/tests/" in rel or rel.endswith("services/llm/clients.py"):
                continue  # the client passes its own parameter through
            tree = ast.parse(path.read_text(encoding="utf-8"))
            constants = _module_string_constants(tree)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                for kw in node.keywords:
                    if kw.arg != "task_type":
                        continue
                    name = _resolve(kw.value, constants)
                    if name is None:
                        unresolved.append((rel, ast.unparse(kw.value)))
                    else:
                        resolved.setdefault(name, set()).add(rel)
    return resolved, unresolved


# Arch (2026-12-05): the sites the census cannot resolve without running code are a
# NAMED, FROZEN list. A new one fails until someone resolves it (pass a literal or a
# ``TaskType`` member) or adds it here with its reason. (file, expression): (count, why).
KNOWN_UNRESOLVED = {
    ("services/domain/llm_domain_service.py", "task_type"): (
        3,
        "LLMDomainService.complete passes its own parameter on and logs it twice; its "
        "callers' names are censused at their own sites",
    ),
    ("services/ethics/semantic_boundary_detector.py", "self.TASK_TYPE"): (
        1,
        "a class attribute; its value is asserted by "
        "test_the_boundary_detectors_class_constant_is_in_the_table below",
    ),
    ("services/llm/config.py", "task_type"): (
        2,
        "resolve_model's two warning log lines, which name the task they were asked for",
    ),
}


def test_every_task_name_the_app_passes_is_in_the_table(capsys):
    resolved, unresolved = census()
    missing = {name: sorted(files) for name, files in resolved.items() if name not in MODEL_CONFIGS}
    with capsys.disabled():
        print(
            f"\n[2536 census] {len(resolved)} task names passed by keyword in services/ and "
            f"web/, {len(unresolved)} sites not resolvable statically (frozen list)"
        )
    assert missing == {}, (
        "task names passed to the LLM client with no MODEL_CONFIGS entry (each would run "
        f"on the unknown-name fallback): {missing}. Add an entry with a ruled tier."
    )
    assert len(resolved) >= 11  # the census is not vacuous


def test_the_unresolvable_sites_are_exactly_the_frozen_list():
    from collections import Counter

    _, unresolved = census()
    found = Counter(unresolved)
    expected = {site: count for site, (count, _why) in KNOWN_UNRESOLVED.items()}
    assert dict(found) == expected, (
        "a task_type= site the census cannot resolve appeared or went away. Pass a string "
        "literal or a TaskType member so it is censused, or record it in KNOWN_UNRESOLVED "
        f"with its reason. found={dict(found)}"
    )
    assert all(why for _count, why in KNOWN_UNRESOLVED.values())


def test_the_boundary_detectors_class_constant_is_in_the_table():
    from services.ethics.semantic_boundary_detector import SemanticBoundaryDetector

    assert SemanticBoundaryDetector.TASK_TYPE in MODEL_CONFIGS


def test_the_census_sees_the_form_the_1829_test_missed():
    """``summarize`` reaches the client as ``TaskType.SUMMARIZE.value``, not a literal."""
    resolved, _ = census()
    assert "summarize" in resolved
    assert any(f.endswith("document_analyzer.py") for f in resolved["summarize"])


@pytest.mark.parametrize("name", SEVEN)
def test_the_seven_are_on_the_default_tier_on_every_provider(name):
    assert MODEL_CONFIGS[name]["model_tier"] == "default"
    for provider in (LLMProvider.ANTHROPIC, LLMProvider.OPENAI):
        with structlog.testing.capture_logs() as cap:
            model = resolve_model(provider, name)
        assert model == PROVIDER_MODELS[provider.value]["default"]
        assert not [e for e in cap if "fallback" in e.get("event", "")]
    heavy = PROVIDER_MODELS["anthropic"].get("heavy")
    assert resolve_model(LLMProvider.ANTHROPIC, name) != heavy


@pytest.mark.parametrize("name", SEVEN)
def test_only_the_tier_changed_for_the_seven(name):
    """They were getting ``reasoning``'s temperature and max_tokens; they still do."""
    assert MODEL_CONFIGS[name]["temperature"] == MODEL_CONFIGS["reasoning"]["temperature"]
    assert MODEL_CONFIGS[name]["max_tokens"] == MODEL_CONFIGS["reasoning"]["max_tokens"]


def test_the_two_chosen_heavy_tasks_stay_heavy():
    assert MODEL_CONFIGS["reasoning"]["model_tier"] == "heavy"
    assert MODEL_CONFIGS["github_content_generation"]["model_tier"] == "heavy"


def test_an_unknown_name_gets_the_default_tier_and_says_so():
    unknown = "a-task-name-nobody-listed-2536"
    assert task_config_for(unknown) is UNKNOWN_TASK_CONFIG
    assert UNKNOWN_TASK_CONFIG["model_tier"] == "default"
    with structlog.testing.capture_logs() as cap:
        model = resolve_model(LLMProvider.ANTHROPIC, unknown)
    assert model == PROVIDER_MODELS["anthropic"]["default"]
    assert model != PROVIDER_MODELS["anthropic"].get("heavy")
    events = [e for e in cap if e.get("event") == "resolve_model_unknown_task_type_fallback"]
    assert events and events[0]["fallback_task_type"] == "default"
    assert events[0]["log_level"] == "warning"


def test_the_client_and_the_resolver_share_one_lookup():
    src = (ROOT / "services" / "llm" / "clients.py").read_text()
    assert "task_config_for(task_type)" in src
    assert 'MODEL_CONFIGS["reasoning"]' not in src
