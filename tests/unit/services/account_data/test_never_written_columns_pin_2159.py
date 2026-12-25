"""Issue 2159 step 2: the pin on the columns the export drops as "never written".

Fourteen JSON columns are left out of a person's export because code stores them from a
field nothing fills, and a counts read (2026-12-24) found only the empty value in them
(``JSON_NEVER_WRITTEN`` in ``services/account_data/owner_inventory.py``). "Nothing fills
it" is a fact about today's code. This file is what makes it safe to rest on: the day
something starts to fill one of these columns, a test here fails, and that is the day the
column gets its read (Arch 01MAMXHGMTZ71HF9ARK4NDV3NJ and 01MAMY9XGWXSFW1BR6T09NXBMX; HOST
01MAMXTY4CSBT7KJ42C0ZZS91K and 01MAMYHYWQV7PCJ672T7J6MJQR).

Two layers, each an exact census over ``services/``, ``web/``, ``scripts/`` and ``cli/``
with no exemption by pattern:

1. STORE SITES: every place a pinned column is put on its row (a constructor keyword on
   the row model, an assignment to the attribute, ``.values(...)``, ``setattr``, and
   every ``setattr`` whose attribute name is a variable). Each carries one line saying
   what feeds it.
2. FEEDERS: every place a value could enter a field a store site reads (a domain object
   built with the field, or from a dict; a call that passes it; a write into it in
   place). This is the layer that fires the day a writer appears.

If a test here fails, do NOT just add the new line to the list. Read what the new site
stores or passes. If it can put a person's data (or anyone else's) in the column, the
column is no longer never written: move it out of ``JSON_NEVER_WRITTEN`` with a read of
its writers, reviewed by Arch and HOST. Only a site that cannot fill the column is added
here, with its reason.
"""

import ast
from collections import Counter
from pathlib import Path

from services.account_data import owner_inventory as inv

_REPO = Path(__file__).resolve().parents[4]
_ROOTS = ("services", "web", "scripts", "cli")

# Row model class -> {attribute on the model: (table, column)}. Checked against the
# models and the inventory by test_the_pinned_columns_are_exactly_the_never_written_map.
ROW_MODELS = {
    "TodoDB": {
        "list_metadata": ("todo_items", "list_metadata"),
        "external_refs": ("todo_items", "external_refs"),
    },
    "ListDB": {"list_metadata": ("lists", "metadata")},
    "ConnectorBinding": {"capability_profile": ("connector_bindings", "capability_profile")},
    "FeedbackDB": {
        "categories": ("feedback", "categories"),
        "tags": ("feedback", "tags"),
        "conversation_context": ("feedback", "conversation_context"),
    },
    "ConversationLinkDB": {"additional_types": ("conversation_links", "additional_types")},
    "KnowledgeEdgeDB": {"node_metadata": ("knowledge_edges", "node_metadata")},
    "ConversationTurnDB": {
        "entities": ("conversation_turns", "entities"),
        "references": ("conversation_turns", "references"),
        "context_used": ("conversation_turns", "context_used"),
    },
    "StandupConversationDB": {"turns": ("standup_conversations", "turns")},
    "ConversationalMemoryEntryDB": {
        "entities_mentioned": ("conversational_memory_entries", "entities_mentioned")
    },
}
_ATTRS = frozenset(a for attrs in ROW_MODELS.values() for a in attrs)

# Domain classes a row is built from -> the fields that feed a pinned column.
DOMAIN_FIELDS = {
    "ConversationTurn": {"entities", "references", "context_used"},
    "Feedback": {"categories", "tags", "conversation_context"},
    "Todo": {"external_refs", "list_metadata"},
    "List": {"metadata"},
    "TodoList": {"metadata"},
    "KnowledgeEdge": {"metadata"},
    "ConversationLink": {"additional_types"},
    "StandupConversation": {"turns"},
    "ConversationalMemoryEntry": {"entities_mentioned"},
}
_FIELD_NAMES = _ATTRS | frozenset(f for fields in DOMAIN_FIELDS.values() for f in fields)
_MUTATORS = frozenset(
    {"add", "append", "clear", "extend", "insert", "pop", "remove", "setdefault", "update"}
)
# Functions on the way to a store site -> the keywords that carry a pinned field. None
# means every call is listed, whatever it passes.
FEEDER_CALLS = {
    "upsert": {"capability_profile"},
    "capture_feedback": {"tags", "categories", "conversation_context"},
    "update_feedback": None,
    "save_conversation_turn": {"entities", "references", "context_used"},
    "_save_conversation_turn": {"entities", "references", "context_used"},
    "record_conversation_end": None,
    "on_session_end": None,
    "on_session_timeout": None,
    "add_turn": None,
    "create_edge": {"metadata"},
    "create_edges_bulk": None,
    "TodoKnowledgeService": None,
}
# A keyword with one of these names, in ANY call, is listed: the names are specific
# enough to mean the pinned field wherever they appear.
SPECIFIC_KEYWORDS = frozenset(
    {
        "additional_types",
        "capability_profile",
        "context_used",
        "conversation_context",
        "entities_mentioned",
        "external_refs",
        "knowledge_service",
        "list_metadata",
        "node_metadata",
    }
)


