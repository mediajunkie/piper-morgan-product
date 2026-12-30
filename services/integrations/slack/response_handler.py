"""
Slack Response Handler
Spatial-to-Intent bridge maintaining metaphor purity for complete integration flow.

This handler processes spatial events through the complete Piper Morgan pipeline:
1. Receives spatial events with integer positions
2. Maps back to Slack context via adapter
3. Creates intents from spatial events
4. Dispatches EXECUTION intents via intent_service direct dispatch (task_type
   registry, Pattern-072) — #1094 deleted the prior OrchestrationEngine chain
5. Routes responses back to Slack with proper targeting
"""

import contextlib
import logging
import time
from collections import defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from uuid import UUID

import structlog

from services.domain.models import Intent, SpatialEvent
from services.integrations.slack.slack_client import SlackClient
from services.integrations.slack.spatial_adapter import SlackSpatialAdapter
from services.intent_service.classifier import IntentClassifier
from services.llm.request_key import LLMKeyRequiredError, request_api_key
from services.security.consequential_outcomes import (
    slack_send_error_outcome as _slack_send_error_outcome,
)
from services.security.consequential_outcomes import (
    slack_send_outcome as _slack_send_audit_outcome,
)
from services.shared_types import IntentCategory
from services.utils.utterance_log import utterance_preview

logger = logging.getLogger(__name__)


def _is_direct_message(slack_context: Dict[str, Any]) -> bool:
    """True when the Slack conversation is a direct message with Piper, where the sender
    is the only reader. Slack's direct-message channel ids start with ``D``.

    The channel id is the only evidence taken. An ``is_dm`` flag in the context is not
    read: nothing in the app sets it, and a wrong ``True`` would post a spending-limit
    line where a whole channel reads it (HOST and Arch, 2026-12-19)."""
    channel = slack_context.get("channel_id")
    return isinstance(channel, str) and channel.startswith("D")


def _looks_like_slack_member_id(value: Any) -> bool:
    """A Slack member id (``U…`` or ``W…``), not a Piper account id or an empty value."""
    return isinstance(value, str) and len(value) > 1 and value[0] in ("U", "W")


def _split_spend_lines(text: str, lines: List[str]) -> Tuple[str, Optional[str]]:
    """Issue 2547: take the recorded spending-limit lines off the end of a reply.

    ``lines`` are what the producer recorded (``IntentProcessingResult.spend_lines``),
    appended last, each after a blank line, or one line that is the whole reply. Returns
    ``(text for the channel, text for the sender)``; the sender's text is the lines
    exactly as recorded, joined by a blank line.

    Nothing is recognised by wording here. When the exact suffix is not there:
    - the reply IS the lines: nothing for the channel;
    - a recorded line appears elsewhere in the reply: the whole reply goes to the
      sender and nothing to the channel (it must not be posted, and it can't be cut);
    - no recorded line appears at all: ``(text, None)``; the caller posts the reply as
      it is and sends the sender nothing.
    """
    joined = "\n\n".join(lines)
    if text == joined:
        return "", joined
    suffix = "\n\n" + joined
    if text.endswith(suffix):
        return text[: -len(suffix)], joined
    if any(line in text for line in lines):
        return "", text
    return text, None


# Circuit breaker for duplicate events (Emergency Fix 1)
PROCESSED_EVENTS: Set[str] = set()
LAST_CLEANUP = time.time()

# Rate limiting for workflow creation (Emergency Fix 3)
from collections import defaultdict

WORKFLOW_RATE_LIMIT = defaultdict(list)  # user_id -> timestamps
MAX_WORKFLOWS_PER_MINUTE = 3

# PM-079-SUB: Message consolidation tracking
MESSAGE_CONSOLIDATION_BUFFER: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
CONSOLIDATION_TIMEOUT = 5.0  # seconds
CONSOLIDATION_MAX_MESSAGES = 5


async def is_duplicate_event(slack_context: Dict[str, Any]) -> bool:
    """
    Check if we've already processed this Slack event to prevent runaway workflows.

    Emergency fix to prevent processing the same Slack event multiple times
    which was causing 80+ unwanted GitHub issues.
    """
    global LAST_CLEANUP

    # Get unique event identifier from Slack context
    event_id = (
        slack_context.get("original_timestamp")
        or slack_context.get("ts")
        or slack_context.get("client_msg_id")
        or ""
    )

    if not event_id:
        logger.warning("No event ID found in Slack context - allowing processing")
        return False

    # Check if already processed
    if event_id in PROCESSED_EVENTS:
        logger.warning(f"🚨 EMERGENCY CIRCUIT BREAKER: Duplicate event detected: {event_id}")
        return True

    # Add to processed set
    PROCESSED_EVENTS.add(event_id)
    logger.info(f"✅ Event {event_id} marked as processed ({len(PROCESSED_EVENTS)} total)")

    # Cleanup old events every 5 minutes to prevent memory leak
    current_time = time.time()
    if current_time - LAST_CLEANUP > 300:  # 5 minutes
        if len(PROCESSED_EVENTS) > 100:
            # Keep only recent 50 events
            PROCESSED_EVENTS.clear()
            LAST_CLEANUP = current_time
            logger.info("🧹 Cleared processed events cache to prevent memory leak")

    return False


def check_workflow_rate_limit(user_id: str) -> bool:
    """
    Check if user has exceeded workflow creation rate limit.

    Emergency fix to prevent workflow spam causing 80+ unwanted GitHub issues.
    """
    current_time = time.time()
    user_timestamps = WORKFLOW_RATE_LIMIT[user_id]

    # Remove timestamps older than 1 minute
    user_timestamps[:] = [ts for ts in user_timestamps if current_time - ts < 60]

    # Check if under limit
    if len(user_timestamps) >= MAX_WORKFLOWS_PER_MINUTE:
        logger.warning(
            f"🚨 EMERGENCY RATE LIMIT: User {user_id} exceeded {MAX_WORKFLOWS_PER_MINUTE} workflows per minute"
        )
        return False

    # Add current timestamp
    user_timestamps.append(current_time)
    logger.info(
        f"✅ Workflow rate check passed for user {user_id} ({len(user_timestamps)}/{MAX_WORKFLOWS_PER_MINUTE})"
    )
    return True


