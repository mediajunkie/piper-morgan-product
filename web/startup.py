"""
Startup Phase Manager for web/app.py

Purpose: Extract lifespan startup/shutdown logic into separate, testable phases.
This follows DDD pattern with each phase handling a single responsibility.

Status: Phase 2 of web/app.py refactoring (Issue #385 - INFR-MAINT-REFACTOR)
Impact: Reduces lifespan from 200+ lines to 25 lines, makes startup testable
"""

import asyncio
from contextlib import asynccontextmanager
from typing import Optional

import structlog

logger = structlog.get_logger()


class DatabaseEnginePhase:
    """Issue 2582 step 2: the server's lifespan owns the global database engine.

    First phase, so the engine is built once, on the loop that serves requests, before any
    phase or request asks for a session. Until now the first ``get_session()`` built it,
    whichever caller that was. Building the engine opens no connection, so this cannot fail on
    a database that is down; a failure here is a configuration fault, and the lazy path in
    ``get_session()`` would meet the same fault on the first request.

    Last to shut down (phases stop in reverse order), so nothing that still holds a session is
    cut off, and the pool is disposed from the loop that owns it.
    """

    @staticmethod
    async def startup(app) -> None:
        from services.database.connection import db

        await db.initialize()
        serving_loop = asyncio.get_running_loop()
        engine_loop = db._engine_loop_ref() if db._engine_loop_ref is not None else None
        if engine_loop is not serving_loop:
            # Arch's condition (mail 01MAA7EGS44QSAZ82YEJYPZX2H): ``initialize()`` returns early
            # when an engine already exists, so one built before the lifespan, on another loop
            # (an ``asyncio.run`` that has since ended), would leave this phase a silent no-op on
            # the wrong loop: the fault this issue is about. Nothing builds it early today; this
            # says so in the served log if that ever changes. It does not stop the start: each
            # session then counts as a loop mismatch, as before. The comparison is through the
            # weak reference, never by id, for the reason given in ``connection.py``.
            logger.warning(
                "database_engine_built_before_lifespan",
                engine_loop_id=db._engine_loop_id,
                serving_loop_id=id(serving_loop),
            )
            return
        logger.info("database_engine_owned_by_lifespan", engine_loop_id=db._engine_loop_id)

    @staticmethod
    async def shutdown(app) -> None:
        from services.database.connection import db

        # ``close()`` logs and swallows a dispose error itself; shutdown must not raise.
        await db.close()


class ServiceContainerPhase:
    """Phase 1.5: ServiceContainer initialization (DDD pattern)"""

    @staticmethod
    async def startup(app) -> None:
        """Initialize ServiceContainer and store in app state"""
        print("\n" + "=" * 60)
        print("🔧 Phase 1.5: Initializing ServiceContainer (DDD pattern)")
        print("=" * 60)

        from services.container import ServiceContainer

        # Issue 2597: main.py's container if it handed one over (hand_container_to_app).
        container = getattr(app.state, "service_container", None) or ServiceContainer()
        if not container.is_initialized():
            logger.info("Container not initialized, initializing now...")
            await container.initialize()
            print("✅ Phase 1.5: ServiceContainer initialized successfully")
            print(f"   Services available: {container.list_services()}")
        else:
            logger.info("Container already initialized (started via main.py)")
            print("✅ Phase 1.5: ServiceContainer already initialized")
            print(f"   Services available: {container.list_services()}")

        # Store container in app state for access
        app.state.service_container = container

    @staticmethod
    async def shutdown(app) -> None:
        """Shutdown ServiceContainer"""
        print("\n🔧 Shutting down ServiceContainer...")
        if hasattr(app.state, "service_container") and app.state.service_container:
            try:
                app.state.service_container.shutdown()
                print("✅ ServiceContainer shutdown successful")
            except Exception as e:
                print(f"⚠️ ServiceContainer shutdown error: {e}")