def _files():
    for root in _ROOTS:
        yield from sorted((_REPO / root).rglob("*.py"))


def _callee(func):
    if isinstance(func, ast.Name):
        return func.id
    return func.attr if isinstance(func, ast.Attribute) else None


class _Walker(ast.NodeVisitor):
    def __init__(self, rel, sink):
        self.rel, self.sink, self.stack = rel, sink, []

    def _scope(self, node):
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _scope

    def where(self):
        return ".".join(self.stack) or "<module>"

    def add(self, form, what):
        self.sink[(self.rel, self.where(), form, what)] += 1


class _StoreWalker(_Walker):
    """Layer 1: every place a pinned column is put on its row."""

    def _row_class(self, func):
        name = _callee(func)
        if name == "cls":  # a row model's own classmethod building itself
            return next((c for c in reversed(self.stack) if c in ROW_MODELS), None)
        return name if name in ROW_MODELS else None

    def visit_Call(self, node):
        name = _callee(node.func)
        model = self._row_class(node.func)
        if model:
            for kw in node.keywords:
                if kw.arg is None:
                    self.add("star", model)
                elif kw.arg in ROW_MODELS[model]:
                    self.add("keyword", f"{model}.{kw.arg}")
        if name in ("values", "update"):
            for kw in node.keywords:
                if kw.arg in _ATTRS:
                    self.add("values", kw.arg)
            for arg in node.args:
                if isinstance(arg, ast.Dict):
                    for key in arg.keys:
                        if isinstance(key, ast.Constant) and key.value in _ATTRS:
                            self.add("values", key.value)
                        elif isinstance(key, ast.Attribute) and key.attr in _ATTRS:
                            self.add("values", key.attr)
        if name == "setattr" and len(node.args) >= 2:
            second = node.args[1]
            if isinstance(second, ast.Constant):
                if second.value in _ATTRS:
                    self.add("setattr", second.value)
            else:
                self.add("setattr-by-variable", ast.unparse(node.args[0]))
        self.generic_visit(node)

    def _target(self, target):
        if isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                self._target(element)
        elif isinstance(target, ast.Attribute) and target.attr in _ATTRS:
            base = ast.unparse(target.value)
            in_row_model = any(c in ROW_MODELS for c in self.stack)
            if base != "self" or in_row_model:
                self.add("assign", f"{base}.{target.attr}")

    def visit_Assign(self, node):
        for target in node.targets:
            self._target(target)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._target(node.target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self._target(node.target)
        self.generic_visit(node)


class _FeederWalker(_Walker):
    """Layer 2: every place a value could enter a field that a store site reads."""

    def visit_Call(self, node):
        name = _callee(node.func)
        if name in DOMAIN_FIELDS:
            for kw in node.keywords:
                if kw.arg is None:
                    self.add("domain-star", name)
                elif kw.arg in DOMAIN_FIELDS[name]:
                    self.add("domain-keyword", f"{name}.{kw.arg}")
        if name in ("from_dict", "model_validate", "parse_obj") and isinstance(
            node.func, ast.Attribute
        ):
            owner = ast.unparse(node.func.value).split(".")[-1]
            if owner in DOMAIN_FIELDS:
                self.add("domain-from-dict", f"{owner}.{name}")
        if name in FEEDER_CALLS:
            wanted = FEEDER_CALLS[name]
            if wanted is None:
                receiver = (
                    ast.unparse(node.func.value) if isinstance(node.func, ast.Attribute) else ""
                )
                what = f"{receiver}.{name}" if receiver else name
                if name == "add_turn":
                    # Three classes have an add_turn. Listed once per file and receiver,
                    # so a new call on a receiver already listed does not move the pin.
                    self.sink[(self.rel, "", "call", what)] = 1
                else:
                    self.add("call", what)
            else:
                for kw in node.keywords:
                    if kw.arg is None:
                        self.add("call-star", name)
                    elif kw.arg in wanted:
                        self.add("call-keyword", f"{name}.{kw.arg}")
        for kw in node.keywords:
            if (
                kw.arg in SPECIFIC_KEYWORDS
                and name not in ROW_MODELS
                and name != "cls"
                and kw.arg not in DOMAIN_FIELDS.get(name, ())
            ):
                self.add("any-keyword", f"{name}.{kw.arg}")
        # A value put INTO a field in place: x.tags.append(...), x.metadata.update(...).
        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr in _MUTATORS
            and isinstance(node.func.value, ast.Attribute)
            and node.func.value.attr in _FIELD_NAMES
        ):
            holder = ast.unparse(node.func.value.value)
            self.add("field-write", f"{holder}.{node.func.value.attr}.{node.func.attr}")
        self.generic_visit(node)

    def _target(self, target):
        if isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                self._target(element)
            return
        if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Attribute):
            if target.value.attr in _FIELD_NAMES:
                holder = ast.unparse(target.value.value)
                self.add("field-write", f"{holder}.{target.value.attr}[]")
        elif isinstance(target, ast.Attribute) and target.attr in _FIELD_NAMES:
            # Plain assignments the store walker does not list: a field on ``self`` outside
            # a row model, and the domain name ``metadata`` (the row attributes differ).
            base = ast.unparse(target.value)
            in_row_model = any(c in ROW_MODELS for c in self.stack)
            if (base == "self" and not in_row_model) or target.attr not in _ATTRS:
                self.add("field-write", f"{base}.{target.attr}=")

    def visit_Assign(self, node):
        for target in node.targets:
            self._target(target)
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        self._target(node.target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        if node.value is not None:
            self._target(node.target)
        self.generic_visit(node)


def _census(walker_class, sources=None):
    sink: Counter = Counter()
    if sources is None:
        sources = (
            (p.relative_to(_REPO).as_posix(), p.read_text(encoding="utf-8")) for p in _files()
        )
    for rel, text in sources:
        walker_class(rel, sink).visit(ast.parse(text))
    return dict(sink)


def store_sites(sources=None):
    return _census(_StoreWalker, sources)


def feeder_sites(sources=None):
    return _census(_FeederWalker, sources)


# ── layer 1: store sites ──
# (file, function, form, what) -> (count, what feeds it)
STORE_SITES = {
    (
        "scripts/inversion_phase3_deletion_gate.py",
        "plan_fallback_outcome_cached",
        "setattr-by-variable",
        "PreClassifier",
    ): (
        2,
        "a measurement script swapping pattern lists on the PreClassifier class; not a row",
    ),
    (
        "scripts/inversion_phase3_deletion_gate.py",
        "reabsorption_check",
        "setattr-by-variable",
        "PreClassifier",
    ): (
        2,
        "a measurement script swapping pattern lists on the PreClassifier class; not a row",
    ),
    ("services/admin/people_store.py", "update_person", "setattr-by-variable", "row"): (
        1,
        "the operator's people row (PersonDB); the keys are a fixed set built in this function",
    ),
    ("services/auth/narrow_flags.py", "set_flag", "setattr-by-variable", "user"): (
        1,
        "a users row; the key is checked against NARROW_FLAGS first",
    ),
    (
        "services/connectors/binding_repository.py",
        "ConnectorBindingRepository.upsert",
        "assign",
        "row.capability_profile",
    ): (
        1,
        "stores the capability_profile argument when it is not None. No caller passes one (layer 2: no capability_profile keyword anywhere)",
    ),
    (
        "services/database/models.py",
        "ConversationTurnDB.from_domain",
        "keyword",
        "ConversationTurnDB.context_used",
    ): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    (
        "services/database/models.py",
        "ConversationTurnDB.from_domain",
        "keyword",
        "ConversationTurnDB.entities",
    ): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    (
        "services/database/models.py",
        "ConversationTurnDB.from_domain",
        "keyword",
        "ConversationTurnDB.references",
    ): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    ("services/database/models.py", "FeedbackDB.from_domain", "keyword", "FeedbackDB.categories"): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    (
        "services/database/models.py",
        "FeedbackDB.from_domain",
        "keyword",
        "FeedbackDB.conversation_context",
    ): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    ("services/database/models.py", "FeedbackDB.from_domain", "keyword", "FeedbackDB.tags"): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    (
        "services/database/models.py",
        "KnowledgeEdgeDB.from_domain",
        "keyword",
        "KnowledgeEdgeDB.node_metadata",
    ): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    ("services/database/models.py", "ListDB.from_domain", "keyword", "ListDB.list_metadata"): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    (
        "services/database/models.py",
        "StandupConversationDB.from_domain",
        "keyword",
        "StandupConversationDB.turns",
    ): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    ("services/database/models.py", "TodoDB.from_domain", "keyword", "TodoDB.external_refs"): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    ("services/database/models.py", "TodoDB.from_domain", "keyword", "TodoDB.list_metadata"): (
        1,
        "the row built from its domain object: copies that object's field. What can fill the field is layer 2",
    ),
    (
        "services/database/repositories.py",
        "BaseRepository.update",
        "setattr-by-variable",
        "entity",
    ): (
        1,
        "any column of the repository's own model, by keyword. A caller naming a pinned attribute is caught by the 'values' form, which reads every call named update",
    ),
    (
        "services/database/repositories.py",
        "ConversationRepository.save_turn",
        "assign",
        "existing.context_used",
    ): (
        1,
        "the turn update copies the domain turn's field. Nothing fills it (layer 2)",
    ),
    (
        "services/database/repositories.py",
        "ConversationRepository.save_turn",
        "assign",
        "existing.entities",
    ): (
        1,
        "the turn update copies the domain turn's field. The one save that takes entities is never passed any (layer 2)",
    ),
    (
        "services/database/repositories.py",
        "ConversationRepository.save_turn",
        "assign",
        "existing.references",
    ): (
        1,
        "the turn update copies the domain turn's field. Nothing fills it (layer 2)",
    ),
    (
        "services/database/repositories.py",
        "StandupConversationRepository.update",
        "assign",
        "row.turns",
    ): (
        1,
        "the standup save copies the domain conversation's turns. Its only append is add_turn, which nothing calls (layer 2)",
    ),
    (
        "services/feedback/feedback_service.py",
        "FeedbackService.update_feedback",
        "assign",
        "feedback_db.categories",
    ): (
        1,
        "inside update_feedback, which nothing calls (layer 2: no update_feedback call)",
    ),
    (
        "services/feedback/feedback_service.py",
        "FeedbackService.update_feedback",
        "assign",
        "feedback_db.tags",
    ): (
        1,
        "inside update_feedback, which nothing calls (layer 2: no update_feedback call)",
    ),
    (
        "services/integrations/slack/attention_model.py",
        "AttentionModel.update_attention_event",
        "setattr-by-variable",
        "event",
    ): (
        1,
        "an in-memory Slack attention event; not a row",
    ),
    (
        "services/intent_service/classifier.py",
        "IntentClassifier.classify",
        "assign",
        "intent_obj.entities",
    ): (
        1,
        "an Intent object in the classifier, not a row and not a turn",
    ),
    (
        "services/intent_service/document_mode_resolve.py",
        "resolve_document_mode",
        "setattr-by-variable",
        "mode",
    ): (
        1,
        "a document-mode object built in this function; not a row",
    ),
    (
        "services/intent_service/repo_clarification.py",
        "note_unbound_analysis_answer",
        "setattr-by-variable",
        "intent_service",
    ): (
        1,
        "a slot on the intent service object, under one fixed attribute name; not a row",
    ),
    (
        "services/onboarding/portfolio_manager.py",
        "PortfolioOnboardingManager.add_turn",
        "assign",
        "session.turns",
    ): (
        1,
        "the onboarding session's own turn list, trimmed in memory; not a pinned row",
    ),
    (
        "services/repositories/conversational_memory_repository.py",
        "ConversationalMemoryRepository.save_entry",
        "keyword",
        "ConversationalMemoryEntryDB.entities_mentioned",
    ): (
        1,
        "the row built from the domain memory entry: copies its entities_mentioned. What can fill it is layer 2",
    ),
    (
        "services/standup/conversation_manager.py",
        "StandupConversationManager.add_turn",
        "assign",
        "conversation.turns",
    ): (
        1,
        "the trim inside the standup manager's add_turn, which nothing calls (layer 2)",
    ),
}

# ── layer 2: feeders ──
# (file, function, form, what) -> (count, why it does not fill a pinned column today)
FEEDER_SITES = {
    (
        "services/analysis/document_analyzer.py",
        "DocumentAnalyzer.analyze",
        "field-write",
        "refused.metadata[]",
    ): (
        1,
        "an analysis result's metadata; not a list or an edge",
    ),
    (
        "services/conversation/conversation_manager.py",
        "ConversationManager.save_conversation_turn",
        "domain-keyword",
        "ConversationTurn.entities",
    ): (
        1,
        "THE feeder for conversation_turns.entities: the turn is built with the entities argument, or the empty list. The argument's one source is the keyword pinned two lines below",
    ),
    (
        "services/database/models.py",
        "ConversationTurnDB.to_domain",
        "domain-keyword",
        "ConversationTurn.context_used",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "ConversationTurnDB.to_domain",
        "domain-keyword",
        "ConversationTurn.entities",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "ConversationTurnDB.to_domain",
        "domain-keyword",
        "ConversationTurn.references",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "FeedbackDB.to_domain",
        "domain-keyword",
        "Feedback.categories",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "FeedbackDB.to_domain",
        "domain-keyword",
        "Feedback.conversation_context",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    ("services/database/models.py", "FeedbackDB.to_domain", "domain-keyword", "Feedback.tags"): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "KnowledgeEdgeDB.to_domain",
        "domain-keyword",
        "KnowledgeEdge.metadata",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    ("services/database/models.py", "ListDB.to_domain", "domain-keyword", "List.metadata"): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "StandupConversationDB.to_domain",
        "domain-keyword",
        "ConversationTurn.context_used",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "StandupConversationDB.to_domain",
        "domain-keyword",
        "ConversationTurn.entities",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "StandupConversationDB.to_domain",
        "domain-keyword",
        "ConversationTurn.references",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/models.py",
        "StandupConversationDB.to_domain",
        "domain-keyword",
        "StandupConversation.turns",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    ("services/database/models.py", "TodoDB.to_domain", "domain-keyword", "Todo.external_refs"): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/database/repositories.py",
        "WorkItemRepository.create_from_workflow",
        "any-keyword",
        "create.external_refs",
    ): (
        1,
        "a WorkItem row (work_items), given the empty object; not todo_items",
    ),
    ("services/domain/models.py", "TodoList.__init__", "domain-star", "List"): (
        1,
        "TodoList's constructor passes its own keywords on to List. Every TodoList construction is listed in this census, and each is a round trip from a row",
    ),
    (
        "services/feedback/feedback_service.py",
        "FeedbackService.capture_feedback",
        "domain-keyword",
        "Feedback.conversation_context",
    ): (
        1,
        "capture_feedback's conversation_context parameter, or the empty object. Its one caller, the feedback route, does not pass it: no 'capture_feedback.conversation_context' line here",
    ),
    (
        "services/feedback/feedback_service.py",
        "FeedbackService.capture_feedback",
        "domain-keyword",
        "Feedback.tags",
    ): (
        1,
        "capture_feedback's tags parameter, or the empty list. Its one caller, the feedback route, does not pass it: no 'capture_feedback.tags' line here",
    ),
    (
        "services/health/integration_health_monitor.py",
        "IntegrationHealthMonitor.record_success",
        "field-write",
        "component.metadata.update",
    ): (
        1,
        "a health component's metadata; not a list or an edge",
    ),
    ("services/intent/intent_service.py", "", "call", "conv_ctx.add_turn"): (
        1,
        "the chat conversation context's add_turn (in memory), not the standup manager's",
    ),
    (
        "services/intent/intent_service.py",
        "IntentService._save_conversation_turn",
        "call-keyword",
        "save_conversation_turn.entities",
    ): (
        1,
        "forwards _save_conversation_turn's own entities parameter. That method's one caller (process_intent) passes no entities: there is no '_save_conversation_turn.entities' line in this census, and one appearing is the writer",
    ),
    ("services/intent_service/conversation_context.py", "", "call", "conv_ctx.add_turn"): (
        1,
        "the chat conversation context's add_turn (in memory), not the standup manager's",
    ),
    (
        "services/intent_service/conversation_context.py",
        "ConversationContext._prune_old_turns",
        "field-write",
        "self.turns=",
    ): (
        2,
        "the chat conversation context's in-memory turn list being pruned; not a row",
    ),
    (
        "services/intent_service/conversation_context.py",
        "ConversationContext.add_turn",
        "field-write",
        "self.turns.append",
    ): (
        1,
        "the chat conversation context's in-memory turn list; not a row",
    ),
    (
        "services/knowledge/knowledge_graph_service.py",
        "KnowledgeGraphService.create_edge",
        "domain-keyword",
        "KnowledgeEdge.metadata",
    ): (
        1,
        "create_edge's metadata parameter, or the empty object. Its one keyword caller is unreachable (below)",
    ),
    (
        "services/knowledge/knowledge_graph_service.py",
        "KnowledgeGraphService.create_edges_bulk",
        "call",
        "self.repo.create_edges_bulk",
    ): (
        1,
        "the graph service's own bulk method. Nothing calls it: the only create_edges_bulk call in this census is its inner call to the repository",
    ),
    (
        "services/knowledge/knowledge_graph_service.py",
        "KnowledgeGraphService.create_edges_bulk",
        "domain-keyword",
        "KnowledgeEdge.metadata",
    ): (
        1,
        "the graph service's own bulk method. Nothing calls it: the only create_edges_bulk call in this census is its inner call to the repository",
    ),
    (
        "services/knowledge/knowledge_graph_service.py",
        "KnowledgeGraphService.update_node",
        "field-write",
        "node.metadata.update",
    ): (
        1,
        "a graph NODE's metadata; knowledge_nodes is not a pinned table",
    ),
    (
        "services/knowledge/semantic_indexing_service.py",
        "SemanticIndexingService.index_node",
        "field-write",
        "node.metadata=",
    ): (
        1,
        "a graph NODE's metadata; knowledge_nodes is not a pinned table",
    ),
    (
        "services/knowledge/semantic_indexing_service.py",
        "SemanticIndexingService.index_node",
        "field-write",
        "node.metadata[]",
    ): (
        1,
        "a graph NODE's metadata; knowledge_nodes is not a pinned table",
    ),
    (
        "services/memory/conversational_memory.py",
        "ConversationalMemoryService.record_conversation_end",
        "domain-keyword",
        "ConversationalMemoryEntry.entities_mentioned",
    ): (
        1,
        "record_conversation_end builds the entry with its entities argument. Its one caller is the session hook below",
    ),
    (
        "services/memory/session_hooks.py",
        "on_session_end",
        "call",
        "memory_service.record_conversation_end",
    ): (
        1,
        "the only caller of record_conversation_end, inside on_session_end. Arch's key: a caller outside services/memory/ is the writer",
    ),
    ("services/memory/session_hooks.py", "on_session_timeout", "call", "on_session_end"): (
        1,
        "on_session_timeout calling on_session_end, inside the hooks module. Nothing outside the module calls either hook",
    ),
    (
        "services/observability/slack_monitor.py",
        "StageMetrics.complete_failure",
        "field-write",
        "self.metadata.update",
    ): (
        1,
        "a Slack stage-metrics object's metadata, in memory; not a row",
    ),
    (
        "services/observability/slack_monitor.py",
        "StageMetrics.complete_success",
        "field-write",
        "self.metadata.update",
    ): (
        1,
        "a Slack stage-metrics object's metadata, in memory; not a row",
    ),
    ("services/onboarding/portfolio_handler.py", "", "call", "self.manager.add_turn"): (
        1,
        "the onboarding portfolio manager's add_turn, not the standup manager's",
    ),
    (
        "services/onboarding/portfolio_manager.py",
        "PortfolioOnboardingManager.add_turn",
        "field-write",
        "session.turns.append",
    ): (
        1,
        "the onboarding session's turn list; not a standup conversation",
    ),
    (
        "services/repositories/conversational_memory_repository.py",
        "ConversationalMemoryRepository._to_domain",
        "domain-keyword",
        "ConversationalMemoryEntry.entities_mentioned",
    ): (
        1,
        "a round trip: the domain object rebuilt from its own row, so it carries only what is already stored",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.create_list",
        "domain-keyword",
        "List.metadata",
    ): (
        1,
        "copies the to-do list's metadata, which is the empty object unless a construction above passes one, and none does",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.create_list",
        "domain-star",
        "TodoList",
    ): (
        1,
        "the list just saved, rebuilt from its row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.get_default_list",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.get_list_by_id",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.get_list_for_read",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.get_lists_by_owner",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.get_lists_shared_with_me",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.share_list",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/repositories/universal_list_repository.py",
        "TodoListRepository.unshare_list",
        "domain-star",
        "TodoList",
    ): (
        1,
        "a to-do list rebuilt from a row's to_dict(): a round trip",
    ),
    (
        "services/standup/conversation_manager.py",
        "StandupConversationManager.add_turn",
        "field-write",
        "conversation.turns.append",
    ): (
        1,
        "THE append for standup_conversations.turns, inside the standup manager's add_turn. Nothing outside tests calls it: every add_turn call in this census is on another class (Lead's trace, 01MAN5J5G1RMAZ5KA4F9Y6BCWS)",
    ),
    (
        "services/todo/todo_knowledge_service.py",
        "TodoKnowledgeService.update_todo_relationships",
        "call-keyword",
        "create_edge.metadata",
    ): (
        1,
        "the one caller that passes edge metadata. It is unreachable: nothing constructs TodoKnowledgeService and nothing passes knowledge_service= (neither appears in this census). Either appearing is the writer for knowledge_edges.node_metadata",
    ),
    (
        "services/todo/todo_management_service.py",
        "TodoManagementService.create_todo",
        "domain-star",
        "Todo",
    ): (
        1,
        "create_todo's extra keywords. Its callers pass due_date, reminder_date and project_id only (read 2026-12-24); a caller passing external_refs or list_metadata would appear here as an 'any-keyword' line",
    ),
}


def _mismatch(found, frozen):
    lines = []
    for key in sorted(set(found) | set(frozen)):
        was = frozen.get(key, (0, ""))[0]
        now = found.get(key, 0)
        if was != now:
            lines.append(f"  {key}: listed {was}, found {now}")
    return "\n".join(lines)


def test_every_store_site_of_a_never_written_column_is_listed():
    diff = _mismatch(store_sites(), STORE_SITES)
    assert not diff, (
        "The sites that store a never-written export column changed (issue 2159):\n"
        + diff
        + "\nRead this file's docstring before editing the list."
    )


def test_every_feeder_of_a_never_written_column_is_listed():
    diff = _mismatch(feeder_sites(), FEEDER_SITES)
    assert not diff, (
        "Something new can put a value in a never-written export column (issue 2159):\n"
        + diff
        + "\nRead this file's docstring before editing the list."
    )


def test_every_listed_site_says_why():
    for listed in (STORE_SITES, FEEDER_SITES):
        for key, (count, why) in listed.items():
            assert count >= 1 and len(why) >= 20, key


def test_the_pinned_columns_are_exactly_the_never_written_map():
    """The walkers' model table and the inventory's map name the same 14 columns, and each
    is the real attribute of the real row model."""
    from services.database.models import Base

    by_class = {m.class_.__name__: m for m in Base.registry.mappers}
    pinned = set()
    for model, attrs in ROW_MODELS.items():
        mapper = by_class[model]
        for attr, (table, column) in attrs.items():
            assert mapper.local_table.name == table, model
            assert mapper.column_attrs[attr].columns[0].name == column, (model, attr)
            pinned.add((table, column))
    listed = {(t, c) for t, cols in inv.JSON_NEVER_WRITTEN.items() for c in cols}
    assert pinned == listed
    assert len(pinned) == 14


def test_the_feeders_that_must_stay_absent_are_absent():
    """The lines whose appearance IS the writer, by name, so the reason travels with the
    failure. Each is absent on main today."""
    found = feeder_sites()
    whats = {key[3] for key in found}
    for absent in (
        "_save_conversation_turn.entities",  # conversation_turns.entities
        "save_conversation_turn.references",
        "save_conversation_turn.context_used",
        "capture_feedback.tags",  # feedback
        "capture_feedback.categories",
        "capture_feedback.conversation_context",
        "upsert.capability_profile",  # connector_bindings
        "TodoKnowledgeService",  # knowledge_edges.node_metadata
    ):
        assert absent not in whats, absent
    forms = {(key[2], key[3].rsplit(".", 1)[-1]) for key in found}
    assert ("any-keyword", "knowledge_service") not in forms
    assert ("any-keyword", "capability_profile") not in forms
    assert ("any-keyword", "additional_types") not in forms
    assert ("any-keyword", "list_metadata") not in forms
    assert not [k for k in found if k[3].endswith("update_feedback")]
    # record_conversation_end and the two session hooks are called only from inside
    # services/memory/ (Arch's key for conversational_memory_entries.entities_mentioned).
    hooks = ("record_conversation_end", "on_session_end", "on_session_timeout")
    callers = {k[0] for k in found if k[2] == "call" and k[3].rsplit(".", 1)[-1] in hooks}
    assert callers == {"services/memory/session_hooks.py"}
    # Every add_turn call is on the chat context or the onboarding manager, never on the
    # standup manager (standup_conversations.turns).
    add_turn = {(k[0], k[3]) for k in found if k[3].endswith("add_turn")}
    assert add_turn == {
        ("services/intent/intent_service.py", "conv_ctx.add_turn"),
        ("services/intent_service/conversation_context.py", "conv_ctx.add_turn"),
        ("services/onboarding/portfolio_handler.py", "self.manager.add_turn"),
    }


def _names_the_standup_manager(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "StandupConversationManager":
            return True
        if isinstance(node, ast.Attribute) and node.attr == "StandupConversationManager":
            return True
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any(
            alias.name == "StandupConversationManager" for alias in node.names
        ):
            return True
    return False


def test_no_file_that_holds_the_standup_manager_calls_its_add_turn():
    """``standup_conversations.turns``, keyed on the CLASS (Arch 01MAN5S2WDKH7F2Y9JYWZHVEQY):
    the name ``add_turn`` belongs to three classes, so a count of the name means little.
    Every file whose code names ``StandupConversationManager``, plus the process adapter
    that is handed one, is listed here, and none of them calls ``add_turn`` on anything.
    A new file that names the class fails this test and gets read.

    Not checked (HOST 01MAN5TWNCF111PX7BNEYDJ9EY): an alias or a subclass override that
    reaches ``add_turn`` under another name, or a manager passed into a file that never
    names the class."""
    holders = set()
    calls = {}
    for path in _files():
        rel = path.relative_to(_REPO).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if rel == "services/standup/conversation_manager.py":
            continue  # the class itself
        if _names_the_standup_manager(tree) or rel == "services/process/adapters.py":
            holders.add(rel)
            calls[rel] = [
                ast.unparse(n.func.value)
                for n in ast.walk(tree)
                if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)
                and n.func.attr == "add_turn"
            ]
    assert holders == {
        "services/conversation/conversation_handler.py",
        "services/process/adapters.py",
        "services/standup/__init__.py",
        "services/standup/conversation_handler.py",
    }
    assert all(found == [] for found in calls.values()), calls


# ── each layer shown failing on a throwaway line (HOST 01MAMYHYWQV7PCJ672T7J6MJQR) ──


def _with(extra_file, text, census):
    sources = [(p.relative_to(_REPO).as_posix(), p.read_text(encoding="utf-8")) for p in _files()]
    return census(sources + [(extra_file, text)])


def test_layer_one_fails_on_a_new_store_site():
    text = (
        "def f(row, todo):\n"
        "    row.capability_profile = {'x': 1}\n"
        "    return TodoDB(external_refs=todo.refs)\n"
    )
    found = _with("services/zz_throwaway.py", text, store_sites)
    diff = _mismatch(found, STORE_SITES)
    assert "row.capability_profile" in diff and "TodoDB.external_refs" in diff
    assert diff.count("listed 0, found 1") == 2


def test_layer_two_fails_on_a_new_feeder():
    text = (
        "async def g(svc, mgr, conv, memory):\n"
        "    await svc._save_conversation_turn(session_id='s', entities=['Acme'])\n"
        "    await mgr.add_turn(conv.id, user_message='hi')\n"
        "    conv.turns.append(1)\n"
        "    await memory.record_conversation_end('c', entities=['Acme'])\n"
    )
    found = _with("web/zz_throwaway.py", text, feeder_sites)
    diff = _mismatch(found, FEEDER_SITES)
    for said in (
        "_save_conversation_turn.entities",
        "mgr.add_turn",
        "conv.turns.append",
        "memory.record_conversation_end",
    ):
        assert said in diff, said
    assert diff.count("listed 0, found 1") == 4
