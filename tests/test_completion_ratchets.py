"""Completion ratchets — the Finish-the-Unfinished sprint's growth guards (#1424).

Each test compares a mechanically-detected debt count against a frozen ceiling in
scripts/ratchet_ceilings.json. Counts may only go DOWN: a fix that removes debt
MUST lower the ceiling in the same commit (the MAX_DISPATCH_SITES discipline);
new debt that raises a count fails the build immediately.

These are growth-only guards: they cannot false-positive existing code, so they
CI-gate from day one (PM-ratified 2026-07-16) while the richer lints run
warn-mode pending Arch ratification.

Detectors:
  - silent_death_core     -> scripts/check_silent_death.py   (#1423)
  - unscoped_reads        -> scripts/check_unscoped_reads.py (#1419)
  - notimplementederror   -> raise-site count in production code (Census C)
  - todo_markers          -> TODO/FIXME/XXX/HACK comment count (Census C)
  - chat_module_lines     -> line count of services/intent/intent_service.py (issue 2580)
  - session_scope_fresh_calls -> scripts/check_session_scope_fresh_calls.py (issue 2582 step 3)
  - services_importing_web / routes_importing_storage -> import statements anywhere in a file (issue 2581)

Plan of record: docs/internal/operations/finish-the-unfinished-sprint-2026-07-16.md
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CEILINGS = json.loads((REPO_ROOT / "scripts" / "ratchet_ceilings.json").read_text())

RATCHET_MSG = (
    "\n{name}: count {count} exceeds frozen ceiling {ceiling} (#1424 ratchet).\n"
    "New debt of this class may not ship. Either remove it, or (for a reviewed "
    "exception) use the detector's annotation mechanism ({fix_hint}).\n"
    "If you MIGRATED debt away, lower the ceiling in scripts/ratchet_ceilings.json "
    "in this same commit."
)

SHRINK_MSG = (
    "\n{name}: count {count} is BELOW ceiling {ceiling} — nice, debt was removed. "
    "Lower the ceiling to {count} in scripts/ratchet_ceilings.json in this same "
    "commit so the improvement is locked in."
)


def _script_count(script: str, flag: str = "--count") -> int:
    out = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / script), flag],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
    )
    assert out.returncode == 0, f"{script} failed: {out.stderr[:500]}"
    return int(out.stdout.strip())


def _grep_count(pattern: str, *, flags: int = 0) -> int:
    """Canonical pure-python recipe (embedded so the ratchet can't drift from a
    shell grep's quoting): count matching LINES in production .py under
    services/ + web/, excluding tests/archive/__pycache__."""
    rx = re.compile(pattern, flags)
    count = 0
    for root in ("services", "web"):
        for f in (REPO_ROOT / root).rglob("*.py"):
            if any(p in ("tests", "archive", "__pycache__") for p in f.parts):
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            count += sum(1 for line in text.splitlines() if rx.search(line))
    return count


def _assert_ratchet(name: str, count: int, fix_hint: str) -> None:
    ceiling = CEILINGS[name]
    assert count <= ceiling, RATCHET_MSG.format(
        name=name, count=count, ceiling=ceiling, fix_hint=fix_hint
    )
    # Shrinkage is success, but an un-lowered ceiling lets the next regression
    # hide inside the slack — force the lock-in.
    assert count == ceiling, SHRINK_MSG.format(name=name, count=count, ceiling=ceiling)


@pytest.mark.smoke
def test_silent_death_ratchet():
    """#1423: broad no-reraise except handlers on the core path may only decrease."""
    _assert_ratchet(
        "silent_death_core",
        _script_count("check_silent_death.py"),
        "narrow the exception type, re-raise, or '# silent-ok: <reason>'",
    )


@pytest.mark.smoke
def test_unescaped_quoted_values_ratchet():
    """Issue 2886 (Arch, mail 01MAZGTDYX7YMB72QS41YFHHEB): values written between
    quotation marks in ``services/`` and ``web/`` without ``markdown_literal``, counted
    from the syntax tree, may only decrease. A builder that starts calling the function
    lowers the ceiling in the same commit (issues 2894 and 2893 each do).

    165 -> 252 on 2026-12-28 is a MEASUREMENT change, not new debt (issue 2894's first
    step; Arch, mail 01MAZNAQMFKNGTDVV1MZEFMABQ: "walk '…' too, leave out logger
    arguments, re-freeze, then lower the count"). The walk now also sees values between
    single quotation marks outside logger calls: 118 sites that were always there,
    unscanned; 31 of them are allow-listed with a reason and 87 are counted. No site
    was added. From here the count only falls."""
    _assert_ratchet(
        "unescaped_quoted_values",
        _script_count("check_unescaped_quoted_values.py"),
        "write the value through reminder_copy.markdown_literal, or, if it is not a "
        "person's text in a Markdown reply, add it to NOT_A_PERSONS_TEXT in "
        "scripts/check_unescaped_quoted_values.py with the reason on its line",
    )


@pytest.mark.smoke
def test_unescaped_list_item_values_ratchet():
    """Issue 2894 (Arch, mails 01MB16D5Z5V8AJM1KJP9PEKC95 and 01MB16G1B9THKCZJ9E63YJCPJA):
    a value written as a list item with no quotation marks (``f"{n}. {title}"``,
    ``f"- {name}"``) without ``markdown_literal``, counted from the syntax tree, may
    only decrease. Its own key, so neither count hides the other.

    A NEW measurement, added 2026-12-29 after Web read the to-do list reply on beta
    writing titles bare: 132 sites on the tree that day, seven escaped in the commit
    that adds the key (the to-do list reply, three not-found lists, three filename
    lists), so the ceiling starts at 125. The allow-list starts empty: code's own
    words in such lines sit inside the ceiling until a reviewed commit names them."""
    _assert_ratchet(
        "unescaped_list_item_values",
        _script_count("check_unescaped_quoted_values.py", "--count-list-items"),
        "write the item through reminder_copy.markdown_literal",
    )


def test_the_list_item_allow_list_is_live_and_holds_no_unreasoned_entry():
    """Issue 2894: every ``NOT_A_PERSONS_LIST_ITEM`` entry matches live sites, exactly
    as many as it says, and carries a reason. It is empty when the key is added."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    rows = census.census(finder=census.list_item_sites_in)
    _counted, live = census.split_list_items(rows)
    declared = {key: n for key, (n, _why) in census.NOT_A_PERSONS_LIST_ITEM.items()}
    assert dict(live) == declared, "list-item allow-list entries and live sites differ"
    assert all(len(why) > 20 for _n, why in census.NOT_A_PERSONS_LIST_ITEM.values())


def test_the_list_item_census_sees_planted_numbered_and_bulleted_lines():
    """Issue 2894: the second walk is tested on source it has not seen. It finds a
    numbered line and a bulleted line with a bare item, behind spacing and Markdown
    markers too; it skips an escaped item, a value in mid-sentence and a logger call."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    source = (
        "def a(rows, t, logger, markdown_literal):\n"
        "    one = [f'{i}. {r.text}' for i, r in enumerate(rows)]\n"
        "    two = f'- {t.name}'\n"
        "    three = f'\\n  • {t.title} (done)'\n"
        "    four = f'**{i}) {t.label}'\n"
        "    ok1 = f'{i}. {markdown_literal(r.text)}'\n"
        "    ok2 = f'- {markdown_literal(t.name)}'\n"
        "    ok3 = f'You have {n} open. {t.name} is first.'\n"
        "    ok4 = f'Added - {t.name}'\n"
        "    logger.info(f'- {t.name}')\n"
    )
    assert census.list_item_sites_in(source) == [
        (2, "r.text"),
        (3, "t.name"),
        (4, "t.title"),
        (5, "t.label"),
    ]


