"""2801 row 1: no database engine of ours puts a row's values in an error's text.

A SQLAlchemy ``StatementError`` ends its text with ``[parameters: ...]``, the
values of the row being written (a to-do title, a message), unless the engine
was made with ``hide_parameters=True``. Arch's ruling (2801): every engine in
the repository outside ``tests/`` passes it (the app, the migrations the deploy
runs, the command line and the scripts), with no allow list, and the hosted app
never echoes its SQL.
"""

import ast
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import StatementError

REPO = Path(__file__).resolve().parents[4]
ENGINE_FACTORIES = {
    "create_engine",
    "create_async_engine",
    "engine_from_config",
    "async_engine_from_config",
}
SECRET = "call the dentist about the 2801 thing"


def _python_files_outside_tests():
    """Every tracked Python file that is not under tests/. No root is left out."""
    listed = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    return [name for name in listed if name and not name.startswith("tests/")]


def _engine_calls():
    """Every call to an engine factory outside tests/: (file, line, call)."""
    found = []
    for name in _python_files_outside_tests():
        path = REPO / name
        if not path.exists():
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=name)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
            if called in ENGINE_FACTORIES:
                found.append((name, node.lineno, node))
    return found


def test_the_search_finds_the_engines_we_know():
    """The pin below is only worth something if the search sees the engines."""
    files = {f for f, _, _ in _engine_calls()}
    assert "services/database/connection.py" in files
    assert "services/database/session_factory.py" in files
    assert "alembic/env.py" in files, "the deploy's migration step builds an engine too"
    assert any(f.startswith("scripts/") for f in files)
    assert any(f.startswith("cli/") for f in files)
    assert len(_engine_calls()) >= 28


def test_every_engine_hides_its_parameters_with_no_allow_list():
    missing = []
    for file, line, call in _engine_calls():
        flags = [k for k in call.keywords if k.arg == "hide_parameters"]
        ok = (
            len(flags) == 1
            and isinstance(flags[0].value, ast.Constant)
            and flags[0].value.value is True
        )
        if not ok:
            missing.append(f"{file}:{line}")
    assert missing == [], (
        "an engine without the literal hide_parameters=True puts row values in "
        f"error text (2801): {missing}"
    )


def _failing_insert(engine):
    with engine.connect() as conn:
        conn.execute(text("INSERT INTO no_such_table (title) VALUES (:title)"), {"title": SECRET})


def test_a_real_statement_error_through_a_flagged_engine_holds_no_value():
    engine = create_engine("sqlite://", hide_parameters=True)
    with pytest.raises(StatementError) as caught:
        _failing_insert(engine)
    message = str(caught.value)
    assert SECRET not in message
    assert "[SQL parameters hidden due to hide_parameters=True]" in message


def test_the_same_error_without_the_flag_does_hold_the_value():
    """The contrast: this is what the flag removes, so the test above can fail."""
    engine = create_engine("sqlite://")
    with pytest.raises(StatementError) as caught:
        _failing_insert(engine)
    assert SECRET in str(caught.value)


@pytest.mark.parametrize("variable", ["PIPER_ENVIRONMENT", "ENVIRONMENT"])
def test_the_hosted_app_never_echoes_sql_whatever_app_debug_says(monkeypatch, variable):
    from services.database.connection import _engine_echo

    monkeypatch.delenv("PIPER_ENVIRONMENT", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.setenv("APP_DEBUG", "true")
    assert _engine_echo() is True
    monkeypatch.setenv(variable, "production")
    assert _engine_echo() is False


def test_echo_is_off_without_app_debug(monkeypatch):
    from services.database.connection import _engine_echo

    monkeypatch.delenv("PIPER_ENVIRONMENT", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    monkeypatch.delenv("APP_DEBUG", raising=False)
    assert _engine_echo() is False


def test_the_main_engine_takes_its_echo_from_the_one_helper():
    """No engine call writes its own echo rule: literal False, or the helper."""
    for file, line, call in _engine_calls():
        for keyword in call.keywords:
            if keyword.arg != "echo":
                continue
            value = keyword.value
            literal_false = isinstance(value, ast.Constant) and value.value is False
            helper = (
                isinstance(value, ast.Call)
                and isinstance(value.func, ast.Name)
                and value.func.id == "_engine_echo"
            )
            assert literal_false or helper, f"{file}:{line} sets echo its own way"


class _Recorder:
    """Stands in for an engine factory: keeps the keywords our constructor passed."""

    def __init__(self):
        self.kwargs = None

    def __call__(self, url, **kwargs):
        self.kwargs = kwargs
        return object()


def _raise_through_an_engine_built_with(kwargs):
    """A real failing statement through an engine built with our constructor's own flags."""
    engine = create_engine(
        "sqlite://", hide_parameters=kwargs.get("hide_parameters", False), echo=kwargs["echo"]
    )
    with pytest.raises(StatementError) as caught:
        _failing_insert(engine)
    return str(caught.value)


@pytest.mark.asyncio
async def test_the_main_engine_our_constructor_builds_hides_a_failed_rows_values(monkeypatch):
    """HOST's condition: the flag asserted is the one our own constructor passes."""
    from services.database import connection

    recorder = _Recorder()
    monkeypatch.setattr(connection, "create_async_engine", recorder)
    monkeypatch.setattr(connection, "async_sessionmaker", lambda *a, **k: None)
    await connection.DatabaseConnection().initialize()

    assert recorder.kwargs["hide_parameters"] is True
    message = _raise_through_an_engine_built_with(recorder.kwargs)
    assert SECRET not in message
    assert "[SQL parameters hidden due to hide_parameters=True]" in message


def test_the_fresh_session_engine_our_factory_builds_hides_a_failed_rows_values(monkeypatch):
    from services.database import session_factory

    recorder = _Recorder()
    monkeypatch.setattr(session_factory, "create_async_engine", recorder)
    monkeypatch.setattr(session_factory, "async_sessionmaker", lambda *a, **k: lambda: None)
    session_factory.AsyncSessionFactory._create_fresh_engine_and_session()

    assert recorder.kwargs["hide_parameters"] is True
    message = _raise_through_an_engine_built_with(recorder.kwargs)
    assert SECRET not in message
    assert "[SQL parameters hidden due to hide_parameters=True]" in message
