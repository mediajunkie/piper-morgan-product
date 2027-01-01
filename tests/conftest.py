"""
conftest.py — Minimal test infrastructure for Piper Morgan
"""

import asyncio
import os
import sys
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Add project root to the Python path
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

# A run that names no database lands on the first test database, before anything below
# or any test module can read the environment (Arch, 2026-12-04; see tests/db_url.py).
from tests.db_url import NoTestDatabase, use_default_test_database  # noqa: E402


# 2672: no test may inherit a caller's repository. A git hook exports GIT_DIR and its kin; on
# 12-13 11:36 three unit tests' own git calls (meant for their temp repos) followed it into the
# shared repo and set core.bare=true and user=test. Drop every variable git itself names, at
# import, so collection-time calls and subprocesses are covered too. Unset in CI already.
def _git_local_env_vars():
    import subprocess as _sp

    try:
        out = _sp.run(
            ["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, timeout=10
        ).stdout.split()
    except (OSError, _sp.SubprocessError):
        out = []
    return out or [
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_CONFIG",
        "GIT_CONFIG_PARAMETERS",
        "GIT_CONFIG_COUNT",
        "GIT_OBJECT_DIRECTORY",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_IMPLICIT_WORK_TREE",
        "GIT_GRAFT_FILE",
        "GIT_INDEX_FILE",
        "GIT_NO_REPLACE_OBJECTS",
        "GIT_REPLACE_REF_BASE",
        "GIT_PREFIX",
        "GIT_SHALLOW_FILE",
        "GIT_COMMON_DIR",
    ]


for _v in _git_local_env_vars():
    os.environ.pop(_v, None)

try:
    TEST_DATABASE_SOURCE = use_default_test_database()
except NoTestDatabase as _no_test_database:
    raise pytest.UsageError(str(_no_test_database)) from None


def pytest_report_header(config):
    """One line at the top of a run on a machine where the test database is not set up."""
    from tests.db_url import NOT_SET_UP_LINE

    return [NOT_SET_UP_LINE] if TEST_DATABASE_SOURCE == "not-set-up" else []


def pytest_terminal_summary(terminalreporter):
    """Issue 2582 step 0: how many times a session was asked for on a loop other than the one
    the global engine was made on, by entry point. A measurement, never a failure; Arch's plan
    needs this number to read 0 before step 2. Printed only when it is not 0, plus one line a
    script can grep either way."""
    from services.database.connection import LOOP_MISMATCHES, SESSION_CALLS

    total = sum(LOOP_MISMATCHES.values())
    # The denominator first (Arch): a count of 2 means little without the calls it is out of.
    terminalreporter.write_line(
        f"get_session calls: {SESSION_CALLS['get_session']}, loop mismatches: {total}"
    )
    terminalreporter.write_line(f"db_engine_loop_mismatch: {total}")
    for caller, n in LOOP_MISMATCHES.most_common(15):
        terminalreporter.write_line(f"  {n:6}  {caller}")


# ============================================================================
# JWT secret for tests (R5/#1845-security, 2026-10-04)
# ============================================================================
# services/auth/jwt_service.py no longer has a hardcoded dev-fallback secret
# — it now fails closed (RuntimeError) whenever JWT_SECRET_KEY is unset, in
# every environment, tests included. Set a fixed, obviously-fake value here,
# at conftest module scope, so it lands in os.environ before any test module
# under tests/ is imported (conftest.py loads before its directory's test
# files during collection) and every `JWTService()` call with no explicit
# secret_key gets ONE consistent value for the whole run — several tests mint
# a token with one JWTService instance and verify it with another, which
# requires that consistency. `setdefault` means a real env override (CI,
# local shell) still wins. Individual tests may still monkeypatch their own
# value for isolation (see tests/auth/test_jwt_service.py).
os.environ.setdefault("JWT_SECRET_KEY", "test-only-jwt-secret-not-for-real-use-32chars-min")

# ============================================================================
# UUID Test Fixtures (Issue #262 - UUID Migration)
# ============================================================================
# Reusable UUIDs for tests - use these instead of hardcoded strings
TEST_USER_ID = UUID("11111111-1111-1111-1111-111111111111")
TEST_USER_ID_2 = UUID("22222222-2222-2222-2222-222222222222")
TEST_SESSION_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
TEST_WORKFLOW_ID = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")

# For xian's actual UUID from migration
XIAN_USER_ID = UUID("3f4593ae-5bc9-468d-b08d-8c4c02a5b963")


# ============================================================================
# Collection ignores that an invocation flag CANNOT drop (#1671, 2026-08-20)
# ============================================================================
# pytest.ini's `addopts` carries --ignore lines for archived/vendored trees,
# but `-o addopts=...` REPLACES that value wholesale — so any one-off run that
# overrides addopts (our own scripts/run-sweep.sh does, in unit and full modes)
# silently re-collects tests/archive and reports ~24 failures that read as a
# regression. Found 2026-08-20 during #1667: a false RED in the instrument we
# use to verify everything else.
#
# `collect_ignore_glob` is honored by conftest collection itself, so it holds
# regardless of what addopts an invocation sets. The addopts lines stay (they
# still short-circuit collection earlier and faster); this is the floor under
# them, not a replacement — belt kept, suspenders added.
collect_ignore_glob = [
    "archive/*",
    "*/archive/*",
]


# ============================================================================
# Load API keys from macOS Keychain for LLM tests (#742): OPT-IN ONLY (#2338)
# ============================================================================
# #2338 (xian's ruling, decisions.log 2026-11-11 11:12; Arch's mechanism 11:16):
# nothing a test run does may read the developer's login keychain unless the
# developer asks for it. The #742/#914 loads below, the `gh auth token` fallback
# (gh keeps its token in the login keychain on macOS) and the live-LLM fixture's
# keychain rung all run ONLY when this variable is set to 1/true/yes. Without it,
# tests use keys already in the environment or skip visibly (#1748's path).
# Pinned by tests/infrastructure/test_keychain_opt_in_2338.py.
KEYCHAIN_OPT_IN_ENV = "PIPER_TESTS_USE_KEYCHAIN"


def _keychain_opted_in() -> bool:
    return os.environ.get(KEYCHAIN_OPT_IN_ENV, "").strip().lower() in ("1", "true", "yes")


def _dev_keychain_or_none():
    """The developer's KeychainService for the live-LLM fixture, or None. None
    without the #2338 opt-in, so the service is never even constructed."""
    if not _keychain_opted_in():
        return None
    from services.infrastructure.keychain_service import KeychainService

    try:
        return KeychainService()
    except Exception:  # silent-ok: no keychain backend -> env-only binding
        return None


def child_app_env(base=None) -> dict:
    """The environment for an app process a test starts (``main.py`` as a child).

    The in-memory keyring swap is in-process only, so a child with no store set
    would read, and could write, the developer's login keychain (#2338). The child
    therefore ALWAYS gets ``PIPER_CREDENTIAL_STORE=db``, opt-in or not (Arch,
    decisions.log 2026-11-11 11:51): read-not-write holds in child processes too,
    and a child's keys reach it through the environment only. setdefault, so an
    explicit store set by the caller or the developer's shell stands. Set on the
    CHILD's environment only, never ``os.environ``, so in-process tests keep the swap."""
    env = dict(os.environ if base is None else base)
    env.setdefault("PIPER_CREDENTIAL_STORE", "db")
    return env


@pytest.fixture(scope="session")
def app_child_env():
    """``child_app_env`` for harnesses that start the app as a subprocess."""
    return child_app_env


def _use_in_memory_keyring() -> bool:
    """#2338: point the ``keyring`` module at a process-local, in-memory backend for
    this test run, so no test READS OR WRITES the developer's login keychain.
    ``KeychainService`` calls ``keyring.get_password`` / ``set_password`` /
    ``delete_password``, which dispatch to whatever backend is current, so one swap
    covers every test. (Found 2026-11-11: a smoke test's Slack OAuth callback stored
    its ``xoxb-test-token`` through the real service on every pre-push run.)

    Only a live OS backend is replaced. Where the backend is already dead (CI, a
    container) nothing changes, so the #1382 database fallback and #1748's pins see
    exactly what they saw before. Returns True when the swap was made."""
    try:
        import keyring
        from keyring.backend import KeyringBackend
        from keyring.errors import PasswordDeleteError
    except ImportError:
        return False
    current = keyring.get_keyring()
    if "fail" in current.__class__.__module__ or getattr(current, "piper_test_in_memory", False):
        return False

    class InMemoryTestKeyring(KeyringBackend):
        priority = 1  # type: ignore[assignment]
        piper_test_in_memory = True

        def __init__(self) -> None:
            super().__init__()
            self._items: dict = {}

        def get_password(self, service, username):
            return self._items.get((service, username))

        def set_password(self, service, username, password):
            self._items[(service, username)] = password

        def delete_password(self, service, username):
            if (service, username) not in self._items:
                raise PasswordDeleteError("not found")
            del self._items[(service, username)]

    backend = InMemoryTestKeyring()
    keyring.set_keyring(backend)
    # #2353 (Arch): the keychain is opt-in only now. In-process tests keep the in-memory
    # backend by handing KeychainService the backend ITSELF. While it is set, every
    # keyring call the service makes goes to this object, whatever a test later does to
    # keyring's global. Never an environment variable: a child process inherits the
    # environment, and must not inherit a keychain opt-in (its keyring would be the real one).
    from services.infrastructure import keychain_service

    keychain_service._test_keyring_backend = backend
    return True


#: The only databases a test run may point at (HOST's line 4; Arch's rulings of
#: 2026-12-04). Both are made by scripts/ensure-test-db.sh, each with a role that can
#: reach nothing else. The suite's fixtures delete every account in the database it
#: points at, so any other name is refused before a single test runs.
TEST_DATABASE_ALLOW_LIST = ("piper_morgan_suite1", "piper_morgan_suite2")
#: The shared local database, the one a person's own local server uses. A test run may
#: use it only when PIPER_TESTS_MAIN_DATABASE=deliberate is set. CI sets it: its
#: database is a throwaway service container that happens to carry this name.
MAIN_DATABASE_NAME = "piper_morgan"
#: The hosted database is named ``piper_morgan`` too, so a name alone does not tell
#: Amber's database from another one (HOST, 2026-12-04). A test run's database is on
#: this machine: these hosts and no other. CI's service container is ``localhost``.
TEST_DATABASE_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def resolved_test_database() -> "tuple[str, str]":
    """(host, database name) of the database a run would connect to, from the SAME
    function the application's connection uses, so the guard and the connection cannot
    disagree: an explicit ``DATABASE_URL`` wins, else the ``POSTGRES_*`` variables."""
    from sqlalchemy.engine import make_url

    from services.database.session_factory import _get_database_url

    url = make_url(_get_database_url())
    return (url.host or ""), (url.database or "")


def refuse_unknown_test_database(environ=None) -> None:
    """Raise ``pytest.UsageError`` unless the database this run would connect to is on
    this machine and on the allow list. ``environ`` (tests only) stands in for the
    process environment, whole."""
    if environ is not None:
        from unittest.mock import patch

        with patch.dict(os.environ, environ, clear=True):
            return refuse_unknown_test_database()
    try:
        host, name = resolved_test_database()
    except Exception as exc:  # an address that cannot be read is not a known database
        raise pytest.UsageError(
            f"refusing to run tests: the database address could not be read ({type(exc).__name__})."
        ) from None
    if host not in TEST_DATABASE_LOCAL_HOSTS:
        raise pytest.UsageError(
            f"refusing to run tests against a database on host {host!r}: the suite deletes "
            "every account in the database it points at, and a test database is on this "
            f"machine ({', '.join(TEST_DATABASE_LOCAL_HOSTS)}). Check DATABASE_URL and "
            "POSTGRES_HOST."
        )
    from tests.db_url import (
        MAIN_DATABASE_DELIBERATE,
        MAIN_DATABASE_VARIABLE,
        main_database_is_deliberate,
    )

    if name == MAIN_DATABASE_NAME and main_database_is_deliberate():
        return
    if name == MAIN_DATABASE_NAME:
        raise pytest.UsageError(
            f"refusing to run tests against {MAIN_DATABASE_NAME!r}, the database a person's "
            "own local server uses: the suite deletes every account in the database it "
            "points at. A plain run uses the first test database by itself; unset "
            f"POSTGRES_DB and DATABASE_URL. To use {MAIN_DATABASE_NAME!r} on purpose, set "
            f"{MAIN_DATABASE_VARIABLE}={MAIN_DATABASE_DELIBERATE}."
        )
    if name not in TEST_DATABASE_ALLOW_LIST:
        raise pytest.UsageError(
            f"refusing to run tests against database {name!r}: the suite deletes every "
            f"account in the database it points at. Allowed: "
            f"{', '.join(TEST_DATABASE_ALLOW_LIST)} (scripts/ensure-test-db.sh makes them)."
        )


def pytest_configure(config):
    """
    Load API keys from macOS Keychain before test collection, when opted in.

    This allows LLM and GitHub integration tests to run when keys are stored
    securely in keychain rather than requiring them to be exported to shell
    environment. Off by default (#2338): set PIPER_TESTS_USE_KEYCHAIN=1.

    Keys are loaded from the "piper-morgan" keychain service.

    Issue #914: Added GitHub token loading from keychain.
    """
    refuse_unknown_test_database()
    if not _keychain_opted_in():
        swapped = _use_in_memory_keyring()
        print(
            f"  [conftest] Keychain not read ({KEYCHAIN_OPT_IN_ENV} unset, #2338); "
            "LLM/GitHub tests use env vars or skip"
            + ("; OS keyring replaced by an in-memory one for this run" if swapped else "")
        )
        return
    try:
        # Import here to avoid dependency issues if keyring not installed
        from services.infrastructure.keychain_service import get_keychain_service

        keychain = get_keychain_service()

        # #1748: only a positively-confirmed OS keyring is a legitimate source
        # of the developer's personal keys. In CI the runner's keyring is dead,
        # so KeychainService routes to the #1382 encrypted-DB fallback backed
        # by the shared per-job Postgres — a table provisioned EMPTY every job,
        # whose only possible writers are tests. Loading a key from there turns
        # test residue (sk-test etc.) into a "real" exported credential:
        # llm-marked tests un-skip and later same-job pytest invocations make
        # live calls with garbage → 401s that read as product failures. Seen
        # live in Tests run 34639901479 (2026-09-11): "[conftest] Loaded
        # ANTHROPIC_API_KEY from keychain" on an ubuntu runner, residue written
        # by the pre-fix #1711 suite. Fail-safe by construction: anything not
        # provably OS-keyring-backed (DB store, degraded no-secure-store, or
        # renamed internals) is refused — worst case keys don't auto-load and
        # llm/github tests skip visibly. Env vars still work everywhere.
        # Pinned by tests/infrastructure/test_credential_pollution_1748.py.
        if (
            getattr(keychain, "_db_store", "missing") is not None
            or getattr(keychain, "_no_secure_store", "missing") is not None
        ):
            print(
                "  [conftest] Keychain service is not OS-keyring-backed — "
                "refusing to load developer keys from it (#1748); "
                "LLM/GitHub tests will use env vars or skip"
            )
        else:
            # Try to load OpenAI key (skip if already in environment)
            if not os.environ.get("OPENAI_API_KEY"):
                openai_key = keychain.get_api_key("openai")
                if openai_key:
                    os.environ["OPENAI_API_KEY"] = openai_key
                    print("  [conftest] Loaded OPENAI_API_KEY from keychain")

            # Try to load Anthropic key (skip if already in environment)
            if not os.environ.get("ANTHROPIC_API_KEY"):
                anthropic_key = keychain.get_api_key("anthropic")
                if anthropic_key:
                    os.environ["ANTHROPIC_API_KEY"] = anthropic_key
                    print("  [conftest] Loaded ANTHROPIC_API_KEY from keychain")

            # Try to load GitHub token (Issue #914)
            # The keychain stores it as "github_token" (via save_github_token route).
            # The codebase reads it from GITHUB_TOKEN env var (get_github_token()).
            if not os.environ.get("GITHUB_TOKEN"):
                github_key = keychain.get_api_key("github_token")
                if github_key:
                    os.environ["GITHUB_TOKEN"] = github_key
                    print("  [conftest] Loaded GITHUB_TOKEN from keychain")

    except ImportError:
        # keyring or keychain_service not available - skip silently
        pass
    except Exception as e:
        # Log but don't fail - tests will just skip when keys unavailable
        print(f"  [conftest] Warning: Could not load API keys from keychain: {e}")

    # Fallback: try `gh auth token` if GITHUB_TOKEN still not set (Issue #914)
    # The gh CLI stores its own auth token — reuse it for integration tests.
    if not os.environ.get("GITHUB_TOKEN"):
        try:
            import subprocess

            result = subprocess.run(
                ["gh", "auth", "token"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if result.returncode == 0 and result.stdout.strip():
                os.environ["GITHUB_TOKEN"] = result.stdout.strip()
                print("  [conftest] Loaded GITHUB_TOKEN from gh CLI")
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass  # gh not installed or timed out - skip silently

    # #2338 (Arch, decisions.log 2026-11-11 11:39): the opt-in grants READING, not
    # writing. The keys are in the environment now, so the rest of the run gets the
    # in-memory keyring too, and a test's leftovers never land in the real one.
    if _use_in_memory_keyring():
        print("  [conftest] Keys loaded; OS keyring replaced by an in-memory one for this run")


# ============================================================================
# Auto-skip tests when required credentials not available
# ============================================================================
def pytest_collection_modifyitems(config, items):
    """
    Auto-skip tests marked with @pytest.mark.llm or @pytest.mark.github
    when the required API keys are not available.

    This prevents test failures in CI/local environments without credentials.
    Tests will show as 'skipped' rather than 'failed'.

    Issue #914: Added GitHub token auto-skip support.
    """
    # Check for LLM API keys
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    has_anthropic = bool(os.environ.get("ANTHROPIC_API_KEY"))
    has_llm_keys = has_openai or has_anthropic

    # Check for GitHub token
    has_github = bool(os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))

    for item in items:
        # Skip LLM tests if no LLM keys
        if not has_llm_keys and "llm" in item.keywords:
            item.add_marker(
                pytest.mark.skip(
                    reason="LLM API keys not available (OPENAI_API_KEY or ANTHROPIC_API_KEY)"
                )
            )

        # #1819: live-LLM tests spend the DEVELOPER'S OWN keys (the env keys that
        # un-skipped them above). Post-#1809/#1819 every provider leg REFUSES an
        # unbound spend, so these tests must hold the binding a real spender would.
        # #1812 step 5: that binding is the EXPLICIT provider-keyed mapping of those
        # same env keys — the operator form (`request_api_key(None)` + gate 1) is
        # deleted with the seam. Same spend, same payer, no operator concept.
        if has_llm_keys and "llm" in item.keywords:
            item.fixturenames.append("_live_llm_spend_binding_1819")

        # Skip GitHub tests if no GitHub token (Issue #914)
        if not has_github and "github" in item.keywords:
            item.add_marker(
                pytest.mark.skip(
                    reason="GitHub token not available (GITHUB_TOKEN or GH_TOKEN). "
                    "Store via: keychain.store_api_key('github_token', 'ghp_...')"
                )
            )


# Session-scoped event loop for async integration tests (Issue #290)
# This ensures all tests in a session share the same event loop, preventing
# "Task attached to different loop" errors when database connections are reused
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the entire test session."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


# Basic fixtures that don't depend on services that may not exist
@pytest.fixture
def mock_session():
    """Provide a mock session for tests that need it"""
    return Mock()


@pytest.fixture
def _live_llm_spend_binding_1819():
    """#1819/#1812: injected by pytest_collection_modifyitems into every `llm`-marked
    test that will actually run (live keys present). See the comment there. Binds the
    developer's own keys as an explicit provider-keyed mapping — the operator binding
    this fixture used to hold was deleted by #1812 step 5. Env first, then the dev
    keychain (only with the #2338 opt-in), per provider: that is exactly the credential set the old operator form
    spent (the server clients were built from the keychain), so live-tier provider
    selection is unchanged by the seam's removal. Never autouse — non-live tests keep
    the refusing UNBOUND default, which is itself under test."""
    from services.llm.request_key import request_api_key

    keychain = _dev_keychain_or_none()  # #2338: None unless the developer opted in

    def _dev_key(provider: str, env_var: str):
        key = os.environ.get(env_var)
        if not key and keychain is not None:
            try:
                key = keychain.get_api_key(provider)
            except Exception:  # silent-ok: fewer providers bound = fail-closed
                key = None
        return key

    binding = {
        provider: key
        for provider, key in (
            ("anthropic", _dev_key("anthropic", "ANTHROPIC_API_KEY")),
            ("openai", _dev_key("openai", "OPENAI_API_KEY")),
        )
        if key
    }
    with request_api_key(binding):
        yield


@pytest.fixture(autouse=True)
def mock_token_blacklist(request):
    """
    Auto-mock TokenBlacklist for unit tests to prevent database session conflicts.

    Investigation (2025-11-20 SLACK-SPATIAL Phase 1.2):
    Confirmed this auto-mock serves its purpose without hiding bugs. All auth tests
    use @pytest.mark.integration and bypass this mock. See investigation report:
    dev/2025/11/20/token-blacklist-investigation-results.md

    WHY THIS EXISTS:
    Issue #281: TokenBlacklist.is_blacklisted() gets async context manager from
    overridden db.get_session() in tests, causing '_AsyncGeneratorContextManager'
    has no attribute 'execute' errors in unit tests that don't properly configure
    database session mocks.

    WHAT IT DOES:
    - Automatically mocks is_blacklisted() to return False for unit tests
    - Allows unit tests to run without complex database session setup
    - Does NOT affect integration tests (they bypass this mock)

    WHEN IT APPLIES:
    - Unit tests (no @pytest.mark.integration marker)
    - Tests that indirectly call TokenBlacklist through JWT validation

    WHEN IT DOESN'T APPLY:
    - Integration tests (marked with @pytest.mark.integration)
    - Tests in tests/unit/services/auth/ (all use integration marker)

    TO DISABLE FOR INVESTIGATION:
    Change autouse=True to autouse=False and run your tests. Remember to re-enable
    after investigation to maintain unit test stability.

    Related Issues: #281 (original issue), #292 (integration test behavior)
    Investigation: piper-morgan-otf (SLACK-SPATIAL Phase 1.2)
    """
    from unittest.mock import AsyncMock, patch

    # Skip mock for integration and performance tests - they use real database/Redis
    if "integration" in request.keywords or "performance" in request.keywords:
        yield
        return

    # Import the module first to ensure it exists before patching
    # This avoids "module has no attribute" errors during patch()
    try:
        from services.auth import token_blacklist  # noqa: F401
    except ImportError:
        # If module doesn't exist, skip the mock
        yield
        return

    # Patch the service class at its module definition location
    with patch(
        "services.auth.token_blacklist.TokenBlacklist.is_blacklisted",
        new=AsyncMock(return_value=False),
    ):
        yield


@pytest.fixture
def mock_async_session():
    """Provide a mock async session for tests that need it"""
    return AsyncMock()


class _PermissiveFakeRedis:
    """A fake Redis client that always lets requests through cleanly.

    Supports exactly the commands UsageCapMiddleware (ADR-076) uses. Reads
    always report "nothing counted yet" so no test unexpectedly hits the
    rate limit or concurrency cap; writes are no-ops. This is deliberately
    permissive, not a behavioral simulation — tests that need to exercise
    the middleware's actual rate-limit/concurrency-cap/fail-closed logic
    use their own precise fake (see test_usage_cap_middleware_1370.py),
    which patches the same target and takes precedence during those tests.
    """

    async def incr(self, key):
        return 1

    async def expire(self, key, seconds):
        return True

    async def ttl(self, key):
        return -1

    # Issue 2646: the sign-in limit reads and clears a count. Permissive, like the rest.
    async def get(self, key):
        return None

    async def delete(self, *keys):
        return 0

    async def zadd(self, key, mapping):
        return len(mapping)

    async def zscore(self, key, member):
        return None

    async def zcard(self, key):
        return 0

    async def zremrangebyscore(self, key, min_score, max_score):
        return 0

    async def close(self):
        pass


@pytest.fixture(autouse=True)
def mock_usage_cap_redis(request):
    """
    Auto-mock Redis for UsageCapMiddleware (ADR-076) so unit/route tests that
    exercise the real FastAPI app (`from web.app import app` + `TestClient`)
    don't fail with 503s when no local Redis is running.

    Investigation (2026-07-06, ADR-076 build): confirmed no Redis service is
    provisioned in this repo's gating CI (`ci.yml` runs bare `pytest tests/`
    with no `services:` block — only pm034-llm/e2e-aaxt workflows provision
    Redis) and none is running in a plain local dev shell without
    `docker compose up -d`. UsageCapMiddleware fails closed (ADR-076 D4) when
    Redis is unavailable, meaning EVERY request through the real app — not
    just usage-cap-specific tests — would get a 503 instead of its expected
    response. Confirmed by running tests/auth/test_auth_endpoints.py before
    this fixture existed: test_login_success failed with
    {"error":"capacity_check_unavailable",...} instead of 200.

    Same shape as mock_token_blacklist above: skip for integration/performance
    tests (they should exercise real infra deliberately), patch for everything
    else. The patch target (`RedisFactory.redis_scope`, a classmethod) is the
    same object regardless of which module's import path names it, so this
    also covers other code that happens to call it during the same test —
    intentional, not a side effect to guard against.

    TO DISABLE FOR INVESTIGATION: add your test's ID to a `-k not` filter, or
    temporarily change autouse=True to autouse=False.
    """
    if "integration" in request.keywords or "performance" in request.keywords:
        yield
        return

    from contextlib import asynccontextmanager

    # Import the module first to ensure it exists before patching (same
    # discipline as mock_token_blacklist above) — mock.patch's dotted-string
    # target resolution needs `services.cache` to already be an attribute of
    # `services`, which isn't guaranteed for every test file's import chain
    # (found via tests/integration/test_route_prefixes_1075.py: "AttributeError:
    # module 'services' has no attribute 'cache'" when nothing else in that
    # file's imports had pulled in services.cache.redis_factory first).
    try:
        from services.cache import redis_factory  # noqa: F401
    except ImportError:
        yield
        return

    fake = _PermissiveFakeRedis()

    @asynccontextmanager
    async def _scope():
        yield fake

    with patch(
        "services.cache.redis_factory.RedisFactory.redis_scope",
        side_effect=_scope,
    ):
        yield


# GREAT-5 Phase 1.5: IntentService test fixtures
# Updated in #212 Phase 0 to add ServiceRegistry initialization (required after #217 refactoring)
@pytest.fixture
async def intent_service():
    """
    Provide properly initialized IntentService for testing.

    This fixture ensures IntentService is available with all required dependencies:
    - ServiceRegistry with LLM service (#217 refactoring requirement)
    - Intent classifier
    - Conversation handler

    Created in GREAT-5 Phase 1.5 to fix initialization issues revealed by
    stricter test assertions in Phase 1.
    Updated in #212 Phase 0 for #217 ServiceRegistry pattern.
    """
    import sys

    from services.container import ServiceContainer
    from services.container.service_registry import ServiceRegistry
    from services.conversation.conversation_handler import ConversationHandler
    from services.domain.llm_domain_service import LLMDomainService
    from services.intent.intent_service import IntentService
    from services.intent_service import classifier

    print("[FIXTURE DEBUG] Starting fixture setup", file=sys.stderr)

    # Initialize ServiceRegistry with LLM domain service (Phase 1.6: Updated to use container pattern)
    llm_domain_service = LLMDomainService()
    await llm_domain_service.initialize()  # Must initialize before use

    # Get container instance and access internal registry for test setup
    container = ServiceContainer()
    print(
        f"[FIXTURE DEBUG] Before register. Registry: {list(container._registry._services.keys())}",
        file=sys.stderr,
    )
    container._registry.register("llm", llm_domain_service)
    container._initialized = True  # Mark as initialized for tests
    print(
        f"[FIXTURE DEBUG] After register. Registry: {list(container._registry._services.keys())}",
        file=sys.stderr,
    )

    # Initialize IntentService with test configuration.
    # #1842: construct the classifier WITH the llm_service (#322's own
    # deprecation note) instead of passing the module-level singleton and
    # relying on its ServiceContainer() fallback — post-#322 that fallback
    # creates a FRESH, uninitialized container (not the one this fixture
    # just initialized), so every keyed-lane llm call died with
    # ContainerNotInitializedError while keyless CI never saw it (llm-marked
    # ⇒ skipped): the "red nobody sees" shape.
    from services.intent_service.classifier import IntentClassifier

    service = IntentService(
        intent_classifier=IntentClassifier(llm_service=llm_domain_service),
        conversation_handler=ConversationHandler(),
    )

    yield service

    # Cleanup: Reset classifier's cached LLM and ServiceContainer (Phase 1.6)
    # The classifier singleton caches the LLM reference, which becomes stale
    # when we clear the container. Must reset it for next test.
    classifier._llm = None
    ServiceContainer.reset()


@pytest_asyncio.fixture
async def initialized_container():
    """
    Initialize ServiceContainer with LLM service for tests that need container setup.

    This fixture provides a minimal container initialization for tests that directly
    instantiate IntentClassifier without going through IntentService. (LLMIntentClassifier
    was deleted 2026-08-02, #1432 — orphaned PM-034 stack.)

    Created to fix piper-morgan-8oz and piper-morgan-ss0 (container initialization bugs).

    Usage:
        @pytest.mark.asyncio
        async def test_classifier(initialized_container):
            classifier = IntentClassifier()  # Now works - container is initialized
            intent = await classifier.classify("message")
    """
    from services.container import ServiceContainer
    from services.domain.llm_domain_service import LLMDomainService

    # Initialize LLM domain service
    llm_domain_service = LLMDomainService()
    await llm_domain_service.initialize()

    # Get container instance and register LLM service
    container = ServiceContainer()
    container._registry.register("llm", llm_domain_service)
    container._initialized = True

    yield container

    # Cleanup: Reset container for next test
    ServiceContainer.reset()


@pytest.fixture
def client_with_intent():
    """
    FastAPI TestClient with IntentService properly initialized in app.state.

    This ensures tests using the web API have access to a working IntentService,
    preventing "IntentService not available - initialization failed" errors.

    Created in GREAT-5 Phase 1.5.
    """
    from fastapi.testclient import TestClient

    from services.conversation.conversation_handler import ConversationHandler
    from services.intent.intent_service import IntentService
    from services.intent_service import classifier
    from web.app import app

    # Ensure IntentService is initialized in app.state
    if not hasattr(app.state, "intent_service") or app.state.intent_service is None:
        app.state.intent_service = IntentService(
            intent_classifier=classifier,
            conversation_handler=ConversationHandler(),
        )

    # #2210: templates are set only by the lifespan's startup phase (web/startup.py,
    # "Phase 4: Web Components"), and this client never enters the lifespan. In a whole
    # suite some earlier test enters it on the shared app and later tests inherit the
    # templates by order; alone, a template route answered 500 "Jinja2Templates not
    # initialized in app state". Set them here the way startup does, so the fixture does
    # not depend on test order.
    if getattr(app.state, "templates", None) is None:
        from pathlib import Path

        from fastapi.templating import Jinja2Templates

        templates = Jinja2Templates(
            directory=str(Path(__file__).resolve().parent.parent / "templates")
        )
        templates.env.globals["asset_v"] = "dev"
        app.state.templates = templates

    client = TestClient(app)
    return client


@pytest_asyncio.fixture(scope="function")
async def db_engine():
    """
    Create fresh async database engine per test.

    Using function scope ensures each test gets a new engine in a fresh event loop,
    avoiding "Future attached to different loop" errors when tests run together.

    Issue #281: Fix async test isolation
    """
    from services.database.connection import db

    # Initialize global db connection if not already done
    if not db._initialized:
        await db.initialize()

    # Build database URL (same as db.initialize() does)
    db_url = db._build_database_url()

    # Create fresh engine for this test
    engine = create_async_engine(
        db_url,
        echo=False,  # Reduce log noise in tests
        pool_pre_ping=True,  # Verify connections are alive
        pool_recycle=3600,
    )

    yield engine

    # Proper cleanup: dispose engine and its connection pool
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_engine):
    """
    Create fresh async database session per test.

    Each test gets a new session from a new engine, ensuring proper event loop isolation.
    The session is automatically cleaned up by the context manager.

    Issue #281: Fix async test isolation
    """
    # Create fresh sessionmaker for this test
    async_session_factory = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,  # Allow access to objects after commit
    )

    # Create session and yield it
    async with async_session_factory() as session:
        yield session
        # Session cleanup happens automatically via context manager


