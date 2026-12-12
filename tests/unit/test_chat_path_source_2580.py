"""2580 step 0: the helper source pins read the chat path through.

LAYER: the helper itself. Against the real tree it must agree with the module's own text; against
a throwaway tree shaped like the plan's end state (a delegator left in the module, the body moved
to a handlers file) it must follow the code.
"""

from __future__ import annotations

import inspect

import pytest

import tests.utils.chat_path_source as cps
from services.intent.intent_service import IntentService


def test_today_the_chat_path_is_the_one_module():
    assert cps.chat_path_paths()[0] == cps.CHAT_MODULE
    module_text = (cps.ROOT / cps.CHAT_MODULE).read_text(encoding="utf-8")
    assert cps.chat_path_file_source() == module_text
    joined = cps.chat_path_source()
    assert joined.startswith(f"# ==== {cps.CHAT_MODULE} ====\n")
    assert module_text in joined


def test_function_source_matches_what_inspect_reads_today():
    """Same lines as ``inspect.getsource`` on the method, apart from the first line's indent."""
    # A method the plan leaves in the class until step 5 (the error result builder). Until
    # step 2 this read ``_check_active_standup``, which moved with the standup family.
    ours = cps.chat_path_function_source("_make_error_result")
    theirs = inspect.getsource(IntentService._make_error_result)
    body = ours.split("\n", 1)[1]  # drop the header line
    assert [ln.strip() for ln in body.strip().splitlines()] == [
        ln.strip() for ln in theirs.strip().splitlines()
    ]


def test_a_function_that_does_not_exist_fails_loudly():
    with pytest.raises(LookupError, match="no function named"):
        cps.chat_path_function_source("_handle_nothing_like_this_2580")


def test_a_file_outside_the_chat_path_is_refused():
    with pytest.raises(KeyError):
        cps.chat_path_file_source("services/intent_service/canonical_handlers.py")


def test_after_a_move_the_pins_follow_the_body(tmp_path, monkeypatch):
    """The plan's end state: IntentService keeps a delegator, the body lives in handlers/."""
    module = tmp_path / "services" / "intent" / "intent_service.py"
    handlers = tmp_path / "services" / "intent_service" / "handlers"
    module.parent.mkdir(parents=True)
    handlers.mkdir(parents=True)
    module.write_text(
        "from __future__ import annotations\n\n\n"
        "class IntentService:\n"
        "    async def _handle_thing(self, intent):\n"
        "        return await issues._handle_thing(self, intent)\n"
    )
    (handlers / "issues.py").write_text(
        "from __future__ import annotations\n\n\n"
        "async def _handle_thing(service, intent):\n"
        "    marker = 'the refusing comparison'\n"
        "    return marker\n"
    )
    monkeypatch.setattr(cps, "ROOT", tmp_path)

    assert cps.chat_path_paths() == [
        "services/intent/intent_service.py",
        "services/intent_service/handlers/issues.py",
    ]
    joined = cps.chat_path_source()
    assert "the refusing comparison" in joined  # a whole-path pin still finds moved text
    assert "# ==== services/intent_service/handlers/issues.py ====" in joined

    fn = cps.chat_path_function_source("_handle_thing")
    assert "return await issues._handle_thing(self, intent)" in fn  # the delegator
    assert "marker = 'the refusing comparison'" in fn  # and the body it moved to
    assert fn.count("# ==== ") == 2

    # one-file pins say which file, and each file still parses on its own
    assert "the refusing comparison" not in cps.chat_path_file_source(cps.CHAT_MODULE)
    import ast

    for text in cps.chat_path_files().values():
        ast.parse(text)


def test_a_body_moved_under_the_plans_name_is_read_with_its_delegator(tmp_path, monkeypatch):
    """Rule 1 of the plan: ``_handle_x`` stays as a one-line delegator and its body moves to
    ``handle_x`` (the method's name without its leading underscores). A "never in the handler" pin
    that read the delegator alone would pass on one line; the helper must return both
    (Arch, 01M9KKPEDQ)."""
    module = tmp_path / "services" / "intent" / "intent_service.py"
    handlers = tmp_path / "services" / "intent_service" / "handlers"
    module.parent.mkdir(parents=True)
    handlers.mkdir(parents=True)
    module.write_text(
        "from __future__ import annotations\n\n\n"
        "class IntentService:\n"
        "    async def _handle_x(self, intent):\n"
        "        return await notion.handle_x(self, intent)\n\n"
        "    def _get_fallback(self):\n"
        "        return fallbacks.get_fallback(self)\n"
    )
    (handlers / "notion.py").write_text(
        "from __future__ import annotations\n\n\n"
        "async def handle_x(service, intent):\n"
        "    properties = {}  # the thing a 'never' pin forbids\n"
        "    return properties\n"
    )
    (handlers / "fallbacks.py").write_text(
        "from __future__ import annotations\n\n\n"
        "def get_fallback(service):\n"
        '    return "I can\'t do that yet"\n'
    )
    monkeypatch.setattr(cps, "ROOT", tmp_path)

    fn = cps.chat_path_function_source("_handle_x")
    assert "return await notion.handle_x(self, intent)" in fn  # the delegator
    assert "properties = {}" in fn  # and the moved body, so a "never" pin still sees it
    assert fn.count("# ==== ") == 2
    assert "intent_service.py:5 _handle_x" in fn
    assert "handlers/notion.py:4 handle_x" in fn

    # the node form returns every match too, the delegator never alone
    nodes = cps.chat_path_function_nodes("_get_fallback")
    assert [(path, node.name) for path, node in nodes] == [
        ("services/intent/intent_service.py", "_get_fallback"),
        ("services/intent_service/handlers/fallbacks.py", "get_fallback"),
    ]

    # only leading underscores are dropped, and only from the name asked for
    with pytest.raises(LookupError, match="no function named"):
        cps.chat_path_function_source("handle_y")
