#!/usr/bin/env python3
"""
Piper Morgan - Main Entry Point

This is the proper way to start Piper Morgan.
It initializes services via ServiceContainer and starts the web server.
"""

# Load environment variables from .env file FIRST (before any other imports)
from dotenv import load_dotenv

# #1258: an inherited EMPTY ANTHROPIC_API_KEY (a Claude Code shell exports one)
# would shadow the real key in .env — dotenv never overrides set vars. Strip
# present-but-empty Anthropic vars BEFORE load_dotenv so hosted/clean launches
# are robust without the CLAUDE.md `env -u` incantation.
from services.utils.env_hygiene import (
    strip_empty_anthropic_vars,
    warn_if_prod_uses_dev_password,
)

strip_empty_anthropic_vars()
load_dotenv()
warn_if_prod_uses_dev_password()  # #1324: unmissable CRITICAL if prod runs the dev default

import argparse
import asyncio
import logging
import os
import sys
import webbrowser

# PA request (2026-06-05) / skunkworks #1145: the web-server port is configurable
# via the PIPER_PORT env var (default 8001) so a second instance — skunkworks,
# e2e, demos — can run without colliding with the live dev server. Single source
# of truth: every host:port reference below derives from these two constants so
# they can't drift.
PIPER_PORT = int(os.environ.get("PIPER_PORT", "8001"))
PIPER_HOST = os.environ.get("PIPER_HOST", "127.0.0.1")
# #1324: overridable for deployed servers (health-check + printed/browser URLs
# were silently wrong off-box); localhost default stays correct for local runs.
PIPER_BASE_URL = os.environ.get("PIPER_BASE_URL", f"http://localhost:{PIPER_PORT}")

# Parse arguments early to set logging level
parser = argparse.ArgumentParser(description="Piper Morgan - AI Assistant")
parser.add_argument(
    "--verbose", "-v", action="store_true", help="Show detailed startup information"
)
parser.add_argument(
    "--no-browser",
    action="store_true",
    help="Don't auto-launch browser on startup (Issue #461: on by default)",
)
parser.add_argument(
    "command",
    nargs="?",
    help="Command to run (setup, status, preferences, migrate-user, keys, rotate-key)",
)
parser.add_argument(
    "provider",
    nargs="?",
    help="Provider for rotate-key command (openai, anthropic, github)",
)

# Parse known args to handle both flags and commands
args, unknown = parser.parse_known_args()

# Setup logging based on verbosity (Issue #254 CORE-UX-QUIET)
if args.verbose:
    # Verbose mode - show all details
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
else:
    # Quiet mode (default) - minimal output. #2350 (Arch): the level is LOG_LEVEL,
    # default WARNING, so a host's log policy is a visible setting (fly.toml) and not
    # an accident of the CLI's quiet mode. Operational evidence does not depend on it:
    # it goes through the ``piper.evidence`` logger, which is always INFO.
    _level_name = (os.getenv("LOG_LEVEL") or "WARNING").strip().upper()
    _level = logging.getLevelName(_level_name)
    logging.basicConfig(
        level=_level if isinstance(_level, int) else logging.WARNING, format="%(message)s"
    )

# SECURITY: Install URL parameter redaction filter to prevent API key leaks in logs
# See: 2026-01-17 security incident (Gemini API key leaked via httpx INFO logs)
from services.infrastructure.logging.url_redaction import (
    install_root_redaction_filter,
    install_url_redaction_filter,
)

# Install on HTTP client loggers (httpx, httpcore, urllib3, etc.)
install_url_redaction_filter()
# Also install on root logger for comprehensive coverage
install_root_redaction_filter()

logger = logging.getLogger(__name__)

# Consciousness-enhanced CLI messages (Issue #633)
from services.consciousness.cli_consciousness import (
    format_cli_error_conscious,
    format_cli_success_conscious,
    format_ready_conscious,
    format_services_ready_conscious,
    format_shutdown_conscious,
    format_startup_conscious,
)


def _is_terminal(stream) -> bool:
    """True only when ``stream`` is a real terminal. A closed, missing or odd stream is not."""
    try:
        return bool(stream is not None and stream.isatty())
    except (AttributeError, ValueError, OSError):
        return False