# ============================================================================
# State Transition Testing Fixtures (Issue #485)
# ============================================================================
# These fixtures support testing state transitions like fresh-install flows,
# catching temporal/ordering bugs that steady-state tests miss.


@pytest_asyncio.fixture(scope="function")
async def fresh_database(db_session):
    """
    Provides a database with schema but NO user data.
    Use for testing fresh-install flows where no users exist yet.

    Unlike other fixtures, this does NOT create test users.
    This catches temporal bugs where operations assume users exist.

    Issue #485: Created to test setup wizard FK violation bug
    """
    from sqlalchemy import text

    # Clear all user-related data to simulate fresh install
    # Order matters due to FK constraints - clear child tables first.
    # #1452: the original 4-table list predated half the schema (the bare
    # users delete FK-failed on personalization_contexts in CI). Full child
    # set, information_schema-derived — same order as delete_test_user_fully.
    for _tbl_stmt in (
        "DELETE FROM conversation_turns",
        "DELETE FROM conversations",
        "DELETE FROM session_activity",
        "DELETE FROM token_blacklist",
        "DELETE FROM password_reset_tokens",
        "DELETE FROM user_api_keys",
        "DELETE FROM audit_logs",
        "DELETE FROM learned_patterns",
        "DELETE FROM learning_settings",
        "DELETE FROM user_trust_profiles",
        "DELETE FROM user_grants",
        "DELETE FROM account_spend_split",
        "DELETE FROM account_spend",
        "DELETE FROM people",
        "DELETE FROM personalization_contexts",
        "DELETE FROM feedback",
        "DELETE FROM invite_tokens",
        # Issue 2813: a document's record links to its upload or saved output with
        # RESTRICT, so the records go first.
        "DELETE FROM documents",
        "DELETE FROM uploaded_files",
        "DELETE FROM knowledge_edges",
        "DELETE FROM knowledge_nodes",
        "DELETE FROM list_items",
        "DELETE FROM list_memberships",
        "WITH del AS (DELETE FROM todo_items RETURNING id) DELETE FROM items WHERE id IN (SELECT id FROM del)",
        # #2254: base items (item_type = 'item') have no owner column and were never
        # deleted here, so the lists delete below left them dangling before s2014items
        # (540 rows on the shared dev DB) and, at head, fails outright: the FK's
        # SET NULL trips ck_items_base_item_has_list, the statement is rolled back
        # below, and lists and users stay behind. Items go before lists.
        "DELETE FROM items",
        "DELETE FROM lists",
        "DELETE FROM project_integrations",
        # 2026-11-13: the project-to-repository links (#866) reference both tables
        # with no cascade and were never deleted here. With one link row present the
        # repositories delete fails, is rolled back, and the users delete fails after
        # it on repositories' FK, so a user row survives a "fresh" database.
        "DELETE FROM project_repository_links",
        "DELETE FROM repositories",
        "DELETE FROM projects",
        "DELETE FROM slack_link_attempts",
        "DELETE FROM slack_link_codes",
        "DELETE FROM slack_identities",
        "DELETE FROM connector_bindings",
        "DELETE FROM connector_configs",
        # MCP OAuth/AS tables (#1462 migrations n1462mcpt + o1462oaut): user_id
        # UUID FK to users, ON DELETE CASCADE.
        "DELETE FROM mcp_access_tokens",
        "DELETE FROM mcp_oauth_codes",
        "DELETE FROM mcp_oauth_refresh_tokens",
        "DELETE FROM users",
    ):
        # Commit PER STATEMENT and roll back on failure, the #1621 shape that
        # delete_test_user_fully already uses: one failed statement (a table
        # absent in this schema build, e.g. a dev DB behind the MCP
        # migrations) aborts the asyncpg transaction, and with a bare `pass`
        # every later DELETE — users included — silently did nothing.
        try:
            await db_session.execute(text(_tbl_stmt))
            await db_session.commit()
        except Exception:
            await db_session.rollback()
    await db_session.commit()

    yield db_session