class ConfigValidationPhase:
    """GREAT-2D: Configuration validation at startup"""

    @staticmethod
    async def startup(app) -> None:
        """Validate configuration and store results in app state"""
        print("\n" + "=" * 60)
        print("🔍 CORE-GREAT-2D: Configuration Validation")
        print("=" * 60)

        try:
            from services.infrastructure.config.config_validator import ConfigValidator

            validator = ConfigValidator()
            validator.validate_all()
            validator.print_summary()

            # Store validation results in app state
            app.state.config_validation = validator.get_summary()

            # Warning for invalid configurations (but don't fail startup)
            if not validator.is_all_valid():
                invalid_services = validator.get_invalid_services()
                print("\n⚠️ WARNING: Some service configurations are invalid")
                print("Services will operate in degraded mode\n")
            else:
                print("✅ All service configurations valid\n")

        except Exception as e:
            print(f"❌ Configuration validation failed: {e}")
            print("⚠️ Continuing startup without validation\n")
            app.state.config_validation = {"error": str(e)}


class UploadStorageProbePhase:
    """#1656: verify the RUNNING PROCESS can write UPLOAD_DIR, at boot.

    Uploads were broken on Fly for a month (root-owned /data mount vs the
    non-root app user) and the only signal was a per-request 500. This phase
    turns that condition into one loud startup line. Non-fatal: the rest of
    the app is healthy even when uploads are not, and the honest per-request
    500 still covers the runtime path.
    """

    @staticmethod
    async def startup(app) -> None:
        from services.file_context.storage import check_upload_base_writable

        ok, message = check_upload_base_writable()
        app.state.upload_dir_writable = ok
        # #1662: the signal rides BOTH channels — print (the boot transcript humans read)
        # and the structured logger (stderr, never block-buffered, greppable by key) — so
        # a probe that ran can always be found in the log, whichever channel a log
        # window happens to retain. A probe that doesn't print is a silent safety net.
        if ok:
            print(f"✅ Upload storage: {message}", flush=True)
            logger.info("upload_dir_writable", detail=message)
        else:
            print(f"🔴 Upload storage: {message}", flush=True)
            logger.error("upload_dir_not_writable", detail=message)


class DocumentIndexProbePhase:
    """#2244: verify the RUNNING PROCESS can write the document index, at boot.

    The index moved onto the mounted volume; a root-owned or missing folder
    there would fail every ingest with nothing saying why. Same shape and same
    two channels as the upload probe above. Non-fatal.
    """

    @staticmethod
    async def startup(app) -> None:
        from services.infrastructure.data_paths import check_document_index_writable

        ok, probe_line = check_document_index_writable()
        app.state.document_index_writable = ok
        if ok:
            print(f"✅ Document index: {probe_line}", flush=True)
            logger.info("document_index_writable", detail=probe_line)
        else:
            print(f"🔴 Document index: {probe_line}", flush=True)
            logger.error("document_index_not_writable", detail=probe_line)


class SchemaValidationPhase:
    """Issue #484: Schema validation at startup

    Validates that SQLAlchemy models match actual database schema.
    Catches model/schema drift before runtime failures occur.

    Can be disabled via PIPER_SKIP_SCHEMA_VALIDATION=1 env var.
    """

    @staticmethod
    async def startup(app) -> None:
        """Validate database schema against models"""
        from services.infrastructure.schema_validator import SchemaValidator, is_validation_disabled

        print("\n" + "=" * 60)
        print("🔍 Issue #484: Database Schema Validation")
        print("=" * 60)

        if is_validation_disabled():
            print("⏭️ Schema validation skipped (PIPER_SKIP_SCHEMA_VALIDATION=1)")
            app.state.schema_validation = {"skipped": True}
            return

        try:
            validator = SchemaValidator()
            result = await validator.validate()
            validator.print_report()

            # Store validation results in app state
            app.state.schema_validation = {
                "is_valid": result.is_valid,
                "tables_checked": result.tables_checked,
                "columns_checked": result.columns_checked,
                "mismatches": len(result.mismatches),
            }

            if not result.is_valid:
                # Log mismatches but don't fail startup (yet)
                # In future, could make this configurable to fail-fast
                print("\n⚠️ WARNING: Schema drift detected!")
                print("Database may not match models. Check logs for details.")
                print("This could cause runtime errors.\n")
            else:
                print("✅ All models match database schema\n")

        except Exception as e:
            print(f"❌ Schema validation failed: {e}")
            print("⚠️ Continuing startup without schema validation\n")
            app.state.schema_validation = {"error": str(e)}


