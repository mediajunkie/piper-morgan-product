"""Issue 2573: the admin People page and its four write routes.

LAYER: the real ASGI app (``from web.app import app``) through a real TestClient: the
real auth middleware and ``require_admin`` (a live ``users.is_admin`` read), a real token
from the app's own JWT service, the real routes, the real template on disk, the real SQL
on Postgres (database 2), and made-up people (addresses at example.invalid) and accounts
inserted by the tests and removed after. The page's CSS and script are NOT run (needs a
browser): the script is checked as source.
DENOMINATOR: the auth gate (signed out 401, non-admin 403, admin 200) on the page and on
EVERY API route; the routes' route table (four writes, no GET); add, paste, edit, delete;
the no-echo pin (four kinds of bad body, each carrying a recognisable address, in no
response and in no captured log: caplog at DEBUG, structlog capture, stdout and stderr);
a failed write (503, changes nothing); an account id in a body; the invite code (whole in
no column, no response, no log); the page (failed read, failed link refresh, every
sentence from the words module, no "active", the copy handler, no innerHTML, no safe
filter, escaping, the card); a non-admin request changes nothing; and the source pins.
"""

from __future__ import annotations

import html
import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
import structlog
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from services.admin import people_store, people_words
from services.auth.container import AuthContainer
from tests.db_url import local_db_url
from web.app import app

ROOT = Path(__file__).resolve().parents[3]
PAGE = "/settings/people"
API = "/api/v1/admin/people"
TEMPLATE = (ROOT / "templates" / "settings_people.html").read_text(encoding="utf-8")
LEAK = "leak_check_2573@example.invalid"
FAKE_CODE = "FAKECODE2573QRSTUVWX6789"  # 24 characters, made up


@pytest.fixture(scope="module")
def client():
    if getattr(app.state, "templates", None) is None:
        from fastapi.templating import Jinja2Templates

        app.state.templates = Jinja2Templates(directory=str(ROOT / "templates"))
    return TestClient(app, follow_redirects=False)


def _cookie(user_id: str) -> str:
    return AuthContainer.get_jwt_service().generate_access_token(
        user_id=uuid.UUID(user_id),
        user_email=f"u2573_{user_id[:8]}@example.invalid",
        scopes=["user"],
    )


def _call(client, method, path, user_id=None, **kwargs):
    if user_id is not None:
        client.cookies.set("auth_token", _cookie(user_id))
    try:
        return client.request(method, path, **kwargs)
    finally:
        client.cookies.delete("auth_token")


def _addr(tag="a") -> str:
    return f"p2573_{tag}{uuid.uuid4().hex[:8]}@example.invalid"