class TransitionState:
    """
    Helper for testing state transitions.
    Tracks before/after state for assertions about database changes.

    Usage:
        async def test_something(fresh_database, transition_state):
            await transition_state.capture_before(fresh_database)
            # ... do some operations ...
            await transition_state.capture_after(fresh_database)
            transition_state.assert_no_new_records('user_api_keys')

    Issue #485: Created for state transition testing
    """

    def __init__(self):
        self.before_counts = {}
        self.after_counts = {}

    async def capture_before(self, session):
        """Capture table row counts before the operation under test."""
        self.before_counts = await self._get_counts(session)

    async def capture_after(self, session):
        """Capture table row counts after the operation under test."""
        self.after_counts = await self._get_counts(session)

    async def _get_counts(self, session):
        """Get row counts for key tables."""
        from sqlalchemy import text

        counts = {}
        tables = ["users", "user_api_keys", "audit_logs", "learned_patterns"]
        for table in tables:
            result = await session.execute(text(f"SELECT COUNT(*) FROM {table}"))
            counts[table] = result.scalar()
        return counts

    def assert_no_new_records(self, *tables):
        """Assert that no new records were created in the specified tables."""
        for table in tables:
            before = self.before_counts.get(table, 0)
            after = self.after_counts.get(table, 0)
            assert before == after, (
                f"Unexpected records created in {table}: " f"before={before}, after={after}"
            )

    def assert_new_records(self, table, count=1):
        """Assert that exactly N new records were created in the table."""
        before = self.before_counts.get(table, 0)
        after = self.after_counts.get(table, 0)
        actual_new = after - before
        assert actual_new == count, (
            f"Expected {count} new record(s) in {table}, "
            f"got {actual_new} (before={before}, after={after})"
        )