class TokenBlacklistInitPhase:
    """#1808: actually call TokenBlacklist.initialize() — it was never called
    anywhere, so Redis was configured, wired, and permanently unused; every
    blacklist check silently took the database fallback in every environment.

    initialize() is fail-soft by design (Redis down, or the DB-seed failing,
    degrades to database-only mode — slower, never wrong), so this phase never
    blocks startup. The activation is safe because of the #1808 contract inside
    the class: the DB stays the durable record (production's existing
    behavior), Redis becomes a write-through read cache seeded from the DB
    here, so historical revocations survive the switch-on and restarts survive
    Redis flaps.
    """

    @staticmethod
    async def startup(app) -> None:
        try:
            from services.auth.container import AuthContainer

            blacklist = AuthContainer.get_token_blacklist()
            await blacklist.initialize()
            print("🔑 Token blacklist initialized")
        except Exception as e:
            # Belt over the fail-soft: even an unexpected error here must not
            # take the app down — checks fall back to the DB path, which is
            # exactly what every deploy before this phase existed did.
            print(f"⚠️ Token blacklist init failed (database fallback stays active): {e}")


class ServiceRetrievalPhase:
    """Phase 1.5: Get services from ServiceContainer"""

    @staticmethod
    async def startup(app) -> None:
        """Retrieve services from container and store in app state.

        #1116 fix 2026-05-25: orchestration service was deleted in #1094 but
        this phase still hard-required it. The outer except was clobbering
        the successfully-set intent_service + llm_service when orchestration
        get_service raised. Now orchestration is in its own nested try since
        it's expected-absent post-#1094, and the outer except only nulls
        attrs that weren't successfully set.
        """
        # Default to None so the except path doesn't clobber valid attrs
        if not hasattr(app.state, "intent_service"):
            app.state.intent_service = None
        if not hasattr(app.state, "llm_service"):
            app.state.llm_service = None
        if not hasattr(app.state, "orchestration_engine"):
            app.state.orchestration_engine = None

        try:
            print("\n🔧 Phase 1.5: Getting services from ServiceContainer...")

            container = app.state.service_container

            # Get IntentService from container
            intent_service = container.get_service("intent")
            app.state.intent_service = intent_service
            print(f"✅ IntentService retrieved from container")

            # Get LLM service from container (for backward compatibility)
            llm_service = container.get_service("llm")
            app.state.llm_service = llm_service
            print(f"✅ LLM service retrieved from container")

            # Get OrchestrationEngine from container — expected-absent post-#1094
            # (γ-preserve deletion of OrchestrationEngine + WorkflowFactory).
            # Don't let its absence clobber the successfully-retrieved intent +
            # llm services above.
            try:
                orchestration_engine = container.get_service("orchestration")
                app.state.orchestration_engine = orchestration_engine
                print(f"✅ OrchestrationEngine retrieved from container")
            except Exception as oe:
                app.state.orchestration_engine = None
                print(f"⚠️  OrchestrationEngine not in container (expected post-#1094): {oe}")

            print("✅ Phase 1.5: All services retrieved from ServiceContainer\n")

        except Exception as e:
            print(f"❌ Phase 1.5: Failed to get services from container: {e}")
            print("⚠️ Continuing with degraded service availability\n")
            # Only null services we didn't successfully set above (preserves
            # any successful retrievals before the exception).
            if not getattr(app.state, "intent_service", None):
                app.state.intent_service = None
            if not getattr(app.state, "llm_service", None):
                app.state.llm_service = None
            if not getattr(app.state, "orchestration_engine", None):
                app.state.orchestration_engine = None