@pytest.mark.smoke
def test_bare_person_named_values_ratchet():
    """Issue 2894, the third shape (Arch, mail 01MB1D58Z0EVW292XH96129YKE): an f-string
    value that is a bare name or attribute named like a person's text (``title``,
    ``name``, ``project_name`` and the rest of ``PERSON_NAMED``), written without
    ``markdown_literal`` and not already counted by the two other walks, may only
    decrease. It is a proxy keyed on the value's name: it misses a person's text held
    under another name and counts code's values that share one.

    A NEW measurement, added 2026-12-29 after Web read the restore reply on beta
    dropping the stars of a project name: 232 sites on the tree that day, 110 escaped
    in the commit that adds the key, so the ceiling starts at 122. The allow-list
    starts empty; code's values sit inside the ceiling until a reviewed commit names
    them."""
    _assert_ratchet(
        "bare_person_named_values",
        _script_count("check_unescaped_quoted_values.py", "--count-bare-names"),
        "write the value through reminder_copy.markdown_literal where the reply is written",
    )


def test_the_bare_name_allow_list_is_live_and_holds_no_unreasoned_entry():
    """Issue 2894: every ``NOT_A_PERSONS_BARE_NAME`` entry matches live sites, exactly
    as many as it says, and carries a reason. It is empty when the key is added."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    rows = census.census(finder=census.bare_named_sites_in)
    _counted, live = census.split_bare_names(rows)
    declared = {key: n for key, (n, _why) in census.NOT_A_PERSONS_BARE_NAME.items()}
    assert dict(live) == declared, "bare-name allow-list entries and live sites differ"
    assert all(len(why) > 20 for _n, why in census.NOT_A_PERSONS_BARE_NAME.values())


def test_the_bare_name_census_sees_a_planted_site_and_counts_no_site_twice():
    """Issue 2894: the third walk on source it has not seen. It finds a bare name and
    a bare attribute; it skips an escaped value, a name outside the vocabulary, a
    logger call, and a site the quoted or list-item walk already counts."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    source = (
        "def a(project, title, count, logger, markdown_literal, n):\n"
        "    one = f'Welcome back, {project.name}!'\n"
        "    two = f'Closed: {title}'\n"
        "    ok1 = f'Welcome back, {markdown_literal(project.name)}!'\n"
        "    ok2 = f'You have {count} left'\n"
        "    logger.info(f'restored {project.name}')\n"
        "    quoted = f'Delete \"{title}\"?'\n"
        "    item = f'- {title}'\n"
    )
    assert census.bare_named_sites_in(source) == [(2, "project.name"), (3, "title")]
    assert census.sites_in(source) == [(7, "title")]
    assert census.list_item_sites_in(source) == [(8, "title")]