@pytest.fixture
def transition_state():
    """
    Provide a TransitionState helper for tests.

    Issue #485: Created for state transition testing
    """
    return TransitionState()


# ---------------------------------------------------------------------------
# #1452 root cure for the poisoned-pool pathology: the app's global
# AsyncSessionFactory keeps a shared engine whose pool accumulates loop-bound
# connections across a full sweep; any later fixture/route/service borrowing
# from it hits `asyncpg: another operation is in progress` (or cross-loop
# futures). Three per-file cures showed the pattern (fresh-engine fixtures,
# NullPool scope patches); this is the systemic version: every test sees a
# session_scope backed by a NullPool engine — no pooled connections exist, so
# nothing can carry a stale loop binding. Semantics mirror the real
# session_scope contract EXACTLY (#1193: commit on clean exit, rollback on
# exception, close always). session_scope_fresh is untouched (already
# per-loop-fresh). Tests that monkeypatch session_scope themselves layer on
# top harmlessly. LIVE code is unaffected — this is test-scope only.
# ---------------------------------------------------------------------------
from contextlib import asynccontextmanager as _1452_acm

from sqlalchemy.pool import NullPool as _1452_NullPool


def _1452_db_url() -> str:
    user = os.getenv("POSTGRES_USER", "piper")
    pw = os.getenv("POSTGRES_PASSWORD", "dev_changeme_in_production")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5433")
    db = os.getenv("POSTGRES_DB", "piper_morgan")
    return f"postgresql+asyncpg://{user}:{pw}@{host}:{port}/{db}"