class WebComponentsInitializationPhase:
    """Phase 4: Web component initialization (templates, parsers, enhancers)"""

    @staticmethod
    async def startup(app) -> None:
        """Initialize web-specific components and store in app state"""
        print("\n" + "=" * 60)
        print("🎨 Phase 4: Initializing Web Components")
        print("=" * 60)

        # #2125: probe the credential store once, at startup, so /health reads it. A bad
        # master key never refuses boot; it reads "unavailable" until the secret is fixed.
        try:
            from services.security.field_encryption import probe_credential_store

            _store = probe_credential_store()
            print(f"   🔐 Credential store: {_store['status']}")
        except Exception as _e:  # never let the probe block startup
            print(f"   🔐 Credential store: probe failed ({type(_e).__name__})")

        try:
            from pathlib import Path

            from fastapi.templating import Jinja2Templates

            from web.personality_integration import PersonalityResponseEnhancer, PiperConfigParser

            # Get project root for template path
            project_root = Path(__file__).parent.parent

            # Initialize Jinja2Templates
            templates = Jinja2Templates(directory=str(project_root / "templates"))
            # #1859: every static tag carries ?v=<deploy sha> so the browser can
            # cache assets for a year and still never serve a stale file across
            # a deploy (the sha changes, the URL changes). Unknown sha → "dev".
            from services.api.health.deploy_identity import _deployed_git_sha

            _sha = _deployed_git_sha() or "unknown"
            templates.env.globals["asset_v"] = "dev" if _sha == "unknown" else _sha[:12]
            app.state.templates = templates
            print("✅ Jinja2Templates initialized")

            # Initialize PiperConfigParser
            config_parser = PiperConfigParser()
            app.state.config_parser = config_parser
            print("✅ PiperConfigParser initialized")

            # Initialize PersonalityResponseEnhancer
            personality_enhancer = PersonalityResponseEnhancer()
            app.state.personality_enhancer = personality_enhancer
            print("✅ PersonalityResponseEnhancer initialized")

            # Get port configuration (for reference - used in __main__)
            from services.configuration.port_configuration_service import get_port_configuration

            port_config = get_port_configuration()
            app.state.port_config = port_config
            print("✅ Port configuration loaded")

            print("✅ Phase 4: Web Components initialized successfully\n")

        except Exception as e:
            print(f"❌ Phase 4: Failed to initialize web components: {e}")
            print("⚠️ Continuing without full web component initialization\n")
            # Set to None so routes can detect missing components
            app.state.templates = None
            app.state.config_parser = None
            app.state.personality_enhancer = None
            app.state.port_config = None


def _mount_plugin_routers_once(app, routers) -> int:
    """Include each plugin router in the app unless one with the same routes is
    already there (``include_router_once``). Returns how many were included now."""
    from web.router_initializer import include_router_once

    return sum(1 for router in routers if include_router_once(app, router))


class PluginInitializationPhase:
    """Phase 3B: Plugin system initialization"""

    @staticmethod
    async def startup(app) -> None:
        """Initialize plugin system and mount plugin routers"""
        print("\n🔌 Phase 3B: Initializing Plugin System...")

        try:
            from services.plugins import get_plugin_registry

            registry = get_plugin_registry()

            # Discover and load enabled plugins from config
            load_results = registry.load_enabled_plugins()

            success_count = sum(1 for success in load_results.values() if success)
            total_count = len(load_results)

            if total_count == 0:
                print("  ⚠️  No plugins enabled in configuration")
            else:
                print(f"  📦 Loaded {success_count}/{total_count} plugin(s)")
                for name, success in load_results.items():
                    status = "✅" if success else "❌"
                    print(f"    {status} {name}")

            # Initialize all registered plugins
            init_results = await registry.initialize_all()

            success_count = sum(1 for success in init_results.values() if success)
            total_count = len(init_results)

            print(f"  ✅ Initialized {success_count}/{total_count} plugin(s)")

            # Mount plugin routers, once per app: this phase runs every time the app's
            # lifespan starts (issue 2585; see `include_router_once`).
            routers = registry.get_routers()
            mounted = _mount_plugin_routers_once(app, routers)

            print(f"  ✅ Mounted {mounted} router(s) ({len(routers) - mounted} already mounted)")

            # Store registry in app state for access
            app.state.plugin_registry = registry

            print(f"✅ Plugin system initialized\n")

        except Exception as e:
            print(f"⚠️ Plugin system initialization failed: {e}")
            print("   Continuing without plugin system\n")
            # Don't fail startup if plugin system has issues
            app.state.plugin_registry = None

    @staticmethod
    async def shutdown(app) -> None:
        """Shutdown plugin system"""
        print("\n🔌 Shutting down Plugin System...")

        if hasattr(app.state, "plugin_registry") and app.state.plugin_registry:
            try:
                shutdown_results = await app.state.plugin_registry.shutdown_all()
                success_count = sum(1 for success in shutdown_results.values() if success)
                print(f"✅ Plugin shutdown: {success_count}/{len(shutdown_results)} successful")
            except Exception as e:
                print(f"⚠️ Plugin shutdown error: {e}")

        print("🛑 Plugin system shutdown complete")