def test_unescaped_quoted_values_allow_list_is_live_and_reasoned():
    """Issue 2886: every allow-list entry matches live sites, exactly as many as it
    says, and carries a reason. A stale entry would hide a new site under an old name."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    _counted, live = census.split(census.census())
    declared = {key: n for key, (n, _why) in census.NOT_A_PERSONS_TEXT.items()}
    assert dict(live) == declared, "allow-list entries and live sites differ"
    assert all(len(why) > 20 for _n, why in census.NOT_A_PERSONS_TEXT.values())


def test_the_quoted_value_census_sees_a_planted_site_and_skips_an_escaped_one():
    """Issue 2886: the census is tested on source it has not seen, so an empty or
    blind walk cannot pass for a clean tree."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    source = (
        "def a(title):\n"
        "    return f'Delete \"{title}\"?'\n"
        "def b(title):\n"
        "    return f'Delete \"{markdown_literal(title)}\"?'\n"
        "T = 'Keep \"{name}\"?'\n"
        "def c(n):\n"
        "    return f'{n} items'\n"
    )
    assert census.sites_in(source) == [(2, "title"), (5, "{name}")]


def test_the_quoted_value_census_sees_single_quotes_but_not_inside_a_logger_call():
    """Issue 2894's first step: a single-quoted value is a site in a reply and in a
    template; the same value in an argument to a logger call is not."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    source = (
        "def a(self, title, logger):\n"
        "    logger.info(f\"saved '{title}'\")\n"
        "    self.logger.warning(\"missing '{name}'\")\n"
        "    return f\"I've added '{title}' to your to-dos.\"\n"
        "T = \"I couldn't find a project called '{name}'.\"\n"
        "def b(title):\n"
        "    return f\"I've added '{markdown_literal(title)}'.\"\n"
    )
    assert census.sites_in(source) == [(4, "title"), (5, "{name}")]


def test_the_quoted_value_census_fails_on_a_file_that_does_not_parse(tmp_path):
    """Issue 2886 (Arch, mail 01MAZNAQMFKNGTDVV1MZEFMABQ): a file the walk cannot parse
    stops the census with its path named. Skipping it would lower the count silently."""
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    try:
        import check_unescaped_quoted_values as census
    finally:
        sys.path.pop(0)
    (tmp_path / "services").mkdir()
    (tmp_path / "web").mkdir()
    (tmp_path / "services" / "good.py").write_text("def a(t):\n    return f'\"{t}\"'\n")
    assert census.census(tmp_path) == [("services/good.py", 2, "t")]
    (tmp_path / "web" / "broken.py").write_text("def a(:\n    pass\n")
    with pytest.raises(census.UnparsedFiles) as raised:
        census.census(tmp_path)
    assert "web/broken.py" in str(raised.value)


@pytest.mark.smoke
def test_session_scope_fresh_calls_ratchet():
    """Issue 2582 step 3 (Arch, mail 01MAAF66KM8SAZ2TJTPA73W2M8): uses of the per-call
    engine scope in services/ and web/, counted from the syntax tree, may only decrease.
    A use that moves to the global engine lowers the ceiling in the same commit."""
    _assert_ratchet(
        "session_scope_fresh_calls",
        _script_count("check_session_scope_fresh_calls.py"),
        "use AsyncSessionFactory.session_scope_no_autocommit() (same exit, the global "
        "engine); a pre-serve asyncio.run site stays, listed in "
        "scripts/session_scope_fresh_exemptions.json with its reason",
    )


def _fresh_scope_detector():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "check_session_scope_fresh_calls",
        REPO_ROOT / "scripts" / "check_session_scope_fresh_calls.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.smoke
def test_session_scope_fresh_detector_counts_an_import_alias():
    """HOST and Arch, 2026-12-20: a use through an alias is a use. Without this the
    number could fall with no site moved. The import line itself is not counted."""
    source = (
        "from services.database.session_factory import session_scope_fresh as fresh\n"
        "async def f():\n"
        "    async with fresh() as s:\n"
        "        return s\n"
    )
    assert _fresh_scope_detector().uses_in_source(source) == [(3, "f")]


@pytest.mark.smoke
def test_session_scope_fresh_detector_counts_a_lookup_by_string():
    """A ``getattr`` by string is a use; a docstring that mentions the name is not."""
    source = (
        "def g(factory):\n"
        '    """Not session_scope_fresh, in words only."""\n'
        '    return getattr(factory, "session_scope_fresh")\n'
    )
    assert _fresh_scope_detector().uses_in_source(source) == [(3, "g")]


@pytest.mark.smoke
def test_session_scope_fresh_exemptions_name_live_sites():
    """Every site kept on the fresh scope by ruling is listed with a reason and still
    exists; a stale entry would let the floor drift."""
    out = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "check_session_scope_fresh_calls.py"),
            "--check-exemptions",
        ],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
        timeout=120,
    )
    assert out.returncode == 0, out.stdout


@pytest.mark.smoke
def test_unscoped_reads_ratchet():
    """#1419: global reads of user-specific credential/config state may only decrease."""
    _assert_ratchet(
        "unscoped_reads",
        _script_count("check_unscoped_reads.py"),
        "pass the principal (username=/user_id=) or '# global-ok: <reason>'",
    )