class SlackResponseHandler:
    """
    Handles complete flow from spatial events to Slack responses.

    Maintains spatial metaphor purity by using adapter for context mapping
    while enabling full integration with Piper Morgan's intent and orchestration systems.
    """

    def __init__(
        self,
        spatial_adapter: Optional[SlackSpatialAdapter] = None,
        intent_classifier: Optional[IntentClassifier] = None,
        slack_client: Optional[SlackClient] = None,
        intent_service: Optional[Any] = None,
    ):
        """Initialize SlackResponseHandler with dependency injection and graceful fallbacks.

        #1094 (2026-05-15): EXECUTION-intent dispatch flows through ``intent_service``
        (direct dispatch via task_type registry, Pattern-072). Lazy-initialized on
        first use to avoid circular-import-at-construction issues with the intent
        module.
        """
        logger = structlog.get_logger()

        try:
            # Initialize spatial adapter with fallback
            if spatial_adapter is None:
                logger.info("Initializing SlackSpatialAdapter with defaults")
                spatial_adapter = SlackSpatialAdapter()
            self.spatial_adapter = spatial_adapter

            # Initialize intent classifier with fallback
            if intent_classifier is None:
                logger.info("Initializing IntentClassifier with defaults")
                intent_classifier = IntentClassifier()
            self.intent_classifier = intent_classifier

            self._intent_service = intent_service

            # Initialize Slack client with fallback.
            # #1110: SlackClient requires a user_id at construction (ADR-058),
            # but this handler is built once with no user context (user_id is
            # per inbound event, available later in slack_context). So the
            # default client is the SlackIntegrationRouter — a startup singleton
            # that builds its per-user SlackClient lazily per send. This also
            # matches the production path, where SlackWebhookRouter injects the
            # router here. The send sites pass user_id from slack_context.
            if slack_client is None:
                logger.info("Initializing SlackIntegrationRouter with defaults")
                from services.integrations.slack.config_service import SlackConfigService
                from services.integrations.slack.slack_integration_router import (
                    SlackIntegrationRouter,
                )

                config_service = SlackConfigService()
                slack_client = SlackIntegrationRouter(config_service)
            self.slack_client = slack_client

            # Keep original logger for backward compatibility
            self.logger = logging.getLogger(__name__)

            logger.info("SlackResponseHandler initialized successfully with dependency injection")

        except ImportError as e:
            logger.error(f"Failed to import required Slack dependencies: {e}")
            logger.warning("SlackResponseHandler will operate in degraded mode")
            # Set minimal defaults to prevent hanging
            self.spatial_adapter = None
            self.intent_classifier = None
            self._intent_service = None
            self.slack_client = None
            self.logger = logging.getLogger(__name__)

        except Exception as e:
            logger.error(f"Failed to initialize SlackResponseHandler dependencies: {e}")
            from services.api.errors import SlackInitializationError

            raise SlackInitializationError(
                f"SlackResponseHandler initialization failed: {e}"
            ) from e

    @property
    def intent_service(self):
        """Lazy-load IntentService to avoid circular-import-at-construction issues.

        #1094 γ-preserve: IntentService is the canonical dispatch path for
        EXECUTION intents (replacing the engine + WorkflowFactory chain that
        silently failed for 8 of 14 WorkflowTypes).
        """
        if self._intent_service is None:
            from services.intent.intent_service import IntentService

            self._intent_service = IntentService()
        return self._intent_service

    def _get_consolidation_key(self, slack_context: Dict[str, Any]) -> str:
        """Generate unique key for message consolidation based on channel and thread"""
        channel_id = slack_context.get("channel_id", "unknown")
        thread_ts = slack_context.get("thread_ts", "main")
        return f"{channel_id}:{thread_ts}"

    def _add_to_consolidation_buffer(
        self, message_data: Dict[str, Any], slack_context: Dict[str, Any]
    ) -> None:
        """Add message to consolidation buffer for potential grouping"""
        consolidation_key = self._get_consolidation_key(slack_context)
        message_data["timestamp"] = time.time()
        MESSAGE_CONSOLIDATION_BUFFER[consolidation_key].append(message_data)

        # Limit buffer size
        if len(MESSAGE_CONSOLIDATION_BUFFER[consolidation_key]) > CONSOLIDATION_MAX_MESSAGES:
            MESSAGE_CONSOLIDATION_BUFFER[consolidation_key] = MESSAGE_CONSOLIDATION_BUFFER[
                consolidation_key
            ][-CONSOLIDATION_MAX_MESSAGES:]

        self.logger.debug(f"Added message to consolidation buffer for {consolidation_key}")

    def _should_consolidate_messages(self, consolidation_key: str) -> bool:
        """Determine if messages should be consolidated based on timing and count"""
        messages = MESSAGE_CONSOLIDATION_BUFFER.get(consolidation_key, [])
        if len(messages) < 2:
            return False

        # Check if messages are within consolidation timeout
        current_time = time.time()
        recent_messages = [
            msg for msg in messages if current_time - msg["timestamp"] <= CONSOLIDATION_TIMEOUT
        ]

        return len(recent_messages) >= 2

    def _format_consolidated_message(
        self, messages: List[Dict[str, Any]], slack_context: Dict[str, Any]
    ) -> str:
        """Format multiple messages into a single consolidated response"""
        if not messages:
            return ""

        # Extract main workflow result (most recent or most important)
        main_message = messages[-1]  # Most recent
        main_content = main_message.get("content", "")

        # Count different types of messages
        workflow_results = [msg for msg in messages if msg.get("type") == "workflow_result"]
        simple_responses = [
            msg for msg in messages if msg.get("type") in ["simple_response", "query_response"]
        ]

        # Build consolidated message
        consolidated_parts = []

        # Main workflow completion message
        if workflow_results:
            main_workflow = workflow_results[-1]
            workflow_content = main_workflow.get("content", "")
            if workflow_content:
                consolidated_parts.append(f"🤖 {workflow_content}")

        # Add summary of additional actions
        if len(messages) > 1:
            additional_count = len(messages) - 1
            if additional_count == 1:
                consolidated_parts.append("   📋 1 additional action completed")
            else:
                consolidated_parts.append(f"   📋 {additional_count} additional actions completed")

        # Add thread/reaction hint for detailed information
        if len(messages) > 1:
            consolidated_parts.append("   💬 Reply with 'details' for full breakdown")

        return "\n".join(consolidated_parts)

    def _clear_consolidation_buffer(self, consolidation_key: str) -> None:
        """Clear consolidation buffer for a specific key"""
        if consolidation_key in MESSAGE_CONSOLIDATION_BUFFER:
            del MESSAGE_CONSOLIDATION_BUFFER[consolidation_key]
            self.logger.debug(f"Cleared consolidation buffer for {consolidation_key}")

    async def _send_consolidated_response(
        self, slack_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Send consolidated response if conditions are met"""
        consolidation_key = self._get_consolidation_key(slack_context)

        if not self._should_consolidate_messages(consolidation_key):
            return None

        messages = MESSAGE_CONSOLIDATION_BUFFER[consolidation_key]
        consolidated_content = self._format_consolidated_message(messages, slack_context)

        if not consolidated_content:
            return None

        # Prepare Slack message parameters
        message_params = {
            "channel": slack_context.get("channel_id"),
            "text": consolidated_content,
        }

        # Add thread targeting if in thread
        thread_ts = slack_context.get("thread_ts")
        if thread_ts:
            message_params["thread_ts"] = thread_ts

        # #1110: resolve outbound credentials by the CONNECTOR-OWNER's Piper
        # user_id (not the sender's Slack user_id). Harmless for a raw
        # SlackClient (ignores the kwarg; user_id was bound at construction).
        message_params["user_id"] = slack_context.get("connector_user_id") or slack_context.get(
            "user_id"
        )

        # Send consolidated message. #1680: the consequential row is written right
        # after the call, on every outcome; credits_spent=False (no LLM call here).
        from services.security.audit_logger import audit_logger

        _audit_kwargs: Dict[str, Any] = {
            "site": "slack.response.consolidated",
            "user_id": message_params["user_id"],
            "resource_type": "slack_channel",
            "resource_id": slack_context.get("channel_id"),
            "message": f"Slack consolidated reply ({len(messages)} messages)",
            "credits_spent": False,
        }
        try:
            response = await self.slack_client.send_message(**message_params)
        except Exception as _send_err:
            _a_status, _a_details = _slack_send_error_outcome(_send_err)
            await audit_logger.log_consequential_action(
                status=_a_status, details=_a_details, **_audit_kwargs
            )
            raise
        _a_status, _a_details = _slack_send_audit_outcome(response)
        await audit_logger.log_consequential_action(
            status=_a_status, details=_a_details, **_audit_kwargs
        )

        # Clear buffer after sending
        self._clear_consolidation_buffer(consolidation_key)

        self.logger.info(
            f"Sent consolidated response ({len(messages)} messages) to channel {slack_context.get('channel_id')}"
        )

        return {
            "slack_response": response,
            "target_channel": slack_context.get("channel_id"),
            "thread_ts": thread_ts,
            "response_content": consolidated_content,
            "consolidated_count": len(messages),
        }

    async def handle_spatial_event(self, spatial_event: SpatialEvent) -> Optional[Dict[str, Any]]:
        """
        Process spatial event through complete integration flow.

        Args:
            spatial_event: SpatialEvent with integer positioning from spatial adapter

        Returns:
            Response result if successful, None if no response needed
        """
        try:
            # Step 1: Get original Slack context from adapter using object position
            slack_context = await self._get_slack_context_from_spatial_event(spatial_event)
            if not slack_context:
                self.logger.warning(f"No Slack context found for spatial event {spatial_event.id}")
                return None

            # EMERGENCY FIX 1: Check for duplicate events to prevent runaway workflows
            if await is_duplicate_event(slack_context):
                self.logger.info(
                    f"🚨 SKIPPING duplicate event - prevented runaway workflow for {spatial_event.id}"
                )
                return None

            # #1809: resolve the acting principal and their OWN LLM key BEFORE the
            # pipeline runs — classification (step 2) and dispatch (step 3) both
            # reach the LLM, and unbound no longer falls back to the server's key
            # (PM ruling, #1812: the server key is not a real concept). The key
            # spent on an inbound Slack turn is the SENDER'S: the Slack caller
            # resolved to a Piper principal via slack_identities (#1466), and
            # #1822 widens that to the PROVIDER-KEYED binding (whichever of their
            # stored anthropic/openai keys exist), reusing the exact same
            # expansion the web routes make (#1819's expand_llm_key_binding) —
            # see `_fetch_sender_llm_key_binding`. Unlinked or keyless senders are
            # NOT bound — non-LLM turns (help/ping/status templates) still work,
            # and the first actual LLM touch raises `LLMKeyRequiredError`,
            # converted below into an honest Slack reply instead of a silent
            # operator spend.
            piper_user_id = await self._resolve_piper_principal(
                slack_context.get("user_id"), slack_context.get("workspace_id")
            )
            if piper_user_id:
                # Stash for _process_through_orchestration — one resolution per event.
                slack_context["piper_user_id"] = piper_user_id
            sender_key_binding = await self._fetch_sender_llm_key_binding(piper_user_id)

            try:
                with contextlib.ExitStack() as stack:
                    if sender_key_binding:
                        # Bound only when the sender actually has AT LEAST ONE
                        # provider key. (Binding None raises since #1812 step 5 —
                        # the operator seam it once encoded is deleted.)
                        stack.enter_context(
                            request_api_key(sender_key_binding, account_id=piper_user_id)
                        )

                        # Issue 2547 (Arch, mail 01M98HY5Y2): the same check before the
                        # turn as the chat route. At or past the sender's own spending
                        # limit, or with a count that can't be read, no step of the
                        # pipeline runs and the reply is CXO's first form.
                        from services.llm.account_spend_words import precheck_line
                        from services.llm.spend_cap import precheck_account_turn

                        spend_stop = await precheck_account_turn()
                        if spend_stop is not None:
                            self.logger.warning(
                                "slack_spend_refusal_2547: sender "
                                f"(piper: {piper_user_id}) stopped before the turn: {spend_stop}"
                            )
                            _stop_line = precheck_line(spend_stop)
                            return await self._send_slack_response(
                                {
                                    "type": "query_response",
                                    "content": _stop_line,
                                    "spend_lines": [_stop_line],
                                    "spend_lines_whole": True,
                                },
                                slack_context,
                            )

                    # Step 2: Create intent from spatial event with preserved context
                    intent = await self._create_intent_from_spatial_event(
                        spatial_event, slack_context
                    )
                    if not intent:
                        self.logger.debug(
                            f"No intent created for spatial event {spatial_event.event_type}"
                        )
                        return None

                    self.logger.info(
                        f"SLACK_PIPELINE: Intent classified as {intent.category.value} - "
                        f"Action: {intent.action}, Confidence: {intent.confidence:.2f}, "
                        f"Channel: {slack_context.get('channel_id')}"
                    )

                    # Step 3: Dispatch via intent_service (post-#1094 direct dispatch)
                    workflow_result = await self._process_through_orchestration(
                        intent, slack_context
                    )
                    if not workflow_result:
                        self.logger.debug(f"No workflow result for intent {intent.action}")
                        return None

                    self.logger.info(
                        f"SLACK_PIPELINE: Workflow creation result: SUCCESS - "
                        f"Type: {workflow_result.get('type', 'unknown')}, "
                        f"Workflow ID: {workflow_result.get('workflow_id', 'N/A')}"
                    )

                    # Step 4: Send response back to Slack with proper targeting
                    response_result = await self._send_slack_response(
                        workflow_result, slack_context
                    )
            except LLMKeyRequiredError as key_err:
                # #1809: the turn needed the LLM and this sender has no key it is
                # entitled to spend. Refuse HONESTLY in-channel — never fall
                # through to the generic error swallow below, and never the
                # server's key. (Caught HERE, inside the slack_context-narrowed
                # scope, so the refusal always has a context to reply into.)
                return await self._send_llm_key_refusal(key_err, slack_context)

            self.logger.info(
                f"✅ COMPLETE INTEGRATION SUCCESS: {spatial_event.event_type} -> "
                f"{intent.action} -> workflow -> response sent to {slack_context.get('channel_id')}"
            )

            return response_result

        except Exception as e:
            self.logger.error(f"Error handling spatial event {spatial_event.id}: {e}")
            return None

    async def _get_slack_context_from_spatial_event(
        self, spatial_event: SpatialEvent
    ) -> Optional[Dict[str, Any]]:
        """
        Get original Slack context from spatial event using adapter.

        Maps from spatial event's object_position back to Slack timestamp,
        then retrieves full context for response routing.
        """
        try:
            # Use object_position to find original Slack timestamp via adapter
            if spatial_event.object_position is None:
                self.logger.warning(f"Spatial event {spatial_event.id} has no object_position")
                return None

            # Get all position mappings to find the one matching our spatial event
            # Since we need reverse lookup by position, we'll search through adapter mappings
            slack_timestamp = None

            # Check adapter's position mappings to find matching timestamp
            async with self.spatial_adapter._lock:
                for timestamp, position in self.spatial_adapter._timestamp_to_position.items():
                    if position == spatial_event.object_position:
                        slack_timestamp = timestamp
                        break

            if not slack_timestamp:
                self.logger.warning(
                    f"No Slack timestamp found for position {spatial_event.object_position}"
                )
                return None

            # Get full response context from adapter
            response_context = await self.spatial_adapter.get_response_context(slack_timestamp)
            if not response_context:
                self.logger.warning(f"No response context found for timestamp {slack_timestamp}")
                return None

            # Enrich with spatial event details
            response_context.update(
                {
                    "spatial_event_type": spatial_event.event_type,
                    "spatial_position": spatial_event.object_position,
                    "territory_position": spatial_event.territory_position,
                    "room_position": spatial_event.room_position,
                    "path_position": spatial_event.path_position,
                    "actor_id": spatial_event.actor_id,
                    "significance_level": spatial_event.significance_level,
                    "original_timestamp": slack_timestamp,
                }
            )

            return response_context

        except Exception as e:
            self.logger.error(f"Error getting Slack context from spatial event: {e}")
            return None

    async def _create_intent_from_spatial_event(
        self, spatial_event: SpatialEvent, slack_context: Dict[str, Any]
    ) -> Optional[Intent]:
        """
        Create intent from spatial event with preserved Slack context.

        Uses enhanced IntentClassifier with spatial context to maintain
        the spatial intelligence throughout the intent classification process.
        """
        try:
            # Determine message content for classification
            message = self._extract_message_from_context(slack_context)
            if not message:
                # Generate synthetic message from spatial event
                message = f"Spatial event: {spatial_event.event_type}"

            # Prepare spatial context for enhanced classification
            spatial_context = {
                "room_id": slack_context.get("channel_id"),
                "territory_id": slack_context.get("workspace_id"),
                "path_id": slack_context.get("thread_ts"),
                "spatial_event_type": spatial_event.event_type,
                "attention_level": slack_context.get("attention_level", "medium"),
                "emotional_valence": slack_context.get("emotional_valence", "neutral"),
                "navigation_intent": slack_context.get("navigation_intent", "monitor"),
                "spatial_coordinates": {
                    "territory_position": spatial_event.territory_position,
                    "room_position": spatial_event.room_position,
                    "path_position": spatial_event.path_position,
                    "object_position": spatial_event.object_position,
                },
            }

            # Classify with spatial context using enhanced IntentClassifier
            intent = await self.intent_classifier.classify(
                message=message,
                context={"user_id": slack_context.get("user_id")},
                spatial_context=spatial_context,
                user_id=slack_context.get("user_id"),
            )

            # Enrich intent context with response targeting
            intent.context.update(
                {
                    "response_target": {
                        "channel_id": slack_context.get("channel_id"),
                        "thread_ts": slack_context.get("thread_ts"),
                        "workspace_id": slack_context.get("workspace_id"),
                    },
                    "spatial_context": spatial_context,
                    "original_spatial_event": spatial_event.id,
                }
            )

            self.logger.debug(
                f"Created intent {intent.action} from spatial event {spatial_event.event_type} "
                f"with confidence {intent.confidence}"
            )

            return intent

        except LLMKeyRequiredError:
            # #1809: a key refusal is a correct answer, not a classification
            # failure — let handle_spatial_event serve the honest copy instead of
            # degrading to a silent None.
            raise
        except Exception as e:
            self.logger.error(f"Error creating intent from spatial event: {e}")
            return None

    async def _process_through_orchestration(
        self, intent: Intent, slack_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Dispatch intent through intent_service (post-#1094 direct dispatch).

        Routes intent through intent_service.process_intent (task_type registry,
        Pattern-072) while preserving spatial context for response generation.
        The prior OrchestrationEngine chain was deleted in #1094.
        """
        try:
            # EMERGENCY FIX 2: Only create workflows for EXECUTION intents
            # This prevents "help" and other simple queries from creating unwanted GitHub issues
            if intent.category != IntentCategory.EXECUTION:
                self.logger.info(
                    f"🚨 EMERGENCY FILTER: Preventing workflow creation for {intent.category.value} intent: {intent.action}"
                )

                # Return appropriate simple response instead of creating workflow
                simple_response = self._get_simple_response_for_intent(intent)
                return {
                    "type": "simple_response",
                    "content": simple_response,
                    "intent": intent,
                }

            # EMERGENCY FIX 3: Check rate limit before creating workflows
            user_id = slack_context.get("user_id", "unknown")
            if not check_workflow_rate_limit(user_id):
                return {
                    "type": "rate_limit_response",
                    "content": "⏳ Please wait a moment before creating more workflows. I'm designed to prevent spam and ensure quality responses.",
                    "intent": intent,
                }

            # Only EXECUTION intents proceed to workflow creation
            self.logger.info(
                f"✅ WORKFLOW CREATION APPROVED: {intent.category.value} intent '{intent.action}' proceeding to orchestration"
            )

            # Skip QUERY intents that don't need orchestration (kept for backward compatibility)
            if intent.category == IntentCategory.QUERY:
                # For queries, generate direct response
                return {
                    "type": "query_response",
                    "content": await self._generate_query_response(intent, slack_context),
                    "intent": intent,
                }

            # Skip monitoring intents that should bypass orchestration
            if intent.action == "monitor_system" or intent.context.get("monitoring"):
                self.logger.debug(f"Bypassing orchestration for monitoring intent: {intent.action}")
                return {
                    "type": "monitoring_response",
                    "content": "Monitoring active - system status normal",
                    "intent": intent,
                }

            # Process EXECUTION and COMMAND intents through intent_service direct dispatch
            # via task_type registry (Pattern-072). The prior orchestration_engine path
            # silently failed for 8 of 14 WorkflowTypes (#1094, closed 2026-05-15).
            self.logger.debug(
                f"Processing {intent.category.value} intent '{intent.action}' via intent_service direct dispatch"
            )

            # #1460: fallback key corrected — was context.get("message"), a key
            # nothing ever writes; the real dict surface is "original_message".
            message = intent.original_message or (intent.context or {}).get("original_message", "")
            if not message:
                self.logger.warning(
                    f"No message available for intent {intent.action}; cannot dispatch"
                )
                return None

            slack_user_id = slack_context.get("user_id")
            slack_team_id = slack_context.get("workspace_id")
            slack_session_id = (
                slack_context.get("thread_ts") or slack_context.get("channel_id") or "slack-default"
            )

            # #1466 (Arch condition 3): NEVER pass a raw Slack id where a Piper
            # UUID is expected — that was the live crash here (UUID(user_id)
            # raising in the intent_service todo rail). Resolve the Slack
            # caller to a Piper principal via the slack_identities mapping;
            # an unlinked caller gets an HONEST DECLINE for owner-scoped
            # intents (with the CXO deep link), never a default/system owner.
            # #1809: handle_spatial_event already resolved this for the key
            # binding — reuse it rather than resolving twice per event.
            piper_user_id = slack_context.get(
                "piper_user_id"
            ) or await self._resolve_piper_principal(slack_user_id, slack_team_id)

            if piper_user_id is None and self._intent_requires_principal(intent):
                from services.auth.slack_link_service import build_link_deep_url
                from services.integrations.slack.link_copy import unlinked_decline

                self.logger.info(
                    f"Unlinked Slack caller {slack_user_id} declined for "
                    f"owner-scoped intent {intent.action} (honest decline, #1466)"
                )
                return {
                    "type": "query_response",
                    "content": unlinked_decline(build_link_deep_url(slack_user_id, slack_team_id)),
                    "intent": intent,
                }

            try:
                result = await self.intent_service.process_intent(
                    message=message,
                    session_id=slack_session_id,
                    user_id=piper_user_id,
                )
            except LLMKeyRequiredError:
                # #1809: propagate the refusal — handle_spatial_event turns it
                # into the honest in-channel reply.
                raise
            except Exception as exc:
                self.logger.error(
                    f"intent_service direct dispatch failed for intent " f"{intent.action}: {exc}",
                    exc_info=True,
                )
                return None

            # #2399 (Arch 2026-11-24 07:10, condition): a said-instead reply (success=True
            # before 2399) is still sent, as it was; every other failure is dropped as before.
            from services.intent_service.not_performed import was_said_instead

            # Issue 2547: a turn stopped by the sender's spending limit comes back
            # unsuccessful with the limit line as its whole message. It is not dropped:
            # the sender is told (privately outside a direct message, see
            # ``_send_slack_response``). Read from what the producer recorded, never
            # from the wording.
            _stopped_by_spending_limit = (
                result is not None
                and getattr(result, "error_type", None) == "spend_limit"
                and bool(getattr(result, "spend_lines_whole", False))
                and bool(getattr(result, "spend_lines", None))
            )
            if result is None or not (
                getattr(result, "success", False)
                or was_said_instead(result)
                or _stopped_by_spending_limit
            ):
                self.logger.warning(
                    f"intent_service dispatch returned no success for intent {intent.action}"
                )
                return None

            self.logger.info(
                f"✅ Successfully processed {intent.category.value} intent '{intent.action}' "
                f"via intent_service direct dispatch"
            )

            return {
                "type": "workflow_result",
                "result": {"message": getattr(result, "message", "")},
                "intent": intent,
                # Issue 2547: the spending-limit lines the turn put into the message,
                # as the code that put them there recorded them.
                "spend_lines": list(getattr(result, "spend_lines", None) or []),
                "spend_lines_whole": bool(getattr(result, "spend_lines_whole", False)),
            }

        except LLMKeyRequiredError:
            # #1809: see above — the refusal must reach handle_spatial_event.
            raise
        except Exception as e:
            self.logger.error(f"Error processing intent through orchestration: {e}")
            return None

    async def _resolve_piper_principal(
        self, slack_user_id: Optional[str], slack_team_id: Optional[str]
    ) -> Optional[str]:
        """#1466: resolve the Slack caller to a Piper user-id STRING, or None.

        A user_id that already is a Piper UUID passes through (web-originating
        contexts). A raw Slack id resolves via the slack_identities mapping,
        keyed by the full (slack_user_id, slack_team_id) pair. Every miss —
        no team, no mapping, lookup error — fails CLOSED to None; never a
        default owner (Arch condition 3 / ADR-070 identity boundary).
        """
        if not slack_user_id:
            return None
        try:
            return str(UUID(slack_user_id))
        except (ValueError, AttributeError, TypeError):
            pass
        if not slack_team_id:
            return None
        try:
            from services.auth.slack_link_service import resolve_slack_principal
            from services.database.session_factory import AsyncSessionFactory

            async with AsyncSessionFactory.session_scope_fresh() as session:
                owner_id = await resolve_slack_principal(session, slack_user_id, slack_team_id)
            return str(owner_id) if owner_id else None
        except Exception as e:
            self.logger.warning(f"Slack principal resolution failed (fail-closed to None): {e}")
            return None

    async def _fetch_sender_llm_key(self, piper_user_id: Optional[str]) -> Optional[str]:
        """#1809: the resolved sender's OWN stored Anthropic key, or None.

        None (unlinked sender, no stored key, or a lookup error — fail-closed)
        means NOTHING is bound: any LLM touch this turn raises the honest
        refusal instead of spending a key that isn't the sender's. The key is
        never logged; it is bound only for the event's duration via
        ``request_api_key`` (per-task ContextVar, reset in finally).

        #1822: this is now only the ANTHROPIC leg of sender key resolution —
        see ``_fetch_sender_llm_key_binding`` for the provider-keyed whole.
        """
        if not piper_user_id:
            return None
        try:
            from services.database.session_factory import AsyncSessionFactory
            from services.security.user_api_key_service import UserAPIKeyService

            # session_scope_fresh: per-call engine bound to the running loop
            # (the #1802 lesson), same as _resolve_piper_principal above.
            async with AsyncSessionFactory.session_scope_fresh() as session:
                return await UserAPIKeyService().retrieve_user_key(
                    session, piper_user_id, "anthropic"
                )
        except Exception as e:
            self.logger.warning(f"Sender LLM key fetch failed (fail-closed to unbound): {e}")
            return None

    async def _fetch_sender_llm_key_binding(
        self, piper_user_id: Optional[str]
    ) -> Union[None, Dict[str, str]]:
        """#1822: the resolved sender's key(s), widened to the PROVIDER-KEYED
        binding — extending #1809's anthropic-only fetch so an OpenAI-only
        sender is served too, instead of getting the honest refusal for
        lacking an anthropic key specifically.

        Reuses the SAME widening the web routes use (``expand_llm_key_binding``,
        #1819) rather than inventing a Slack-specific rule, so when a sender
        holds BOTH keys, provider SELECTION (per-user default + fallback,
        #1415/#1819) decides which is actually spent — identically to the web
        routes. Two arms, both fail-closed to ``None`` (nothing bound → the
        honest refusal fires at the first actual LLM touch, same as before
        #1822):

          - sender HAS a stored anthropic key → ``expand_llm_key_binding``
            widens it with their stored openai key too, if any — the exact
            call ``/api/v1/intent`` makes (#1819; the ``/api/v1/documents`` routes
            that made it too were deleted by issue 2819).
          - sender has NO anthropic key → fetch their stored openai key
            directly. ``expand_llm_key_binding`` cannot do this: it REQUIRES a
            resolved Anthropic key (and raises on an empty one since #1812
            step 5 — the ``None``-means-operator contract it once carried is
            deleted along with the seam).
        """
        if not piper_user_id:
            return None
        anthropic_key = await self._fetch_sender_llm_key(piper_user_id)
        if anthropic_key:
            from web.utils.llm_key import expand_llm_key_binding

            return await expand_llm_key_binding(anthropic_key, piper_user_id)
        try:
            from web.utils.llm_key import _fetch_stored_provider_key

            openai_key = await _fetch_stored_provider_key(piper_user_id, "openai")
        except Exception as e:
            self.logger.warning(f"Sender OpenAI key fetch failed (fail-closed to unbound): {e}")
            return None
        return {"openai": openai_key} if openai_key else None

    async def _send_llm_key_refusal(
        self, key_err: Exception, slack_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """#1809: turn an LLM key refusal into an honest in-channel Slack reply.

        Two cases, two remediations (the #1520 lesson — serving the wrong one is
        its own bug):
          - UNLINKED sender (no Piper principal) → the #1466 link-your-account
            decline with the deep link: their key may well exist, Piper just
            can't know whose turn this is yet.
          - LINKED but keyless → CXO's "no key configured" copy from the error
            table (#1812 step 2), single-sourced rather than restated here.
        """
        if slack_context.get("piper_user_id"):
            from services.ui_messages.user_friendly_errors import UserFriendlyErrorService

            translated = UserFriendlyErrorService().make_user_friendly(key_err)
            content = f"{translated['message']} {translated.get('recovery', '')}".strip()
        else:
            from services.auth.slack_link_service import build_link_deep_url
            from services.integrations.slack.link_copy import unlinked_decline

            content = unlinked_decline(
                build_link_deep_url(slack_context.get("user_id"), slack_context.get("workspace_id"))
            )

        self.logger.info(
            "slack_llm_key_refusal_1809: sender "
            f"{slack_context.get('user_id')} (piper: {slack_context.get('piper_user_id')}) "
            "refused honestly — no key bound, server key not spent"
        )
        return await self._send_slack_response(
            {"type": "query_response", "content": content}, slack_context
        )

    @staticmethod
    def _intent_requires_principal(intent: Intent) -> bool:
        """#1466: the owner-scoped action family — the intents whose dispatch
        reads/writes a specific user's state (the intent_service todo rail).
        These get the honest unlinked decline; everything else dispatches with
        no principal rather than being blanket-refused."""
        from services.intent_service.action_mapper import ActionMapper

        owner_scoped_actions = {
            "create_todo",
            "create_reminder",
            "list_todos",
            "next_todo",
            "complete_todo",
            "delete_todo",
        }
        return ActionMapper.map_action(intent.action) in owner_scoped_actions

    async def _send_slack_response(
        self, workflow_result: Dict[str, Any], slack_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Send response back to Slack with proper targeting and message consolidation.

        Uses preserved Slack context to route response to correct
        channel/thread with spatial awareness and PM-079-SUB consolidation.
        """
        try:
            # Extract response content
            response_content = self._format_response_content(workflow_result)
            if not response_content:
                self.logger.debug("No response content to send")
                return None

            # Issue 2547 (HOST 01M98N84MP, CXO 01M98NEH20): outside a direct message, the
            # spending-limit lines go to the sender only. Split here, before the text is
            # logged, buffered or sent, so no line reaches the channel, a log line or the
            # consolidation buffer.
            spend_lines = [line for line in (workflow_result.get("spend_lines") or []) if line]
            if spend_lines and not _is_direct_message(slack_context):
                response_content, private_text = _split_spend_lines(response_content, spend_lines)
                # The buffer keeps the whole workflow result, and this turn's holds the
                # lines (in its message and in the recorded list): from here on it is a
                # copy without either.
                workflow_result = {
                    "type": workflow_result.get("type"),
                    "intent": workflow_result.get("intent"),
                }
                if private_text is None:
                    self.logger.warning(
                        "slack_spend_lines_not_found_2547: the recorded lines are not in "
                        "the reply; posted as it is and nothing sent to the sender"
                    )
                else:
                    sent = await self._send_to_sender_only(private_text, slack_context)
                    if not response_content:
                        # The line was the whole reply: the channel shows nothing (CXO,
                        # mail 01MA8FA080QTT78PHA7CSP0HM0).
                        return {
                            "slack_response": None,
                            "target_channel": slack_context.get("channel_id"),
                            "thread_ts": slack_context.get("thread_ts"),
                            "response_content": "",
                            "consolidated_count": 0,
                            "sender_only": sent,
                        }

            # Issue #1081: Append Notion-refs section if the incoming Slack
            # message contained Notion URLs that were successfully unfurled.
            # Per Pattern-073 discipline: only render refs that were actually
            # resolved (ok=True); honest-failure marker for the rest.
            notion_refs = slack_context.get("notion_refs", [])
            if notion_refs:
                from services.integrations.slack.notion_url_unfurler import (
                    format_notion_refs_for_slack,
                )

                refs_block = format_notion_refs_for_slack(notion_refs)
                if refs_block:
                    response_content = f"{response_content}\n\n{refs_block}"

            self.logger.info(
                f"SLACK_PIPELINE: Response generated: {utterance_preview(response_content, 100)} "
                f"({len(response_content)} chars)"
            )

            # PM-079-SUB: Add message to consolidation buffer
            message_data = {
                "content": response_content,
                "type": workflow_result.get("type", "unknown"),
                "workflow_result": workflow_result,
            }
            self._add_to_consolidation_buffer(message_data, slack_context)

            # Check if we should send consolidated response
            consolidated_response = await self._send_consolidated_response(slack_context)
            if consolidated_response:
                return consolidated_response

            # If no consolidation, send individual message
            # Prepare Slack message parameters with proper targeting
            message_params = {
                "channel": slack_context.get("channel_id"),
                "text": response_content,
            }

            # Add thread targeting if in thread
            thread_ts = slack_context.get("thread_ts")
            if thread_ts:
                message_params["thread_ts"] = thread_ts

            # #1110: outbound credentials use the connector-owner's Piper
            # user_id (not the sender's Slack user_id).
            message_params["user_id"] = slack_context.get("connector_user_id") or slack_context.get(
                "user_id"
            )

            # Send message via Slack client. #1680: the consequential row is written
            # right after the call, on every outcome; credits_spent=False (no LLM here).
            from services.security.audit_logger import audit_logger

            _audit_kwargs: Dict[str, Any] = {
                "site": "slack.response.individual",
                "user_id": message_params["user_id"],
                "resource_type": "slack_channel",
                "resource_id": slack_context.get("channel_id"),
                "message": "Slack reply",
                "credits_spent": False,
            }
            try:
                response = await self.slack_client.send_message(**message_params)
            except Exception as _send_err:
                _a_status, _a_details = _slack_send_error_outcome(_send_err)
                await audit_logger.log_consequential_action(
                    status=_a_status, details=_a_details, **_audit_kwargs
                )
                raise
            _a_status, _a_details = _slack_send_audit_outcome(response)
            await audit_logger.log_consequential_action(
                status=_a_status, details=_a_details, **_audit_kwargs
            )

            self.logger.info(
                f"Sent individual Slack response to channel {slack_context.get('channel_id')} "
                f"{'in thread' if thread_ts else 'in channel'}"
            )

            return {
                "slack_response": response,
                "target_channel": slack_context.get("channel_id"),
                "thread_ts": thread_ts,
                "response_content": response_content,
                "consolidated_count": 1,
            }

        except Exception as e:
            self.logger.error(f"Error sending Slack response: {e}")
            return None

    async def _send_to_sender_only(self, text: str, slack_context: Dict[str, Any]) -> bool:
        """Issue 2547: show ``text`` to the person who sent the Slack message and to
        nobody else (``chat.postEphemeral``, same channel, same thread). True if Slack
        accepted it.

        If it can't be sent (no sender id, Slack refuses, the call raises), the failure
        is logged and NOTHING is posted to the channel: the sender gets no line this
        turn (HOST, CXO, Arch, 2026-12-19). The text is never logged and never written
        to the audit row, which holds the site, the channel and the sender's Slack id.
        """
        from services.security.audit_logger import audit_logger

        channel = slack_context.get("channel_id")
        sender = slack_context.get("user_id")
        client = self.slack_client
        if (
            client is None
            or not channel
            or not isinstance(sender, str)
            or not _looks_like_slack_member_id(sender)
        ):
            self.logger.error(
                "slack_sender_only_not_sent_2547: no Slack client, no channel or no Slack "
                "member id for the sender; nothing posted, the sender gets no line this turn"
            )
            return False

        owner = slack_context.get("connector_user_id") or sender
        _audit_kwargs: Dict[str, Any] = {
            "site": "slack.response.sender_only",
            "user_id": owner,
            "resource_type": "slack_channel",
            "resource_id": channel,
            "message": "Slack sender-only reply",
            "credits_spent": False,
        }
        try:
            response = await client.send_ephemeral(
                channel=channel,
                user=sender,
                text=text,
                user_id=owner,
                thread_ts=slack_context.get("thread_ts"),
            )
        except Exception as _send_err:
            _a_status, _a_details = _slack_send_error_outcome(_send_err)
            await audit_logger.log_consequential_action(
                status=_a_status, details={**_a_details, "slack_user": sender}, **_audit_kwargs
            )
            self.logger.error(
                "slack_sender_only_failed_2547: the send raised "
                f"({type(_send_err).__name__}); nothing posted to the channel, the sender "
                "gets no line this turn"
            )
            return False
        _a_status, _a_details = _slack_send_audit_outcome(response)
        await audit_logger.log_consequential_action(
            status=_a_status, details={**_a_details, "slack_user": sender}, **_audit_kwargs
        )
        if _a_status != "success":
            self.logger.error(
                f"slack_sender_only_failed_2547: Slack did not confirm the send ({_a_status}); "
                "nothing posted to the channel, the sender gets no line this turn"
            )
            return False
        return True

    def _extract_message_from_context(self, slack_context: Dict[str, Any]) -> Optional[str]:
        """Extract original message content from Slack context"""
        # Try to get original message content from context
        content = slack_context.get("content")
        if content and isinstance(content, str):
            return content.strip()
        return None

    def _get_simple_response_for_intent(self, intent: Intent) -> str:
        """
        Generate simple responses for non-execution intents to prevent workflow creation.

        Emergency fix to prevent "help" and other queries from creating GitHub issues.
        """
        action = intent.action.lower()

        # Specific responses for common actions that were creating unwanted workflows
        if "help" in action:
            return "🤖 I'm Piper Morgan, your AI Product Management Assistant. I can help you create tickets, analyze data, and manage your projects. Try asking me to 'create a GitHub issue' or 'analyze project status'."
        elif "status" in action:
            return "📊 Current system status: All services operational. Slack integration active."
        elif "hello" in action or "hi" in action:
            return "👋 Hello! I'm here to assist with your product management tasks."
        elif "ping" in action:
            return "🏓 Pong! System is responsive."
        elif "test" in action:
            return "✅ Test successful. All systems operational."
        else:
            return f"🔍 I understand you want to {intent.action}. For complex tasks that require workflow creation, please be more specific about what you'd like me to execute."

    async def _generate_query_response(self, intent: Intent, slack_context: Dict[str, Any]) -> str:
        """Generate response content for query intents"""
        # Simple query response generation - could be enhanced with knowledge base
        action = intent.action

        if "status" in action.lower():
            return "📊 Current system status: All services operational"
        elif "help" in action.lower():
            return "🤖 I'm Piper Morgan, your AI Product Management Assistant. How can I help you today?"
        else:
            return f"🔍 I understand you want to {action}. Let me look into that for you."

    def _format_response_content(self, workflow_result: Dict[str, Any]) -> Optional[str]:
        """Format workflow result into response content"""
        result_type = workflow_result.get("type")

        if result_type == "simple_response":
            return workflow_result.get("content")
        elif result_type == "rate_limit_response":
            return workflow_result.get("content")
        elif result_type == "query_response":
            return workflow_result.get("content")
        elif result_type == "monitoring_response":
            return workflow_result.get("content")
        elif result_type == "workflow_result":
            result = workflow_result.get("result", {})
            if isinstance(result, dict):
                # Extract meaningful content from workflow result
                if "summary" in result:
                    return f"✅ {result['summary']}"
                elif "message" in result:
                    return result["message"]
                else:
                    # PM-079: Don't send generic success messages - prevents spam
                    logger.debug(
                        f"No specific message for workflow result, suppressing notification"
                    )
                    return None
            else:
                return str(result)

        return None

    async def get_handler_stats(self) -> Dict[str, Any]:
        """Get statistics about response handler performance"""
        # Calculate consolidation statistics
        total_buffered_messages = sum(
            len(messages) for messages in MESSAGE_CONSOLIDATION_BUFFER.values()
        )
        active_consolidation_keys = len(MESSAGE_CONSOLIDATION_BUFFER)

        return {
            "handler_type": "SlackResponseHandler",
            "adapter_stats": await self.spatial_adapter.get_mapping_stats(),
            "components": {
                "spatial_adapter": True,
                "intent_classifier": True,
                "intent_service": True,
                "slack_client": True,
            },
            "consolidation_stats": {
                "active_buffers": active_consolidation_keys,
                "total_buffered_messages": total_buffered_messages,
                "consolidation_timeout": CONSOLIDATION_TIMEOUT,
                "max_messages_per_buffer": CONSOLIDATION_MAX_MESSAGES,
            },
        }

    async def get_detailed_message_breakdown(self, slack_context: Dict[str, Any]) -> Optional[str]:
        """Get detailed breakdown of consolidated messages for user request"""
        consolidation_key = self._get_consolidation_key(slack_context)
        messages = MESSAGE_CONSOLIDATION_BUFFER.get(consolidation_key, [])

        if not messages:
            return "No detailed information available."

        breakdown_parts = ["📋 **Detailed Message Breakdown:**"]

        for i, message in enumerate(messages, 1):
            msg_type = message.get("type", "unknown")
            content = message.get("content", "")
            timestamp = message.get("timestamp", 0)

            breakdown_parts.append(f"{i}. **{msg_type}**: {content}")
            if timestamp:
                time_str = time.strftime("%H:%M:%S", time.localtime(timestamp))
                breakdown_parts.append(f"   ⏰ {time_str}")

        return "\n".join(breakdown_parts)