class BackgroundCleanupPhase:
    """Background cleanup job for token blacklist (Issue #227 - CORE-USERS-JWT)"""

    @staticmethod
    async def startup(app) -> None:
        """Start background cleanup job for token blacklist"""
        print("\n🧹 Starting Background Cleanup Job...")
        try:
            import asyncio

            from services.scheduler.blacklist_cleanup_job import BlacklistCleanupJob

            cleanup_job = BlacklistCleanupJob(interval_hours=24)
            cleanup_task = asyncio.create_task(cleanup_job.start())

            # Store in app state for shutdown
            app.state.blacklist_cleanup_job = cleanup_job
            app.state.blacklist_cleanup_task = cleanup_task

            print("✅ Blacklist cleanup job started (runs every 24 hours)")
        except Exception as e:
            print(f"⚠️ Failed to start blacklist cleanup job: {e}")
            print("   Continuing without background cleanup\n")

    @staticmethod
    async def shutdown(app) -> None:
        """Shutdown background cleanup job"""
        print("\n🧹 Shutting down Background Cleanup Job...")
        if hasattr(app.state, "blacklist_cleanup_job") and app.state.blacklist_cleanup_job:
            try:
                await app.state.blacklist_cleanup_job.stop()
                print("✅ Blacklist cleanup job stopped")
            except Exception as e:
                print(f"⚠️ Cleanup job shutdown error: {e}")

        print("🛑 Background cleanup shutdown complete")


class AttentionDecayPhase:
    """Background job for attention decay updates (Issue #365 - SLACK-ATTENTION-DECAY)

    Implements Pattern-048: Periodic Background Job
    """

    @staticmethod
    async def startup(app) -> None:
        """Start attention decay background job"""
        print("\n⏱️ Starting Attention Decay Job...")
        try:
            import asyncio

            from services.integrations.slack.attention_model import AttentionModel
            from services.scheduler.attention_decay_job import AttentionDecayJob

            # Create attention model for decay tracking
            # Note: This creates a dedicated model instance for the decay job
            # In production, this could be shared via ServiceContainer
            attention_model = AttentionModel()

            decay_job = AttentionDecayJob(
                attention_model=attention_model,
                interval_minutes=5,  # Default, can be configured
            )
            decay_task = asyncio.create_task(decay_job.start())

            # Store in app state for shutdown
            app.state.attention_decay_job = decay_job
            app.state.attention_decay_task = decay_task

            print("✅ Attention decay job started (runs every 5 minutes)")
        except Exception as e:
            print(f"⚠️ Failed to start attention decay job: {e}")
            print("   Continuing without attention decay updates\n")

    @staticmethod
    async def shutdown(app) -> None:
        """Shutdown attention decay job"""
        print("\n⏱️ Shutting down Attention Decay Job...")
        if hasattr(app.state, "attention_decay_job") and app.state.attention_decay_job:
            try:
                await app.state.attention_decay_job.stop()
                print("✅ Attention decay job stopped")
            except Exception as e:
                print(f"⚠️ Attention decay job shutdown error: {e}")

        print("🛑 Attention decay shutdown complete")


class GitHubAppRefreshPhase:
    """#2342 (Arch 2026-11-12 06:52): background refresh of GitHub App grants, so the
    decrypt-only MCP app nearly always finds a live token. Each pass is a no-op outside
    App mode and in a scoped process, so the job is safe to start everywhere."""

    @staticmethod
    async def startup(app) -> None:
        try:
            import asyncio

            from services.scheduler.github_app_refresh_job import GitHubAppRefreshJob

            job = GitHubAppRefreshJob()
            task = asyncio.create_task(job.start())
            app.state.github_app_refresh_job = job
            app.state.github_app_refresh_task = task
            print("✅ GitHub App grant refresh job started (every 30 minutes; App mode only)")
        except Exception as e:
            print(f"⚠️ Failed to start GitHub App grant refresh job: {e}")

    @staticmethod
    async def shutdown(app) -> None:
        job = getattr(app.state, "github_app_refresh_job", None)
        if job:
            try:
                await job.stop()
            except Exception as e:
                print(f"⚠️ GitHub App grant refresh job shutdown error: {e}")