@pytest.mark.smoke
def test_unscoped_repo_reads_ratchet():
    """ADR-079 D2b: owner-bearing repository reads without an owner predicate may
    only decrease. The model set is DERIVED (D3) — a new owner-bearing table is
    auto-covered, so genuinely-new unscoped reads raise this count and fail here.
    Legit-indirect scoping (fetch-then-check, join/subquery) gets
    '# global-ok: <how>' per the D4/D6 allowlist discipline (Arch calibrates)."""
    _assert_ratchet(
        "unscoped_repo_reads",
        _script_count("check_unscoped_reads.py", flag="--count-repo"),
        "add the owner predicate to the WHERE, or '# global-ok: <how it is scoped>'",
    )


@pytest.mark.smoke
def test_notimplementederror_ratchet():
    """Census C: NotImplementedError raise sites in production code may only decrease."""
    # Lines carrying '# nie-ok: <reason>' are reviewed LOUD stubs (e.g. the
    # Arch-ruled security raise in token_blacklist, #1436 F4) — the ratchet
    # hunts silent stubs, and converting a silent no-op into a loud raise is an
    # improvement the raw count would misread as regression.
    count = _grep_count(r"raise NotImplementedError") - _grep_count(
        r"raise NotImplementedError\(.*# nie-ok:"
    )
    _assert_ratchet(
        "notimplementederror",
        count,
        "implement it, annotate '# nie-ok: <reason>' for a reviewed loud stub, "
        "or route through a documented-legit abstract/guard shape",
    )


@pytest.mark.smoke
def test_todo_marker_ratchet():
    """Census C: TODO/FIXME/XXX/HACK comment markers may only decrease."""
    _assert_ratchet(
        "todo_markers",
        _grep_count(r"#\s*(TODO|FIXME|XXX|HACK)\b", flags=re.IGNORECASE),
        "do the work, file an issue and reference it, or delete the stale marker",
    )


# ---------------------------------------------------------------------------
# #1522 / #1499: surface-reachability ratchets — the dead-surface class may
# only SHRINK. A router defined but mounted nowhere, or a backup/shadow file
# sitting in the tree, manufactures false confidence (tests pass against code
# no request can reach; audits chase route defs that never serve). Both
# audits ended with "make this a ratchet so the class cannot regrow" — this
# is that ratchet. Each guard is an EXPLICIT allowlist plus a count ceiling:
# a NEW dark router or shadow file fails by being found; a router that gets
# mounted or deleted (or a file removed) fails "stays tight" until it leaves
# the list, so the allowlist can never quietly outlive its referents.
#
# LAYER (m-43): static — AST over module-level ``X = APIRouter(...)`` in
# web/ + services/, mount sites = ``RouterInitializer.mount_router(app, "<mod>",
# "<var>", ...)`` calls in web/app.py + web/startup.py. DENOMINATOR (m-44):
# module-level routers only. KNOWN BLIND SPOT, stated not hidden: routers
# created as CLASS attributes (plugin routers mounted at runtime via
# registry.get_routers()) are outside this scan — those are live by
# construction — a class-scoped router census is the follow-up if this ever
# needs to see them. (The Slack webhook router that used to be the other
# example here no longer has a class-scoped APIRouter to miss: #1499 Class 2's
# member strip, 2026-09-23, removed self.router/APIRouter construction from
# SlackWebhookRouter entirely — see the allowlist note below.)
# ---------------------------------------------------------------------------