def should_open_browser() -> bool:
    """Check if browser should be opened (Issue #461: on by default)"""
    # Don't open if explicitly disabled with --no-browser flag
    if args.no_browser:
        return False

    # Don't open unless a person is at a terminal on both ends (HOST and Arch,
    # decisions.log 2026-11-24 07:40). A person who types ``python main.py`` has a terminal
    # on stdin and stdout and keeps the tab. A seat's shell, a script, nohup with a log
    # file or a LaunchAgent has neither, and must never open one: twice (11-11, 11-24) a
    # seat-started server opened a tab in xian's own browser, and had his browser not been
    # running the same call would have LAUNCHED it from a seat's shell, which no guard on
    # command lines can see. ``--no-browser`` stays, as a second guard.
    if not (_is_terminal(sys.stdin) and _is_terminal(sys.stdout)):
        return False

    # Don't open if no display (CI/CD, SSH)
    if not os.environ.get("DISPLAY") and sys.platform != "darwin":
        return False

    # Don't open for commands (setup, status, etc.)
    if args.command:
        return False

    return True


async def open_browser_delayed():
    """Open browser after verifying server is ready via health endpoint.

    Issue #645: Fixed race condition where browser opened before server ready.
    Now polls /health endpoint instead of using fixed 2-second delay.
    """
    import aiohttp

    max_attempts = 30  # 30 seconds max wait
    health_url = f"{PIPER_BASE_URL}/health"

    for attempt in range(max_attempts):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(health_url, timeout=aiohttp.ClientTimeout(total=1)) as resp:
                    if resp.status == 200:
                        webbrowser.open(PIPER_BASE_URL)
                        if args.verbose:
                            logger.info(f"Browser opened after {attempt + 1} health check(s)")
                        else:
                            print("   🌐 Browser opened")
                        return
        except Exception:
            pass  # Server not ready yet, retry
        await asyncio.sleep(1)

    # Fallback: open browser anyway after timeout (better than nothing)
    if args.verbose:
        logger.warning(
            f"Server health check timed out after {max_attempts}s, opening browser anyway"
        )
    else:
        print("   ⚠️ Server slow to start, opening browser anyway")
    webbrowser.open(PIPER_BASE_URL)


def refuse_unsafe_owner_first_signup(bind_host: str) -> None:
    """Issue 2474 (Arch, mails 01M8GBYFT7 and 01M8GCJRT5): with
    ``PIPER_OWNER_FIRST_SIGNUP=1``, refuse to start on a hosted deployment, and refuse
    to start when the server would listen anywhere but this computer. Each refusal
    prints its named line and exits; the setting is never ignored silently: a value
    other than ``1`` leaves owner setup off, and one line says so. When neither
    refusal applies, arm the owner route for this process. With the setting absent
    this does nothing at all."""
    from services.auth import owner_first_signup

    line = owner_first_signup.startup_refusal(bind_host)
    if line is not None:
        print(line, file=sys.stderr)
        sys.exit(1)
    if owner_first_signup.set_but_not_one():
        # Arch's condition A: Piper starts, unarmed, and says the setting is off.
        print(f"\n   {owner_first_signup.SET_BUT_NOT_ONE_LINE}\n")
    owner_first_signup.arm(bind_host)


def refuse_plain_http_network_bind(bind_host: str) -> None:
    """Issue 2533 (Arch, HOST, 2026-12-05): a self-hosted copy refuses to listen on a
    network address unless the owner has said an HTTPS front stands before it
    (``PIPER_HTTPS_FRONT=1``) and ``PIPER_BASE_URL`` is an https address. At every
    start, not only before setup. Prints the named line and exits. On a hosted
    deployment, and on a loopback bind, this does nothing at all."""
    from services.auth import https_front

    line = https_front.startup_refusal(bind_host)
    if line is not None:
        print(line, file=sys.stderr)
        sys.exit(1)


async def print_owner_first_signup_line() -> None:
    """Issue 2474: say once, at start, whether the next account becomes the owner.
    Printed whatever the log level, since the owner has to see it. A failed read
    prints nothing and never stops the start: the route decides for itself."""
    from services.auth import owner_first_signup

    if not owner_first_signup.armed():
        return
    try:
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope_fresh() as session:
            line = await owner_first_signup.startup_line(session)
    except Exception as e:  # silent-ok: a line about the setting, not a gate
        logger.warning(f"owner-first sign-up line not printed: {type(e).__name__}")
        return
    if line:
        print(f"\n   {line}\n")


def hand_container_to_app(container) -> None:
    """Issue 2597: give the web app the container this process just initialized.

    ServiceContainer has not been a singleton since issue 322, so the fresh one the
    app's start-up built was never this one: every start through here built the
    services twice and dropped the first set. The start-up phase
    (``ServiceContainerPhase`` in ``web/startup.py``) now uses the container it finds
    on ``app.state`` and builds its own only when there is none (``uvicorn
    web.app:app``, a test app). Its edit there is kept to the same line count:
    an allow-list in the architecture tests names lines of that file by number.
    uvicorn loads ``web.app:app`` by name, which is this same module object, so the
    app that serves is the one written to here."""
    from web.app import app

    app.state.service_container = container