class EthicsAuditCleanupPhase:
    """Issue #1018 Phase 2: scheduled retention sweep for ethics_audit_log table.

    Sibling pattern to BackgroundCleanupPhase + AttentionDecayPhase.
    Includes the post-#948 task-cancellation hygiene (start() captures
    asyncio.current_task(); stop() cancels-and-awaits) so shutdown is
    sub-second on Ctrl-C.
    """

    @staticmethod
    async def startup(app) -> None:
        print("\n📜 Starting Ethics Audit Cleanup Job...")
        try:
            import asyncio

            from services.scheduler.ethics_audit_cleanup_job import EthicsAuditCleanupJob

            cleanup_job = EthicsAuditCleanupJob(interval_hours=24, retention_days=90)
            cleanup_task = asyncio.create_task(cleanup_job.start())
            app.state.ethics_audit_cleanup_job = cleanup_job
            app.state.ethics_audit_cleanup_task = cleanup_task

            print("✅ Ethics audit cleanup job started (runs every 24 hours; 90-day retention)")
        except Exception as e:
            print(f"⚠️ Failed to start ethics audit cleanup job: {e}")
            print("   Continuing without scheduled retention sweep\n")

    @staticmethod
    async def shutdown(app) -> None:
        print("\n📜 Shutting down Ethics Audit Cleanup Job...")
        if hasattr(app.state, "ethics_audit_cleanup_job") and app.state.ethics_audit_cleanup_job:
            try:
                await app.state.ethics_audit_cleanup_job.stop()
                print("✅ Ethics audit cleanup job stopped")
            except Exception as e:
                print(f"⚠️ Ethics audit cleanup shutdown error: {e}")
        print("🛑 Ethics audit cleanup shutdown complete")


class McpClientPrunePhase:
    """Issue 2643: daily prune of registered applications that were never connected.
    Same shape as ``EthicsAuditCleanupPhase``. The job starts in dry-run (it logs a count
    and deletes nothing) until HOST has read that count."""

    @staticmethod
    async def startup(app) -> None:
        print("\n🧹 Starting registered-application prune job...")
        try:
            import asyncio

            from services.scheduler.mcp_client_prune_job import McpClientPruneJob

            job = McpClientPruneJob(interval_hours=24)
            app.state.mcp_client_prune_job = job
            app.state.mcp_client_prune_task = asyncio.create_task(job.start())
            print(f"✅ Registered-application prune job started (dry run: {job.dry_run})")
        except Exception as e:
            print(f"⚠️ Failed to start the registered-application prune job: {e}")
            print("   Continuing without it\n")

    @staticmethod
    async def shutdown(app) -> None:
        job = getattr(app.state, "mcp_client_prune_job", None)
        if job:
            try:
                await job.stop()
            except Exception as e:
                print(f"⚠️ Registered-application prune shutdown error: {e}")


class OutputFilterWiringPhase:
    """Issue #1017 Phase 2.3: attach the OutputFilter to the module-level LLMClient.

    Output filtering can't construct at module-import time because
    BoundaryEnforcer pulls in config + audit_transparency dependencies
    that aren't ready at import. Doing it in a startup phase keeps the
    eager-import surface clean while still wiring before the first
    LLM call.

    On wiring failure the LLM client continues to operate WITHOUT
    filtering (graceful degradation). The failure is logged loudly so
    operators see the gap; the alternative — failing startup entirely
    — would be a worse outage shape for a defense-in-depth layer.
    """

    @staticmethod
    async def startup(app) -> None:
        print("\n🛡  Wiring OutputFilter into LLMClient...")
        try:
            from services.ethics.output_filter import build_default_output_filter
            from services.llm.clients import llm_client

            output_filter = build_default_output_filter()
            llm_client.set_output_filter(output_filter)

            app.state.output_filter = output_filter
            print("✅ OutputFilter wired (PII + secrets + boundary categories)")
        except Exception as e:
            print(f"⚠️ Failed to wire OutputFilter: {e}")
            print("   LLM outputs will pass through UNFILTERED until the next startup\n")

    @staticmethod
    async def shutdown(app) -> None:
        # No teardown needed — filter is stateless aside from the
        # BoundaryEnforcer reference, which has its own lifecycle.
        pass