_ROUTER_ROOTS = ("web", "services")
_MOUNT_FILES = ("web/app.py", "web/startup.py")

# All four module-level dark routers disposed 2026-09-23 (#1499 Class 2, Arch Rule-0 GO):
# feedback_api (collision-armed twin of the mounted web/api/routes/feedback.py),
# staging_health (deploy_identity() extracted first, then the dead router deleted),
# conversation_context_demo + loading_demo (unreferenced demo routers). Allowlist is
# empty, not removed — a NEW dark router should fail loud, not silently need a re-add.
# See docs/internal/architecture/design-records/disposal-record-1499-class-2-dark-routers-2026-09-23.md.
#
# services/integrations/slack/webhook_router.py's SlackWebhookRouter used to be the
# worked example for the KNOWN BLIND SPOT above (a class-scoped APIRouter this AST
# scan can't see). #1499 Class 2's member strip (2026-09-23) removed self.router /
# APIRouter construction / _register_routes / register_webhook_routes / get_router /
# get_webhook_urls entirely — the class is still live (socket_mode_runner.py
# instantiates it for slash commands via _process_slash_command) but no longer has
# an APIRouter of its own for this scan to miss. See
# tests/unit/services/integrations/slack/test_webhook_router_socket_mode_only_1499.py
# and the disposal record for the member table.
UNMOUNTED_ROUTER_ALLOWLIST: set[tuple[str, str]] = set()

# Tracked backup/shadow files the audits flagged as misleaders (#1499 Class 5, #1522) —
# all six deleted 2026-09-23 (#1499 Class 2, Arch Rule-0 GO). Allowlist is empty, not
# removed — a NEW shadow file should fail loud.
SHADOW_FILE_ALLOWLIST: set[str] = set()
_SHADOW_PATTERNS = re.compile(
    r"(\.bak$|\.backup(-|\.|$)|\.orig$|-backup$|\.security-fix-backup$|^backup_.*\.sql$)"
)


def _defined_module_level_routers() -> set[tuple[str, str]]:
    import ast

    found: set[tuple[str, str]] = set()
    for base in _ROUTER_ROOTS:
        for p in (REPO_ROOT / base).rglob("*.py"):
            if "__pycache__" in p.parts or "tests" in p.parts:
                continue
            try:
                tree = ast.parse(p.read_text())
            except (SyntaxError, UnicodeDecodeError):
                continue
            mod = ".".join(p.relative_to(REPO_ROOT).with_suffix("").parts)
            for node in tree.body:
                targets = []
                value = None
                if isinstance(node, ast.Assign):
                    targets, value = node.targets, node.value
                elif isinstance(node, ast.AnnAssign) and node.value is not None:
                    targets, value = [node.target], node.value
                if not isinstance(value, ast.Call):
                    continue
                f = value.func
                fname = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
                if fname != "APIRouter":
                    continue
                for t in targets:
                    if isinstance(t, ast.Name):
                        found.add((mod, t.id))
    return found


