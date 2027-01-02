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
    """They were getting ``reasoning``'s temperature and max_tokens (0.7 and 2000); they
    still do. ``reasoning`` itself was deleted by issue 2548, so the values are named."""
    assert MODEL_CONFIGS[name]["temperature"] == 0.7
    assert MODEL_CONFIGS[name]["max_tokens"] == 2000
    assert UNKNOWN_TASK_CONFIG["temperature"] == 0.7
    assert UNKNOWN_TASK_CONFIG["max_tokens"] == 2000


# Issue 2548 (Arch, mail 01M95Z1GEH): heavy only with a reason.
def test_a_heavy_entry_carries_a_reason():
    """REMOVED by issue 2548: ``test_the_two_chosen_heavy_tasks_stay_heavy``. Nothing
    called ``reasoning`` or ``github_content_generation``, so both entries are gone and
    this replaces that pin: any heavy entry must say why."""
    for name, config in MODEL_CONFIGS.items():
        if config.get("model_tier") == "heavy":
            reason = config.get("heavy_reason")
            assert (
                isinstance(reason, str) and len(reason.strip()) >= 20
            ), f"{name} is on the heavy tier with no heavy_reason; a reason is Arch's ruling"


def test_the_reason_check_bites(monkeypatch):
    monkeypatch.setitem(MODEL_CONFIGS, "made_up_heavy_2548", {"model_tier": "heavy"})
    with pytest.raises(AssertionError, match="no heavy_reason"):
        test_a_heavy_entry_carries_a_reason()
    monkeypatch.setitem(
        MODEL_CONFIGS,
        "made_up_heavy_2548",
        {"model_tier": "heavy", "heavy_reason": "a made-up reason long enough to count"},
    )
    test_a_heavy_entry_carries_a_reason()


def test_no_entry_is_heavy_today_and_the_two_old_names_fall_to_default():
    assert [n for n, c in MODEL_CONFIGS.items() if c.get("model_tier") == "heavy"] == []
    for name in ("reasoning", "github_content_generation"):
        assert name not in MODEL_CONFIGS
        assert task_config_for(name) is UNKNOWN_TASK_CONFIG
        for provider in (LLMProvider.ANTHROPIC, LLMProvider.OPENAI):
            assert resolve_model(provider, name) == PROVIDER_MODELS[provider.value]["default"]


def test_every_tier_named_in_the_table_exists_for_both_providers():
    tiers = {c.get("model_tier", "default") for c in MODEL_CONFIGS.values()}
    assert tiers <= {"default", "light", "routing", "heavy"}
    for provider in ("anthropic", "openai"):
        for tier in tiers:
            assert tier in PROVIDER_MODELS[provider]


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


# Issue 2548 (Arch, mail 01M962KS5M): the router has its own tier.
ROUTING_TIER_MODELS = {
    "anthropic": "claude-haiku-4-5",
    "openai": "gpt-4o-mini",
    "gemini": "gemini-2.5-flash",
}


def test_the_router_is_the_only_task_on_the_routing_tier():
    on_routing = [n for n, c in MODEL_CONFIGS.items() if c.get("model_tier") == "routing"]
    assert on_routing == ["inversion_routing"]


def test_the_routing_tier_names_todays_router_models_on_every_provider():
    """A failure here is a ROUTER change, not a pin to edit: rule 7 first (x6 on every
    row that moves, the full run, and the bar in Arch's mail 01M962KS5M)."""
    assert set(PROVIDER_MODELS) == set(ROUTING_TIER_MODELS)
    for provider, model in ROUTING_TIER_MODELS.items():
        assert PROVIDER_MODELS[provider]["routing"].value == model
        assert resolve_model(LLMProvider(provider), "inversion_routing").value == model


def test_moving_the_light_tier_does_not_move_the_router(monkeypatch):
    before = resolve_model(LLMProvider.ANTHROPIC, "inversion_routing")
    monkeypatch.setitem(
        PROVIDER_MODELS["anthropic"], "light", PROVIDER_MODELS["anthropic"]["heavy"]
    )
    assert resolve_model(LLMProvider.ANTHROPIC, "inversion_routing") == before
    assert resolve_model(LLMProvider.ANTHROPIC, "document_map") != before


def test_the_light_tier_holds_the_four_sub_step_tasks():
    on_light = sorted(n for n, c in MODEL_CONFIGS.items() if c.get("model_tier") == "light")
    assert on_light == [
        "document_map",
        "document_mode",
        "milestone_resolution",
        "project_namer",  # issue 2934
        "todo_detail_read",  # issue 2810; built and tested, not served
        "todo_selection",
    ]