class CompostingSchedulerPhase:
    """Issue #1035 Phase 5: scheduled composting cycle ("filing dreams").

    Wraps `services.mux.composting_scheduler.CompostingScheduler` in
    `services.scheduler.composting_scheduler_job.CompostingSchedulerJob` and
    runs it as a startup-managed lifecycle task. The scheduler ticks every
    hour by default; `maybe_run()` decides whether the tick actually runs a
    composting cycle (quiet-hours + min_pending + min_interval gates per
    `composting-experience-design.md`).

    Sibling pattern to `EthicsAuditCleanupPhase` (#1018 Phase 2). Includes
    post-#948 task-cancellation hygiene so shutdown is sub-second.

    Each instance constructs its own CompostBin + CompostingPipeline +
    CompostingScheduler. CompostBin is in-memory and starts empty on each
    boot — per audit Q1 (May 3) the queue is rebuilt from candidate-objects
    on demand rather than persisted across restarts. Insights themselves
    persist via the InsightJournal repository (#1035 Phase 4).
    """

    @staticmethod
    async def startup(app) -> None:
        print("\n🌱 Starting Composting Scheduler Job...")
        try:
            import asyncio

            from services.mux.compost_bin import CompostBin
            from services.mux.composting_pipeline import (
                CompostingPipeline,
                InsightJournal,
            )
            from services.mux.composting_scheduler import (
                CompostingSchedule,
                CompostingScheduler,
            )
            from services.scheduler.composting_scheduler_job import (
                CompostingSchedulerJob,
            )

            # Build the domain stack
            compost_bin = CompostBin()
            journal = InsightJournal()  # repository-backed (#1035 Phase 4)
            pipeline = CompostingPipeline(journal=journal)
            schedule = CompostingSchedule()  # quiet_hours=[2,3,4] default per spec
            scheduler = CompostingScheduler(
                compost_bin=compost_bin,
                pipeline=pipeline,
                schedule=schedule,
            )

            # Wrap in the runtime job
            job = CompostingSchedulerJob(
                scheduler=scheduler,
                interval_seconds=3600,  # tick every hour; gates decide whether to run
            )
            task = asyncio.create_task(job.start())
            app.state.composting_scheduler_job = job
            app.state.composting_scheduler_task = task
            # Expose the bin so callers (object-archival paths, etc.) can add
            # candidate objects later. Kept on app.state for now until a more
            # formal contributor surface is designed.
            app.state.compost_bin = compost_bin

            print(
                "✅ Composting scheduler started " "(ticks hourly; quiet-hours composting per spec)"
            )
        except Exception as e:
            print(f"⚠️ Failed to start composting scheduler: {e}")
            print("   Continuing without scheduled composting\n")

    @staticmethod
    async def shutdown(app) -> None:
        print("\n🌱 Shutting down Composting Scheduler Job...")
        if hasattr(app.state, "composting_scheduler_job") and app.state.composting_scheduler_job:
            try:
                await app.state.composting_scheduler_job.stop()
                print("✅ Composting scheduler stopped")
            except Exception as e:
                print(f"⚠️ Composting scheduler shutdown error: {e}")
        print("🛑 Composting scheduler shutdown complete")


class SlackSocketModePhase:
    """#1129: Slack inbound via Socket Mode (rebuild of the Oct-2025-removed
    webhook path, PM path C). Starts only when fully configured (app-level
    token + a user-scoped bot token) — honest absence otherwise. Setup UX gap
    tracked in #1201."""

    @staticmethod
    async def startup(app) -> None:
        try:
            container = getattr(app.state, "service_container", None)
            if not container:
                print("⚠️ Slack Socket Mode skipped: no service container")
                return
            intent_service = container.get_service("intent")
            from services.integrations.slack.socket_mode_runner import build_runner

            runner = await build_runner(intent_service)
            if runner is None:
                print("ℹ️ Slack inbound (Socket Mode) not configured — skipping (see #1201)")
                return
            await runner.start()
            app.state.slack_socket_runner = runner
            print("✅ Slack inbound connected (Socket Mode) — DM or @mention the bot")
        except Exception as e:
            print(f"⚠️ Failed to start Slack Socket Mode: {e}")
            print("   Continuing without Slack inbound\n")

    @staticmethod
    async def shutdown(app) -> None:
        runner = getattr(app.state, "slack_socket_runner", None)
        if runner:
            print("🔌 Disconnecting Slack Socket Mode...")
            await runner.stop()