@pytest.fixture(scope="session")
def _1452_nullpool_engine():
    engine = create_async_engine(_1452_db_url(), poolclass=_1452_NullPool)
    yield engine


@pytest_asyncio.fixture(autouse=True)
async def _1452_session_scope_nullpool(_1452_nullpool_engine, monkeypatch):
    from services.database.session_factory import AsyncSessionFactory as _ASF

    maker = async_sessionmaker(_1452_nullpool_engine, class_=AsyncSession, expire_on_commit=False)

    @_1452_acm
    async def _scope():
        session = maker()
        try:
            yield session
            await session.commit()
        except Exception:
            try:
                await session.rollback()
            except Exception:
                pass
            raise
        finally:
            try:
                await session.close()
            except Exception:
                pass

    # Issue 2582 step 2: ``session_scope_no_autocommit()`` is the same session on the same per-test engine,
    # without the commit, so a call site moved onto it behaves in tests as it does served.
    @_1452_acm
    async def _read_scope():
        session = maker()
        try:
            yield session
        except Exception:
            try:
                await session.rollback()
            except Exception:
                pass
            raise
        finally:
            try:
                await session.close()
            except Exception:
                pass

    monkeypatch.setattr(_ASF, "session_scope", staticmethod(_scope))
    monkeypatch.setattr(_ASF, "session_scope_no_autocommit", staticmethod(_read_scope))
    yield


