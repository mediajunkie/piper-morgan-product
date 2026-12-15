---
title: Environment Variables Reference
status: reference doc — Docs-maintained; not one of the six living core docs
owner: Documentation Management (Docs)
last_updated: 2026-09-23
last_verified: 2026-09-23
valid_from: 2026-09-23
---

# Environment Variables Reference

**Last Updated**: September 23, 2026

This document lists the environment variables most relevant to configuring, running, and
debugging Piper Morgan day to day. It is **not** an exhaustive enumeration of every variable
read anywhere in the codebase — see "Coverage note" near the bottom for the denominator and how
to regenerate the full list yourself.

**Verified against live code 2026-09-23** (#1846): every entry below was checked against an
actual `os.environ`/`os.getenv` read (or, where noted, a `feature_flags.py`-style indirection)
as of that date, not carried forward from the previous version of this doc.

---

## Ethics & Safety

### `ENABLE_ETHICS_ENFORCEMENT`

**Purpose**: Enable/disable ethics boundary enforcement

**Type**: Boolean (string "true" or "false")

**Default**: `false` (disabled for gradual rollout)

**Added**: October 18, 2025 (Issue #197)

**Verified**: `services/intent/intent_service.py:2107` — `os.getenv("ENABLE_ETHICS_ENFORCEMENT", "false").lower() == "true"`. Default and read site unchanged since the doc's last real touch.

**Usage**:

```bash
# Enable ethics enforcement
export ENABLE_ETHICS_ENFORCEMENT=true

# Disable ethics enforcement (default)
export ENABLE_ETHICS_ENFORCEMENT=false
```

**Behavior**:

- **`true`**: All requests through IntentService are checked for ethics violations
  - Harassment content blocked (HTTP 422)
  - Professional boundary violations blocked (HTTP 422)
  - Inappropriate content blocked (HTTP 422)
  - Complete audit trail logged
- **`false`**: Ethics checks skipped, all requests processed normally

**Documentation**: `docs/internal/architecture/current/ethics-architecture.md` (file confirmed present)

**Testing**:

```bash
# Test with ethics enabled
ENABLE_ETHICS_ENFORCEMENT=true python dev/2025/10/18/test-ethics-integration.py

# Test with ethics disabled
ENABLE_ETHICS_ENFORCEMENT=false python dev/2025/10/18/test-ethics-integration.py
```

*(Both test files confirmed present at this path as of 2026-09-23.)*

---

### `ENABLE_KNOWLEDGE_GRAPH`

**Purpose**: Enable/disable Knowledge Graph context enhancement

**Type**: Boolean (string "true" or "false")

**Default**: `false` (disabled for gradual rollout)

**Added**: October 18, 2025 (Issue #99 - CORE-KNOW)

**Verified**: `services/intent/intent_service.py:2177` — `os.getenv("ENABLE_KNOWLEDGE_GRAPH", "false").lower() == "true"`. Default and read site unchanged.

**Usage**:

```bash
# Enable Knowledge Graph enhancement
export ENABLE_KNOWLEDGE_GRAPH=true

# Disable Knowledge Graph enhancement (default)
export ENABLE_KNOWLEDGE_GRAPH=false
```

**Behavior**:

- **`true`**: All requests through IntentService are enhanced with Knowledge Graph context
- **`false`**: Knowledge Graph queries skipped, standard processing continues

**Testing**:

```bash
# Test with Knowledge Graph enabled
ENABLE_KNOWLEDGE_GRAPH=true python dev/2025/10/18/test-knowledge-graph-integration.py

# Test with Knowledge Graph disabled
ENABLE_KNOWLEDGE_GRAPH=false python dev/2025/10/18/test-knowledge-graph-integration.py
```

---

## Integration Configuration

**Restructured 2026-09-23** — the previous version of this section documented a pre-MCP,
uniform direct-credential model for Slack/Notion/Google Calendar. That model is no longer
accurate for all three, and it was never uniform: per `docs/internal/architecture/CONNECTORS.md`
(the living core doc that is now the canonical source of per-connector transport/grant/scope
truth — check it directly for anything not covered here), only **GitHub** actually runs over
real MCP. Calendar and Notion use adapter classes that are named as if they were MCP but are
not; Slack's chat-answering adapter is dead code, though its credentials remain live for a
different purpose. Details per connector below.

### GitHub — real MCP

**Transport**: Real MCP — calls go through the MCP SDK over streamable-HTTP to a deployed
`ghcr.io/github/github-mcp-server` sidecar (ADR-070 + Amendment A). This is the one connector
where "MCP" in the doc/code is not aspirational.

#### `GITHUB_TOKEN`

**Purpose**: GitHub personal access token
**Type**: String (starts with `ghp_` or `github_pat_`)
**Required**: Yes (for GitHub integration)
**Permissions**: repo, read:org, workflow
**Alias**: `GH_TOKEN` is accepted as a fallback in several read sites (e.g. `services/config/github_config.py:73`, `services/infrastructure/github_repo_validator.py:42`) — `GITHUB_TOKEN` takes precedence when both are set.
**Example**: `ghp_YOUR_GITHUB_TOKEN_HERE`

#### `GITHUB_MCP_SERVER_URL`

**Purpose**: URL of the GitHub MCP sidecar the backend talks to. Previously undocumented — added
2026-09-23.
**Type**: String (URL)
**Default**: `http://localhost:9100/mcp`
**Verified**: `services/mcp/consumer/github_oauth_handler.py:37`; also the target key in `services/connectors/server_ref_resolver.py:35`.

---

### Google Calendar — direct SDK, not MCP (deliberately)

**Transport**: Google API SDK direct — CONNECTORS.md calls this an "honest shim": the MCP stub's
`_server_params_for` deliberately raises `NotImplementedError` (#1220, open, not urgent). Do not
assume a `*MCP*`-sounding class name here means MCP transport.

#### `GOOGLE_CALENDAR_ID`

**Purpose**: Google Calendar ID
**Type**: String (email format, or `primary`)
**Required**: No — **corrected 2026-09-23** (previous doc said "Yes"). Falls back to the
user's PIPER.user.md `calendar_id`, then to the literal string `"primary"`.
**Verified**: `services/integrations/calendar/config_service.py:196`
**Example**: `your-calendar@group.calendar.google.com`

#### `GOOGLE_CALENDAR_TIMEOUT`

**Purpose**: Google Calendar API timeout
**Type**: Integer (seconds)
**Default**: `30`
**Verified**: `services/integrations/calendar/config_service.py:199`

#### Other real Calendar variables (previously undocumented, added 2026-09-23)

All read in `services/integrations/calendar/config_service.py`, same env-var-overrides-PIPER.user.md-overrides-default priority order as the two above:

- `GOOGLE_CLIENT_SECRETS_FILE` — path to the OAuth client secrets file; default `credentials.json`
- `GOOGLE_TOKEN_FILE` — OAuth token cache path; default `token_{user_id}.json` (user-scoped since #734)
- `GOOGLE_CALENDAR_SCOPES` — comma-separated OAuth scopes; default `https://www.googleapis.com/auth/calendar.readonly`
- `GOOGLE_CALENDAR_CIRCUIT_TIMEOUT` — circuit-breaker timeout in seconds; default `300`
- `GOOGLE_CALENDAR_ERROR_THRESHOLD` — circuit-breaker error count threshold; default `5`
- `GOOGLE_CALENDAR_CREDENTIALS` — separately read as a coarse "is Calendar configured at all" signal in `services/integrations/integration_status_service.py:168` (alongside `MCP_ENABLED`); it is not the credentials-file path itself (that's `GOOGLE_CLIENT_SECRETS_FILE` above) — don't conflate the two when debugging a "not configured" status.

---

### Notion — REST, not MCP (naming debt)

**Transport**: `notion_client` REST — CONNECTORS.md flags the adapter class as **misleadingly
named** `NotionMCPAdapter` even though it is not MCP transport; this is tracked as naming debt to
fix when the class is next touched, not a transport claim to trust from the name.

#### `NOTION_API_KEY`

**Purpose**: Notion integration token
**Type**: String (starts with `secret_`)
**Required**: Yes (for Notion integration)
**Resolution order (local, single-tenant) — corrected 2026-09-23**: env var → PIPER.user.md
`authentication.api_key` → the user's own key (`services/integrations/notion/config_service.py`,
Issue #579/#734; the user-store fallback via `UserAPIKeyService` since #2238).
Note this is the **opposite precedence from LLM provider keys** (which check keychain before
env var — see LLM Provider Configuration below): for Notion, an env var wins over a
keychain-stored key **locally**.
**On a hosted deployment (#2238, 2026-11-01) this variable is NOT read for the key.** The user's
own key is the only source (`is_hosted_deployment()`, `services/infrastructure/deployment.py`):
a global key would override every user's own key and a keyless user would read the global
workspace (#1442's N1/C1). A keyless user is "not connected"; there is no env or file fallback.
The user's key is read the way `save_notion_key` wrote it, through
`UserAPIKeyService.retrieve_user_key` (the encrypted `user_api_keys` row, then the keychain),
so the status surface and chat read the same thing.
**Example**: `secret_YOUR_NOTION_API_KEY_HERE`

#### `NOTION_WORKSPACE_ID`

**Purpose**: Notion workspace/page ID
**Type**: String (UUID format)
**Required**: No, default `""`
**Example**: `12345678-1234-1234-1234-123456789012`

#### `NOTION_TIMEOUT_SECONDS`

**Purpose**: Notion API request timeout
**Type**: Integer
**Default**: `30`
**Verified**: `services/integrations/notion/config_service.py:206`

#### Other real Notion variables (previously undocumented, added 2026-09-23)

- `NOTION_API_BASE_URL` — default `https://api.notion.com/v1`
- `NOTION_MAX_RETRIES` — default `3`
- `NOTION_RATE_LIMIT_RPM` — default `30`

---

### Slack — chat adapter is dead code; credentials still live for a narrower purpose

**Transport / status — restructured 2026-09-23**: per CONNECTORS.md, the Slack adapter used for
answering chat queries is a keychain-status shim with **zero importers (dead)**. That does *not*
mean the Slack env vars below are dead: socket-mode inbound (receiving Slack messages) still
exists in code and is read by `services/integrations/slack/socket_mode_runner.py`, but it is
**config-gated off by default**. The same credentials are also read by the settings/integration-
status UI (`web/api/routes/settings_integrations.py`, `services/infrastructure/config/config_validator.py`)
independent of whether the chat-answering path is live. Don't assume "the adapter is dead" means
"these vars do nothing."

#### `PIPER_SLACK_INBOUND_ENABLED`

**Purpose**: Gate for Slack socket-mode inbound listening. Previously undocumented — added
2026-09-23.
**Type**: Boolean-ish (`"1"`, `"true"`, `"yes"` = on; anything else, including unset, = off)
**Default**: off (empty string)
**Verified**: `services/integrations/slack/socket_mode_runner.py:224`

#### `SLACK_BOT_TOKEN`

**Purpose**: Slack bot OAuth token
**Type**: String (starts with `xoxb-`)
**Required**: Yes (for socket-mode inbound and integration-status/settings)
**Example**: `xoxb-YOUR-BOT-TOKEN-HERE`

#### `SLACK_APP_TOKEN`

**Purpose**: Slack app-level token
**Type**: String (starts with `xapp-`)
**Required**: Yes (for Socket Mode)
**Example**: `xapp-YOUR-APP-TOKEN-HERE`

#### `SLACK_SIGNING_SECRET`

**Purpose**: Slack request verification secret
**Type**: String
**Required**: Yes (for webhook verification)
**Example**: `YOUR-SIGNING-SECRET-HERE`

#### `SLACK_USER_TOKEN` (previously undocumented, added 2026-09-23)

**Purpose**: User-scope token (`xoxp-`) for Web API methods a bot token cannot call (e.g.
`search.messages`). Persisted as the `slack_user` keychain key after OAuth; empty when the user
hasn't granted user scopes (#1338).
**Type**: String (starts with `xoxp-`)
**Required**: No
**Verified**: `services/integrations/slack/config_service.py:44`

---

## Development & Testing

### `PYTHONPATH`

**Purpose**: Python module search path
**Type**: String (colon-separated paths)
**Required**: Yes (for running tests/scripts)
**Example**: `PYTHONPATH=/Users/xian/Development/piper-morgan`

**Note**: this is a standard Python interpreter mechanism, not something Piper's own code reads via `os.getenv` — it governs import resolution before any app code runs.

**Usage**:

```bash
# Run tests
PYTHONPATH=/Users/xian/Development/piper-morgan pytest tests/

# Run scripts
PYTHONPATH=/Users/xian/Development/piper-morgan python scripts/some_script.py
```

---

## Feature Flags

### Spatial Intelligence

All four verified 2026-09-23 against `services/infrastructure/config/feature_flags.py`. Note:
these vars are read via `FeatureFlags._get_boolean_flag(flag_name, default)`, where `flag_name`
is passed as a parameter — the literal env-var name lives in the method's docstring, not in a
directly-greppable string literal at the call site. A plain grep for `os.getenv("VAR_NAME"...)`
will miss these; check `feature_flags.py`'s docstrings directly.

#### `USE_SPATIAL_SLACK`

**Purpose**: Enable Slack spatial intelligence adapter
**Type**: Boolean
**Default**: `true`

#### `USE_SPATIAL_CALENDAR`

**Purpose**: Enable Calendar spatial intelligence
**Type**: Boolean
**Default**: `true`

#### `USE_SPATIAL_NOTION`

**Purpose**: Enable Notion spatial intelligence
**Type**: Boolean
**Default**: `true`

#### `USE_SPATIAL_GITHUB` (previously undocumented, added 2026-09-23)

**Purpose**: Whether `GitHubIntegrationRouter` uses `GitHubSpatialIntelligence` (8-dimensional
spatial analysis) as primary, vs. falling back to legacy GitHub integration
**Type**: Boolean
**Default**: `true`
**Verified**: `services/infrastructure/config/feature_flags.py` (`should_use_spatial_github`)

A parallel set of `ALLOW_LEGACY_{GITHUB,CALENDAR,NOTION,SLACK}` and
`GITHUB_DEPRECATION_WARNINGS` flags also exist in the same file for the spatial-migration
deprecation window (all default `False` except the deprecation-warnings flag, which defaults
`True`). Not given full entries here — see `feature_flags.py` directly if you need them.

### MCP (Model Context Protocol) — file search, distinct from the connector-MCP question above

**This is a different "MCP" than the GitHub/Calendar/Notion connector-transport question
covered under Integration Configuration** — it's the infrastructure-level MCP file-search
capability, not a connector's transport layer. Don't conflate the two.

#### `ENABLE_MCP_FILE_SEARCH`

**Purpose**: Enable MCP file search functionality
**Type**: Boolean
**Default**: `false`
**Status**: Experimental
**Verified**: `services/infrastructure/config/feature_flags.py` (`is_mcp_content_search_enabled`)

#### `MCP_SERVER_URL` (previously undocumented, added 2026-09-23)

**Purpose**: MCP server endpoint for the file-search capability above (infrastructure-level;
distinct from `GITHUB_MCP_SERVER_URL`, which is the GitHub connector's own MCP sidecar URL)
**Type**: String
**Default**: `stdio://./scripts/mcp_file_server.py`
**Verified**: `services/infrastructure/config/feature_flags.py` (`get_mcp_server_url`)

---

## Authentication

### `JWT_SECRET_KEY`

**Purpose**: Signing secret for all JWTs the app issues (access, refresh, CLI-session, API tokens).
**Type**: String
**Default**: **none — there is no fallback, in any environment** (changed 2026-10-04, R5/#1845-security).
Earlier versions of this app fell back to a hardcoded string
(`"dev-secret-key-change-in-production"`) whenever this was unset, refusing the fallback only when
`PIPER_ENVIRONMENT`/`ENVIRONMENT` read literally `production`. That hardcoded string lived in
public source, so anyone who read the repo could forge a valid session token against any
dev/staging/alpha host running with another env name. The carve-out is gone: `JWTService` now
raises `RuntimeError` at construction whenever `JWT_SECRET_KEY` is unset, regardless of env name.
**Required**: Yes — the server will not start without it (see `web/app.py`'s `AuthMiddleware`
registration, which re-raises rather than booting with no auth if this fails).
**Verified**: `services/auth/jwt_service.py` (`JWTService._get_secret_key`)

**Local dev — generate one yourself, once:**

```bash
export JWT_SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
```

Put it in your own untracked `.env` (see `.env.example`) so you don't have to re-export it every
shell. Any value works for local dev — there is no format check — but treat it as a real secret
(don't commit it, don't reuse your production value locally).

**Tests**: `tests/conftest.py` sets a fixed, obviously-fake value
(`test-only-jwt-secret-not-for-real-use-32chars-min`) via `os.environ.setdefault(...)` before any
test module is imported, so `JWTService()` with no explicit `secret_key` works out of the box
under pytest. A real env override (CI, your shell) still wins over the default. Individual tests
that need to exercise the unset/misconfigured case use `monkeypatch.delenv("JWT_SECRET_KEY")` —
see `tests/auth/test_jwt_service.py`.

**Staging/production**: must be set in the deploy's secrets store (Fly: `fly secrets set
JWT_SECRET_KEY=...`, not committed to `fly.toml`). This script run did not check live Fly secrets
(out of scope — no `fly`/`ssh` access); if the app is reachable and issuing sessions today, the
var is already set there, since the old prod-only guard already required it in literal
`PIPER_ENVIRONMENT=production`.

---

## Server Configuration

**Corrected 2026-09-23** — the previous version of this section documented bare `PORT`/`HOST`
against `python -m uvicorn web.app:app`. Per CLAUDE.md's own Critical Paths, **the entry point is
`main.py`, not `web/app.py`** — and `main.py` reads different, `PIPER_`-prefixed variable names.
Bare `PORT`/`HOST` are not read anywhere in current application code.

### `PIPER_PORT`

**Purpose**: Web server port for `main.py` (the actual entry point)
**Type**: Integer
**Default**: `8001`
**Verified**: `main.py:37`
**Usage**:

```bash
PIPER_PORT=9000 python main.py
```

**Note**: added so a second instance (skunkworks, e2e, demos) can run without colliding with the live dev server (PA request 2026-06-05 / #1145).

### `PIPER_HOST`

**Purpose**: Web server host for `main.py`
**Type**: String
**Default**: `127.0.0.1`
**Verified**: `main.py:38`

### `PIPER_BASE_URL`

**Purpose**: Overridable base URL for health checks and printed/browser URLs on deployed
(off-box) servers, where `localhost` would be silently wrong (#1324)
**Type**: String (URL)
**Default**: `http://localhost:{PIPER_PORT}`
**Verified**: `main.py:41`

### Legacy `PORT`/`HOST`-adjacent variables — `web/app.py` direct-launch path only

`services/configuration/port_configuration_service.py` reads `BACKEND_PORT`, `WEB_PORT`,
`BACKEND_HOST`, `WEB_HOST` (environment-profile-dependent: production/staging/development
defaults differ). These are only exercised if you launch `web/app.py` directly rather than
through `main.py` — a path CLAUDE.md explicitly says is not the current entry point. Documented
here for completeness in case you're debugging an older launch script, not as current guidance.

---

## Database Configuration

**Restructured 2026-09-23** — the previous version of this doc documented only `DATABASE_URL`
with an inaccurate default password. In current code (`services/database/connection.py:58-88`),
the connection string is built from individual `POSTGRES_*` variables by default, and an
explicit `DATABASE_URL` — when set — overrides that entirely (12-factor / Fly-attach path, #1278).
This is also where `POSTGRES_PORT` (cited in CLAUDE.md's own Quick Reference launch command)
actually lives; the previous version of this doc didn't mention it at all.

### `DATABASE_URL`

**Purpose**: PostgreSQL connection string — explicit override, checked first
**Type**: String (URL format)
**Required**: No — if unset, built from the `POSTGRES_*` variables below
**Verified**: `services/database/connection.py:71`, `services/database/session_factory.py:56`
**Example**: `postgresql://user:pass@host:port/database`

### `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_HOST` / `POSTGRES_PORT` / `POSTGRES_DB`

**Purpose**: Component parts used to build the connection string when `DATABASE_URL` is unset
**Defaults**: `piper` / `dev_changeme_in_production` / `localhost` / `5433` / `piper_morgan`
**Verified**: `services/database/connection.py:77-81` — **corrected 2026-09-23**: the previous
doc's example (`postgresql://piper:piper@localhost:5433/piper_morgan`) had the wrong default
password; the actual default is `dev_changeme_in_production` (matches `.env.example`).
**Note**: Piper Morgan uses port `5433` (not standard `5432`) — confirmed still real and
separately read, matching the `POSTGRES_PORT=5433` used in CLAUDE.md's server-restart command.

### `POSTGRES_SSL_MODE` / `POSTGRES_SSL_ROOT_CERT` / `POSTGRES_SSL_CERT` / `POSTGRES_SSL_KEY`

**Purpose**: TLS configuration for the Postgres connection (Issue #229 CORE-USERS-PROD)
**Default**: `POSTGRES_SSL_MODE` defaults to `prefer`; the cert-path vars are unset unless using
`verify-ca`/`verify-full`
**Verified**: `services/database/connection.py:62-88`, `.env.example`

### `ALEMBIC_DATABASE_URL` (previously undocumented, added 2026-09-23)

**Purpose**: Migration-specific override, checked before `DATABASE_URL` for Alembic runs
**Type**: String (URL format)
**Verified**: `services/database/session_factory.py:76-80`

---

## LLM Provider Configuration

**Resolution order — clarified 2026-09-23.** All four providers below resolve through
`services/config/llm_config_service.py`'s `get_api_key()`, in this order (docstring + code at
lines ~224-299 as of this verification):

1. **The current request's own resolved key** (BYOC — `services/llm/request_key.py`; header-supplied or the caller's own stored key; #1814/#1819)
2. **Keychain** (`KeychainService` — secure storage; per CLAUDE.md, this appends `_api_key` to account names automatically, so a key stored via the raw `security` CLI without that suffix is invisible to the app)
3. **Environment variable** `{PROVIDER}_API_KEY` — logged as a `warning` ("migrate to keychain for security") when used; this is a fallback path, not the primary one

This is the mechanism behind CLAUDE.md's "Restarting the server" gotcha: a Claude Code shell
exports an **empty** `ANTHROPIC_API_KEY`, which — if the server is launched from that shell
without stripping it — is read at step 3 as a present-but-empty override and produces
`APIConnectionError` even though the real key resolves fine via keychain in a clean shell. See
CLAUDE.md's Quick Reference section for the full incident and the fix (`env -u ANTHROPIC_API_KEY …`).
Not duplicated here — that section is the canonical explanation; this doc just points to it.

### OpenAI

#### `OPENAI_API_KEY`

**Purpose**: OpenAI API key
**Type**: String (starts with `sk-`)
**Required**: Yes (for OpenAI provider)
**Storage**: Keychain first, env var fallback (see resolution order above)
**Example**: `sk-YOUR_OPENAI_API_KEY_HERE`

### Anthropic (Claude)

#### `ANTHROPIC_API_KEY`

**Purpose**: Anthropic API key
**Type**: String (starts with `sk-ant-`)
**Required**: Yes (for Anthropic provider)
**Storage**: Keychain first, env var fallback (see resolution order above — and the shadowing gotcha above it)
**Example**: `sk-ant-YOUR_ANTHROPIC_API_KEY_HERE`

### Google (Gemini)

#### `GEMINI_API_KEY`

**Purpose**: Google Gemini API key
**Type**: String
**Required**: Yes (for Gemini provider)
**Storage**: Keychain first, env var fallback

### Perplexity

#### `PERPLEXITY_API_KEY`

**Purpose**: Perplexity API key
**Type**: String (starts with `pplx-`)
**Required**: Yes (for Perplexity provider)
**Storage**: Keychain first, env var fallback
**Example**: `pplx-YOUR_PERPLEXITY_API_KEY_HERE`

---

## Logging & Monitoring

### `LOG_LEVEL` — corrected 2026-09-23: not currently read by application code

**Status**: `.env.example` still lists `LOG_LEVEL=INFO`, but a repo-wide grep of
`services/`, `web/`, `main.py`, and `config/` for `LOG_LEVEL` found **no read site**. The actual
current entry point (`main.py`) sets logging level from the `--verbose` CLI flag instead
(`logging.basicConfig(level=logging.INFO, ...)` if `--verbose`, else `logging.WARNING` by
default — `main.py:67-75`), not from an environment variable. Treat the previous doc's
`LOG_LEVEL=DEBUG python -m uvicorn web.app:app` example as stale — it also assumed the
`web/app.py` direct-launch path, which is not the current entry point either.

**If you need verbose logging from `main.py`**:

```bash
python main.py --verbose
```

---

## Quick Reference

### Common Development Setup

```bash
# Minimal development setup
export PYTHONPATH=/Users/xian/Development/piper-morgan
export ENABLE_ETHICS_ENFORCEMENT=false  # Start disabled
export ENABLE_KNOWLEDGE_GRAPH=false     # Start disabled

# With integrations
export GITHUB_TOKEN="ghp_..."
export GOOGLE_CALENDAR_ID="calendar@group.calendar.google.com"
export SLACK_BOT_TOKEN="xoxb-..."
export SLACK_APP_TOKEN="xapp-..."
export SLACK_SIGNING_SECRET="..."
export NOTION_API_KEY="secret_..."

# Start server (main.py is the entry point — not web/app.py)
python main.py
```

### Production Setup

```bash
# Production environment variables
export ENABLE_ETHICS_ENFORCEMENT=true   # Enable ethics
export ENABLE_KNOWLEDGE_GRAPH=true      # Enable Knowledge Graph
export PIPER_HOST=0.0.0.0
export PIPER_PORT=8001
export DATABASE_URL="postgresql://piper:${DB_PASSWORD}@db:5433/piper_morgan"

# Integration tokens (from secure storage)
export GITHUB_TOKEN="${GITHUB_TOKEN}"
export SLACK_BOT_TOKEN="${SLACK_BOT_TOKEN}"
# ... etc

# Start server
python main.py
```

### Testing Setup

```bash
# Test with ethics enabled
export ENABLE_ETHICS_ENFORCEMENT=true
export ENABLE_KNOWLEDGE_GRAPH=true
export PYTHONPATH=/Users/xian/Development/piper-morgan
pytest tests/ethics/ -v

# Test specific integration
export SLACK_BOT_TOKEN="test_token"
pytest tests/integrations/test_slack.py -v
```

---

## Security Notes

### Sensitive Variables

The following variables contain sensitive data and should **NEVER** be committed to version control:

- `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`, `SLACK_SIGNING_SECRET`, `SLACK_USER_TOKEN`
- `GITHUB_TOKEN` (or `GH_TOKEN`)
- `NOTION_API_KEY`
- `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `PERPLEXITY_API_KEY`
- `DATABASE_URL` (if it contains a password), `POSTGRES_PASSWORD`

**Storage**: Use `.env` files (gitignored) or secure secret management systems

**Keychain**: LLM provider keys and the Notion key (once migrated off env var) are resolved
through the OS keychain via `KeychainService` — see LLM Provider Configuration above for the
exact resolution order and the `_api_key`-suffix gotcha.

---

## Troubleshooting

### Variable Not Taking Effect

**Problem**: Changed environment variable but application still uses old value

**Solution**:

```bash
# Verify variable is set
echo $ENABLE_ETHICS_ENFORCEMENT

# Restart application
kill <pid>
python main.py
```

### Integration Configuration Missing

**Problem**: Integration shows as "missing" or "invalid"

**Solution**:

1. Check variable is set: `echo $SLACK_BOT_TOKEN`
2. Verify format: Slack tokens start with `xoxb-`
3. Check server logs for configuration errors
4. Restart application after setting variables

### LLM provider fails with "All configured LLM providers failed" despite a stored/keychain key

**This is a specific, previously-diagnosed footgun, not a generic auth failure** — see CLAUDE.md's
Quick Reference "Restarting the server" section for the full mechanism and fix. Short version: a
Claude Code shell exports an **empty** `ANTHROPIC_API_KEY` (plus `ANTHROPIC_BASE_URL` /
`ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_CUSTOM_HEADERS`), which shadows the real keychain-resolved
credential if you launch `main.py` directly from that shell. A plain `curl` to `api.anthropic.com`
succeeding while the server's authenticated call fails is the tell (rules out a rate limit, which
would be an HTTP 429). Fix: strip the inherited vars before launching (`env -u ANTHROPIC_API_KEY
-u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_CUSTOM_HEADERS ...`).

---

## Every variable the code reads

Added 2026-12-14 for issue 2596. This table is the full list: every name that `services/`,
`web/` or a Python file at the repo root reads from the environment, with one line on what it
sets. The sections above say more about the ones used day to day.

A test keeps the table whole (`tests/unit/test_env_reads_documented_2596.py`): a name the code
reads that has no row here fails it, and so does a row for a name nothing reads any more. So a
new variable needs a row in the same change, and a removed one loses its row.

To see where each name is read:

```bash
python scripts/env_reads.py --names
```

Not in this table, because the name is not written where it is read: 17 read sites
take their name from a variable (a loop over provider key names, a helper that is handed the
name). `scripts/env_credential_read_lint.py` pins how many such sites each file may have.

Values marked a secret are set on the host and never written in a file in this repo.

| Variable | What it sets |
|---|---|
| `ALEMBIC_DATABASE_URL` | Database address for migrations only. It is read before `DATABASE_URL`. |
| `APP_DEBUG` | `true` makes the database engine log every statement. Default `false`. |
| `AUTONOMOUS_EXECUTION_ENABLED` | `true` lets high-confidence learned patterns run read-only actions without asking. Default `false`. |
| `BACKEND_HOST` | Address the port configuration reports for the backend. Default `0.0.0.0`. |
| `BACKEND_PORT` | Port the port configuration reports for the backend. Default `8001`. |
| `DATABASE_URL` | Whole database address. When set it replaces the `POSTGRES_*` parts. |
| `DEMO_API_ENDPOINT` | Address the demo integration calls. Only used with the demo plugin. |
| `DEMO_API_KEY` | Key for the demo integration. Only used with the demo plugin. |
| `DEMO_ENABLED` | `true` turns the demo integration on. Default `false`. |
| `DISPLAY` | Set by a Linux desktop session. `main.py` does not open a browser when it is missing. |
| `ENABLE_ETHICS_ENFORCEMENT` | `false` turns ethics boundary enforcement off. On unless set to `false`. |
| `ENABLE_KNOWLEDGE_GRAPH` | `true` turns knowledge graph context on in chat. Default `false`. |
| `ENABLE_MCP_FILE_SEARCH` | `true` lets file lookup use the MCP file server. Default `false`. |
| `ENCRYPTION_SCOPED_SUBKEYS` | Per-purpose encryption subkeys, as one line of `context=key` pairs. A secret, set on the host. |
| `ENVIRONMENT` | Older name for the kind of deployment (`development`, `production`). Several safety checks read it. |
| `FLY_APP_NAME` | Set by Fly on a hosted machine. Its presence is how the code knows it is hosted. |
| `GITHUB_API_PER_PAGE` | Page size for GitHub API lists. Default `30`. |
| `GITHUB_API_TIMEOUT` | Seconds before a GitHub API call gives up. Default `30`. |
| `GITHUB_APP_CLIENT_ID` | Client id of the GitHub App that people connect through. |
| `GITHUB_APP_CLIENT_SECRET` | Client secret of that GitHub App. A secret, set on the host. |
| `GITHUB_APP_SLUG` | The GitHub App's short name, used to build its install address. |
| `GITHUB_ENABLE_CONTENT_GENERATION` | `false` turns generated GitHub content off. Default `true`. |
| `GITHUB_ENABLE_METRICS` | `false` turns GitHub call metrics off. Default `true`. |
| `GITHUB_MCP_SERVER_URL` | Address of the GitHub MCP server. Default is a local one. |
| `GITHUB_OAUTH_REDIRECT_URI` | Where GitHub sends a person back after they approve. Default is built from `PIPER_BASE_URL`. |
| `GITHUB_USE_PRODUCTION_CLIENT` | `false` makes the GitHub integration use its test client. Default `true`. |
| `GOOGLE_CALENDAR_CIRCUIT_TIMEOUT` | Seconds the calendar circuit breaker stays open after repeated errors. |
| `GOOGLE_CALENDAR_CREDENTIALS` | Presence marks the calendar as configured in the status read, only when no account is acting. |
| `GOOGLE_CALENDAR_ERROR_THRESHOLD` | Errors in a row before the calendar circuit breaker opens. |
| `GOOGLE_CALENDAR_ID` | Which calendar to read. Default `primary`. |
| `GOOGLE_CALENDAR_REDIRECT_URI` | Where Google sends a person back after they approve calendar access. |
| `GOOGLE_CALENDAR_SCOPES` | Calendar permissions to ask Google for, in place of the defaults. |
| `GOOGLE_CALENDAR_TIMEOUT` | Seconds before a calendar call gives up. Default `30`. |
| `GOOGLE_CLIENT_ID` | Client id of the Google OAuth app. |
| `GOOGLE_CLIENT_SECRET` | Client secret of the Google OAuth app. A secret, set on the host. |
| `GOOGLE_CLIENT_SECRETS_FILE` | Path of a Google client secrets file, for a local copy. Default `credentials.json`. |
| `GOOGLE_SETTINGS_REDIRECT_URI` | Where Google sends a person back when they connect from Settings. |
| `GOOGLE_TOKEN_FILE` | Path of a stored Google token file, for a local copy. Default `token.json`. |
| `JWT_SECRET_KEY` | Key that signs sign-in tokens. A secret. The server refuses to start without it. |
| `LOG_LEVEL` | How much the server logs. Default `WARNING`. |
| `MCP_ALLOWED_HOSTS` | Host names the MCP server answers to, comma separated. |
| `MCP_ENABLED` | Presence marks the calendar as configured in the status read, only when no account is acting. Not a credential. |
| `MCP_OAUTH_CONSENT_SECRET` | Key that signs the MCP consent step. A secret, set on the host. |
| `MCP_OAUTH_ISSUER_URL` | Address the MCP server names as its OAuth issuer. |
| `MCP_RATE_LIMIT_FAIL_CLOSED` | `true` makes the MCP server answer 503 when its rate limit check itself fails. Default `false`. |
| `MCP_RATE_LIMIT_PER_MINUTE` | Calls a minute the MCP server allows one caller. |
| `MCP_RESOURCE_SERVER_URL` | Address the MCP server names as itself to OAuth clients. |
| `MCP_SERVER_URL` | Address of the MCP file server. Default is the bundled script over stdio. |
| `NOTION_API_BASE_URL` | Base address of the Notion API. |
| `NOTION_API_KEY` | A Notion key for a local copy. On a hosted copy the Notion config ignores it and uses only each person's own key. |
| `NOTION_API_TOKEN` | Older name for the Notion key. Presence marks Notion as configured in the status read. |
| `NOTION_ENVIRONMENT` | Which Notion setup to use (`development`, `production`). |
| `NOTION_MAX_RETRIES` | Tries before a Notion call gives up. |
| `NOTION_RATE_LIMIT_RPM` | Notion calls a minute Piper allows itself. |
| `NOTION_TIMEOUT_SECONDS` | Seconds before a Notion call gives up. |
| `NOTION_WORKSPACE_ID` | Notion workspace to use when the config file names none. |
| `PIPER_BASE_URL` | The public address of this copy. Sign-in links, OAuth returns and the HTTPS check are built from it. |
| `PIPER_CREDENTIAL_STORE` | `keychain` stores credentials in the OS keychain. Unset, or any other value, uses the database. |
| `PIPER_DATA_DIR` | Durable folder for the document index and Slack's spatial memory. Unset, each keeps its old relative path. |
| `PIPER_DEFAULT_PROVIDER` | Model provider to use first. |
| `PIPER_DEFAULT_REPO` | A deployment-wide default GitHub repository. Read only where no account is acting. |
| `PIPER_DEMO_PLUGIN` | `true` loads the demo plugin, which is left out by default. |
| `PIPER_ENVIRONMENT` | The kind of deployment (`development`, `staging`, `beta`, `production`). Shown on the health page and read by safety checks. |
| `PIPER_EXCLUDED_PROVIDERS` | Model providers never to use, comma separated. |
| `PIPER_FALLBACK_PROVIDERS` | Model providers to try, in order, when the first fails. |
| `PIPER_FTUX_INTERVIEW` | `true` turns the first-conversation interview on. Off by default. Turning it on is a product decision. |
| `PIPER_GITHUB_HANDLE` | A deployment-wide GitHub handle. Never used for a real account. |
| `PIPER_GIT_SHA` | The commit this copy was built from, shown on the health page. |
| `PIPER_HOST` | Address `main.py` listens on. Default `127.0.0.1`. |
| `PIPER_HTTPS_FRONT` | `1` says an HTTPS front sits before this copy, which allows listening beyond this computer. |
| `PIPER_INVERSION_LIVE_CATEGORIES` | Intent categories the new routing path answers live, comma separated. |
| `PIPER_INVERSION_LIVE_MIN_CONFIDENCE` | Confidence the new routing path needs before it answers live. Default `0.8`. |
| `PIPER_INVERSION_LOG_UTTERANCE` | `1` lets routing logs carry a preview of what a person wrote. Off by default: fingerprints only. |
| `PIPER_INVERSION_SHADOW` | `true` runs the new routing path beside the old one and records both, without answering from it. |
| `PIPER_INVERSION_SHADOW_SAMPLE` | Share of messages the shadow run covers, from 0 to 1. Default `1.0`. |
| `PIPER_KEYCHAIN_TIMEOUT_SECONDS` | Seconds to wait for the OS keychain before giving up. Default `5`. |
| `PIPER_LIST_STALENESS_DAYS` | Days before a list item counts as stale. Default `60`. |
| `PIPER_MCP_HOST` | Address the MCP server process listens on. Default `0.0.0.0`. |
| `PIPER_OWNER_FIRST_SIGNUP` | `1` lets the first account on a new local copy sign up with no invite code and become its admin. |
| `PIPER_PM_USER_ID` | Account id recorded as the owner of documents brought in from the command line or a backfill. |
| `PIPER_PORT` | Port `main.py` listens on. Default `8001`. |
| `PIPER_PRECLAIM_SHADOW` | `true` runs the pre-claim check in shadow and records what it would have done. |
| `PIPER_PRECLAIM_SHADOW_SAMPLE` | Share of messages the pre-claim shadow covers, from 0 to 1. Default `1.0`. |
| `PIPER_SHADOW_LLM_KEY` | Model key the shadow runs use, so they are never billed to a person's own key. A secret, set on the host. |
| `PIPER_SKIP_SCHEMA_VALIDATION` | `1` skips the database schema check at start. |
| `PIPER_SLACK_INBOUND_ENABLED` | `true` starts the listener for incoming Slack messages. |
| `PIPER_VERSION` | Version string shown on the health page. Unset, the `VERSION` file in the image is used. |
| `PORT` | Port the MCP server process listens on. Default `8080`. |
| `POSTGRES_DB` | Database name. Default `piper_morgan`. |
| `POSTGRES_HOST` | Database host. Default `localhost`. |
| `POSTGRES_PASSWORD` | Database password. A secret outside local development. |
| `POSTGRES_PORT` | Database port. Default `5433`. |
| `POSTGRES_SSL_CERT` | Path of the client certificate for the database connection. |
| `POSTGRES_SSL_KEY` | Path of the client key for the database connection. |
| `POSTGRES_SSL_MODE` | TLS mode for the database connection. Default `prefer`. |
| `POSTGRES_SSL_ROOT_CERT` | Path of the root certificate for the database connection. |
| `POSTGRES_USER` | Database user. Default `piper`. |
| `REDIS_URL` | Address of Redis. Default is a local one. |
| `REQUIRE_AUTH` | `false` lets the standup routes answer without sign-in, for tests only. Default `true`. |
| `SIGN_IN_LIMIT_CODE_FAILURES_PER_ADDRESS` | Wrong codes allowed from one address in the code window. Default `20`. |
| `SIGN_IN_LIMIT_CODE_WINDOW_SECONDS` | Length of the code window in seconds. Default `3600`. |
| `SIGN_IN_LIMIT_FAILURES_PER_ACCOUNT` | Wrong sign-ins allowed on one account in the window. Default `10`. |
| `SIGN_IN_LIMIT_FAILURES_PER_ADDRESS` | Wrong sign-ins allowed from one address in the window. Default `30`. |
| `SIGN_IN_LIMIT_WINDOW_SECONDS` | Length of the sign-in window in seconds. Default `900`. |
| `SLACK_API_BASE_URL` | Base address of the Slack API. |
| `SLACK_APP_TOKEN` | Slack app-level token, for the incoming message listener. A secret. |
| `SLACK_BOT_TOKEN` | A deployment-wide Slack bot token. A secret. |
| `SLACK_BURST_LIMIT` | Slack calls allowed in a burst. Default `10`. |
| `SLACK_CLIENT_ID` | Client id of the Slack app. |
| `SLACK_CLIENT_SECRET` | Client secret of the Slack app. A secret, set on the host. |
| `SLACK_DEFAULT_CHANNEL` | Channel to post to when none is named. |
| `SLACK_ENVIRONMENT` | Which Slack setup to use (`development`, `production`). |
| `SLACK_MAX_RETRIES` | Tries before a Slack call gives up. Default `3`. |
| `SLACK_RATE_LIMIT_RPM` | Slack calls a minute Piper allows itself. |
| `SLACK_REDIRECT_URI` | Where Slack sends a person back after they approve. |
| `SLACK_SETTINGS_REDIRECT_URI` | Where Slack sends a person back when they connect from Settings. |
| `SLACK_SETUP_REDIRECT_URI` | Where Slack sends a person back when they connect during setup. |
| `SLACK_SIGNING_SECRET` | Key that proves an incoming request is from Slack. A secret. |
| `SLACK_TIMEOUT_SECONDS` | Seconds before a Slack call gives up. Default `30`. |
| `SLACK_USER_TOKEN` | A deployment-wide Slack user token. A secret. |
| `SLACK_WEBHOOK_URL` | A Slack incoming webhook address to post to. |
| `TEMPORAL_HOST` | Host the setup check looks for Temporal on. Default `localhost`. |
| `TEMPORAL_PORT` | Port the setup check looks for Temporal on. Default `7233`. |
| `UPLOAD_DIR` | Folder uploaded files are written to. Default `uploads`. |
| `USAGE_CAP_IDLE_SECONDS` | Seconds of quiet before a session stops counting as open. Default `600`. |
| `USAGE_CAP_MAX_CONCURRENT` | Sessions allowed open at once. Default `10`. |
| `USAGE_CAP_RATE_PER_MINUTE` | Requests a minute one caller is allowed. Default `100`. |
| `WEB_HOST` | Address the port configuration reports for the web server. Default `0.0.0.0`. |
| `WEB_PORT` | Port the port configuration reports for the web server. Default `8080`. |

---

## Coverage note — this doc is not exhaustive

**Since 2026-12-14 the table in "Every variable the code reads" above lists every name, and a
test keeps it complete. The detailed sections are still a selection, as this note says. The rows
in that table were written from the line that reads each name. A few were checked against the
surrounding code and the rest were not, so read them as a first draft, not as verified like the
sections above.**

A full grep of the codebase for env-var reads as of 2026-09-23 surfaces well over 100 distinct
names — many are narrow per-feature timeouts/retry-limits inside integration config services,
OAuth settings-UI redirect URIs, or internal ops flags (`USAGE_CAP_*`, `DEMO_*`,
`PIPER_INVERSION_*`, `PIPER_LIST_STALENESS_DAYS`, `PIPER_SKIP_SCHEMA_VALIDATION`,
`PIPER_CREDENTIAL_STORE`, `PIPER_DEFAULT_PROVIDER`, `PIPER_EXCLUDED_PROVIDERS`,
`PIPER_FALLBACK_PROVIDERS`, `PIPER_PM_USER_ID`, `JWT_SECRET_KEY`, `REQUIRE_AUTH`,
`AUTONOMOUS_EXECUTION_ENABLED`, and several GitHub/Slack OAuth client-id/secret/redirect-URI
pairs used only by the settings UI, among others). This doc covers the ones judged most relevant
for daily dev/ops use and debugging; it does not claim to cover all of them.

To regenerate the full current list yourself:

```bash
grep -rn "os\.environ\|os\.getenv\|environ\.get" services/ web/ main.py config/ --include="*.py" -A2 \
  | grep -oE '"[A-Z][A-Z0-9_]{2,}"' | sort -u
```

**This grep misses `feature_flags.py`-style indirection** (see the Feature Flags section above)
— the literal env-var name there lives in a docstring, not a string literal at the call site.
Check `services/infrastructure/config/feature_flags.py` directly for that family.

---

## See Also

- **Connector transport/grant/scope truth (living core doc)**: `docs/internal/architecture/CONNECTORS.md` — the canonical source for what each connector actually is; check it directly for anything not reflected here yet
- **Ethics Architecture**: `docs/internal/architecture/current/ethics-architecture.md`
- **Feature Flags**: `services/infrastructure/config/feature_flags.py`
- **Configuration files**: `config/PIPER.md` (tracked, generic — what the code loads) and `config/PIPER.user.md.example` (the gitignored personal-overlay template; the real `config/PIPER.user.md` is optional and legitimately absent on a given checkout, per CLAUDE.md's Critical Paths)
- **LLM credential resolution / the ANTHROPIC_* shadowing gotcha**: CLAUDE.md, Quick Reference section

*(Removed: a "Configuration Management" archived-framework link that no longer resolves to any file in the repo — confirmed absent 2026-09-23, not moved, just gone.)*

---

**Maintained by**: Documentation Management (Docs)
**Created**: October 18, 2025
**Last Verified**: September 23, 2026 — see frontmatter `last_verified` (#1846)