class LoopWatchdogPhase:
    """#2101: a daemon thread that logs the main thread's stack when the event loop
    stops answering for more than STALL_SECONDS (services/infrastructure/loop_watchdog.py).
    Last phase, so a slow phase before it is not read as a stall."""

    @staticmethod
    async def startup(app) -> None:
        try:
            from services.infrastructure.loop_watchdog import LoopWatchdog

            watchdog = LoopWatchdog()
            watchdog.start()
            app.state.loop_watchdog = watchdog
        except Exception as e:  # silent-ok: #2101 — an instrument must never block startup; logged, app continues without it
            print(f"⚠️  Event-loop watchdog not started: {e}")

    @staticmethod
    async def shutdown(app) -> None:
        watchdog = getattr(app.state, "loop_watchdog", None)
        if watchdog is not None:
            try:
                await watchdog.stop()
            except Exception as e:  # silent-ok: #2101 — shutdown must not raise over an instrument
                print(f"⚠️  Event-loop watchdog stop failed: {e}")


class StartupManager:
    """Orchestrates all startup phases in sequence"""

    def __init__(self, app):
        """Initialize startup manager"""
        self.app = app
        self.phases = [
            DatabaseEnginePhase,  # 2582 step 2: the engine is built on the serving loop, first
            ServiceContainerPhase,
            ConfigValidationPhase,
            UploadStorageProbePhase,  # #1656: loud boot signal when UPLOAD_DIR is unwritable
            DocumentIndexProbePhase,  # #2244: the same signal for the document index
            SchemaValidationPhase,  # Issue #484: Validate models match DB schema
            TokenBlacklistInitPhase,  # #1808: light the Redis cache (seeded, write-through)
            ServiceRetrievalPhase,
            WebComponentsInitializationPhase,
            PluginInitializationPhase,
            BackgroundCleanupPhase,
            AttentionDecayPhase,  # Issue #365: SLACK-ATTENTION-DECAY
            EthicsAuditCleanupPhase,  # Issue #1018 Phase 2: ethics_audit_log retention sweep
            McpClientPrunePhase,  # Issue 2643: never-connected registered applications
            OutputFilterWiringPhase,  # Issue #1017 Phase 2.3: attach OutputFilter to LLMClient
            CompostingSchedulerPhase,  # Issue #1035 Phase 5: insight composting cycle
            GitHubAppRefreshPhase,  # #2342: background refresh of GitHub App grants
            SlackSocketModePhase,  # Issue #1129: Slack inbound (Socket Mode)
            LoopWatchdogPhase,  # #2101: name the call that blocks the event loop
        ]

    async def startup(self) -> None:
        """Execute all startup phases"""
        for phase_class in self.phases:
            await phase_class.startup(self.app)

        # #2362 (Arch): the URL redaction filter goes on every log handler. main.py
        # installs it before serving; this runs it again at the END of startup, for any
        # handler a phase created, and for a start that did not come through main.py
        # (``uvicorn web.app:app``). Idempotent, and it never blocks startup.
        try:
            from services.infrastructure.logging.url_redaction import (
                install_root_redaction_filter,
                install_url_redaction_filter,
            )

            install_url_redaction_filter()
            install_root_redaction_filter()  # also covers every handler that exists now
        except Exception as _e:  # pragma: no cover
            print(f"   ⚠️ log redaction re-install failed ({type(_e).__name__})")

        print("🚀 Web server startup complete")

    async def shutdown(self) -> None:
        """Execute all shutdown phases in reverse order"""
        # Shutdown in reverse order of startup
        for phase_class in reversed(self.phases):
            if hasattr(phase_class, "shutdown"):
                await phase_class.shutdown(self.app)

        print("🛑 Web server shutdown complete")

    @asynccontextmanager
    async def lifespan_context(self):
        """Context manager for FastAPI lifespan"""
        await self.startup()
        yield
        await self.shutdown()


@asynccontextmanager
async def lifespan(app):
    """
    FastAPI lifespan context manager for startup/shutdown events
    Delegates to StartupManager for orchestration of startup phases
    """
    manager = StartupManager(app)
    async with manager.lifespan_context():
        yield