def _mounted_routers() -> set[tuple[str, str]]:
    import ast

    mounted: set[tuple[str, str]] = set()
    for rel in _MOUNT_FILES:
        tree = ast.parse((REPO_ROOT / rel).read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "mount_router":
                consts = [a.value for a in node.args if isinstance(a, ast.Constant)]
                if len(consts) >= 2:
                    mounted.add((consts[0], consts[1]))
    return mounted


@pytest.mark.smoke
def test_unmounted_routers_ratchet():
    """#1522/#1499: every module-level APIRouter is mounted, or explicitly allowlisted."""
    dark = _defined_module_level_routers() - _mounted_routers()
    new = dark - UNMOUNTED_ROUTER_ALLOWLIST
    assert not new, (
        f"NEW unmounted router(s) {sorted(new)} — mount it (web/app.py or web/startup.py "
        "via RouterInitializer.mount_router) or delete it; do not add to the allowlist "
        "without an issue number."
    )
    stale = UNMOUNTED_ROUTER_ALLOWLIST - dark
    assert not stale, (
        f"allowlist row(s) {sorted(stale)} no longer dark (mounted or deleted) — remove them "
        "and lower the ceiling: the list must never outlive its referents."
    )
    _assert_ratchet(
        "unmounted_routers",
        len(dark),
        "mount or delete the router (Rule-0 ruling for deletions, #1499 Class 2)",
    )


@pytest.mark.smoke
def test_shadow_files_ratchet():
    """#1522/#1499 Class 5: no tracked backup/shadow files beyond the pinned set."""
    tracked = subprocess.run(
        ["git", "ls-files"], capture_output=True, text=True, cwd=REPO_ROOT, check=True
    ).stdout.splitlines()
    shadows = {
        f for f in tracked if _SHADOW_PATTERNS.search(Path(f).name) or f.startswith("backup_")
    }
    new = shadows - SHADOW_FILE_ALLOWLIST
    assert (
        not new
    ), f"NEW backup/shadow file(s) tracked: {sorted(new)} — delete them; never commit backups."
    stale = SHADOW_FILE_ALLOWLIST - shadows
    assert (
        not stale
    ), f"allowlist row(s) {sorted(stale)} no longer exist — remove them and lower the ceiling."
    _assert_ratchet("shadow_files", len(shadows), "delete the shadow file (audit-misleader)")


# ---------------------------------------------------------------------------
# #1522 legs 3 + 4 (2026-09-23): templates reachable-or-allowlisted, assets
# referenced-or-allowlisted. The audit's "48% of components included by
# nothing" was a one-shot census; these make it a ceiling.
#
# LAYER (m-43): static. Templates — roots are every ``"<name>.html"`` string
# literal in web/ + services/ + main.py (TemplateResponse / get_template /
# render sites), edges are Jinja ``include`` / ``extends`` / ``import`` /
# ``from`` tags; a template is DARK when no root reaches it. Assets — every
# tracked file under web/static + web/assets is LIVE when its basename occurs
# in any template, JS, CSS or python file other than itself. DENOMINATOR
# (m-44): templates/ only (web/templates/admin is dev_trust's private root, one
# file, mounted by its own router — not scanned); basename matching is
# deliberately loose in the LIVE direction (a basename that appears anywhere
# counts), so this can under-report dark assets but never invents one; a
# template rendered via a dynamic path (f-string) is outside the root scan and
# would show as dark — none exist today (census 2026-09-23), and a false-dark
# fails loudly by name rather than silently passing.
# ---------------------------------------------------------------------------

_TEMPLATES_ROOT = "templates"
_TEMPLATE_ROOT_SCAN = ("web", "services", "main.py")
_ASSET_ROOTS = ("web/static", "web/assets")
_ASSET_REFERRER_ROOTS = ("templates", "web", "services", "main.py")
_JINJA_EDGE = re.compile(r"""{%-?\s*(?:include|extends|import|from)\s+['"]([^'"]+)['"]""")
_HTML_LITERAL = re.compile(r"""['"]([\w\-/\.]+\.html)['"]""")

# Dark today (fresh census 2026-09-23), each with the issue that owns its fate.
# Disposal (delete vs re-wire) is #1522's Rule-0 item with Arch; until ruled,
# pinned so no NEW dark template can join them.
#
# 2026-10-05 (#1522 INERT deletions): "layouts/base.html" and
# "components/navigation.html" removed from this allowlist -- both files were
# `rm`'d (zero live references, grep-verified against templates/, web/,
# services/, static/, tests/: layouts/base.html had no `{% extends %}` left --
# insights.html, the only page that ever did, now extends app_shell.html --
# and navigation.html's own header comment already documented it as dead
# pending #1298's verified-safe removal). dark_templates ceiling lowered
# 18->16 in the same commit (scripts/ratchet_ceilings.json).
# 2026-12-28 (issue 2889, Arch's Rule 0, mail 01MAZ6MM5BXW3R9EADP9EXB382): "404.html",
# "500.html" and "network-error.html" removed from this allowlist: the three files
# were deleted (no exception handler rendered them; the app answers JSON, a refusal
# page or not_found.html). dark_templates ceiling lowered 13->10 in the same commit.
# 2026-12-30 (issue 2909, second landing): "components/preference_suggestion.html"
# removed from this allowlist: the file was deleted. Nothing included it (its only
# mention was its own usage comment), and it still carried the "Confidence: N%"
# markup that 2909 removed from the card a page can draw. Ceiling 10->9.
DARK_TEMPLATE_ALLOWLIST = {
    "components/channel_continuity.html",
    "components/insight_card.html",
    "components/insight_controls.html",
    "components/lifecycle_detail.html",
    "components/lifecycle_notification.html",
    "components/privacy_mode.html",
    "components/reflection_summary.html",
    "components/skeleton.html",
    "components/spinner.html",
}

# 2026-10-05 (#1522 INERT deletions): "web/assets/markdown-renderer-v2.js",
# "web/assets/markdown-renderer-v3.js" and "web/static/css/home-modules.css"
# removed from this allowlist -- all three `rm`'d (zero live references,
# grep-verified). markdown-renderer.js (NOT v2/v3) stays live: it's loaded by
# web/debug-markdown.html via the dev-gated /debug-markdown route
# (web/api/routes/debug.py, mounted in web/app.py) -- confirmed before
# deciding to keep it. web/static/js/home-modules.js was ALSO deleted in the
# same pass (zero live references -- its basename only appeared inside
# home-modules.css's own now-deleted comment, which is why the census never
# flagged it dark in the first place: a same-pass cross-reference between two
# files that both went away together, not a surviving asset). dark_assets
# ceiling lowered 10->7 in the same commit.
DARK_ASSET_ALLOWLIST = {
    "web/assets/favicon-16x16.png",  # only favicon.ico is linked
    "web/assets/favicon-32x32.png",
    "web/assets/favicon-icon.ico",
    "web/assets/favicon-simple.ico",
    "web/static/admin/compose.css",  # #1499 — admin surface, nothing links it
    "web/static/admin/compose.js",
    "web/static/css/skeleton.css",  # pairs with dark components/skeleton.html
}


# ---------------------------------------------------------------------------
# Issue 2580: the chat module's size. Issue 2581: layering.
# Both from an outside review's findings, 2026-12-08; Arch ruled a ratchet for each
# (mail 01M9BV88AK). Same discipline as every count above: it may only go down, and
# a change that lowers it lowers the ceiling in the same commit.
# ---------------------------------------------------------------------------

CHAT_MODULE = "services/intent/intent_service.py"


def _chat_module_lines() -> int:
    """Lines in the chat module, counted as `wc -l` counts them."""
    return (REPO_ROOT / CHAT_MODULE).read_bytes().count(b"\n")


@pytest.mark.smoke
def test_chat_module_lines_ratchet():
    """Issue 2580: the chat path is one module, and nothing stopped it growing. Its
    line count may not exceed the ceiling. New chat behaviour goes in a module of its
    own and is called from here; Arch's extraction plan says which family moves when.

    "At most", not "equal" (Arch, mail 01M9C34E0B): a line count moves with every
    edit by any seat, and an exact number would make the ceilings file a conflict
    point for no gain. A commit that extracts code from the module lowers the ceiling
    to the new count in the same commit."""
    count, ceiling = _chat_module_lines(), CEILINGS["chat_module_lines"]
    assert count <= ceiling, (
        f"\nchat_module_lines: {CHAT_MODULE} has {count} lines, over its ceiling of "
        f"{ceiling} (issue 2580). Put the new code in its own module under "
        "services/intent/ or services/intent_service/ and call it. No annotation "
        "lifts this one, and the ceiling is never raised."
    )


def _imports(path: Path) -> list[str]:
    """Absolute module names imported anywhere in a file: top level, inside a
    function, under TYPE_CHECKING. Every import statement counts (Arch, mail
    01M9C34E0B), so moving one into a function does not get it past a ceiling."""
    import ast

    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.append(node.module)
    return names


def _is_under(module: str, *packages: str) -> bool:
    return any(module == package or module.startswith(package + ".") for package in packages)


def _services_files_importing_web() -> list[str]:
    hits = []
    for path in sorted((REPO_ROOT / "services").rglob("*.py")):
        if any(part in ("tests", "archive", "__pycache__") for part in path.parts):
            continue
        if any(_is_under(name, "web") for name in _imports(path)):
            hits.append(str(path.relative_to(REPO_ROOT)))
    return hits


def _route_files_importing_storage() -> list[str]:
    hits = []
    for path in sorted((REPO_ROOT / "web" / "api" / "routes").glob("*.py")):
        if any(
            _is_under(name, "services.repositories", "services.database") for name in _imports(path)
        ):
            hits.append(str(path.relative_to(REPO_ROOT)))
    return hits


# The one service file that imports the web layer today, inside a function: Slack's
# reply path reads the request's model key through web.utils.llm_key. It is the known
# case behind the ceiling of 1, not drift. When it goes, the ceiling goes to 0.
KNOWN_SERVICE_IMPORTING_WEB = "services/integrations/slack/response_handler.py"


@pytest.mark.smoke
def test_services_importing_web_ratchet():
    """Issue 2581: service files that import the web layer may only decrease. A
    service is called by the web layer, not the other way round."""
    hits = _services_files_importing_web()
    _assert_ratchet(
        "services_importing_web",
        len(hits),
        "move what you need into services/, or pass it in; no annotation lifts this "
        f"one. Files counted now: {hits}",
    )
    assert hits == [KNOWN_SERVICE_IMPORTING_WEB], hits


@pytest.mark.smoke
def test_routes_importing_storage_ratchet():
    """Issue 2581: route files that import services.repositories or
    services.database may only decrease. A route asks a service; the service owns
    the storage."""
    hits = _route_files_importing_storage()
    _assert_ratchet(
        "routes_importing_storage",
        len(hits),
        "call a service from the route and let the service read the repository; "
        f"no annotation lifts this one. Files counted now: {hits}",
    )


def _tracked(*roots: str) -> list[str]:
    return subprocess.run(
        ["git", "ls-files", *roots], capture_output=True, text=True, cwd=REPO_ROOT, check=True
    ).stdout.split()


def _dark_templates() -> set[str]:
    troot = REPO_ROOT / _TEMPLATES_ROOT
    templates = {str(p.relative_to(troot)) for p in troot.rglob("*.html")}
    edges = {t: set(_JINJA_EDGE.findall((troot / t).read_text())) for t in templates}
    roots: set[str] = set()
    for base in _TEMPLATE_ROOT_SCAN:
        paths = [REPO_ROOT / base] if base.endswith(".py") else (REPO_ROOT / base).rglob("*.py")
        for p in paths:
            if "__pycache__" in p.parts or "tests" in p.parts:
                continue
            roots.update(_HTML_LITERAL.findall(p.read_text(errors="ignore")))
    reach: set[str] = set()
    stack = [r for r in roots if r in templates]
    while stack:
        t = stack.pop()
        if t in reach:
            continue
        reach.add(t)
        stack.extend(r for r in edges[t] if r in templates)
    return templates - reach


def _dark_assets() -> set[str]:
    assets = [a for a in _tracked(*_ASSET_ROOTS) if not a.endswith((".md", ".txt"))]
    corpus: dict[str, str] = {}
    for base in _ASSET_REFERRER_ROOTS:
        paths = [REPO_ROOT / base] if base.endswith(".py") else (REPO_ROOT / base).rglob("*")
        for p in paths:
            if p.is_file() and p.suffix in (".html", ".js", ".css", ".py", ".json"):
                if "__pycache__" in p.parts or "node_modules" in p.parts:
                    continue
                corpus[str(p.relative_to(REPO_ROOT))] = p.read_text(errors="ignore")
    return {a for a in assets if not any(Path(a).name in s for p, s in corpus.items() if p != a)}


@pytest.mark.smoke
def test_dark_templates_ratchet():
    """#1522 leg 3: every template is reachable from a render site, or allowlisted."""
    dark = _dark_templates()
    new = dark - DARK_TEMPLATE_ALLOWLIST
    assert not new, (
        f"NEW unreachable template(s) {sorted(new)} — render it (a TemplateResponse root or "
        "a Jinja include/extends from a reachable one) or delete it; do not add to the "
        "allowlist without an issue number."
    )
    stale = DARK_TEMPLATE_ALLOWLIST - dark
    assert not stale, (
        f"allowlist row(s) {sorted(stale)} no longer dark (wired or deleted) — remove them "
        "and lower the ceiling: the list must never outlive its referents."
    )
    _assert_ratchet(
        "dark_templates", len(dark), "wire or delete the template (Rule-0 ruling, #1522)"
    )


@pytest.mark.smoke
def test_dark_assets_ratchet():
    """#1522 leg 4: every tracked static asset is referenced somewhere, or allowlisted."""
    dark = _dark_assets()
    new = dark - DARK_ASSET_ALLOWLIST
    assert not new, (
        f"NEW unreferenced asset(s) {sorted(new)} — reference it or delete it; do not add to "
        "the allowlist without an issue number."
    )
    stale = DARK_ASSET_ALLOWLIST - dark
    assert not stale, (
        f"allowlist row(s) {sorted(stale)} no longer dark (referenced or deleted) — remove "
        "them and lower the ceiling."
    )
    _assert_ratchet("dark_assets", len(dark), "reference or delete the asset (#1522)")


@pytest.mark.smoke
def test_principal_blind_suites_ratchet():
    """#1533: test files that drive a principal-keyed surface without ever passing a
    real user_id may only decrease. Census + denominator:
    scripts/census_principal_blind_tests.py (batch 2, 2026-09-23: 30 of 92 keyed)."""
    _assert_ratchet(
        "principal_blind_suites",
        _script_count("census_principal_blind_tests.py"),
        "add an authenticated sibling class (two real user_ids, one session_id) — shape: "
        "tests/intent/contracts/test_multiuser_contracts.py::TestMultiUserContractsAuthenticated",
    )
