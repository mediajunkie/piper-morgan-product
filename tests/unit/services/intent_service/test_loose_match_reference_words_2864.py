"""Issue 2864, change B: the loose tier never rests on "one" alone.

Concept: "the overdue one", "the big one" and "the first one" point at a row without
naming it. Their last word is an ordinary word that can sit in a title. Served on beta
9b0959cbdc, ``complete the overdue one`` asked ``Mark "zz throwaway one" as done?``
because that title was the only one holding "one": one shared word of two scores 0.5
against the loose tier's 0.3.

Arch's rule (mail 01MATWJBW0AD6ECNGKARFNFRZG): in the shared matcher a candidate
counts only if its overlap with the named words holds a word outside
``{"one", "ones"}``. ``_STOPWORDS`` is untouched, so the exact tier still finds a
to-do titled "one" named "one". Shrink only: fewer candidates, never more. The matcher
is shared by complete and the delete gate, so both are pinned.
"""

import pytest

from services.intent_service import todo_handlers as th
from services.intent_service.todo_handlers import (
    _STOPWORDS,
    match_todos_by_text,
    resolve_named_todo_target,
)
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _classified,
    _session,
    _todo,
    service,
    todos,
)

STRAY = "zz throwaway one"
WEBS_TITLES = ["call mom", "sweep the porch", "call dad", STRAY, "zz throwaway two", "review prs"]


def _rows(titles=WEBS_TITLES):
    return [_todo(t) for t in titles]


def _titles(rows):
    return [t.text for t in rows]


# ── the matcher ──


@pytest.mark.parametrize(
    "named",
    ["overdue one", "the overdue one", "big one", "the big one", "first one", "last one"]
    + ["the other ones", "the late ones", "one"],
)
def test_a_reference_phrase_never_matches_a_title_by_one_alone(named):
    rows = _rows()
    assert STRAY not in _titles(resolve_named_todo_target(named, rows))
    assert STRAY not in [t.text for _score, t in match_todos_by_text(named, rows)]


@pytest.mark.parametrize(
    "named", ["throwaway one", "zz throwaway one", "the throwaway one", "zz one", "throwaway"]
)
def test_a_name_that_shares_a_real_word_still_finds_it(named):
    assert STRAY in _titles(resolve_named_todo_target(named, _rows()))


def test_a_to_do_titled_one_named_one_stays_exact():
    rows = _rows(["one", STRAY, "call mom"])
    assert _titles(resolve_named_todo_target("one", rows)) == ["one"]
    assert _titles(resolve_named_todo_target("the one", rows)) == ["one"]


def test_ones_named_against_a_title_of_ones():
    rows = _rows(["ones", "sort the loose ones"])
    assert _titles(resolve_named_todo_target("ones", rows)) == ["ones"]
    assert _titles(resolve_named_todo_target("the big ones", rows)) == []


def test_the_exact_tiers_stopwords_are_untouched():
    """Arch: leave ``_STOPWORDS`` alone; the exact tier reads it."""
    assert "one" not in _STOPWORDS and "ones" not in _STOPWORDS
    assert th._REFERENCE_ONLY_WORDS == frozenset({"one", "ones"})


def test_it_only_shrinks():
    """Every candidate the matcher returns now, it returned before the filter."""
    rows = _rows(WEBS_TITLES + ["one", "pick one of the venues", "the big one"])
    for named in ["overdue one", "big one", "one", "pick one", "venues one", "call", "zz"]:
        scored = [(th.fuzzy_todo_match_score(named, t.text), t) for t in rows]
        before = [t.text for s, t in scored if s >= th._FUZZY_MATCH_THRESHOLD]
        now = [t.text for _s, t in match_todos_by_text(named, rows)]
        assert set(now) <= set(before)


# ── whole turns: complete and the delete gate ──


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["complete_todo", "delete_todo"])
@pytest.mark.parametrize("words", ["the big one", "the overdue one"])
@pytest.mark.parametrize("router", [False, True])
async def test_a_whole_turn_never_asks_about_the_stray_title(
    monkeypatch, service, todos, action, words, router
):
    todos["todos"] = _rows()
    verb = "complete" if action == "complete_todo" else "delete"
    message = f"{verb} {words}"
    _classified(
        monkeypatch,
        service,
        message,
        router_targets=[f"name:{words}"] if router else None,
        action=action,
    )
    out = await service.process_intent(message=message, session_id=_session(), user_id=_USER)
    assert f'"{STRAY}"?' not in out.message
    assert f'Mark "{STRAY}"' not in out.message
    assert f'Delete "{STRAY}"' not in out.message
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("action,verb", [("complete_todo", "complete"), ("delete_todo", "delete")])
async def test_a_whole_turn_naming_a_real_word_still_reaches_it(
    monkeypatch, service, todos, action, verb
):
    todos["todos"] = _rows()
    message = f"{verb} throwaway one"
    _classified(monkeypatch, service, message, router_targets=None, action=action)
    out = await service.process_intent(message=message, session_id=_session(), user_id=_USER)
    assert STRAY in out.message or todos["completed"] == [STRAY]
