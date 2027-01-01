"""
LLM Configuration
Central place for model selection and settings
"""

from enum import Enum
from typing import Any, Dict, Optional


class LLMProvider(Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GEMINI = "gemini"


class LLMModel(Enum):
    # Anthropic models
    CLAUDE_OPUS = "claude-opus-4-8"
    CLAUDE_SONNET = "claude-sonnet-4-6"

    # #1595 Phase 1: Haiku-class tier for the inversion routing call (Arch
    # ruling 2026-08-09 ②: "Haiku-class + ENFORCED structured output").
    # claude-haiku-4-5 is the cheapest current Anthropic model ($1/$5 per MTok).
    CLAUDE_HAIKU = "claude-haiku-4-5"

    # Issue 2548: Anthropic's light tier since 2026-12-06 (Arch's ruling, mail
    # 01M963XP5R). The four light tasks resolve to it; the router does NOT (its tier is
    # "routing", still claude-haiku-4-5). $0.10 / $0.50 per MTok up to a 100,000-token
    # prompt (services/llm/spend_cap.py).
    CLAUDE_HAIKU_55 = "claude-haiku-5-5"

    # Issue 2568: named so it can be MEASURED on the default tier. No tier resolves to
    # it: PROVIDER_MODELS and TIER_FALLBACK_MODELS do not name it, and a test holds that.
    # Moving a tier to it is a separate change with its own evidence (Arch's bar, mail
    # 01M9VX1TD7) and, if it costs more per turn, xian's word through Exec.
    CLAUDE_SONNET_55 = "claude-sonnet-5-5"

    # OpenAI models
    GPT4 = "gpt-4o"
    GPT35 = "gpt-4o-mini"

    # Google Gemini models (wired Apr 16 per #950-adjacent provider diversification)
    GEMINI_FLASH = "gemini-2.5-flash"
    GEMINI_PRO = "gemini-2.5-pro"


# Issue #1126 (2026-05-27): Models that don't accept the `temperature` parameter.
# Anthropic deprecated `temperature` for extended-thinking models like
# claude-opus-4-8 — passing it returns HTTP 400 ("temperature is deprecated
# for this model"). LLMClient checks this set at request-build time and
# omits `temperature` from the payload when the target model is listed here.
#
# When adding new models to LLMModel above: if the model accepts temperature,
# do nothing here. If it doesn't, add the model-id string to this set.
MODELS_WITHOUT_TEMPERATURE: set[str] = {
    "claude-opus-4-8",  # Extended-thinking model; temperature deprecated
}


# Issue 2548 (Arch, mail 01M95Z1GEH): what a model needs in its request, as DATA. The
# Anthropic leg reads the row for the model it is about to call; it never tests a model
# id itself. Keys, all optional:
#   "omit_temperature": True  -> no ``temperature`` in the payload.
#   "thinking": {...}         -> sent as the request's ``thinking``.
#   "extra_body": {...}       -> sent through the SDK's ``extra_body`` (the pinned SDK,
#                                anthropic 0.69.0, has no ``output_config`` parameter;
#                                the upgrade is issue 2565).
#   "min_max_tokens": N       -> ``max_tokens`` is raised to at least N (thinking counts
#                                toward it).
# claude-haiku-5-5 (source: Anthropic's API reference as packaged with the seat tooling,
# cached 2026-11-03, and CIO's read of the pricing page, 2026-12-05): any non-default
# ``temperature`` is a 400; thinking is on by default and may be disabled at effort
# high or below. This row is the measured shape that ships: thinking off, the closest to
# how claude-haiku-4-5 was called. The other arm (thinking on, effort low) was measured
# on 2026-12-06 and came out close on every figure; thinking off is the simpler one.
# Records: dev/2026/12/06/2548-haiku55/.
# claude-sonnet-5-5 (issue 2568; source: the same packaged reference, cached 2026-11-03):
# a non-default ``temperature`` is a 400, and so is ``thinking: {"type": "disabled"}``.
# The one way to turn thinking off is ``{"type": "between_tools"}``, sent with no other
# field and only at effort high or below. This row is the FIRST MEASUREMENT ARM (Arch,
# mail 01M9VX1TD7): between_tools at effort low, the closest to how claude-sonnet-4-6 is
# called today. It is not a shipped shape, because nothing resolves to this model. The
# second arm (adaptive thinking, effort low) is set by the measurement harness, in its
# own process. A forced ``tool_choice`` is also a 400 on this model; the Anthropic leg
# sends none.
MODEL_REQUEST_SHAPES: Dict[str, Dict[str, Any]] = {
    "claude-haiku-5-5": {
        "omit_temperature": True,
        "thinking": {"type": "disabled"},
    },
    "claude-sonnet-5-5": {
        "omit_temperature": True,
        "thinking": {"type": "between_tools"},
        "extra_body": {"output_config": {"effort": "low"}},
    },
}


# Per-provider model preferences for each task type.
# The provider is NOT specified here — it's determined at runtime from user config.
# Issue #940: Removed hardcoded provider assignments that caused UAT failures
# when the pinned provider was unavailable.
PROVIDER_MODELS: Dict[str, Dict[str, LLMModel]] = {
    "anthropic": {
        "default": LLMModel.CLAUDE_SONNET,
        "heavy": LLMModel.CLAUDE_OPUS,
        # "light" tier (#1595): cheapest/fastest model per provider — used by
        # constrained classification-shaped calls (inversion routing). Providers
        # without an explicit light entry fall back to "default" in
        # resolve_model (provider_models.get(tier, provider_models["default"])).
        # Issue 2548 (2026-12-06): claude-haiku-5-5. Measured before the move, each task
        # on its own evidence (Arch's bar, mail 01M962KS5M): document_map on eight
        # summaries of three files (CXO); todo_selection 13 of 13 rows and document_mode
        # 8 of 8 rows identical x6; milestone_resolution 7 of 8, where "when's the
        # milestone deadline" now gets the list of milestones with their dates instead
        # of the next one (CXO and PPM chose the list). The ROUTER is not on this tier.
        "light": LLMModel.CLAUDE_HAIKU_55,
        # "routing" tier (issue 2548, Arch's ruling 2026-12-06, mail 01M962KS5M): the
        # inversion router's model, on its own tier so that a cheap move of the light
        # tier can never carry the router with it. The router's model is catalog-level:
        # changing it changes every route. A change to THIS row is a router change:
        # rule 7 (x6 on every row that moves, then the full run) against the bar in that
        # mail (no asserted write row on a different write; no asserted row regressing
        # outside its noise; the hidden-entry rows hold; no new gate row; net matches at
        # least today's; the gate rows re-run with act_without_asking granted).
        "routing": LLMModel.CLAUDE_HAIKU,
    },
    "openai": {
        "default": LLMModel.GPT4,
        "heavy": LLMModel.GPT4,
        "light": LLMModel.GPT35,
        "routing": LLMModel.GPT35,
    },
    "gemini": {
        "default": LLMModel.GEMINI_FLASH,
        "heavy": LLMModel.GEMINI_PRO,
        "light": LLMModel.GEMINI_FLASH,
        "routing": LLMModel.GEMINI_FLASH,
    },
}

# Issue 2548 (Arch's ruling 2026-12-06, mail 01M9659Z0Z; PPM's bar, mail 01M96581P8): a
# cost saving must not break a feature that works for someone today. Anthropic's own
# reference says a model can be unavailable to an organization (a 404 ``not_found_error``)
# or blocked by an access requirement (a 403 ``permission_error``), so a person's own key
# may be refused the newer light model. For that ONE case the tier names the model it
# used before. The Anthropic leg uses it only when the provider refuses the tier's model
# with its not-found or permission-denied error TYPE (never on text, a timeout, an
# overload, a 5xx, a rejected key or the spend cap), once, for that call. The fallback
# call is reserved and settled like any call and is logged with both model names. It is
# an explicit, logged choice named here as data; there is no other fallback between
# models. The "routing" tier has NO entry: the router never falls back.
TIER_FALLBACK_MODELS: Dict[str, Dict[str, LLMModel]] = {
    "anthropic": {"light": LLMModel.CLAUDE_HAIKU},
}


def fallback_model_for(provider: LLMProvider, task_type: str) -> Optional[LLMModel]:
    """The model to use if the provider refuses ``task_type``'s model as unavailable to
    this key, or None (the usual case: the refusal stands)."""
    tier = task_config_for(task_type).get("model_tier", "default")
    return TIER_FALLBACK_MODELS.get(provider.value, {}).get(tier)


# Task configurations — provider-agnostic.
# "model_tier" selects from PROVIDER_MODELS: "default", "light", "routing" or "heavy".
# Issue 2548 (Arch's ruling, 2026-12-06, mail 01M95Z1GEH): the tier is code's choice.
#   default: anything that answers the person.
#   light:   a sub-step whose output feeds another call (map, classify, extract).
#   routing: the inversion router only. Its model changes only as a router change.
#   heavy:   only with a reason. A heavy entry carries a ``heavy_reason`` string, and the
#            census test fails on one without it. A reason is Arch's ruling, not a
#            default. No entry is heavy today: ``reasoning`` and
#            ``github_content_generation`` were the last two, no call site named either
#            (traced 2026-12-06), and both were deleted. A name with no entry gets
#            ``UNKNOWN_TASK_CONFIG``, the default tier.
# Issue 2536 (Arch's ruling, 2026-12-05): what a task name with NO entry below gets.
# It used to get ``MODEL_CONFIGS["reasoning"]``, the heavy tier, so a name nobody had
# listed bought the top model on the person's own key (every document summary ran on
# ``claude-opus-4-8`` on Anthropic). An unknown name now costs the ordinary price. The
# fallback still logs its warning, so it stays loud; ``temperature`` and ``max_tokens``
# are the values those callers were already getting from ``reasoning``.
UNKNOWN_TASK_CONFIG: Dict[str, Any] = {
    "model_tier": "default",
    "temperature": 0.7,
    "max_tokens": 2000,
}


def task_config_for(task_type: str) -> Dict[str, Any]:
    """The config for ``task_type``, or ``UNKNOWN_TASK_CONFIG`` when it has no entry.
    The one lookup ``resolve_model`` and the client share, so they cannot disagree."""
    return MODEL_CONFIGS.get(task_type, UNKNOWN_TASK_CONFIG)


MODEL_CONFIGS: Dict[str, Dict[str, Any]] = {
    # ADR-085 condition 5 (issue 2505): the router-hidden entries are reachable only when
    # this task's model names one of their keys. That was measured on these settings and
    # on PROVIDER_MODELS' "default" model for anthropic and openai (2026-12-04, record in
    # dev/2026/12/04/2505-classifier-measurement/). Changing the tier, the settings or
    # either default model needs that measurement re-run first; the pin is in
    # tests/unit/services/configuration/test_classifier_prompt_2410.py.
    "intent_classification": {
        "model_tier": "default",
        "temperature": 0.3,
        "max_tokens": 500,
    },
    "code_generation": {
        "model_tier": "default",
        "temperature": 0.5,
        "max_tokens": 1500,
    },
    # Issue #907: Conversational floor — contextual LLM responses for unmatched queries
    "conversation": {
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 1000,
    },
    # Issue #1004 Fix B: Semantic boundary detector — JSON classification only.
    # Low temperature for deterministic classification; small max_tokens since
    # output is the SemanticDetectorOutput envelope (~150 tokens worst case).
    "boundary_detection": {
        "model_tier": "default",
        "temperature": 0.2,
        "max_tokens": 400,
    },
    # Issue 2536 (Arch's ruling, 2026-12-05): seven task names the app passes had no
    # entry and fell through to "reasoning", the heavy tier. Nobody chose the top model
    # for them; each is on the default tier now (Sonnet on Anthropic, gpt-4o on OpenAI).
    # Only the tier changes: temperature and max_tokens are what "reasoning" gave them.
    # A new task name needs an entry here: tests/unit/services/llm/
    # test_every_task_name_has_a_config_2536.py reads every ``task_type=`` the app passes.
    # Issue 2534 (Arch's levers, 2026-12-05; measured in dev/2026/12/05/2534-pieces-pricing):
    # a long file is read in pieces. The map call (one per piece) is on the LIGHT tier
    # with a hard 300-token cap; the reduce call is on the default tier.
    "document_map": {  # document_analyzer: one digest per piece of a long file
        "model_tier": "light",
        "temperature": 0.2,
        "max_tokens": 300,
    },
    # document_reduce keeps a 2,000-token cap, the same as "summarize", NOT the 1,000
    # first ruled: measured on the built path 2026-12-05, a 1,000 cap cut Sonnet's JSON
    # summary short (it wrote 1,548 output tokens for the fixture book) and the person
    # saw "Parsing Error". Lowering it needs a shorter summary asked for in the prompt
    # and a measured run first.
    "document_reduce": {  # document_analyzer: the summary over a long file's digests
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "summarize": {  # document_analyzer: every document summary
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "question_answering": {  # document_handlers: a question about a document
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "document_comparison": {  # document_handlers
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "conversational_reference": {  # document_handlers
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "relationship_analysis": {  # knowledge_graph/ingestion
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "work_item_extraction": {  # domain/work_item_extractor
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    "general": {  # domain/llm_domain_service
        "model_tier": "default",
        "temperature": 0.7,
        "max_tokens": 2000,
    },
    # Issue #1126 (2026-05-27): Slot extraction — JSON extraction of structured
    # slot values from natural-language user messages. Use default-tier model
    # (Sonnet) — the task is structured extraction, not deep reasoning. Low
    # temperature for deterministic output. Previously fell through to
    # "reasoning" default which routed to CLAUDE_OPUS (heavy tier), which
    # doesn't accept temperature, which is why #1121's slot-extraction live
    # smoke failed today.
    "slot_extraction": {
        "model_tier": "default",
        "temperature": 0.2,
        "max_tokens": 800,
    },
    # #1595 Phase 1: the Inversion's constrained routing call — one Haiku-class
    # call per turn whose output is CONSTRAINED to the registry-derived grammar
    # (Arch ruling 2026-08-09). Low temperature for deterministic selection;
    # output is a small JSON object (operation/args/confidence/rationale).
    # Model tier is the configuration knob for the router's model (the app's
    # standard model-selection path — change it here, not in the router).
    # Issue 2548: its own tier, "routing" (see PROVIDER_MODELS). Same models as before.
    "inversion_routing": {
        "model_tier": "routing",
        "temperature": 0.1,
        "max_tokens": 400,
    },
    # Issue 2934 (Arch, mail 01MB6E00MZX4TGDXBNGTQCEQYX): the op-local call at the hidden
    # project-to-do entry that names which stored project the message names. Its reply
    # is a one-key JSON object that code checks against the stored names. Its own task
    # type, so its spend is its own line.
    "project_namer": {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 80,
    },
    # #2197 (Arch 2026-11-01): the op-local milestone resolver — one small call
    # after the router picked get_project_status / list_milestones, whose reply
    # is a tiny JSON object (an index into the milestones code read). Same tier
    # and temperature as the router; without an entry it would fall through to
    # "reasoning" (heavy tier, #1829).
    "milestone_resolution": {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 100,
    },
    # #2219 / #2295 (Arch 2026-11-06 07:31): the op-local todo selector, one small
    # call after the router picked list_todos_query; its reply is a one-key JSON
    # object ("next", "completed" or null). Same tier and temperature as the router.
    "todo_selection": {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 30,
    },
    # Issue 2541 (Arch 2026-12-05): the op-local mode call inside analyze_document, one
    # small call after one of the person's files is bound; its reply is a one-key JSON
    # object ("fact" or "whole"). Same tier and temperature as the router.
    "document_mode": {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 30,
    },
    # Issue 2810 (Arch's seam, 2026-12-24, choice 4): the op-local call that copies a
    # to-do's title and due words out of the request; its reply is a two-key JSON object
    # of the person's own words, which code checks before use. Its own task type, so its
    # spend is its own line. Not served: ``todo_detail_read.SERVED`` is False.
    "todo_detail_read": {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 120,
    },
}


# Map deprecated model IDs to current equivalents (PA proposal, Lead-approved
# 2026-06-12). Update ONE entry here when Anthropic deprecates a model —
# downstream code/config/env passing a deprecated ID resolves gracefully
# instead of hard-erroring. Resolution logs a warning so stale IDs stay findable.
MODEL_ALIASES: Dict[str, str] = {
    "claude-sonnet-4-20250514": "claude-sonnet-4-6",
    "claude-opus-4-7": "claude-opus-4-8",
}


def resolve_model_alias(model_id: str) -> str:
    """Translate a deprecated model ID to its current equivalent.

    Logs on alias HIT — silent resolution forever is how stale IDs linger
    (#1193 doc/behavior-honesty principle); the warning makes them findable
    without breaking anyone.
    """
    resolved = MODEL_ALIASES.get(model_id, model_id)
    if resolved != model_id:
        import structlog

        structlog.get_logger().warning("model_alias_resolved", from_id=model_id, to_id=resolved)
    return resolved


def resolve_model(provider: LLMProvider, task_type: str) -> LLMModel:
    """Resolve the appropriate model for a provider + task type combination.

    #1829 (Arch finding, 2026-09-19): this function is TOTAL, but by FALLING
    THROUGH rather than by covering its domain — an unrecognized task_type
    silently bought the "reasoning" (heavy) tier, and an unrecognized
    provider silently returned OpenAI's models, with nothing failing or
    logging either way. Under BYOC (#1812: every call is billed to the
    caller's own key) the first case is a spend defect, not only a
    correctness one.

    Decision (Lead via #1829 lane, 2026-09-24): KEEP both fallbacks —
    raising here would take down the whole request path for an axis that's
    unreached today (CXO's #1823 measurement: 8/8 MODEL_CONFIGS task types
    resolve for 3/3 PROVIDER_MODELS providers, no failing pair) — but stop
    them being SILENT. Each fallback now logs a structured warning naming
    exactly which axis (task_type vs. provider) fell through and what it
    fell through TO, so a typo'd/renamed task_type or a not-yet-registered
    provider is discoverable in logs instead of quietly buying the most
    expensive tier or the wrong vendor's model IDs. Enforced by
    tests/unit/services/llm/test_provider_agnosticism_1829.py, which asserts
    (a) every currently-known (task_type, provider) pair resolves WITHOUT
    tripping either fallback log line, and (b) a deliberately-unknown pair
    DOES trip it (the fallback stays reachable and loud, not vestigial).
    """
    import structlog

    config = MODEL_CONFIGS.get(task_type)
    if config is None:
        # Issue 2536: falls to the DEFAULT tier (was "reasoning", the heavy tier).
        structlog.get_logger().warning(
            "resolve_model_unknown_task_type_fallback",
            task_type=task_type,
            fallback_task_type="default",
            provider=getattr(provider, "value", provider),
        )
        config = UNKNOWN_TASK_CONFIG
    tier = config.get("model_tier", "default")
    provider_key = provider.value
    provider_models = PROVIDER_MODELS.get(provider_key)
    if provider_models is None:
        structlog.get_logger().warning(
            "resolve_model_unknown_provider_fallback",
            provider=provider_key,
            fallback_provider="openai",
            task_type=task_type,
        )
        provider_models = PROVIDER_MODELS["openai"]
    return provider_models.get(tier, provider_models["default"])


def get_default_model_for_provider(provider_name: str) -> str:
    """Get the default model ID string for a provider.

    #947: Single source of truth for model defaults, used by both LLMClient
    (via resolve_model) and LLMDomainService adapter initialization.
    Eliminates hardcoded model strings that drift out of sync.
    """
    provider_models = PROVIDER_MODELS.get(provider_name, PROVIDER_MODELS.get("openai", {}))
    model_enum = provider_models.get("default")
    if model_enum and hasattr(model_enum, "value"):
        return model_enum.value
    return "gpt-4o"  # safe fallback