# ---------------------------------------------------------------------------
# Issue 2582 step 1: no test leaves the global engine behind for the next one.
# Before the test, an engine whose loop is gone is forgotten. After it, an engine
# the test built on its own loop is closed there. The rule and its reasons are in
# tests/utils/global_engine.py; a test that never touched ``db`` pays one read.
# ---------------------------------------------------------------------------
@pytest_asyncio.fixture(autouse=True)
async def _2582_no_leftover_global_engine():
    from tests.utils.global_engine import close_or_forget_global_engine

    await close_or_forget_global_engine()
    yield
    await close_or_forget_global_engine()


# ---------------------------------------------------------------------------
# #1452: THE one test-user cascade delete. 26 FK references from 24 tables
# point at users (information_schema-derived 2026-07-21); per-site cleanup
# lists drift every time a table lands (personalization_contexts bit three
# helper files + both e2e conftests in one week). Order matters: grandchild →
# child → users. On a new FK violation here, re-derive the list (query in the
# #1452 thread) and extend THIS function only.
# ---------------------------------------------------------------------------
# #1747/#1809 (2026-09-19): a syntactically-valid-shaped but FAKE key. Post-#1809 every
# provider leg refuses an unbound spend, so tests whose principal holds no stored key are
# (correctly) refused at /intent's gate before reaching the deterministic paths they
# actually test. Tests exercising NON-SPENDING paths bind this via the documented
# X-User-Api-Key header rung (the first rung of resolve_request_api_key — real product
# path, not a test backdoor). If a test's path unexpectedly makes a live LLM call, this
# key 401s loudly instead of silently spending anything — which is itself the #1821
# key-independence property. Tests that assert the keyless REFUSAL must NOT send it.
from tests.utils.made_up_credentials import joined as _joined_2397  # noqa: E402