async def main():
    """Main entry point."""
    try:
        # Issue 2474: before any service starts, and before anything is served.
        refuse_unsafe_owner_first_signup(PIPER_HOST)
        # Issue 2533: the same moment, for a network bind with no HTTPS front declared.
        refuse_plain_http_network_bind(PIPER_HOST)

        # Human-readable startup messages (Issue #254 CORE-UX-QUIET)
        if args.verbose:
            logger.info("Starting Piper Morgan...")
        else:
            print(format_startup_conscious())

        # Initialize service container
        from services.container import ServiceContainer

        container = ServiceContainer()

        if args.verbose:
            logger.info("Initializing services...")
        else:
            print("   ⏳ Initializing services...")

        await container.initialize()

        if args.verbose:
            logger.info(f"Services initialized: {container.list_services()}")
        else:
            services = container.list_services()
            print(f"   {format_services_ready_conscious(len(services))}")

        await print_owner_first_signup_line()

        # Start web server
        import uvicorn

        if args.verbose:
            logger.info(f"Starting web server on http://{PIPER_HOST}:{PIPER_PORT}")
        else:
            # G50: Clear Server Startup Message with all necessary URLs
            # Issue #633: Consciousness-enhanced messaging
            print("\n" + "=" * 60)
            print(format_ready_conscious(PIPER_BASE_URL))
            print("=" * 60)
            print(f"\n   Web Interface:     {PIPER_BASE_URL}")
            print(f"   API Documentation: {PIPER_BASE_URL}/docs")
            print(f"   Health Check:      {PIPER_BASE_URL}/health")
            print("\nPress Ctrl+C to stop the server")
            print("=" * 60 + "\n")

        # Auto-launch browser by default unless --no-browser flag specified (Issue #461)
        if should_open_browser():
            asyncio.create_task(open_browser_delayed())
            if not args.verbose:
                print("   ⏳ Browser will open when server is ready...")

        # Issue #720: Race condition - "Ready" message printed before server binds socket
        # Solution: Use log_level="info" to show uvicorn's startup message, which only
        # appears AFTER the socket is bound. Users should wait for that message.
        # The open_browser_delayed() already polls /health before opening browser.
        if not args.verbose:
            print("\n   Note: Wait for 'Application startup complete' before navigating manually")

        config = uvicorn.Config(
            "web.app:app",
            host=PIPER_HOST,
            port=PIPER_PORT,
            reload=False,  # Disable reload (incompatible with initialized services)
            # Issue #720: Always show INFO level to display "Application startup complete"
            # This message only appears after socket is bound, signaling true readiness
            log_level="info",
        )
        # #2362: uvicorn.Config() has just built the uvicorn and uvicorn.access
        # handlers. They do not propagate to the root, so they need the redaction
        # filter themselves (an access line carries the request's query string).
        from services.infrastructure.logging.url_redaction import (
            install_handler_redaction_filter,
        )

        install_handler_redaction_filter()
        # Issue 2597: the app's start-up reuses this container instead of building
        # and initializing a second one. Here, last, so web.app is imported no
        # earlier than uvicorn would have imported it.
        hand_container_to_app(container)

        server = uvicorn.Server(config)
        await server.serve()

    except KeyboardInterrupt:
        if args.verbose:
            logger.info("Shutting down gracefully...")
        else:
            print(f"\n{format_shutdown_conscious()}")
        container = ServiceContainer()
        container.shutdown()
    except Exception as e:
        if args.verbose:
            logger.error(f"Startup failed: {e}", exc_info=True)
        else:
            print(format_cli_error_conscious(str(e)))
        sys.exit(1)