class _Db:
    def __init__(self):
        self.engine = create_async_engine(local_db_url(), echo=False)
        self.factory = sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.users: list[str] = []

    async def add_account(self, is_admin=False, email=None, verified=True) -> str:
        user_id = str(uuid.uuid4())
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO users (id, username, email, is_active, is_verified, "
                    "created_at, updated_at, role, is_alpha, is_admin, preferences) "
                    "VALUES (:id, :u, :e, true, :v, :now, :now, 'user', true, :a, "
                    "CAST('{}' AS jsonb))"
                ),
                {
                    "id": user_id,
                    "u": f"p2573_{user_id[:8]}",
                    "e": email or f"u2573_{user_id[:8]}@example.invalid",
                    "v": verified,
                    "now": datetime.now(timezone.utc),
                    "a": is_admin,
                },
            )
            await s.commit()
        self.users.append(user_id)
        return user_id

    async def scalar(self, sql, **params):
        async with self.factory() as s:
            return (await s.execute(text(sql), params)).scalar()

    async def people_count(self) -> int:
        return await self.scalar("SELECT count(*) FROM people")

    async def close(self):
        async with self.factory() as s:
            await s.execute(
                text("DELETE FROM people WHERE address LIKE 'p2573\\_%' OR address = :leak"),
                {"leak": LEAK},
            )
            await s.execute(text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": self.users})
            await s.commit()
        await self.engine.dispose()


@pytest.fixture
async def db():
    d = _Db()
    try:
        yield d
    finally:
        await d.close()


@pytest.fixture
async def admin(db):
    return await db.add_account(is_admin=True)


def _good(**kw):
    body = {"address": _addr(), "name": "Made Up Person", "source": "alpha", "status": "invited"}
    body.update(kw)
    return body


def _main(page: str) -> str:
    return page.split('id="people-page"', 1)[1].split("</main>", 1)[0]


# ── the gate: page and every route ──

WRITES = [
    ("POST", API, lambda: _good()),
    ("POST", API + "/paste", lambda: {"lines": _addr(), "source": "alpha", "status": "invited"}),
    ("PUT", API + "/{id}", lambda: {"note": "x"}),
    ("DELETE", API + "/{id}", lambda: None),
]


def _target(path):
    return path.replace("{id}", str(uuid.uuid4()))


def test_signed_out_is_refused_on_the_page_and_every_route(client):
    assert _call(client, "GET", PAGE).status_code == 401
    for method, path, body in WRITES:
        kwargs = {} if body() is None else {"json": body()}
        assert _call(client, method, _target(path), **kwargs).status_code == 401, (method, path)


async def test_a_non_admin_is_refused_on_the_page_and_every_route(client, db):
    person = await db.add_account()
    before = await db.people_count()
    assert _call(client, "GET", PAGE, person).status_code == 403
    for method, path, body in WRITES:
        kwargs = {} if body() is None else {"json": body()}
        r = _call(client, method, _target(path), person, **kwargs)
        assert r.status_code == 403, (method, path)
    assert await db.people_count() == before  # nothing was written


async def test_an_admin_is_served_on_the_page_and_every_route(client, db, admin):
    assert _call(client, "GET", PAGE, admin).status_code == 200
    r = _call(client, "POST", API, admin, json=_good())
    assert r.status_code == 200
    pid = r.json()["id"]
    assert _call(client, "POST", API + "/paste", admin, json=body_paste()).status_code == 200
    assert _call(client, "PUT", f"{API}/{pid}", admin, json={"note": "x"}).status_code == 200
    assert _call(client, "DELETE", f"{API}/{pid}", admin).status_code == 200


def body_paste(lines=None):
    return {"lines": lines or _addr(), "source": "alpha", "status": "invited"}


def test_the_api_has_the_four_write_routes_and_no_read():
    """HOST: no route under the API answers a GET with people data or counts."""
    methods = {}
    for route in app.routes:
        path = getattr(route, "path", "")
        if path.startswith(API):
            methods[path] = methods.get(path, set()) | set(route.methods)
    assert methods == {
        API: {"POST"},
        API + "/paste": {"POST"},
        API + "/{person_id}": {"PUT", "DELETE"},
    }


async def test_a_get_under_the_api_returns_no_people_data(client, db, admin):
    address = _addr("get")
    await people_store.add_person(address, "Made Up Person", "alpha", "invited", None, None, None)
    for path in (API, API + "/counts", API + "/paste", f"{API}/{uuid.uuid4()}"):
        r = _call(client, "GET", path, admin)
        assert r.status_code in (404, 405), path
        assert address not in r.text and "Made Up" not in r.text and '"total"' not in r.text


# ── the happy paths ──


async def test_add_paste_edit_delete(client, db, admin):
    body = _good(address=_addr("Up").upper(), invited_on="2026-12-01", note="a note")
    r = _call(client, "POST", API, admin, json=body)
    assert r.status_code == 200
    row = r.json()
    assert row["address"] == body["address"].lower() and row["shown_status"] == "invited"
    assert row["invited_on"] == "2026-12-01" and "user_id" not in row and "account_id" not in row
    pid = row["id"]

    first, second = _addr("p1"), _addr("p2")
    r = _call(
        client,
        "POST",
        API + "/paste",
        admin,
        json=body_paste(f"{first}\nMade Up Two <{second}>\n{first}\njunk line\n"),
    )
    assert r.json() == {"added": 2, "already_present": 1, "not_understood": 1}

    r = _call(client, "PUT", f"{API}/{pid}", admin, json={"status": "waitlisted", "name": ""})
    assert r.status_code == 200 and r.json()["status"] == "waitlisted" and r.json()["name"] is None
    assert (
        _call(client, "PUT", f"{API}/{uuid.uuid4()}", admin, json={"note": "x"}).status_code == 404
    )
    assert _call(client, "PUT", f"{API}/not-a-uuid", admin, json={"note": "x"}).status_code == 404

    assert _call(client, "DELETE", f"{API}/{pid}", admin).json() == {"id": pid, "removed": True}
    assert await db.scalar("SELECT count(*) FROM people WHERE id = CAST(:i AS uuid)", i=pid) == 0
    assert _call(client, "DELETE", f"{API}/{pid}", admin).status_code == 404

    dup = _call(client, "POST", API, admin, json=_good(address=first))
    assert dup.status_code == 409 and people_words.ALREADY_ON_THE_LIST_LINE in dup.text


# ── no echo ──


def _all_logs(caplog, capsys, captured) -> str:
    out, err = capsys.readouterr()
    return "\n".join(
        [caplog.text, out, err, repr(captured)] + [repr(r.__dict__) for r in caplog.records]
    )


BAD_BODIES = [
    ("bad address", lambda: _good(address="no_at_" + LEAK.replace("@", "."))),
    ("bad address with a second at", lambda: _good(address=LEAK + "@" + LEAK)),
    ("over-long name", lambda: _good(address=LEAK, name=LEAK + "n" * 201)),
    ("over-long note", lambda: _good(address=LEAK, note=LEAK + "n" * 501)),
    ("wrong status", lambda: _good(address=LEAK, status=LEAK)),
    ("wrong source", lambda: _good(address=LEAK, source=LEAK)),
    ("account_made as status", lambda: _good(address=LEAK, status="account_made")),
    ("bad date", lambda: _good(address=LEAK, invited_on=LEAK)),
    ("bad code", lambda: _good(address=LEAK, invite_code="leak code " + LEAK)),
    ("unknown key", lambda: {**_good(address=LEAK), LEAK: LEAK}),
    ("an account id", lambda: {**_good(address=LEAK), "user_id": str(uuid.uuid4())}),
    ("a list", lambda: [LEAK]),
    ("a string", lambda: LEAK),
]


@pytest.mark.parametrize("name,make", BAD_BODIES, ids=[n for n, _ in BAD_BODIES])
async def test_bad_input_is_the_same_fixed_400_and_is_never_echoed(
    client, db, admin, caplog, capsys, name, make
):
    caplog.set_level("DEBUG")
    before = await db.people_count()
    with structlog.testing.capture_logs() as captured:
        pid = await people_store.add_person(_addr("t"), None, "alpha", "invited", None, None, None)
        responses = [
            _call(client, "POST", API, admin, json=make()),
            _call(client, "PUT", f"{API}/{pid}", admin, json=make()),
        ]
        if not isinstance(make(), dict) or "lines" not in make():
            responses.append(
                _call(
                    client,
                    "POST",
                    API + "/paste",
                    admin,
                    json={"lines": make(), "source": LEAK, "status": LEAK},
                )
            )
    for r in responses:
        assert r.status_code == 400, (name, r.status_code, r.text)
        assert people_words.BAD_INPUT_LINE in r.text
        assert LEAK not in r.text and "leak_check" not in r.text and "leak" not in r.text.lower()
    assert "leak" not in _all_logs(caplog, capsys, captured).lower()
    assert await db.people_count() == before + 1  # only the row this test made


async def test_a_body_that_is_not_json_is_the_same_fixed_400(client, db, admin, caplog, capsys):
    caplog.set_level("DEBUG")
    for method, path in (("POST", API), ("POST", API + "/paste"), ("PUT", f"{API}/{uuid.uuid4()}")):
        r = _call(
            client,
            method,
            path,
            admin,
            content=LEAK.encode() + b"{",
            headers={"content-type": "application/json"},
        )
        assert r.status_code == 400 and people_words.BAD_INPUT_LINE in r.text
        assert "leak" not in r.text.lower()
    assert "leak" not in caplog.text.lower() and "leak" not in "".join(capsys.readouterr())


async def test_a_failed_write_is_the_fixed_503_and_changes_nothing(
    client, db, admin, monkeypatch, caplog, capsys
):
    caplog.set_level("DEBUG")
    before = await db.people_count()

    async def boom(*args, **kwargs):
        raise RuntimeError(f"storage down {LEAK}")

    monkeypatch.setattr(people_store, "add_person", boom)
    monkeypatch.setattr(people_store, "add_many", boom)
    monkeypatch.setattr(people_store, "update_person", boom)
    monkeypatch.setattr(people_store, "delete_person", boom)
    with structlog.testing.capture_logs() as captured:
        got = [
            _call(client, "POST", API, admin, json=_good()),
            _call(client, "POST", API + "/paste", admin, json=body_paste()),
            _call(client, "PUT", f"{API}/{uuid.uuid4()}", admin, json={"note": "x"}),
            _call(client, "DELETE", f"{API}/{uuid.uuid4()}", admin),
        ]
    for r in got:
        assert r.status_code == 503 and people_words.COULD_NOT_SAVE_LINE in r.text
        assert "leak" not in r.text.lower() and "storage down" not in r.text
    assert "leak" not in _all_logs(caplog, capsys, captured).lower()
    assert await db.people_count() == before


async def test_no_route_takes_an_account_id_from_the_body(client, db, admin):
    other = await db.add_account()
    pid = (await _post_ok(client, admin, _good())).json()["id"]
    for method, path in (("POST", API), ("PUT", f"{API}/{pid}")):
        r = _call(client, method, path, admin, json={**_good(), "user_id": other})
        assert r.status_code == 400
        r = _call(client, method, path, admin, json={**_good(), "account_id": other})
        assert r.status_code == 400
    assert await db.scalar("SELECT user_id FROM people WHERE id = CAST(:i AS uuid)", i=pid) is None


async def _post_ok(client, admin, body):
    r = _call(client, "POST", API, admin, json=body)
    assert r.status_code == 200
    return r


async def test_the_whole_invite_code_appears_nowhere(client, db, admin, caplog, capsys):
    caplog.set_level("DEBUG")
    with structlog.testing.capture_logs() as captured:
        r = await _post_ok(client, admin, _good(invite_code=FAKE_CODE))
        pid = r.json()["id"]
        r2 = _call(client, "PUT", f"{API}/{pid}", admin, json={"invite_code": FAKE_CODE.lower()})
        page = _call(client, "GET", PAGE, admin)
    assert r.json()["invite_code"] == "FAKE…6789" and r2.json()["invite_code"] == "FAKE…6789"
    row = await db.scalar("SELECT p::text FROM people p WHERE id = CAST(:i AS uuid)", i=pid)
    for seen in (row, r.text, r2.text, page.text, _all_logs(caplog, capsys, captured)):
        assert FAKE_CODE not in seen.upper() and FAKE_CODE[4:-4] not in seen.upper()


# ── the page ──


async def test_a_failed_read_shows_the_line_and_no_table_or_number(client, db, admin, monkeypatch):
    async def boom():
        raise RuntimeError("storage down")

    monkeypatch.setattr(people_store, "list_people", boom)
    r = _call(client, "GET", PAGE, admin)
    assert r.status_code == 200
    assert people_words.LOAD_FAILED_LINE in html.unescape(r.text)
    assert "<table" not in r.text and 'id="people-counts"' not in r.text
    main = _main(r.text).split("<script", 1)[0]
    body = html.unescape(re.sub(r"<[^>]+>", " ", main))
    assert not re.search(r"\d", body)


async def test_a_failed_link_refresh_never_fails_the_page(client, db, admin, monkeypatch):
    address = _addr("lk")
    await people_store.add_person(address, "Made Up Person", "alpha", "invited", None, None, None)

    async def boom():
        raise RuntimeError(f"link failed {LEAK}")

    monkeypatch.setattr(people_store, "link_accounts", boom)
    r = _call(client, "GET", PAGE, admin)
    assert r.status_code == 200 and address in r.text
    assert LEAK not in r.text and people_words.LOAD_FAILED_LINE not in html.unescape(r.text)


async def test_the_page_links_for_an_admin_and_changes_nothing_for_anyone_else(client, db, admin):
    email = _addr("lnk")
    account = await db.add_account(email=email)
    await people_store.add_person(email, None, "alpha", "invited", None, None, None)
    person = await db.add_account()
    assert _call(client, "GET", PAGE, person).status_code == 403
    assert _call(client, "GET", PAGE).status_code == 401
    where = "SELECT user_id::text FROM people WHERE address = :a"
    assert await db.scalar(where, a=email) is None  # the refused requests linked nothing
    page = html.unescape(_call(client, "GET", PAGE, admin).text)
    assert await db.scalar(where, a=email) == account
    row = re.search(r'<tr data-id=[^>]*data-address="%s".*?</tr>' % re.escape(email), page, re.S)
    assert 'data-shown-status="account_made"' in row.group(0)


async def test_an_unverified_account_is_not_shown_as_an_account(client, db, admin):
    email = _addr("unv")
    await db.add_account(email=email, verified=False)
    await people_store.add_person(email, None, "alpha", "invited", None, None, None)
    page = html.unescape(_call(client, "GET", PAGE, admin).text)
    row = re.search(r'<tr data-id=[^>]*data-address="%s".*?</tr>' % re.escape(email), page, re.S)
    assert 'data-shown-status="invited"' in row.group(0)
    assert "unverified" not in page.lower() and "verified" not in row.group(0).lower()


async def test_the_page_has_the_words_counts_and_definitions(client, db, admin):
    await people_store.add_person(_addr("w"), "Made Up Person", "alpha", "invited", None, None, "n")
    page = html.unescape(_call(client, "GET", PAGE, admin).text)
    for sentence in (
        people_words.REMOVAL_NOTE,
        people_words.REMOVAL_NO_ACCOUNT_NOTE,
        people_words.DEFINITIONS_HEADING,
        people_words.ADD_HEADING,
        people_words.PASTE_HELP,
        people_words.BUTTON_COPY,
        people_words.BUTTON_EDIT,
        people_words.BUTTON_REMOVE,
    ):
        assert sentence in page, sentence
    for term, meaning in people_words.DEFINITIONS:
        assert f"<dt>{term}</dt>" in page and meaning in page
    for column in people_words.COLUMNS:
        assert f'<th scope="col">{column}</th>' in page
    assert re.search(
        r'id="people-counts">\d+ (person|people)\. Waitlisted: \d+\. Invited: \d+\. '
        r"Account made: \d+\. Has used Piper: \d+\.",
        page,
    )
    # the four defined once each, and Days used pointing at the Usage page
    defined = [t for t, _ in people_words.DEFINITIONS]
    assert defined == ["Waitlisted", "Invited", "Account made", "Has used Piper", "Days used"]
    assert "the same count as on the Usage page" in people_words.DEFINITIONS[-1][1]
    assert "the linked account has sent a message on at least one day (UTC)" in (
        people_words.DEFINITIONS[3][1].replace("The l", "the l", 1)
    )


def test_every_sentence_comes_from_the_words_module():
    body = TEMPLATE.split("{% block main %}", 1)[1]
    text_nodes = [t.strip() for t in re.findall(r">([^<>{}]+)<", body) if t.strip()]
    assert text_nodes == []
    for name in (
        "PAGE_TITLE", "LOAD_FAILED_LINE", "NO_PEOPLE_LINE", "REMOVAL_NOTE",
        "REMOVAL_NO_ACCOUNT_NOTE", "DEFINITIONS", "ADD_HEADING", "PASTE_HEADING",
        "PASTE_HELP", "COLUMNS", "BUTTON_EDIT", "BUTTON_REMOVE", "BUTTON_COPY",
        "FILTER_STATUS_LABEL", "FILTER_SOURCE_LABEL", "SOURCES", "SETTABLE_STATUSES",
        "SHOWN_STATUSES", "counts_line", "date_or_none_recorded",
    ):  # fmt: skip
        assert f"words.{name}" in TEMPLATE, name


def test_the_word_active_is_nowhere_on_the_people_page_or_in_its_words():
    """CXO: the status is "Has used Piper"; the word "active" is not used."""
    words_source = (ROOT / "services" / "admin" / "people_words.py").read_text(encoding="utf-8")
    store_source = (ROOT / "services" / "admin" / "people_store.py").read_text(encoding="utf-8")
    for source in (words_source, store_source, TEMPLATE):
        assert "active" not in source.lower()
    shown = " ".join(
        str(v)
        for k, v in vars(people_words).items()
        if not k.startswith("_") and isinstance(v, (str, tuple, dict))
    )
    assert "active" not in shown.lower()


async def test_the_rendered_page_has_no_active(client, db, admin):
    await people_store.add_person(
        _addr("na"), "Made Up Person", "alpha", "invited", None, None, None
    )
    page = _call(client, "GET", PAGE, admin).text
    visible = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    main = visible.split('id="people-page"', 1)[1].split("</main>", 1)[0]
    assert "active" not in main.lower()


def test_the_copy_handler_makes_no_server_call():
    start = TEMPLATE.index("// copy-handler-start")
    end = TEMPLATE.index("// copy-handler-end")
    handler = TEMPLATE[start:end]
    assert "function copyAddresses" in handler and "navigator.clipboard" in handler
    for call in ("fetch(", "XMLHttpRequest", "sendBeacon", "call(", "WebSocket", "EventSource"):
        assert call not in handler, call
    # it reads the rows already on the page, the ones the filters show
    assert "row.hidden" in handler and "dataset.address" in handler


def test_no_inner_html_and_no_safe_filter():
    assert "innerHTML" not in TEMPLATE and "outerHTML" not in TEMPLATE
    assert "insertAdjacentHTML" not in TEMPLATE and "document.write" not in TEMPLATE
    assert not re.search(r"\|\s*safe", TEMPLATE) and "autoescape false" not in TEMPLATE
    assert "textContent" in TEMPLATE


async def test_addresses_names_and_notes_are_escaped(client, db, admin):
    address = f"p2573_x{uuid.uuid4().hex[:6]}<b>@example.invalid"
    async with db.factory() as s:  # a hostile row, written past the validator
        await s.execute(
            text(
                "INSERT INTO people (id, address, name, source, status, note) VALUES "
                "(gen_random_uuid(), :a, :n, 'alpha', 'invited', :t)"
            ),
            {"a": address, "n": "<script>alert(1)</script>", "t": '"><img src=x onerror=1>'},
        )
        await s.commit()
    page = _call(client, "GET", PAGE, admin).text
    assert address not in page and "p2573_x" in page
    assert "&lt;b&gt;@example.invalid" in page
    assert "<script>alert(1)</script>" not in page and "<img src=x" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page


async def test_the_settings_card_is_shown_to_an_admin_only(client, db, admin):
    person = await db.add_account()
    as_admin = _call(client, "GET", "/settings", admin).text
    as_person = _call(client, "GET", "/settings", person).text
    assert 'href="/settings/people"' in as_admin
    assert people_words.CARD_DESCRIPTION in as_admin
    assert 'href="/settings/people"' not in as_person
    assert as_admin.index('href="/settings/usage"') < as_admin.index('href="/settings/people"')


def test_the_words_are_plain_and_carry_no_input():
    assert people_words.PAGE_PATH == PAGE and people_words.CARD_TITLE == "People"
    # CXO's three examples, byte for byte (mail 01M9BN1QP0). The first version read
    # "0 has used piper" on xian's first look at the page on beta (2026-12-08).
    line = people_words.counts_line
    assert line({"total": 0, "by_status": {}}) == (
        "0 people. Waitlisted: 0. Invited: 0. Account made: 0. Has used Piper: 0."
    )
    assert line(
        {
            "total": 12,
            "by_status": {"waitlisted": 5, "invited": 4, "account_made": 2, "has_used_piper": 1},
        }
    ) == ("12 people. Waitlisted: 5. Invited: 4. Account made: 2. Has used Piper: 1.")
    assert line({"total": 1, "by_status": {"waitlisted": 1}}) == (
        "1 person. Waitlisted: 1. Invited: 0. Account made: 0. Has used Piper: 0."
    )
    for counts in ({"total": 0, "by_status": {}}, {"total": 3, "by_status": {"account_made": 3}}):
        said = line(counts)
        assert "piper" not in said and "Piper" in said  # the name keeps its capital
        assert " has used" not in said and " account made" not in said  # never after a count
    assert people_words.paste_result_line(2, 1, 3) == (
        "Added 2. 1 already on the list and left as they were. 3 not understood."
    )
    assert people_words.date_or_none_recorded(None) == "None recorded"
    for line in (
        people_words.BAD_INPUT_LINE,
        people_words.ALREADY_ON_THE_LIST_LINE,
        people_words.COULD_NOT_SAVE_LINE,
    ):
        assert "{" not in line


# ── who may call what ──


def _git_grep(pattern):
    return sorted(
        subprocess.run(
            ["git", "grep", "--untracked", "-l", "-E", pattern, "--", "services", "web"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        ).stdout.split()
    )


def test_only_the_two_route_files_import_the_store():
    found = _git_grep(r"import people_store|people_store import|services\.admin\.people_store")
    assert found == ["web/api/routes/admin_people.py", "web/api/routes/ui.py"]


def test_the_write_functions_are_called_only_from_the_api_routes():
    found = _git_grep(r"people_store\.(add_person|update_person|delete_person|add_many)\(")
    assert found == ["web/api/routes/admin_people.py"]


def test_the_link_write_is_called_only_from_the_page_route():
    found = _git_grep(r"link_accounts\(")
    assert found == ["services/admin/people_store.py", "web/api/routes/ui.py"]
    ui = (ROOT / "web" / "api" / "routes" / "ui.py").read_text(encoding="utf-8")
    route = ui.split("async def people_admin_page", 1)[1].split("@router.get", 1)[0]
    assert (
        "link_accounts()" in route
        and "Depends(require_admin)" in ui.split("async def people_admin_page", 1)[1][:200]
    )


def test_the_routes_use_no_pydantic_request_model():
    source = (ROOT / "web" / "api" / "routes" / "admin_people.py").read_text(encoding="utf-8")
    assert "import BaseModel" not in source and "from pydantic" not in source
    assert "(BaseModel)" not in source
    assert "request.json()" in source and "Depends(require_admin)" in source
    assert source.count("Depends(require_admin)") == 4


def test_remove_asks_through_the_apps_own_dialog_never_the_browsers():
    """The native-dialog gate (scripts/native_dialog_lint.py, baseline zero) forbids
    ``confirm(``; a real delete still has to ask first, so it goes through ``Dialog``
    with words from the words module."""
    template = (ROOT / "templates" / "settings_people.html").read_text(encoding="utf-8")
    assert "window.confirm(" not in template and "alert(" not in template
    assert "await Dialog.confirm({" in template
    assert "W.confirmRemoveTitle" in template and "W.confirmRemove," in template
    assert "destructive: true" in template
    from services.admin import people_words

    assert people_words.CONFIRM_REMOVE_TITLE == "Remove this person from the list"
    assert "?" not in people_words.CONFIRM_REMOVE_TITLE + people_words.CONFIRM_REMOVE


# -- the reviewers' changes (CXO 01M99HY68S, HOST 01M99J0HB1) ---------------------------


def test_the_remove_lines_say_what_a_backup_keeps_and_never_for_good():
    assert people_words.REMOVAL_NOTE == (
        "Removing a person deletes their entry. A hosting backup can keep it for about "
        "five days. A person who asks to be forgotten is removed here."
    )
    assert people_words.CONFIRM_REMOVE == (
        "This removes the person from the list and deletes their entry. A hosting backup "
        "can keep it for about five days."
    )
    for line in (people_words.REMOVAL_NOTE, people_words.CONFIRM_REMOVE):
        assert "for good" not in line


def test_the_page_says_which_status_shows_and_the_code_uses_that_order():
    assert people_words.FURTHEST_STATUS_NOTE == (
        "A person shows the furthest of these: Waitlisted, then Invited, then Account "
        "made, then Has used Piper."
    )
    template = (ROOT / "templates" / "settings_people.html").read_text(encoding="utf-8")
    assert "words.FURTHEST_STATUS_NOTE" in template
    shown = people_store.shown_status
    assert shown("waitlisted", False, 0) == "waitlisted"
    assert shown("invited", False, 0) == "invited"
    assert shown("waitlisted", True, 0) == "account_made"  # an account outranks what was set
    assert shown("invited", True, 0) == "account_made"
    assert shown("invited", True, 3) == "has_used_piper"  # and use outranks an account
    assert shown("waitlisted", True, 1) == "has_used_piper"


def test_the_remove_dialog_opens_with_cancel_focused():
    """CXO: a destructive confirm that a stray Enter completes is the wrong default. The
    app's promise-style confirm lists Cancel first and the dialog focuses the first
    action button; pinned here because this page depends on both."""
    js = (ROOT / "web" / "static" / "js" / "dialog.js").read_text(encoding="utf-8")
    body = js.split("// (3) Promise style", 1)[1].split("async _doConfirm()", 1)[0]
    assert body.index("config.cancelText || 'Cancel'") < body.index(
        "config.confirmText || 'Confirm'"
    )
    assert "const firstBtn = actionsEl.querySelector('button');" in js


async def test_the_page_and_every_response_that_carries_an_address_say_no_store(client, db, admin):
    """HOST: a response that carries an address is never kept by a browser. The refusals
    carry no address (fixed sentences; pinned by the no-echo tests above)."""
    assert _call(client, "GET", PAGE, admin).headers.get("cache-control") == "no-store"
    address = f"p2573_ns{uuid.uuid4().hex[:6]}@example.invalid"
    new = {"address": address, "source": "alpha", "status": "invited"}
    added = _call(client, "POST", API, admin, json=new)
    assert added.status_code == 200 and added.headers.get("cache-control") == "no-store"
    person_id = added.json()["id"]
    pasted = _call(
        client,
        "POST",
        f"{API}/paste",
        admin,
        json={"lines": "", "source": "alpha", "status": "invited"},
    )
    edited = _call(client, "PUT", f"{API}/{person_id}", admin, json={"note": "made-up note"})
    removed = _call(client, "DELETE", f"{API}/{person_id}", admin)
    for answer in (pasted, edited, removed):
        assert answer.status_code == 200, answer.request.method
        assert answer.headers.get("cache-control") == "no-store", answer.request.method
    # and a refusal carries no address at all
    again = _call(client, "POST", API, admin, json={"address": "not an address"})
    assert again.status_code == 400 and "@" not in again.text


async def test_an_id_that_is_not_a_uuid_is_a_bare_404_and_this_modules_logs_never_carry_it(
    client, db, admin
):
    """HOST: the id comes from the URL, so this module checks it is a UUID before any of
    its own log lines can carry it. LIMIT, said plainly: the app's request-logging
    middleware logs every request's path, for every route, so a value typed into a URL
    path is in that line whatever this module does. The page never puts an address in a
    URL: it sends ids only."""
    from structlog.testing import capture_logs

    marker = "leak_check_2573_path@example.invalid"
    with capture_logs() as structured:
        put = _call(client, "PUT", f"{API}/{marker}", admin, json={"note": "x"})
        delete = _call(client, "DELETE", f"{API}/{marker}", admin)
    assert (put.status_code, delete.status_code) == (404, 404)
    assert marker not in put.text and marker not in delete.text
    ours = [entry for entry in structured if str(entry.get("event", "")).startswith("people_")]
    assert marker not in repr(ours)
    # a failure AFTER the check logs the checked id, which is a UUID's text
    assert all("person_id" not in e or len(str(e["person_id"])) == 36 for e in ours)


def test_the_page_never_puts_an_address_in_a_url():
    template = (ROOT / "templates" / "settings_people.html").read_text(encoding="utf-8")
    script = template.split("<script>", 1)[1]
    assert "encodeURIComponent(row.dataset.id)" in script
    assert "dataset.address)" not in script.split("call(", 1)[1].split("applyFilters", 1)[0]