E2E_FAKE_BYOC_KEY = _joined_2397("sk", "-ant-", "e2e-fake-never-live-1747")


async def delete_test_user_fully(session, user_id: str) -> None:
    from sqlalchemy import text as _text

    uid = {"u": str(user_id)}
    for stmt in (
        "DELETE FROM conversation_turns WHERE conversation_id IN (SELECT id FROM conversations WHERE user_id = :u)",
        "DELETE FROM conversations WHERE user_id = :u",
        # #1621: session_activity.owner_id is VARCHAR in the real DB (the model
        # declares UUID — #1603-class model/DB drift). The old CAST(:u AS uuid)
        # comparison raised "operator does not exist: character varying = uuid",
        # which ABORTED the transaction — and with per-statement exceptions
        # swallowed below, every later statement (including the final users
        # delete) silently no-oped. ::text on the COLUMN side works for either
        # column type, so this survives the #1252-P7 uuid cutover too.
        "DELETE FROM session_activity WHERE owner_id::text = :u",
        # #1629 audit: four varchar-keyed, FK-less tables were absent from this
        # cascade entirely — rows there outlive their user silently (138
        # orphaned standup_conversations found from ~69 past test users, dev DB
        # 2026-08-15). ::text-on-column form throughout, same cutover-safety
        # rationale as session_activity above.
        "DELETE FROM standup_conversations WHERE user_id::text = :u OR owner_id::text = :u",
        "DELETE FROM conversational_memory_entries WHERE user_id::text = :u OR owner_id::text = :u",
        "DELETE FROM insights WHERE user_id::text = :u OR owner_id::text = :u",
        # Issue 2813: a document's record links to its upload or saved output with
        # RESTRICT, so the person's records go before both.
        "DELETE FROM documents WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM artifacts WHERE owner_id::text = :u",
        "DELETE FROM token_blacklist WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM password_reset_tokens WHERE user_id = :u",
        "DELETE FROM user_api_keys WHERE user_id = :u",
        "DELETE FROM audit_logs WHERE user_id = :u",
        "DELETE FROM learned_patterns WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM learning_settings WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM user_trust_profiles WHERE user_id = :u",
        "DELETE FROM user_grants WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM account_spend_split WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM account_spend WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM people WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM personalization_contexts WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM feedback WHERE user_id = CAST(:u AS uuid) OR owner_id = CAST(:u AS uuid)",
        # slack_link_attempts: no user FK (rate-limit ledger keyed by Slack ids) — blanket-cleared in fresh_database only
        "DELETE FROM slack_link_codes WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM slack_identities WHERE owner_id = CAST(:u AS uuid)",
        "UPDATE invite_tokens SET used_by_user_id = NULL WHERE used_by_user_id = :u",
        "DELETE FROM uploaded_files WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM knowledge_edges WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM knowledge_nodes WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM list_items WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM list_memberships WHERE owner_id = CAST(:u AS uuid)",
        "WITH del AS (DELETE FROM todo_items WHERE owner_id = CAST(:u AS uuid) RETURNING id) "
        "DELETE FROM items WHERE id IN (SELECT id FROM del)",
        # #2254: the user's base items go before the user's lists (see fresh_database).
        "DELETE FROM items WHERE list_id IN (SELECT id FROM lists WHERE owner_id = CAST(:u AS uuid))",
        "DELETE FROM lists WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM project_integrations WHERE owner_id = CAST(:u AS uuid)",
        # 2026-11-13: the user's project-to-repository links go first (see fresh_database).
        "DELETE FROM project_repository_links WHERE repository_id IN "
        "(SELECT id FROM repositories WHERE owner_id = CAST(:u AS uuid)) "
        "OR project_id IN (SELECT id FROM projects WHERE owner_id = :u)",
        "DELETE FROM repositories WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM projects WHERE owner_id = :u",
        "DELETE FROM connector_bindings WHERE owner_id = CAST(:u AS uuid)",
        "DELETE FROM connector_configs WHERE owner_id = CAST(:u AS uuid)",
        # MCP OAuth/AS tables (#1462): user_id UUID FK to users (CASCADE).
        "DELETE FROM mcp_access_tokens WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM mcp_oauth_codes WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM mcp_oauth_refresh_tokens WHERE user_id = CAST(:u AS uuid)",
        "DELETE FROM users WHERE id = :u",
    ):
        try:
            await session.execute(_text(stmt), uid)
            # #1621: commit PER STATEMENT. One failed statement aborts the
            # asyncpg transaction; under the old single-commit shape that
            # poisoned every subsequent statement (all swallowed below), so a
            # single type-cast miss silently skipped the ENTIRE rest of the
            # cascade — users included. Found live 2026-08-15 by the #1621
            # count-verified cleanup on its first run.
            await session.commit()
        except Exception:
            # a table absent in this schema build or a type-cast miss must not
            # strand the rest of the cascade (rollback clears the aborted-txn
            # state so the next statement actually runs); callers who need
            # PROOF of cleanup must count afterward — tests/live/conftest.py
            # does exactly that
            await session.rollback()