if __name__ == "__main__":
    # Check for CLI commands (Issue #218 CORE-USERS-ONBOARD)
    if args.command:
        command = args.command

        if command == "setup":
            # Run interactive setup wizard
            from scripts.setup_wizard import run_setup_wizard

            success = asyncio.run(run_setup_wizard())
            sys.exit(0 if success else 1)

        elif command == "status":
            # Run system health check
            from scripts.status_checker import run_status_check

            asyncio.run(run_status_check())
            sys.exit(0)

        elif command == "preferences":
            # Run preference questionnaire (Issue #267 CORE-PREF-QUEST)
            from scripts.preferences_questionnaire import main as run_preferences

            success = asyncio.run(run_preferences())
            sys.exit(0 if success else 1)

        elif command == "keys":
            # Lightweight key management CLI (keychain-first)
            # Usage:
            #   python main.py keys add <provider>
            # (``keys list`` and ``keys validate`` were removed by issue 2519.)
            from getpass import getpass

            from services.config.llm_config_service import LLMConfigService
            from services.infrastructure.keychain_service import KeychainService

            subargs = unknown  # remaining argv after first parse

            # Issue 2519: said for ``keys list`` and ``keys validate``, which are gone.
            KEYS_COMMAND_REMOVED_LINE = (
                "`keys {action}` was removed. Each account's keys are shown and checked "
                "in Settings → LLM API Keys."
            )

            def print_keys_help():
                print("Usage:")
                print("  python main.py keys add <provider>")
                print()
                print("Providers: openai, anthropic, gemini, perplexity")

            if not subargs:
                print_keys_help()
                sys.exit(1)

            action = subargs[0]
            keychain = KeychainService()
            llm_config = LLMConfigService()

            if action == "add":
                if len(subargs) < 2:
                    print("Error: provider required\n")
                    print_keys_help()
                    sys.exit(1)
                provider = subargs[1].lower()
                secret = getpass(f"Enter {provider} API key: ")
                if not secret:
                    print("No key entered. Aborting.")
                    sys.exit(1)
                # Store in OS keychain (global scope)
                try:
                    keychain.store_api_key(provider, secret)
                    print(
                        format_cli_success_conscious(
                            "stored", f"your {provider} key in the OS keychain"
                        )
                    )
                except Exception as e:
                    print(f"❌ Failed to store key: {e}")
                    sys.exit(1)
                # Optional validation
                try:
                    valid = asyncio.run(llm_config.validate_api_key(provider, secret))
                    if valid:
                        print(f"✓ {provider} key validated successfully")
                    else:
                        print(
                            f"⚠ Validation failed for {provider}. Key saved; re-check provider/limits."
                        )
                except Exception as e:
                    print(f"⚠ Validation error: {e}")
                sys.exit(0)

            elif action in ("list", "validate"):
                # Issue 2519 (2026-12-05): these two described the server's own keys.
                # Piper Morgan keeps no model key of its own, so there is nothing to
                # list or check here. The words are CXO's.
                print(KEYS_COMMAND_REMOVED_LINE.format(action=action))
                sys.exit(1)
            else:
                print_keys_help()
                sys.exit(1)

        elif command == "rotate-key":
            # Interactive key rotation workflow (Issue #270 CORE-KEYS-ROTATION-WORKFLOW)
            from cli.commands.keys import rotate_key_interactive

            if not args.provider:
                print("Error: provider required\n")
                print("Usage: python main.py rotate-key <provider>")
                print()
                print("Providers: openai, anthropic, github")
                sys.exit(1)

            provider = args.provider.lower()
            success = asyncio.run(rotate_key_interactive(provider))
            sys.exit(0 if success else 1)

        else:
            print(f"Unknown command: {command}")
            print()
            print("Available commands:")
            print("  python main.py setup              - Interactive setup wizard")
            print("  python main.py status             - Check system health")
            print("  python main.py preferences        - Configure user preferences")
            print("  python main.py keys               - Manage API keys (keychain)")
            print(
                "  python main.py rotate-key <prov>  - Rotate API key (openai, anthropic, github)"
            )
            print("  python main.py migrate-user       - Migrate alpha user to production")
            print("  python main.py [--verbose]        - Start Piper Morgan")
            print()
            print("Options:")
            print("  --verbose, -v               - Show detailed startup information")
            print("  --no-browser                - Don't auto-launch browser (on by default)")
            sys.exit(1)

    # Check for pending database migrations (Issue #605: prevent cryptic errors)
    from services.infrastructure.migration_checker import check_pending_migrations

    pending = asyncio.run(check_pending_migrations())
    if pending:
        print("\n" + "=" * 60)
        print("⚠️  Database migrations pending!")
        print("=" * 60)
        print(f"\nYou have {len(pending)} pending migration(s):")
        for migration in pending[:5]:  # Show first 5
            print(f"  • {migration}")
        if len(pending) > 5:
            print(f"  ... and {len(pending) - 5} more")
        print("\nRun this command to apply migrations:")
        print("  python -m alembic upgrade head")
        print("\nThen restart the server.\n")
        sys.exit(1)

    # Check if setup is complete before starting normally
    from scripts.setup_wizard import is_setup_complete

    setup_complete = asyncio.run(is_setup_complete())

    if not setup_complete:
        print("\n" + "=" * 60)
        print("🚀 Welcome to Piper Morgan!")
        print("=" * 60)
        print("\nFirst-time setup required.")
        print("The server will start and you'll complete setup in your browser.")
        print(f"\n👉 Visit: {PIPER_BASE_URL}/setup")
        print("=" * 60 + "\n")

    # Normal startup (start server regardless of setup status)
    # The web UI will redirect to /setup if needed
    asyncio.run(main())