@pytest.fixture(autouse=True)
def _2327_no_floored_action_counter_writes(request, monkeypatch):
    """#2327: tests must not write to the floored-action counter.

    Every chat turn that reaches a floor fallthrough site with an action name outside
    the vocabulary calls ``floored_action_audit.note_floored_action``, which upserts a
    row. Hundreds of tests drive those sites with made-up names ("unknown", "test",
    "analyze_vibes_unrailed"), so on the first whole-tree run with the audit in place
    they wrote 15 rows of test names into the shared developer database
    (2026-11-14). The counter write is replaced by a no-op for every test except the
    counter's own database-layer file, where the write IS the test subject. The
    evidence line and the vocabulary check still run for real."""
    if "test_floored_action_counter_2327" in str(request.node.fspath):
        return
    try:
        from services.intent_service import floored_action_audit
    except Exception:  # an import failure is the subject of other tests, not this fixture
        return

    async def _no_write(name, site):
        return None

    monkeypatch.setattr(floored_action_audit, "_increment", _no_write)


@pytest.fixture(autouse=True)
def _1452_usage_cap_headroom(request, monkeypatch):
    """#1452: the instance-wide concurrency cap (10) is an OPS guard, not
    test-subject behavior — sweep residue in the shared dev Redis fills the
    gauge and 503s unrelated endpoint tests. Patch the limits AND clear the
    gauge key (the middleware may capture values before this runs; the key
    clear is the order-proof leg). EXEMPT the middleware's own test module —
    there the caps ARE the test subject (patching RATE_LIMIT to 100000 made
    'exceeding limit' unreachable and failed its 429 asserts)."""
    if "test_usage_cap_middleware" in str(request.node.fspath):
        return
    try:
        import web.middleware.usage_cap_middleware as _ucm

        monkeypatch.setattr(_ucm, "MAX_CONCURRENT_SESSIONS", 1000)
        monkeypatch.setattr(_ucm, "RATE_LIMIT_PER_MINUTE", 100000)
    except Exception:
        pass
    try:
        import redis as _redis

        # REDIS_URL lets a second suite use its own Redis index (test-db-2.env sets
        # /1), so two suites, and a person's own local run, never delete each
        # other's key. Unset is index 0 on localhost, as before.
        r = _redis.Redis.from_url(
            os.getenv("REDIS_URL", "redis://localhost:6379"), socket_connect_timeout=1
        )
        r.delete("usage_cap:active_sessions")
        r.close()
    except Exception:
        pass


@pytest.fixture(autouse=True)
def _2189_reset_session_slice_offer_state():
    """#2189: the #846 pending offer (and the row 11 push mute) now ride the
    module-level ConversationContext registry, not a per-instance dict. Before
    #2189 every fresh WorkflowOfferService started with an empty store; reset
    exactly those slice fields between tests so that isolation holds and a
    test's fixed session id never inherits another test's armed offer. The
    rest of each context is left alone (its pre-#2189 sharing is unchanged)."""
    yield
    try:
        from services.intent_service.conversation_context import _conversation_contexts
    except Exception:
        return
    for _ctx in list(_conversation_contexts.values()):
        _ctx.pending_offer = None
        _ctx.pending_offer_armed_at = None
        _ctx.pending_offer_id = None
        _ctx.last_consumed_offer_id = None
        _ctx.pending_offer_lapsed = False
        _ctx.push_session_muted_at = None
        # 2459: the last-shown issue slot rides the same registry; a test's fixed
        # session id must not inherit another test's shown issue.
        _ctx.last_shown_issue = None


@pytest.fixture(autouse=True)
def _1680_consequential_audit_stub(request, monkeypatch):
    """#1680: instrumented send/write sites await
    ``audit_logger.log_consequential_action``, which opens its OWN fresh session and
    commits a row. A test that mocks the GitHub/Slack client but not the helper would
    otherwise write real ``audit_logs`` rows into whatever database the run points at.
    Replace the write with a stub that keeps the helper's argument contract (unknown
    site or status still raises ``ValueError``) and returns None. Tests that exercise
    the real write opt out with ``@pytest.mark.consequential_audit_db``; site pin tests
    patch the helper themselves on top of this."""
    if request.node.get_closest_marker("consequential_audit_db"):
        return
    try:
        from services.security import audit_logger as _al
        from services.security.consequential_sites import CONSEQUENTIAL_SITES
    except Exception:  # silent-ok: module absent in a partial tree -> nothing to stub
        return

    async def _stub(self, *, site, status, **_kwargs):
        if site not in CONSEQUENTIAL_SITES:
            raise ValueError(f"#1680: unknown consequential site {site!r}")
        if status not in _al.CONSEQUENTIAL_STATUSES:
            raise ValueError(f"#1680: bad consequential status {status!r}")
        return None

    monkeypatch.setattr(_al.AuditLogger, "log_consequential_action", _stub)


@pytest.fixture(autouse=True)
def _2939_the_not_in_project_note_reads_no_database(monkeypatch):
    """Issue 2939 (Arch's condition 5, mail 01MB77TMV86CMTW33WPXSPQRQA): a plain to-do
    create now reads the person's active projects after its row is saved, to decide
    whether to add the not-in-a-project sentence. Left alone, every create test that
    does not replace the project read would reach a database through it.

    This keeps that one read off a database: while ``todo_project_attach._active_projects``
    is the real function, the note's read returns no projects. A test that replaces
    ``_active_projects`` (a table of projects, a recorder, a raising mock) is honoured,
    because the note then reads through whatever the test put there. Nothing else in the
    module is touched, and a test that wants the real read can set
    ``_projects_for_note`` back itself."""
    try:
        from services.intent_service import todo_project_attach as attach
    except Exception:
        return
    real_read = attach._active_projects

    async def _note_read(user_id):
        current = attach._active_projects
        if current is real_read:
            return []
        return await current(user_id)

    monkeypatch.setattr(attach, "_projects_for_note", _note_read)
