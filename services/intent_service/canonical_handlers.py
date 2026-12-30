"""
Canonical Query Handlers
Specialized handlers for the 4 canonical categories:
- TEMPORAL: "What time is it?" / "What's on my calendar?"
- GUIDANCE: "What should I do?" / "How can you help me?"
- PORTFOLIO: Project management operations
- CONVERSATION: Simple greetings and conversational responses

Issue #286: CONVERSATION added to canonical section (was handled separately)
Issue #963: Removed dead handlers for IDENTITY, DISCOVERY, TRUST, MEMORY
  (migrated to conversational floor Apr 8-11). Removed STATUS, PRIORITY
  from can_handle() (floor-routed since #925, Apr 13). STATUS/PRIORITY
  handler methods retained as safety net (still callable from handle()).
"""

import logging
import string
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import structlog

from services.configuration.piper_config_loader import piper_config_loader
from services.conversation.conversation_handler import ConversationHandler
from services.domain.models import Intent, IntentCategory
from services.infrastructure.deployment import is_hosted_deployment
from services.integrations.integration_status_service import (
    offered_connector_names,
    offered_connectors,
)
from services.intent_service.reminder_copy import markdown_literal
from services.plugins import get_plugin_registry
from services.shared_types import IntentCategory as IntentCategoryEnum
from services.user_context_service import user_context_service

# Issue 2852: the zone getter is read through the module at call time, never bound here.
from services.utils import datetime_utils
from services.utils.datetime_utils import (
    ALL_DAY_FACE,
    DEFAULT_USER_TIMEZONE,
    format_iso_as_user_time,
    format_user_time,
    now_in_zone,
    zone_label,
)
from services.utils.text_sanitation import display_title

logger = structlog.get_logger()

# Issue #287: Timezone abbreviation mapping
# Maps IANA timezone identifiers to common abbreviations
TIMEZONE_ABBREVIATIONS = {
    # US Timezones
    "America/Los_Angeles": "PT",
    "America/New_York": "ET",
    "America/Chicago": "CT",
    "America/Denver": "MT",
    "America/Phoenix": "MST",  # Arizona (no DST)
    "America/Anchorage": "AKT",
    "Pacific/Honolulu": "HST",
    # International
    "Europe/London": "GMT",
    "Europe/Paris": "CET",
    "Europe/Berlin": "CET",
    "Asia/Tokyo": "JST",
    "Asia/Shanghai": "CST",
    "Asia/Hong_Kong": "HKT",
    "Asia/Singapore": "SGT",
    "Australia/Sydney": "AEDT",
    "Australia/Melbourne": "AEDT",
    # Fallback
    "UTC": "UTC",
}


# #2042 rung 2 (2026-10-29): keys in a turn's provenance dict that are
# instrumentation (the floor's listed-records event), not sources the reply
# drew on. The "why did you suggest that?" citation skips them.
_PROVENANCE_INSTRUMENTATION_KEYS = frozenset({"record_references"})


#: Issue 2479: what each connector is for, in the getting-started checklist. Keyed as
#: ``offered_connectors()`` keys them. This is NOT a list of connectors: a key that is
#: not offered on this host is never read, and an offered connector with no entry is
#: named without a purpose.
_SETUP_CHECKLIST_PURPOSE: Dict[str, str] = {
    "github": "for issue tracking",
    "calendar": "for meeting awareness",
}


def setup_checklist_connector_lines() -> List[str]:
    """One line per connector this host offers, from ``offered_connectors()``."""
    lines = []
    for key, name in offered_connectors().items():
        purpose = _SETUP_CHECKLIST_PURPOSE.get(key)
        lines.append(f"{name} {purpose}" if purpose else name)
    return lines


#: Punctuation that may sit at either edge of a word in a sentence. A hyphen, a slash
#: and an inner dot are NOT here: they join the parts of a longer name.
_WORD_EDGE_PUNCTUATION = "?!.,;:'\"()[]"


def _names_setup_target(text: str, noun: str) -> bool:
    """Issue 2478 (Arch 01M8J5Z9V0): a setup noun counts only when it stands alone.

    The detector matched a plain substring, so "piper" inside "piper-test" sent
    "set up a milestone … in piper-test" to the getting-started checklist, as would any
    repository, project or file whose name holds "piper" or "system". A noun now has to
    be a word of its own, not part of a longer name (``piper-test``, ``owner/piper``,
    ``subsystem``, ``piper.md``). This only shrinks what the code catches. Plain word
    comparison, no pattern: the binder ratchet (#1943) stays where it is."""
    return any(word.strip(_WORD_EDGE_PUNCTUATION) == noun for word in text.split())


def nothing_connected_line() -> str:
    """The integrations guidance's empty state: what can be connected, and where."""
    return (
        f"Nothing is connected yet. You can connect {offered_connector_names()} "
        "in **Settings → Integrations** (/settings/integrations)."
    )


def next_meeting_note(meeting_title: str, time_available: Optional[int]) -> str:
    """The focus reply's line about the next meeting. The title comes from the
    calendar, so it is written escaped and the page shows it as typed (issue 2893)."""
    if time_available is not None:
        return (
            f'**Note**: You have "{markdown_literal(meeting_title)}" '
            f"in {time_available} minutes.\n"
        )
    return f'**Note**: You have "{markdown_literal(meeting_title)}" coming up.\n'


class CanonicalHandlers:
    """Handlers for canonical standup queries using PIPER.md context"""

    def __init__(self):
        self.config_loader = piper_config_loader

    def _get_dynamic_capabilities(self) -> Dict[str, list]:
        """
        #923: Get dynamic capabilities from dispatcher registry + PluginRegistry.

        Capabilities are derived from runtime sources — not hardcoded lists.
        This ensures IDENTITY/DISCOVERY responses match what Piper can actually do.

        Returns a dict with:
        - core: Core PM capabilities (conversational, always present)
        - workflows: Registered workflow capabilities from dispatcher
        - integrations: Active integrations from plugins
        - capabilities_list: Flat list for API response
        """
        # Conversational capabilities always available
        core_capabilities = [
            "conversational PM guidance",
            "strategic thinking and prioritization",
        ]

        # #923: Workflow capabilities from dispatcher registry
        workflow_capabilities = []
        try:
            from services.intent_service.workflow_dispatcher import get_registered_workflows

            registered = get_registered_workflows()
            for wf_type, entry in registered.items():
                desc = entry.description or wf_type.replace("_", " ")
                workflow_capabilities.append(desc)
        except Exception as e:
            logger.warning(f"Could not get workflow capabilities: {e}")

        # Integration capabilities from plugin registry
        integrations = []
        try:
            registry = get_plugin_registry()
            plugin_status = registry.get_status_all()

            for name, status in plugin_status.items():
                is_configured = status.get("configured", False)
                is_active = status.get("active", False) or status.get("status") == "active"

                if is_configured or is_active:
                    plugin = registry.get_plugin(name)
                    if plugin:
                        metadata = plugin.get_metadata()
                        integrations.append(
                            {
                                "name": name,
                                "description": metadata.description,
                                "capabilities": metadata.capabilities,
                            }
                        )
        except Exception as e:
            logger.warning(f"Could not get plugin capabilities: {e}")

        # Build flat capabilities list for API response
        capabilities_list = core_capabilities.copy()
        capabilities_list.extend(workflow_capabilities)
        for integration in integrations:
            capabilities_list.append(f"{integration['name']} integration")

        return {
            "core": core_capabilities,
            "workflows": workflow_capabilities,
            "integrations": integrations,
            "capabilities_list": capabilities_list,
        }

    def claims_category(self, intent: Intent) -> bool:
        """Category-only claim: is this intent's category one this handler owns
        at all? Deliberately NOT rail-aware — it does not check whether
        ``intent.action`` is a rail key, so it will say True for an action the
        rail actually owns (e.g. ``archive_project``).

        Split out 2026-10-04 (Arch's ruling, unparking "the rail owns every
        rail key": mailboxes/lead/inbox/rule-arch-to-lead-cc-cxo-exec-take-a-
        split-predicate-adapter-parity-lands-with-it-b-uses-0926-sequencing-
        2026-10-04.md) from ``can_handle``, which gained a rail-key decline
        that the multi-intent orchestrator's two callers
        (``IntentService._is_orchestratable_sibling``,
        ``IntentOrchestrator._execute_single``) cannot adopt without a
        regression: both ultimately dispatch to ``CanonicalHandlers.handle()``
        directly, never through ``_dispatch_action_rail``, so a sibling whose
        action is a rail key would otherwise be dropped to the floor mid-
        multi-intent (the #1763 guard) or silently answered wrong by whichever
        sibling lands first in message order. Use THIS predicate for anything
        in the multi-intent orchestration path.

        KNOWN COST (narrowed by #2057): because the orchestrator calls
        ``CanonicalHandlers.handle()`` directly rather than the rail, a
        PORTFOLIO write named as a multi-intent sibling cannot reach the
        #1509 consent gate. Since #2057 the legacy write branches no longer
        write: such a sibling gets the operation's how-to statement (the
        ``rail_dispatch`` record's message), never an unconsented write. This predicate does not create that gap — it is
        the pre-2026-10-04 behavior, preserved rather than regressed. Tracked
        follow-up: give the orchestrator its own rail-aware dispatch (b) in
        the same ruling above.
        """
        canonical_categories = {
            IntentCategoryEnum.TEMPORAL,
            IntentCategoryEnum.GUIDANCE,  # Setup requests only (action gate enforces)
            IntentCategoryEnum.PORTFOLIO,  # Issue #675: Portfolio management queries
            IntentCategoryEnum.CONVERSATION,  # Issue #286: greeting only (action gate enforces)
            IntentCategoryEnum.PROVENANCE,  # Issue #1030 R4: "why did you suggest that?"
        }
        return intent.category in canonical_categories

    def can_handle(self, intent: Intent) -> bool:
        """Check if this handler can process the intent — rail-aware.

        Issue #963: After M1 floor inversion (#911) and Action Gate updates,
        only TEMPORAL, GUIDANCE, PORTFOLIO, and CONVERSATION remain canonical.
        IDENTITY/DISCOVERY/TRUST/MEMORY removed Apr 8-11.
        STATUS/PRIORITY removed Apr 13 (#925) — floor-routed via Action Gate.

        NOT the same predicate as ``claims_category`` above — this one is
        rail-aware (declines any rail key) and is for the MAIN single-intent
        path only (``IntentService._process_intent_internal``). Do not read
        this method as "the" canonical claim; the multi-intent orchestrator
        deliberately uses ``claims_category`` instead (see its docstring for
        why, and the known consent-skip cost that split exists to contain).
        """
        if not self.claims_category(intent):
            return False
        # Arch's ruling 2026-10-04 (generalizing Lead's 1926 needs_confirm-only
        # fix, mailboxes/lead/inbox/rule-arch-to-lead-cc-cxo-exec-cio-canonical-
        # must-not-claim-any-rail-key-hold-read-portfolio-flip-pard-findings-
        # 2026-10-04.md §1): the rail owns EVERY rail key, not just
        # confirm-needing ones — this is the documented #1124 order ("the rail
        # dispatches before category routing"), and the code order here (this
        # category claim fires BEFORE _dispatch_action_rail) quietly
        # contradicted it. The incident that found the narrower bug: a canonical
        # claim bypassing the #1190 DESTRUCTIVE confirm for unlink_repo (surface 1
        # now names it directly via REPO_UNLINK_PATTERNS; without a decline here
        # its turns got the portfolio help menu instead of CXO's confirm). But
        # confirm isn't the only rail property a category claim can bypass:
        # WRITE rail entries also carry needs_consent (the #1509 gate), and any
        # rail entry at all is a signal that the rail — not this handler — is
        # the op's owner. So the test widens from "needs_confirm" to "has any
        # rail entry": a canonical-category intent whose action is a rail key
        # (entry is not None in get_action_workflows()) is declined here and
        # left to _dispatch_action_rail, unconditionally.
        try:
            from services.intent_service.workflow_dispatcher import get_action_workflows

            entry = get_action_workflows().get(intent.action or "")
        except Exception:  # silent-ok: registry unavailable means category routing as before
            entry = None
        if entry is not None:
            return False
        return True

    async def handle(self, intent: Intent, session_id: str, user_id: Optional[str] = None) -> Dict:
        """Route to appropriate canonical handler.

        Issue #582: Added user_id parameter to enable database project lookup.
        Issue #963: Removed IDENTITY, DISCOVERY, TRUST, MEMORY branches (dead
        since Apr 8-11 Action Gate migration). Removed STATUS, PRIORITY branches
        (floor-routed since #925, Apr 13).
        """
        try:
            if intent.category == IntentCategoryEnum.TEMPORAL:
                # Issue #596: Pass user_id for timezone-aware calendar queries
                return await self._handle_temporal_query(intent, session_id, user_id)
            elif intent.category == IntentCategoryEnum.GUIDANCE:
                return await self._handle_guidance_query(intent, session_id, user_id)
            elif intent.category == IntentCategoryEnum.PORTFOLIO:
                # Issue #675: Handle portfolio management queries
                return await self._handle_portfolio_query(intent, session_id, user_id)
            elif intent.category == IntentCategoryEnum.CONVERSATION:
                # Issue #286: Handle CONVERSATION in canonical section
                # Issue #849: Thread user_id for user-scoped calendar auth
                return await self._handle_conversation_query(intent, session_id, user_id=user_id)
            elif intent.category == IntentCategoryEnum.PROVENANCE:
                # Issue #1030 R4: "why did you suggest that?" lookups
                return await self._handle_provenance_query(intent, session_id, user_id=user_id)
            else:
                # Fallback to conversation
                # Issue #908: Flag as generic — handler doesn't know what to do
                return {
                    "message": "I'm here to help with your questions!",
                    "is_generic_response": True,
                    "intent": {
                        "category": IntentCategoryEnum.CONVERSATION.value,
                        "action": "fallback_response",
                        "confidence": 0.5,
                        "context": {"original_intent": intent.category.value},
                    },
                    "requires_clarification": False,
                }

        except Exception as e:
            logger.error(f"Canonical handler failed: {e}")
            # Issue #908: Flag as generic — error response is not user-specific
            return {
                "message": "I'm having trouble processing that right now. You could try rephrasing, or ask me something else — I'm still here to help.",
                "is_generic_response": True,
                "intent": {
                    "category": IntentCategoryEnum.CONVERSATION.value,
                    "action": "error_fallback",
                    "confidence": 0.5,
                    "context": {"error": str(e)},
                },
                "requires_clarification": False,
            }

    async def _handle_temporal_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle 'What day is it?' and time-related queries with spatial awareness.

        GREAT-4C Phase 1: Adds spatial intelligence for calendar detail level.
        Issue #499: Routes agenda requests to dedicated handler.
        Issue #501: Routes retrospective requests to dedicated handler.
        Issue #504: Routes last activity requests to dedicated handler.
        Issue #596: Added user_id parameter for timezone-aware calendar queries.
        """
        # Issue #499: Check if this is an agenda request first
        if self._detect_agenda_request(intent):
            # Issue #849: Thread user_id for user-scoped calendar auth
            return await self._handle_agenda_query(intent, session_id, user_id=user_id)

        # Issue #501: Check if this is a retrospective request
        if self._detect_retrospective_request(intent):
            return await self._handle_retrospective_query(intent, session_id)

        # Issue #504: Check if this is a last activity request
        project_name = self._detect_last_activity_request(intent)
        if project_name:
            return await self._handle_temporal_last_activity(intent, session_id, project_name)

        # Issue #505: Check if this is a duration request
        duration_project = self._detect_duration_request(intent)
        if duration_project:
            return await self._handle_temporal_project_duration(
                intent, session_id, duration_project, user_id=user_id
            )

        # Get spatial pattern (GREAT-4C Phase 1: Spatial intelligence)
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # #1163 (sibling of #1150): compute date + time in a NAMED tz so they're
        # correct regardless of the server process's tz. Was naive
        # datetime.now() (server-local) + a manual label — on a non-local-tz
        # instance that reported the wrong time/date.
        #
        # #1576 (audit F2, the "config-tz labeled" category — 3 of the 27 wrong
        # faces): the named tz used to come from the CONFIG FILE, i.e. the same
        # zone for every user on the instance. That face is the hardest kind to
        # catch, because it *looks* careful: it carries a label, so a reader has
        # no cue that the label describes the deployment rather than them. Now
        # it is the user's stored zone (#1574), via the one getter the calendar
        # adapter's day-boundary math already uses.
        user_tz = await datetime_utils.user_timezone_name(user_id)
        _now = now_in_zone(user_tz)
        timezone_short = zone_label(_now)
        current_date = _now.strftime("%A, %B %d, %Y")
        current_time = f"{_now.strftime('%I:%M %p').lstrip('0')} {timezone_short}"

        # Base message
        if spatial_pattern == "EMBEDDED":
            # Brief: Just date/time
            message = f"{current_date}"
        else:
            # Standard/Granular: Include time
            message = f"Today is {current_date} at {current_time}."
            # #2324 (CXO 11-07 20:02, Arch 20:03): both days on every time reply,
            # so "what day is it tomorrow?" is answered without reading the words.
            _tomorrow = _now + timedelta(days=1)
            message += f" Tomorrow is {_tomorrow.strftime('%A, %B')} {_tomorrow.day}."
            if user_tz == DEFAULT_USER_TIMEZONE:
                # The face is honest but the zone is the DEFAULT, not a choice the
                # user made (#1876) — say so and point at the one place to change it.
                message += (
                    f" That's on the default zone ({user_tz}) — set yours under "
                    'Settings → Preferences, or say "set my timezone to Helsinki".'
                )

        calendar_context = {}

        # Enhanced: Get real calendar data from CalendarIntegrationRouter
        try:
            from services.integrations.calendar.calendar_integration_router import (
                CalendarIntegrationRouter,
            )

            # Issue #596: Pass user_id for timezone-aware calendar queries
            # Issue #843: Pass user_id for user-scoped calendar authentication
            calendar_adapter = CalendarIntegrationRouter(user_id=user_id)
            temporal_summary = await calendar_adapter.get_temporal_summary(user_id=user_id)

            # Issue #597: Check explicit success state before interpreting calendar data
            # If calendar query failed, don't make claims about meeting count
            if not temporal_summary.get("success", True):  # Default True for backward compat
                logger.warning(
                    f"Calendar query failed: {temporal_summary.get('error', 'Unknown error')}"
                )
                if spatial_pattern != "EMBEDDED":
                    message += "\n\n⚠️ Note: Calendar data unavailable right now."
                calendar_context["calendar_service"] = "unavailable"
                calendar_context["error"] = temporal_summary.get("error")
            # Issue #790's one-time setup offer is NOT made here (CXO 10-24 09:33): a time
            # question is not a calendar ask, and the first showing is the one the user
            # remembers. The agenda ask and the attention reply carry the connect line.
            elif not temporal_summary.get("calendar_connected", True):
                calendar_context["calendar_connected"] = False
            # Adjust calendar detail based on spatial pattern
            elif spatial_pattern == "EMBEDDED":
                # EMBEDDED: Minimal - just current/next meeting
                if temporal_summary.get("current_meeting"):
                    current_meeting = temporal_summary["current_meeting"]
                    message += f" (in meeting)"
                    calendar_context["current_meeting"] = current_meeting.get("title", "Meeting")
                elif temporal_summary.get("next_meeting"):
                    next_meeting = temporal_summary["next_meeting"]
                    # #1576: `start_time` is the adapter's raw ISO instant. This
                    # line printed it verbatim — "(next: 2026-09-23T15:00:00-07:00)".
                    face = self._meeting_face(next_meeting, user_tz)
                    message += f" (next: {face})"
                    calendar_context["next_meeting"] = {"time": face}

            elif spatial_pattern == "GRANULAR":
                # GRANULAR: Comprehensive calendar breakdown
                if temporal_summary.get("current_meeting"):
                    current_meeting = temporal_summary["current_meeting"]
                    message += f"\n\n**Current Meeting**: {current_meeting.get('title', 'Meeting')}"
                    message += f"\n- Duration: {current_meeting.get('duration', 'Unknown')}"
                    calendar_context["current_meeting"] = current_meeting.get("title", "Meeting")

                if temporal_summary.get("next_meeting"):
                    next_meeting = temporal_summary["next_meeting"]
                    face = self._meeting_face(next_meeting, user_tz)
                    message += f"\n\n**Next Meeting**: {next_meeting.get('title', 'Meeting')}"
                    message += f"\n- Time: {face}"
                    calendar_context["next_meeting"] = {
                        "title": next_meeting.get("title", "Meeting"),
                        "time": face,
                    }

                free_blocks = temporal_summary.get("free_blocks", [])
                if free_blocks:
                    message += f"\n\n**Focus Time Available**: {len(free_blocks)} blocks"
                    # #1880 render-whole: the header states the count, the
                    # list must match it. Free blocks in a day are a bounded,
                    # user-owned set (the gatherer emits gaps between actual
                    # meetings — a handful), same §5b ruling as the #1762
                    # portfolio cohort — not an epic-6 cashable-offer case.
                    for block in free_blocks:
                        # #1576: read `start`, which free blocks have never had
                        # (get_free_time_blocks emits `start_time`), so every
                        # block rendered as "0 min at TBD" — a section that could
                        # not be right, sitting under a heading that promised it
                        # was. Wrong key AND unlabeled face, one line.
                        block_face = self._meeting_face(block, user_tz)
                        message += f"\n- {block.get('duration_minutes', 0)} min at {block_face}"

                stats = temporal_summary.get("stats", {})
                if stats.get("total_meetings_today", 0) > 0:
                    meeting_count = stats["total_meetings_today"]
                    meeting_hours = stats.get("total_meeting_time_minutes", 0) / 60
                    message += f"\n\n**Meeting Load**: {meeting_count} meeting{'s' if meeting_count != 1 else ''} ({meeting_hours:.1f} hours)"  # #2129
                    calendar_context["meeting_load"] = {
                        "count": meeting_count,
                        "hours": meeting_hours,
                    }

            else:
                # DEFAULT: Standard detail
                # Issue #287 Fix #2: Prevent contradictory messages
                # Only show stats block if no current/next meeting mentioned
                if temporal_summary.get("current_meeting"):
                    current_meeting = temporal_summary["current_meeting"]
                    # Issue #597: Use normalized 'title' field, fallback to 'summary'
                    meeting_title = current_meeting.get("title") or current_meeting.get(
                        "summary", "a meeting"
                    )
                    # #1565: "You're currently in: <title>" read the current
                    # event's TITLE as if it were a PLACE ("You're currently
                    # in: Sandra and Brian" for a two-day all-day block PM
                    # confirmed is a real calendar event, not a location). An
                    # all-day block also isn't bounded by "right now" the way
                    # a timed meeting is, and the timed branch printed no end
                    # time at all — no way to tell how long "currently in"
                    # would last. Two distinct faces now, neither claiming a
                    # place.
                    if current_meeting.get("is_all_day"):
                        through = self._all_day_through_label(current_meeting)
                        through_note = f" (through {through})" if through else ""
                        # CXO copy pass pending (#1565)
                        message += f" Today is an all-day block: {meeting_title}{through_note}."
                    else:
                        until_face = self._meeting_face(current_meeting, user_tz, key="end_time")
                        # CXO copy pass pending (#1565)
                        message += (
                            f" You're in a meeting right now: {meeting_title} "
                            f"(until {until_face})."
                        )
                    calendar_context["current_meeting"] = meeting_title
                elif temporal_summary.get("next_meeting"):
                    next_meeting = temporal_summary["next_meeting"]
                    # Issue #597 used `start_time_formatted` when present and
                    # otherwise strftime'd the raw ISO. #1576: BOTH branches
                    # produced a bare face ("3:00 PM") with no zone, and the
                    # fallback's final `except` put the raw ISO string itself on
                    # screen. One formatter now, labeled, either way.
                    face = self._meeting_face(next_meeting, user_tz)
                    # Issue #597: Use normalized 'title' field, fallback to 'summary'
                    meeting_title = next_meeting.get("title") or next_meeting.get(
                        "summary", "Meeting"
                    )
                    message += f" Your next meeting is: {meeting_title} at {face}"
                    calendar_context["next_meeting"] = {
                        "title": meeting_title,
                        "time": face,
                    }
                else:
                    # No current or upcoming meeting - show daily summary
                    stats = temporal_summary.get("stats", {})
                    if not temporal_summary.get("events_read_established"):
                        # #2151 CAL-SWALLOW: success=True with no events read is a failed
                        # read, not a free day (CXO's template, 10-23).
                        message += (
                            " I couldn't check your calendar just now, so I can't say "
                            "what's on it today."
                        )
                        calendar_context["calendar_status"] = "read_failed"
                    elif stats.get("total_meetings_today", 0) > 0:
                        meeting_count = stats["total_meetings_today"]
                        message += f" ({meeting_count} meeting{'s' if meeting_count != 1 else ''} scheduled today)"  # #2129
                        calendar_context["meeting_load"] = {"count": meeting_count}
                    else:
                        message += " (No meetings - great day for deep work!)"
                        calendar_context["calendar_status"] = "free_day"

        except Exception as e:
            # Issue #287 Fix #3: Enhanced calendar validation and error handling
            # Calendar unavailable - log but continue with helpful message
            logger.warning(f"Calendar service unavailable: {e}", exc_info=True)

            if spatial_pattern != "EMBEDDED":
                # Provide user-friendly error message (not for EMBEDDED - too verbose)
                error_type = type(e).__name__
                if "timeout" in str(e).lower() or "TimeoutError" in error_type:
                    message += "\n\n⚠️ Note: Calendar check timed out. Your calendar may be temporarily unavailable."
                elif "auth" in str(e).lower() or "permission" in str(e).lower():
                    message += "\n\n⚠️ Note: Calendar authentication needed. Please check your calendar connection."
                else:
                    message += "\n\n⚠️ Note: I couldn't access your calendar right now. The calendar service may be unavailable."

            calendar_context["calendar_service"] = "unavailable"
            calendar_context["fallback_used"] = True
            calendar_context["error_type"] = type(e).__name__

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.TEMPORAL.value,
                "action": "provide_current_time_with_calendar",
                "confidence": 1.0,
                "context": {
                    "current_date": current_date,
                    "current_time": current_time,
                    # #1576: was the hardcoded literal "Pacific Time" — a claim
                    # about the reader's location, made by a string constant.
                    "timezone": timezone_short,
                    "calendar_context": calendar_context,
                },
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    def _detect_project_specific_query(self, intent: Intent, projects: List[str]) -> Optional[str]:
        """
        Issue #500: Detect if query asks about a specific project.

        Returns the matched project name if found, None otherwise.
        Patterns recognized:
        - "What's the status of HealthTrack?"
        - "How is the HealthTrack project going?"
        - "Status of HealthTrack"
        - "Tell me about HealthTrack"
        """
        if not intent or not intent.original_message or not projects:
            return None

        query = intent.original_message.lower()

        # Patterns that indicate project-specific query
        specific_patterns = [
            r"status of\s+(.+?)(?:\?|$|\s+project)",
            r"how is\s+(.+?)\s+(?:going|doing|project)",
            r"tell me about\s+(.+?)(?:\?|$)",
            r"update on\s+(.+?)(?:\?|$)",
            r"(.+?)\s+status(?:\?|$)",
            r"what about\s+(.+?)(?:\?|$)",
        ]

        import re

        for pattern in specific_patterns:
            match = re.search(pattern, query)
            if match:
                potential_project = match.group(1).strip()
                # Try to match against known projects (case-insensitive)
                for project in projects:
                    if project.lower() == potential_project.lower():
                        return project
                    # Fuzzy match: project name contains the query term or vice versa
                    if (
                        potential_project.lower() in project.lower()
                        or project.lower() in potential_project.lower()
                    ):
                        return project

        return None

    def _detect_landscape_request(self, intent: Intent) -> bool:
        """
        Issue #510: Detect if this is a 'show me the project landscape' query.
        Returns True if landscape pattern detected, False otherwise.
        """
        import re

        if not intent or not intent.original_message:
            return False

        query = intent.original_message.lower()

        # Patterns for landscape/portfolio queries
        patterns = [
            r"project\s+landscape",
            r"portfolio",
            r"project\s+overview",
            r"all\s+projects?\s+health",
            r"project\s+health",
            r"portfolio\s+health",
        ]

        for pattern in patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return True

        return False

    def _detect_status_report_request(self, intent: Intent) -> bool:
        """
        Issue #513: Detect if this is a 'give me a status report' query.
        Returns True if status report pattern detected, False otherwise.
        """
        import re

        if not intent or not intent.original_message:
            return False

        query = intent.original_message.lower()

        # Patterns for status report queries
        patterns = [
            r"status\s+report",
            r"give\s+me\s+(?:a\s+)?status",
            r"project\s+status",
            r"what'?s?\s+the\s+status",
            r"current\s+status",
            r"how\s+are\s+things\s+going",
        ]

        for pattern in patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return True

        return False

    def _calculate_project_health(
        self, project_name: str, github_data: Optional[Dict]
    ) -> Dict[str, str]:
        """
        Issue #510: Calculate project health status.

        Returns dict with:
        - status: "healthy", "at-risk", or "stalled"
        - reason: Human-readable explanation

        Health criteria:
        - Healthy: Activity within 14 days
        - At-risk: 14-30 days since last activity OR >20 open issues
        - Stalled: >30 days since last activity
        """
        from datetime import datetime

        if not github_data:
            return {"status": "unknown", "reason": "No GitHub data available"}

        # Check days since last activity
        last_activity = github_data.get("updated_at")
        days_since_activity = None

        if last_activity:
            try:
                dt = datetime.fromisoformat(last_activity.replace("Z", "+00:00"))
                days_since_activity = (datetime.now(dt.tzinfo) - dt).days
            except Exception:
                pass

        # Check open issues count
        open_issues = github_data.get("open_issues_count", 0)

        # Determine health status
        if days_since_activity is not None:
            if days_since_activity > 30:
                return {
                    "status": "stalled",
                    "reason": f"{days_since_activity} days since last activity",
                }
            elif days_since_activity > 14 or open_issues > 20:
                reasons = []
                if days_since_activity > 14:
                    reasons.append(f"{days_since_activity} days since last activity")
                if open_issues > 20:
                    reasons.append(f"{open_issues} open issues")
                return {"status": "at-risk", "reason": ", ".join(reasons)}
            else:
                return {
                    "status": "healthy",
                    "reason": f"Active within {days_since_activity} days",
                }

        # Fallback to issue count only
        if open_issues > 20:
            return {"status": "at-risk", "reason": f"{open_issues} open issues"}

        return {"status": "healthy", "reason": "Recent activity"}

    def _detect_project_list_request(self, intent: Intent) -> bool:
        """
        Issue #509: Detect if this is a project list query.
        Returns True if asking for list of projects.

        Patterns recognized:
        - "what projects are we working on"
        - "list projects"
        - "show projects"
        - "our projects"
        """
        if not intent or not intent.original_message:
            return False

        query = intent.original_message.lower()

        project_list_patterns = [
            "what projects",
            "list projects",
            "show projects",
            "our projects",
            "my projects",
            "all projects",
            "which projects",
        ]

        return any(pattern in query for pattern in project_list_patterns)

    def _format_project_specific_status(
        self, project: str, metadata: Dict, user_context, spatial_pattern: Optional[str] = None
    ) -> str:
        """
        Issue #500: Format detailed status for a single project.
        """
        if spatial_pattern == "EMBEDDED":
            # Brief format
            issues_count = metadata.get("open_issues_count")
            if issues_count is not None:
                return f"{project}: {issues_count} open issues"
            return f"{project}: Active"

        # Standard/Granular format
        lines = [f"**{project} Status**\n"]

        # GitHub metadata if available
        if metadata.get("has_github"):
            issues_count = metadata.get("open_issues_count")
            if issues_count is not None:
                lines.append(f"📋 **Open Issues**: {issues_count}")

                # Show issue previews
                issues_preview = metadata.get("issues_preview", [])
                if issues_preview and spatial_pattern != "EMBEDDED":
                    for issue in issues_preview[: 5 if spatial_pattern == "GRANULAR" else 3]:
                        number = issue.get("number", "?")
                        # #1628: degenerate GitHub titles never render verbatim
                        title = display_title(issue.get("title"), f"(untitled issue #{number})")[
                            :60
                        ]
                        lines.append(f"  - #{number}: {markdown_literal(title)}")

            repo = metadata.get("repository", "")
            if repo:
                lines.append(f"\n🔗 **Repository**: {repo}")
        else:
            lines.append("📊 **Status**: Active development")
            lines.append("ℹ️ No GitHub repository linked - add one in Settings → Projects")

        # Add organization context
        if user_context and user_context.organization:
            lines.append(f"\n🏢 **Organization**: {user_context.organization}")

        # Add priorities if GRANULAR
        if spatial_pattern == "GRANULAR" and user_context and user_context.priorities:
            lines.append("\n🎯 **Current Priorities**:")
            # #1762 (epic-6 sweep, 2026-09-24): all of them, and SILENTLY —
            # this cap carried no marker at all, so an elided priority left no
            # trace in the render the model reads back next turn. Same set and
            # same ruling as `_format_standard_priorities` / the GRANULAR
            # agenda: `user_context.priorities` is the hand-authored PIPER.md
            # list (bounded by construction), so render == data is both correct
            # and cheap. GatherOutcome §5b. Missed by the 2026-09-13 class-(a)
            # sweep because this site is silent, in the MOST detailed mode.
            for priority in user_context.priorities:
                lines.append(f"  - {markdown_literal(priority)}")

        return "\n".join(lines)

    async def _handle_status_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle 'What am I working on?' queries with spatial awareness.

        GREAT-4C Phase 1: Adds spatial intelligence for response granularity.
        GREAT-4C Phase 2: Adds error handling for missing configuration.
        Issue #500: Routes project-specific queries to dedicated handler.
        Issue #582: Added user_id parameter to enable database project lookup.
        """
        # Try to get user context with error handling
        # Issue #582: Pass user_id to enable loading projects from database
        try:
            user_context = await user_context_service.get_user_context(session_id, user_id)
        except Exception as e:
            logger.error(f"Failed to load user context: {e}")
            # Issue #908: Flag as generic — config error is not user-specific
            return {
                "message": "I'm having trouble accessing your configuration right now. "
                "Your PIPER.md file may be missing or unreadable. "
                "Would you like help setting it up?",
                "error": "config_unavailable",
                "action_required": "setup_piper_config",
                "is_generic_response": True,
                "intent": {
                    "category": IntentCategoryEnum.STATUS.value,
                    "action": "provide_status",
                    "confidence": 1.0,
                },
            }

        # Get spatial pattern (GREAT-4C Phase 1: Spatial intelligence)
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # Get projects from user context
        projects = user_context.projects

        # Check if we have project data
        if not projects:
            # ADR-059: Onboarding session start disabled (onboarding on ice).
            # Instead of offering interactive onboarding, give a simple floor response.
            # Issue #908: Flag as generic — no project data means template response
            return {
                "message": "You don't have any active projects configured yet. "
                "You can tell me about your projects anytime and I'll help you track them.",
                "is_generic_response": True,
                "intent": {
                    "category": IntentCategoryEnum.STATUS.value,
                    "action": "provide_status",
                    "confidence": 1.0,
                },
            }

        # Issue #509: Check for project list request first
        if self._detect_project_list_request(intent):
            return await self._handle_spatial_project_list(
                intent, session_id, user_context, spatial_pattern
            )

        # Issue #510: Check for landscape/portfolio health request
        if self._detect_landscape_request(intent):
            return await self._handle_spatial_project_landscape(
                intent, session_id, user_context, spatial_pattern
            )

        # Issue #513: Check for status report request
        if self._detect_status_report_request(intent):
            return await self._handle_status_report(
                intent, session_id, user_context, spatial_pattern
            )

        # Issue #500: Check for project-specific query
        specific_project = self._detect_project_specific_query(intent, projects)
        if specific_project:
            # Fetch metadata for just this project
            project_metadata = await self._get_project_metadata([specific_project], user_id=user_id)
            metadata = project_metadata.get(specific_project, {})
            message = self._format_project_specific_status(
                specific_project, metadata, user_context, spatial_pattern
            )
            if metadata.get("has_github"):
                # #2270: the project's GitHub status was read this turn.
                from services.intent_service.conversation_context import record_read

                record_read(
                    session_id, user_id, "get_project_status", str(specific_project), "its status"
                )
            return {
                "message": message,
                "intent": {
                    "category": IntentCategoryEnum.STATUS.value,
                    "action": "provide_project_specific_status",
                    "confidence": 1.0,
                    "context": {
                        "project": specific_project,
                        "spatial_pattern": spatial_pattern,
                        "has_github": metadata.get("has_github", False),
                    },
                },
                "spatial_pattern": spatial_pattern,
                "project_specific": True,
                "requires_clarification": False,
            }

        # Issue #18: Fetch project metadata from GitHub (for all projects)
        project_metadata = await self._get_project_metadata(projects, user_id=user_id)

        # Adjust response detail based on spatial pattern
        if spatial_pattern == "GRANULAR":
            # Detailed status with full project breakdown
            message = self._format_detailed_status(projects, user_context, project_metadata)
        elif spatial_pattern == "EMBEDDED":
            # Brief consolidated status
            message = self._format_consolidated_status(projects, user_context, project_metadata)
        else:
            # Standard moderate detail
            message = self._format_standard_status(projects, user_context, project_metadata)

        message += self._degrade_nudge(project_metadata)  # #1231
        if project_metadata:
            # #2270: the projects' GitHub status was read this turn.
            from services.intent_service.conversation_context import record_read

            record_read(session_id, user_id, "get_project_status", "your projects", "their status")

        project_context = {
            "projects": projects,
            "spatial_pattern": spatial_pattern,
            "organization": user_context.organization,
            "project_metadata": project_metadata,  # Issue #18: Include metadata
        }

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.STATUS.value,
                "action": "provide_project_status",
                "confidence": 1.0,
                "context": project_context,
            },
            "spatial_pattern": spatial_pattern,
            "has_github_metadata": bool(project_metadata),  # Issue #18: Flag for metadata
            "requires_clarification": False,
        }

    def _format_detailed_status(
        self, projects: list, user_context, project_metadata: Dict = None
    ) -> str:
        """GRANULAR: Full project details with comprehensive breakdown.

        Issue #18: Enhanced with real project metadata from GitHub when available.
        """
        if not projects:
            return "No active projects configured in your PIPER.md."

        project_metadata = project_metadata or {}
        details = ["Here's your detailed project status:\n"]

        for i, project in enumerate(projects, 1):
            details.append(f"\n**{i}. {markdown_literal(project)}**")

            # Issue #18: Use real metadata if available
            metadata = project_metadata.get(project, {})
            if metadata.get("has_github"):
                repo = metadata.get("repository", "")
                issues_count = metadata.get("open_issues_count")
                if issues_count is not None:
                    details.append(f"  - Open Issues: {issues_count}")
                    # Show issue previews in detailed view
                    issues_preview = metadata.get("issues_preview", [])
                    if issues_preview:
                        details.append("  - Recent issues:")
                        for issue in issues_preview[:3]:
                            number = issue.get("number", "?")
                            # #1628: degenerate GitHub titles never render verbatim
                            title = display_title(
                                issue.get("title"), f"(untitled issue #{number})"
                            )[:50]
                            details.append(f"    - #{number}: {markdown_literal(title)}")
                if repo:
                    details.append(f"  - Repository: {repo}")
            else:
                details.append(f"  - Status: Active development")

            details.append(f"  - Organization: {user_context.organization or 'Not specified'}")

        if user_context.priorities:
            # #1762 (epic-6 sweep): the whole hand-authored PIPER.md list —
            # the `[:3]` here was silent, under a label ("Current priorities:")
            # that reads as a complete enumeration. Same set, same ruling as
            # `_format_standard_priorities` (§5b).
            details.append(f"\n\nCurrent priorities: {', '.join(user_context.priorities)}")

        return "\n".join(details)

    def _format_consolidated_status(
        self, projects: list, user_context, project_metadata: Dict = None
    ) -> str:
        """EMBEDDED: Brief overview suitable for embedded context.

        Issue #18: Enhanced with total open issues count when available.
        """
        if not projects:
            return "No active projects."

        project_metadata = project_metadata or {}

        # Issue #18: Calculate total open issues if metadata available
        total_issues = 0
        has_metadata = False
        for project in projects:
            metadata = project_metadata.get(project, {})
            if metadata.get("has_github"):
                has_metadata = True
                issues_count = metadata.get("open_issues_count")
                if issues_count is not None:
                    total_issues += issues_count

        # Build response with optional issue count
        if len(projects) == 1:
            base = f"Working on: {projects[0]}"
        elif len(projects) <= 3:
            base = f"Working on {len(projects)} projects: {', '.join(projects)}"
        else:
            # #1762: EMBEDDED is a BREVITY mode, not a data-loss licence. The
            # rendered string is the only per-turn record reaching next-turn
            # context, so "+ N more" deleted projects from the model's world
            # (#1738's mechanism). `projects` here is the user's hand-authored
            # PIPER.md list — bounded by a human typing it, so naming all of
            # them stays a single line. GatherOutcome §5b.
            base = f"Working on {len(projects)} projects: {', '.join(projects)}"

        if has_metadata and total_issues > 0:
            return f"{base} ({total_issues} open issues)"
        return base

    def _format_standard_status(
        self, projects: list, user_context, project_metadata: Dict = None
    ) -> str:
        """DEFAULT: Moderate detail level for standard queries.

        Issue #18: Enhanced with open issues count per project when available.
        """
        if not projects:
            return "No active projects configured in your PIPER.md. Add projects to the 'Projects' section to see them here."

        project_metadata = project_metadata or {}
        summary = [
            f"You're working on {len(projects)} active project{'s' if len(projects) != 1 else ''}:\n"
        ]

        # #1762: every project, no "...and N more" — the header above already
        # claims len(projects), and a render that shows fewer than it counts is
        # a gap the assistant cannot answer about next turn (the render IS the
        # next-turn record; #1738's mechanism, GatherOutcome §5b).
        for project in projects:
            # Issue #18: Add issue count if available
            metadata = project_metadata.get(project, {})
            issues_count = metadata.get("open_issues_count")
            if issues_count is not None:
                summary.append(f"- {markdown_literal(project)} ({issues_count} open issues)")
            else:
                summary.append(f"- {markdown_literal(project)}")

        if user_context.organization:
            summary.append(f"\nOrganization: {user_context.organization}")

        return "\n".join(summary)

    def _format_project_list_embedded(self, projects: list, project_metadata: Dict = None) -> str:
        """
        Issue #509: EMBEDDED format for project list - brief overview.
        Returns: "You have X active projects: [names]"
        """
        if not projects:
            return "No active projects"

        project_count = len(projects)
        if project_count == 1:
            return f"You have 1 active project: {projects[0]}"
        elif project_count <= 3:
            return f"You have {project_count} active projects: {', '.join(projects)}"
        else:
            # #1762: see _format_consolidated_status — brevity mode, full set.
            return f"You have {project_count} active projects: {', '.join(projects)}"

    def _format_project_list_standard(self, projects: list, project_metadata: Dict = None) -> str:
        """
        Issue #509: STANDARD format for project list - names + issue counts + last activity.
        """
        if not projects:
            return "You don't have any active projects configured in your PIPER.md yet."

        project_metadata = project_metadata or {}
        lines = [f"You have {len(projects)} active project{'s' if len(projects) != 1 else ''}:\n"]

        for project in projects:
            metadata = project_metadata.get(project, {})

            # Build project line with metadata
            project_line = f"- **{project}**"

            # Add issue count if available
            issues_count = metadata.get("open_issues_count")
            if issues_count is not None:
                project_line += f" - {issues_count} open issue{'s' if issues_count != 1 else ''}"

            # Add last activity if available
            last_activity = metadata.get("last_activity")
            if last_activity:
                project_line += f", last activity: {last_activity}"

            lines.append(project_line)

        return "\n".join(lines)

    def _format_project_list_granular(self, projects: list, project_metadata: Dict = None) -> str:
        """
        Issue #509: GRANULAR format for project list - full details per project.
        """
        if not projects:
            return "You don't have any active projects configured in your PIPER.md yet."

        project_metadata = project_metadata or {}
        lines = ["**Your Active Projects**\n"]

        for i, project in enumerate(projects, 1):
            metadata = project_metadata.get(project, {})

            lines.append(f"\n**{i}. {markdown_literal(project)}**")

            # Repository info
            repo = metadata.get("repository")
            if repo:
                lines.append(f"   - Repository: {repo}")

            # Open issues
            issues_count = metadata.get("open_issues_count")
            if issues_count is not None:
                lines.append(f"   - Open Issues: {issues_count}")

                # Show issue previews
                issues_preview = metadata.get("issues_preview", [])
                if issues_preview:
                    lines.append("   - Recent issues:")
                    for issue in issues_preview[:3]:
                        number = issue.get("number", "?")
                        # #1628: degenerate GitHub titles never render verbatim
                        title = display_title(issue.get("title"), f"(untitled issue #{number})")[
                            :50
                        ]
                        lines.append(f"     - #{number}: {markdown_literal(title)}")

            # Last activity
            last_activity = metadata.get("last_activity")
            if last_activity:
                lines.append(f"   - Last Activity: {last_activity}")

            # GitHub status
            if metadata.get("has_github"):
                lines.append("   - GitHub: Connected")
            else:
                lines.append("   - GitHub: Not configured")

        return "\n".join(lines)

    async def _handle_spatial_project_list(
        self, intent: Intent, session_id: str, user_context, spatial_pattern: Optional[str]
    ) -> Dict:
        """
        Issue #509: Handle "What projects are we working on?" queries with enhanced metadata.

        Returns formatted list of projects with GitHub metadata (issue counts, last activity).
        Response format varies based on spatial_pattern (EMBEDDED/STANDARD/GRANULAR).
        """
        # Get projects from user context
        projects = user_context.projects

        # Check if we have projects
        if not projects:
            return {
                "message": "You don't have any active projects configured in your PIPER.md yet. "
                "Would you like me to help you set up your project portfolio?",
                "action_required": "configure_projects",
                "intent": {
                    "category": IntentCategoryEnum.STATUS.value,
                    "action": "provide_project_list",
                    "confidence": 1.0,
                },
                "spatial_pattern": spatial_pattern,
                "requires_clarification": False,
            }

        # Fetch project metadata from GitHub (#1547: user-scoped gate)
        project_metadata = await self._get_project_metadata(
            projects, user_id=getattr(user_context, "user_id", None)
        )

        # Format response based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_project_list_embedded(projects, project_metadata)
        elif spatial_pattern == "GRANULAR":
            message = self._format_project_list_granular(projects, project_metadata)
        else:
            message = self._format_project_list_standard(projects, project_metadata)

        message += self._degrade_nudge(project_metadata)  # #1231

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.STATUS.value,
                "action": "provide_project_list",
                "confidence": 1.0,
                "context": {
                    "projects": projects,
                    "spatial_pattern": spatial_pattern,
                    "has_github_metadata": bool(project_metadata),
                },
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    async def _handle_priority_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle 'What's my top priority?' queries with spatial awareness.

        GREAT-4C Phase 1: Adds spatial intelligence for response granularity.
        GREAT-4C Phase 2: Adds error handling for missing configuration.
        Issue #511: Routes priority recommendation queries to dedicated handler.
        Issue #582: Added user_id parameter to enable database project lookup.
        """
        # Try to get user context with error handling
        # Issue #582: Pass user_id to enable loading projects from database
        try:
            user_context = await user_context_service.get_user_context(session_id, user_id)
        except Exception as e:
            logger.error(f"Failed to load user context: {e}")
            # Issue #908: Flag as generic — config error is not user-specific
            return {
                "message": "I'm having trouble accessing your configuration right now. "
                "Your PIPER.md file may be missing or unreadable. "
                "Would you like help setting it up?",
                "error": "config_unavailable",
                "action_required": "setup_piper_config",
                "is_generic_response": True,
                "intent": {
                    "category": IntentCategoryEnum.PRIORITY.value,
                    "action": "provide_priority",
                    "confidence": 1.0,
                },
            }

        # Get spatial pattern (GREAT-4C Phase 1: Spatial intelligence)
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # Issue #511: Check if this is a priority recommendation request
        if self._detect_priority_recommendation_request(intent):
            return await self._handle_spatial_priority_recommendation(
                intent, session_id, user_context, spatial_pattern
            )

        # Get priorities from user context
        priorities = user_context.priorities

        # Check if we have priority data
        if not priorities:
            # Issue #908: Flag as generic — no priority data means template response
            return {
                "message": "You don't have any priorities configured in your PIPER.md yet. "
                "Would you like me to help you set up your priority list?",
                "action_required": "configure_priorities",
                "is_generic_response": True,
                "intent": {
                    "category": IntentCategoryEnum.PRIORITY.value,
                    "action": "provide_priority",
                    "confidence": 1.0,
                },
            }

        # Issue #496: Fetch priority metadata from GitHub
        priority_metadata = await self._get_priority_metadata(user_id=user_id)

        # Adjust response detail based on spatial pattern
        if spatial_pattern == "GRANULAR":
            # Detailed priorities with breakdown
            message = self._format_detailed_priorities(priorities, user_context, priority_metadata)
        elif spatial_pattern == "EMBEDDED":
            # Brief priority statement
            message = self._format_consolidated_priorities(
                priorities, user_context, priority_metadata
            )
        else:
            # Standard moderate detail
            message = self._format_standard_priorities(priorities, user_context, priority_metadata)

        priority_context = {
            "priorities": priorities,
            "spatial_pattern": spatial_pattern,
            "organization": user_context.organization,
            "priority_metadata": priority_metadata,  # Issue #496: Include metadata
        }

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.PRIORITY.value,
                "action": "provide_top_priority",
                "confidence": 1.0,
                "context": priority_context,
            },
            "spatial_pattern": spatial_pattern,
            "has_github_metadata": bool(priority_metadata.get("has_github")),  # Issue #496
            "requires_clarification": False,
        }

    # #1799: the one honest sentence all three PRIORITY renders share when
    # `_get_priority_metadata`'s GitHub read failed (`source_failed=True`).
    # Before #1799 only GRANULAR (`_format_detailed_priorities`) read the
    # flag; STANDARD and EMBEDDED rendered the failure's empty
    # `high_priority_issues` list identically to a genuinely clean read —
    # a false all-clear (m-44). One shared string, not three copies, so the
    # renders can never drift apart on what "we couldn't check" says.
    _PRIORITY_SOURCE_FAILED_NOTE = (
        "I couldn't check your high-priority GitHub issues just now — try again in a moment."
    )
    # #1799 EMBEDDED register — CXO ruling 2026-09-24: the "(N total)" count is the
    # hand-authored PIPER.md list's length and is NOT touched by the GitHub read, so
    # it stays exactly as it renders; the failed read only removes the "+ N urgent
    # GitHub issues" clause, so the gap is stated as its OWN terse clause after the
    # count — never packed into the count's parenthetical (a certain fact next to an
    # unrelated gap must not read as one uncertain thing), never dropped (the count
    # was never in question). Terse on purpose: EMBEDDED's whole design point is
    # brevity, so it gets its own form of the same honest fact rather than
    # STANDARD/GRANULAR's full sentence.
    _PRIORITY_SOURCE_FAILED_EMBEDDED_TAIL = "GitHub priorities unchecked"

    def _format_detailed_priorities(
        self, priorities: list, user_context, priority_metadata: Dict = None
    ) -> str:
        """GRANULAR: Detailed priority breakdown.

        Issue #496: Enhanced with GitHub high-priority issues when available.
        """
        if not priorities:
            return "No priorities configured in your PIPER.md."

        priority_metadata = priority_metadata or {}
        details = ["Here are your priorities in detail:\n"]

        for i, priority in enumerate(priorities, 1):
            details.append(f"\n**Priority {i}: {priority}**")
            details.append(f"  - Status: Active")

        # Issue #496: Add high-priority GitHub issues if available
        high_priority_issues = priority_metadata.get("high_priority_issues", [])
        if high_priority_issues:
            details.append("\n\n**GitHub High-Priority Issues:**")
            for issue in high_priority_issues[:5]:
                number = issue.get("number", "?")
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(issue.get("title"), f"(untitled issue #{number})")
                labels = ", ".join(issue.get("labels", []))
                details.append(f"  - #{number}: {markdown_literal(title)}")
                if labels:
                    details.append(f"    Labels: {labels}")
        elif priority_metadata.get("source_failed"):
            # #1425/F2: source errored — be honest that we couldn't check, never
            # assert emptiness (the false-claim this fix kills). #1799: this is
            # now the shared note all three PRIORITY renders use verbatim.
            details.append(f"\n\n*{self._PRIORITY_SOURCE_FAILED_NOTE}*")
        elif priority_metadata.get("has_github"):
            details.append("\n\n*No high-priority (P0/P1) GitHub issues found.*")
        elif priority_metadata.get("degrade_reason"):
            # #1231 (Arch-ratified): derive the "connect me" nudge from the shared
            # reason→copy policy — not a silent omission, not an inline string.
            from services.intent_service.degradation_copy import degrade_nudge

            # #2407: the connector the metadata degraded on, never a default.
            nudge = degrade_nudge(
                priority_metadata["degrade_reason"], priority_metadata["degrade_connector"]
            )
            details.append(f"\n\n*{nudge}*")

        if user_context.organization:
            details.append(f"\n\nOrganization context: {user_context.organization}")

        return "\n".join(details)

    def _format_consolidated_priorities(
        self, priorities: list, user_context, priority_metadata: Dict = None
    ) -> str:
        """EMBEDDED: Brief priority summary.

        Issue #496: Enhanced with high-priority issue count when available.
        Issue #1799: a failed GitHub read used to be counted as
        `len([]) == 0` and silently drop the urgent-issues clause — rendering
        identically to a genuinely clean check. It now renders the shared
        honest note instead (checked first, before the count is derived).
        """
        if not priorities:
            return "No priorities set."

        priority_metadata = priority_metadata or {}

        base = f"Top priority: {priorities[0]}"
        if len(priorities) > 1:
            base += f" ({len(priorities)} total)"

        if priority_metadata.get("source_failed"):
            return f"{base} — {self._PRIORITY_SOURCE_FAILED_EMBEDDED_TAIL}"

        high_priority_count = len(priority_metadata.get("high_priority_issues", []))
        if high_priority_count > 0:
            return f"{base} + {high_priority_count} urgent GitHub issues"
        return base

    def _format_standard_priorities(
        self, priorities: list, user_context, priority_metadata: Dict = None
    ) -> str:
        """DEFAULT: Moderate detail for priorities.

        Issue #496: Enhanced with high-priority GitHub issues when available.
        """
        if not priorities:
            return "No priorities configured in your PIPER.md. Add priorities to the 'Priorities' section to see them here."

        priority_metadata = priority_metadata or {}
        message = [f"Your top priority today is: **{priorities[0]}**\n"]

        if len(priorities) > 1:
            message.append("\nOther priorities:")
            # #1762: all of them. `priorities` is the user's hand-authored
            # PIPER.md list (bounded by construction), and the render is the
            # only per-turn record the model reads back next turn — an elided
            # priority is one it believes it was never told (#1738's mechanism,
            # GatherOutcome §5b).
            for priority in priorities[1:]:
                message.append(f"- {markdown_literal(priority)}")

        # Issue #496 / #1799: Add high-priority GitHub issues if available,
        # or the shared honest failure note if the read failed. Before #1799
        # a failed read's empty `high_priority_issues` list fell through this
        # `if` silently — the section just wasn't there, indistinguishable
        # from "checked, none found" (m-44 false all-clear).
        high_priority_issues = priority_metadata.get("high_priority_issues", [])
        if high_priority_issues:
            message.append("\n\n**Urgent GitHub Issues:**")
            # #1762 (epic-6 sweep): every issue we HOLD. The held set is
            # already gather-capped upstream (`high_priority_issues[:5]` in
            # _get_priority_metadata — that cap's honesty is #1776/#1781's
            # lane, not this render's), so this `[:3]` dropped 2 of 5 items
            # the handler had in hand, silently, under a heading that reads
            # as the complete urgent set. PPM's epic-6 threshold rules the
            # case directly: a hidden tail of ≤3 is ceremony — show them.
            for issue in high_priority_issues:
                number = issue.get("number", "?")
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(issue.get("title"), f"(untitled issue #{number})")
                message.append(f"- #{number}: {markdown_literal(title)}")
        elif priority_metadata.get("source_failed"):
            message.append(f"\n\n*{self._PRIORITY_SOURCE_FAILED_NOTE}*")

        if user_context.organization:
            message.append(f"\n\nOrganization: {user_context.organization}")

        return "\n".join(message)

    def _get_immediate_focus(self, current_hour: int, user_context) -> str:
        """Get time-based immediate focus suggestion with fallback for missing context."""
        if 6 <= current_hour < 9:
            if user_context and user_context.organization:
                return f"Morning development work - perfect time for deep focus on {user_context.organization} implementation and coordination."
            else:
                return "Morning development work - perfect time for deep focus and complex problem-solving."
        elif 9 <= current_hour < 14:
            if user_context and user_context.organization:
                return f"Collaboration time - coordinate with your team on {user_context.organization} implementation."
            else:
                return "Collaboration time - good for meetings and team coordination."
        elif 14 <= current_hour < 17:
            if user_context and user_context.projects:
                top_project = user_context.projects[0]
                return f"Project execution - work on {top_project} tasks."
            else:
                return "Execution time - work on your current tasks and deliverables."
        elif 17 <= current_hour < 18:
            return "Documentation and handoff preparation - wrap up today's work and prepare for tomorrow."
        else:
            return "Flexible time - consider strategic planning or methodology refinement."

    # The literal every calendar render used to fall back to. Kept as a named
    # constant only so the tests that pin its ABSENCE have something to point
    # at: "TBD" was not a graceful degrade, it was the visible symptom of a key
    # that did not exist (#1576).
    _NO_TIME_FACE = "time unknown"

    @staticmethod
    def _meeting_face(item: Optional[Dict], tz_name: Optional[str], key: str = "start_time") -> str:
        """The one way this file turns a calendar instant into printable text.

        #1576 (audit F2). Every calendar time render in this file did its own
        thing: print the raw ISO, strftime it bare, or fall back to the literal
        "TBD" — sometimes all three in one function. They now share this.

        Reads the adapter's own key (``start_time``) rather than the ``start``
        several call sites guessed at, and returns an explicit "time unknown"
        rather than a plausible-looking placeholder when the instant is missing
        or unparseable: a render that cannot say *when* should say so, not
        print three letters the reader will try to interpret.
        """
        if not item:
            return CanonicalHandlers._NO_TIME_FACE
        if item.get("is_all_day"):
            return ALL_DAY_FACE
        face = format_iso_as_user_time(item.get(key) or item.get("start"), tz_name)
        return face or CanonicalHandlers._NO_TIME_FACE

    @staticmethod
    def _all_day_through_label(item: Dict) -> Optional[str]:
        """Weekday name of an all-day block's last covered day, or ``None`` for
        a single-day block.

        #1565: the Google adapter's ``end_time`` for an all-day event is the
        API's EXCLUSIVE end date (a 2-day block spanning Mon-Tue reports
        ``end_time`` of Wed), so the last real day is one before it. Returns
        ``None`` when start and (adjusted) end collapse to the same calendar
        day, so a single-day all-day event doesn't grow a spurious
        "(through Monday)" onto itself.
        """
        start_raw = item.get("start_time")
        end_raw = item.get("end_time")
        if not start_raw or not end_raw:
            return None
        try:
            start_date = datetime.fromisoformat(str(start_raw).replace("Z", "+00:00")).date()
            last_date = (
                datetime.fromisoformat(str(end_raw).replace("Z", "+00:00")) - timedelta(days=1)
            ).date()
        except (ValueError, TypeError):
            return None
        if last_date <= start_date:
            return None
        return last_date.strftime("%A")

    async def _get_calendar_context(self, user_id: Optional[str] = None) -> Optional[Dict]:
        """
        Issue #495: Get calendar context for meeting-aware guidance.

        Returns next meeting and free time blocks if calendar is configured.
        Falls back gracefully if calendar is not available.

        Issue #847: Uses config_service.is_configured(user_id) instead of
        plugin.is_configured() which always returns False without user context (#784).
        """
        try:
            # Issue #847: Check configuration using config_service with user_id
            # Plugin-level is_configured() always returns False without user context (#784)
            if not user_id:
                return None

            from services.integrations.calendar.config_service import CalendarConfigService

            try:
                config_service = CalendarConfigService()
                if not config_service.is_configured(user_id):
                    return None
            except Exception as e:  # silent-ok: calendar context degrades to absent, but LOGGED — a FAILED config probe must not silently read as not-configured (wrong-empty, #1423 3b; honest degrade_reason is #1231-family follow-up)
                logger.warning("calendar_config_probe_failed", error=str(e), user_id=user_id)
                return None

            # Get calendar router from plugin
            from services.integrations.calendar.calendar_integration_router import (
                CalendarIntegrationRouter,
            )

            # Issue #849: Thread user_id for user-scoped calendar auth
            calendar_router = CalendarIntegrationRouter(user_id=user_id)

            # Get next meeting
            next_meeting = await calendar_router.get_next_meeting()
            free_blocks = await calendar_router.get_free_time_blocks()

            # #1576: the zone for every FACE below, resolved once.
            tz_name = await datetime_utils.user_timezone_name(user_id)

            # Annotated because the literal makes mypy infer dict[str, bool]
            # from its single `True`, and every subsequent key here is a dict,
            # list or int — four [assignment] errors that were being absorbed
            # by the #1436 ceiling rather than fixed. #1576 adds a fifth
            # (`free_blocks`), so the annotation lands with it.
            calendar_context: Dict[str, Any] = {
                "has_calendar": True,
            }

            # #1576 — the contract this dict owes its three consumers, stated
            # once because getting it wrong was silent for months:
            #   `start`/`end`   aware ISO INSTANTS, for arithmetic only
            #                   (_synthesize_focus_recommendation's time-until).
            #   `*_display`     the labeled FACE, the only thing that prints.
            # They used to be read off `next_meeting.get("start")` — a key the
            # calendar adapter does not emit (it emits `start_time`) — so
            # `start` was None for every user with a working calendar, and all
            # three agenda formatters printed the literal "TBD". A dead render
            # and an unlabeled face stacked on the same line; naming the two
            # roles apart is what stops them recurring as one bug.
            if next_meeting:
                start_iso = next_meeting.get("start_time") or next_meeting.get("start")
                end_iso = next_meeting.get("end_time") or next_meeting.get("end")
                calendar_context["next_meeting"] = {
                    "title": next_meeting.get("title", next_meeting.get("summary", "Untitled")),
                    "start": start_iso,
                    "end": end_iso,
                    "start_display": self._meeting_face(next_meeting, tz_name),
                }

            if free_blocks:
                # #1576: `free_blocks` itself was never written here, so the
                # GRANULAR agenda's "Focus Time Available" section was
                # unreachable behind a key nothing set — a whole render that
                # could not run, with no error to notice.
                calendar_context["free_blocks"] = [
                    {
                        "start": block.get("start_time"),
                        "end": block.get("end_time"),
                        "duration_minutes": block.get("duration_minutes"),
                        "start_display": self._meeting_face(block, tz_name),
                        "end_display": self._meeting_face(block, tz_name, key="end_time"),
                    }
                    for block in free_blocks
                ]
                # Get first free block
                first_free = free_blocks[0] if free_blocks else None
                if first_free:
                    calendar_context["next_free_block"] = {
                        "start": first_free.get("start_time"),
                        "start_display": self._meeting_face(first_free, tz_name),
                        "duration_minutes": first_free.get("duration_minutes"),
                    }
                calendar_context["free_blocks_count"] = len(free_blocks)

            return calendar_context

        except Exception as e:
            logger.debug(f"Calendar context unavailable: {e}")
            return None

    async def _apply_calendar_offer(
        self,
        *,
        user_id: Optional[str],
        user_intent_mentions_calendar: bool,
    ) -> str:
        """Issue #790: Apply trust-gated calendar setup offer policy.

        Looks up the user's trust stage + prior offer state, runs the
        decision helper, and persists any new state. Returns the offer
        text to append to the response message (empty if no offer).

        Returns "" if user_id is missing (anonymous request) or any
        infra lookup fails — never raises.
        """
        if not user_id:
            return ""

        try:
            from uuid import UUID

            from services.domain.user_preference_manager import UserPreferenceManager
            from services.intent_service.calendar_offer_policy import (
                decide_calendar_offer,
            )

            user_uuid = UUID(user_id)
            preference_manager = UserPreferenceManager()
            current_state = await preference_manager.get_calendar_setup_offer_state(user_uuid)

            # No trust read (ADR-086; Arch's reader ruling 2026-12-06): this is a
            # once-only setup prompt governed by its own offer state, not a grant.
            decision = decide_calendar_offer(
                calendar_connected=False,
                current_state=current_state,
                user_intent_mentions_calendar=user_intent_mentions_calendar,
            )

            if decision.new_state is not None and decision.new_state != current_state:
                await preference_manager.set_calendar_setup_offer_state(
                    user_uuid, decision.new_state
                )

            return decision.offer_text if decision.should_offer else ""
        except Exception as e:
            logger.warning(f"Calendar offer policy failed: {e}")
            return ""

    def _degrade_nudge(self, metadata: Dict) -> str:
        """#1231 (Arch-ratified): the "connect me" nudge to append ONCE when a connector was
        skipped (not-configured/not-connected), derived from the shared reason→copy policy —
        never a silent omission. '' when the connector is available. Once-per-response for
        connector-level degrade (Arch: per-item only for partial/item-level misses)."""
        reason = metadata.get("__degrade_reason__") if metadata else None
        if reason is None:
            return ""
        from services.intent_service.degradation_copy import degrade_nudge

        # #2407: the connector the metadata degraded on, never a default.
        return f"\n\n*{degrade_nudge(reason, metadata['__degrade_connector__'])}*"

    async def _get_project_metadata(
        self, projects: list, user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Issue #18: Get real project metadata from GitHub.

        Returns metadata for each project including:
        - open_issues_count: Number of open issues
        - has_github: Whether GitHub is connected
        - repository: Repository name if matched

        Falls back gracefully if GitHub is not available.

        #1547 (audit F3): the gate reads the canonical IntegrationStatusService
        (user-scoped, binding-first). The previous `plugin.is_configured()` gate
        is constant-false (#784), so EVERY project-status answer degraded and
        nudged already-connected users to connect (#1231 copy). Sibling
        `_get_priority_metadata` was fixed for this in #847; this one was missed.
        """
        project_metadata = {}

        try:
            # Canonical user-scoped check (binding-first — OAuth counts)
            from services.integrations.integration_status_service import (
                IntegrationStatusService,
            )

            if not await IntegrationStatusService().is_configured(user_id, "github"):
                from services.mcp.consumer.connector import DegradationReason

                logger.debug("GitHub not configured — honest-degrade (#1231)")
                return {
                    "__degrade_reason__": DegradationReason.NOT_CONFIGURED,
                    "__degrade_connector__": "GitHub",
                }

            # Import and instantiate GitHub domain service
            from services.domain.github_domain_service import GitHubDomainService

            github_service = GitHubDomainService()

            # Check connection status
            connection_status = github_service.get_connection_status()
            if not connection_status.get("connected"):
                from services.mcp.consumer.connector import DegradationReason

                logger.debug("GitHub not connected — honest-degrade (#1231)")
                return {
                    "__degrade_reason__": DegradationReason.CONNECT_REQUIRED,
                    "__degrade_connector__": "GitHub",
                }

            # Get repositories list (#1723: async since the adapter implemented it)
            repos = await github_service.list_repositories()
            repo_names = {repo.get("name", "").lower(): repo for repo in repos}

            # Try to match projects to repositories
            for project in projects:
                project_lower = project.lower().replace(" ", "-").replace("_", "-")

                # Look for matching repository
                matched_repo = None
                for repo_name, repo_data in repo_names.items():
                    if project_lower in repo_name or repo_name in project_lower:
                        matched_repo = repo_data
                        break

                if matched_repo:
                    # Get open issues for this repository
                    try:
                        full_name = matched_repo.get("full_name", "")
                        open_issues = await github_service.get_open_issues(full_name, days_back=30)
                        project_metadata[project] = {
                            "has_github": True,
                            "repository": full_name,
                            "open_issues_count": len(open_issues),
                            "issues_preview": open_issues[:3] if open_issues else [],
                        }
                    except Exception as e:
                        logger.debug(f"Could not get issues for {project}: {e}")
                        project_metadata[project] = {
                            "has_github": True,
                            "repository": matched_repo.get("full_name", ""),
                            "open_issues_count": None,
                        }
                else:
                    project_metadata[project] = {
                        "has_github": False,
                        "repository": None,
                    }

            return project_metadata

        except Exception as e:
            logger.debug(f"Project metadata unavailable: {e}")
            return {}

    async def _get_priority_metadata(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Issue #496: Get priority-related metadata from GitHub.

        Returns metadata including:
        - high_priority_issues: List of P0/P1 labeled issues
        - has_github: Whether GitHub is connected
        - milestone_info: Current milestone if any

        Falls back gracefully if GitHub is not available.

        Issue #847: Uses config_service.is_configured(user_id) instead of
        plugin.is_configured() which always returns False without user context (#784).

        #1547 (audit F4): the gate is now the canonical IntegrationStatusService,
        which is binding-FIRST (#1329) — GitHubConfigService.is_configured is
        PAT-only, so an OAuth-bound-no-PAT user read "not configured" here while
        the web /health page correctly said healthy. Chat and web now share one
        status source.
        """
        try:
            # Issue #847: user-scoped check (plugin-level is constant-false, #784)
            if not user_id:
                logger.debug("No user_id, returning empty priority metadata")
                return {}

            try:
                from services.integrations.integration_status_service import (
                    IntegrationStatusService,
                )

                if not await IntegrationStatusService().is_configured(user_id, "github"):
                    # #1231 (Arch-ratified): carry the DegradationReason so the formatter
                    # surfaces "connect me" via the shared copy policy, never a silent {}.
                    # NOT_CONFIGURED = onboard gap (never set up), distinct from CONNECT_REQUIRED.
                    from services.mcp.consumer.connector import DegradationReason

                    logger.debug("GitHub not configured for user — honest-degrade (#1231)")
                    return {
                        "degrade_reason": DegradationReason.NOT_CONFIGURED,
                        "degrade_connector": "GitHub",
                    }
            except Exception as e:  # silent-ok: degrades to empty context, but LOGGED — this block's own comment says "never a silent {}" and the exception path was doing exactly that (#1423 3b)
                logger.warning("github_status_probe_failed", error=str(e), user_id=user_id)
                return {}

            # Import and instantiate GitHub domain service
            from services.domain.github_domain_service import GitHubDomainService

            github_service = GitHubDomainService()

            # Check connection status
            connection_status = github_service.get_connection_status()
            if not connection_status.get("connected"):
                # Configured but this user hasn't connected → CONNECT_REQUIRED (reconnect gap).
                from services.mcp.consumer.connector import DegradationReason

                logger.debug("GitHub not connected — honest-degrade (#1231)")
                return {
                    "degrade_reason": DegradationReason.CONNECT_REQUIRED,
                    "degrade_connector": "GitHub",
                }

            # Get default repository from the user-scoped resolver (#1366 Component A).
            # piper_config_loader.load_github_config().default_repository is a single
            # unscoped file read at server-instance level — on a shared instance it would
            # hand every user PM's own default repo. ConnectorConfigService (via
            # get_user_default_repo) is the per-user, DB-backed source of truth.
            from uuid import UUID

            from services.integrations.github.repo_resolver import get_user_default_repo

            default_repo = await get_user_default_repo(UUID(user_id))

            if not default_repo:
                return {"has_github": True, "high_priority_issues": []}

            # Get open issues and filter by priority labels
            try:
                open_issues = await github_service.get_open_issues(default_repo, days_back=30)

                # #2458: the one rule for "high priority" (PPM's label set), shared
                # with the status gather and the floor's lines.
                from services.integrations.github.priority_labels import is_high_priority

                high_priority_issues = []

                for issue in open_issues:
                    if is_high_priority(issue.get("labels", [])):
                        high_priority_issues.append(
                            {
                                "number": issue.get("number"),
                                "title": issue.get("title", "")[:60],
                                "labels": issue.get("labels", []),
                                "url": issue.get("url", issue.get("html_url", "")),
                            }
                        )

                return {
                    "has_github": True,
                    "repository": default_repo,
                    "high_priority_issues": high_priority_issues[:5],  # Top 5
                    "total_open_issues": len(open_issues),
                }

            except Exception as e:  # silent-ok: failure surfaces as honest "couldn't check" via source_failed (#1425)
                # #1425/F2: source FAILED — flag it so the renderer says "I couldn't
                # check" (honest) instead of "no high-priority issues found" (a false
                # claim about the user's work). Raised from DEBUG to WARNING: a
                # swallowed error that changes what the user is told is not debug noise.
                logger.warning(f"Could not get priority issues (source failed): {e}")
                return {"has_github": True, "high_priority_issues": [], "source_failed": True}

        except (
            Exception
        ) as e:  # silent-ok: failure surfaces as honest "couldn't check" via source_failed (#1425)
            logger.warning(f"Priority metadata unavailable (source failed): {e}")
            return {"source_failed": True}

    def _synthesize_focus_recommendation(
        self,
        current_hour: int,
        user_context,
        calendar_context: Optional[Dict],
        project_metadata: Optional[Dict],
        priority_metadata: Optional[Dict],
    ) -> Dict[str, Any]:
        """
        Issue #497: Synthesize focus recommendation from all available context.

        Combines calendar, projects, and priorities to provide personalized guidance.
        Suggests missing integrations when appropriate.

        Returns:
            Dict with:
            - recommendation: Primary focus recommendation
            - time_available: Minutes until next commitment (if known)
            - urgent_items: Count of urgent items needing attention
            - missing_integrations: List of integrations that would help
            - context_level: "rich" | "partial" | "minimal"
        """
        recommendation = {
            "primary_focus": None,
            "time_available": None,
            "urgent_items": 0,
            "open_issues": 0,
            "missing_integrations": [],
            "context_level": "minimal",
            "suggestions": [],
        }

        # Determine context richness
        has_calendar = bool(calendar_context and calendar_context.get("has_calendar"))
        has_projects = bool(project_metadata)
        has_priorities = bool(priority_metadata and priority_metadata.get("has_github"))
        has_user_priorities = bool(user_context and user_context.priorities)

        if has_calendar and has_projects and has_priorities:
            recommendation["context_level"] = "rich"
        elif has_calendar or has_projects or has_priorities:
            recommendation["context_level"] = "partial"

        # Suggest missing integrations
        if not has_calendar:
            recommendation["missing_integrations"].append("calendar")
        if not has_priorities and not has_projects:
            recommendation["missing_integrations"].append("github")

        # Calculate time available until next meeting
        if calendar_context and calendar_context.get("next_meeting"):
            next_meeting = calendar_context["next_meeting"]
            start_time = next_meeting.get("start")
            if start_time:
                # Try to parse and calculate minutes
                try:
                    from datetime import datetime

                    # Handle ISO format or time string
                    if "T" in str(start_time):
                        meeting_time = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
                        now = (
                            datetime.now(meeting_time.tzinfo)
                            if meeting_time.tzinfo
                            else datetime.now()
                        )
                        delta = meeting_time - now
                        recommendation["time_available"] = max(0, int(delta.total_seconds() / 60))
                except Exception:
                    pass  # Can't parse, skip time calculation

        # Count urgent items — a FAILED read is carried as a fact, never as zero
        # (#1799 / #1425: absence ≠ failed check).
        if priority_metadata:
            recommendation["priority_source_failed"] = bool(priority_metadata.get("source_failed"))
            if not recommendation["priority_source_failed"]:
                urgent_issues = priority_metadata.get("high_priority_issues", [])
                recommendation["urgent_items"] = len(urgent_issues)
                recommendation["open_issues"] = priority_metadata.get("total_open_issues", 0)

        # Generate primary focus recommendation
        time_available = recommendation["time_available"]
        urgent_count = recommendation["urgent_items"]

        # Build contextual recommendation
        if time_available is not None and time_available < 30:
            # Less than 30 minutes - quick tasks only
            recommendation["primary_focus"] = "quick-tasks"
            recommendation["suggestions"].append(
                "Short time window - handle quick tasks or prepare for your meeting"
            )
        elif time_available is not None and time_available < 60:
            # 30-60 minutes - focused but short
            if urgent_count > 0:
                recommendation["primary_focus"] = "urgent-issues"
                recommendation["suggestions"].append(
                    f"Address {urgent_count} urgent issue(s) before your meeting"
                )
            else:
                recommendation["primary_focus"] = "focused-work"
                recommendation["suggestions"].append(
                    "Good window for focused work on your top priority"
                )
        elif urgent_count > 0:
            # Has urgent items
            recommendation["primary_focus"] = "urgent-issues"
            recommendation["suggestions"].append(
                f"You have {urgent_count} urgent GitHub issue(s) requiring attention"
            )
        elif has_user_priorities:
            # Focus on top priority
            recommendation["primary_focus"] = "top-priority"
            top_priority = user_context.priorities[0]
            recommendation["suggestions"].append(f"Focus on your top priority: {top_priority}")
        else:
            # Generic time-based recommendation
            recommendation["primary_focus"] = "time-based"

        # Add integration suggestions
        if recommendation["missing_integrations"]:
            missing = recommendation["missing_integrations"]
            if "calendar" in missing and "github" in missing:
                recommendation["suggestions"].append(
                    "Tip: Connect your calendar and GitHub for more personalized guidance"
                )
            elif "calendar" in missing:
                recommendation["suggestions"].append(
                    "Tip: Connect your calendar for meeting-aware recommendations"
                )
            elif "github" in missing:
                recommendation["suggestions"].append(
                    "Tip: Connect GitHub to see your project issues and priorities"
                )

        return recommendation

    def _format_detailed_guidance(
        self,
        current_hour: int,
        user_context,
        calendar_context: Optional[Dict] = None,
        project_metadata: Optional[Dict] = None,
        priority_metadata: Optional[Dict] = None,
        focus_recommendation: Optional[Dict] = None,
    ) -> str:
        """GRANULAR: Comprehensive guidance with all timeframes and context.

        Issue #497: Enhanced with synthesized focus recommendation.
        """
        focus = self._get_immediate_focus(current_hour, user_context)
        priority_text = (
            user_context.priorities[0]
            if user_context and user_context.priorities
            else "your key priorities"
        )
        org_text = (
            user_context.organization
            if user_context and user_context.organization
            else "your projects"
        )

        focus_recommendation = focus_recommendation or {}
        details = ["Here's comprehensive guidance for your focus:\n"]

        # Issue #497: Show synthesized recommendation first if available
        suggestions = focus_recommendation.get("suggestions", [])
        if suggestions:
            details.append("**Recommended Focus**:")
            for suggestion in suggestions[:2]:  # Top 2 suggestions
                details.append(f"  → {suggestion}")
            details.append("")

        details.append(f"**Immediate Focus (Right Now)**:")
        details.append(f"  {focus}\n")

        # Issue #495: Add calendar context if available
        if calendar_context and calendar_context.get("next_meeting"):
            next_meeting = calendar_context["next_meeting"]
            meeting_title = next_meeting.get("title", "Upcoming meeting")
            time_available = focus_recommendation.get("time_available")
            details.append(f"**Next Meeting**: {meeting_title}")
            if time_available is not None:
                details.append(f"  Time available: {time_available} minutes\n")
            elif next_meeting.get("start_display"):
                # #1576: was `next_meeting['start']`, which is the aware ISO
                # instant — "Starting at: 2026-09-23T15:00:00-07:00". The face
                # and the instant now have separate keys precisely so a render
                # cannot reach for the wrong one by accident.
                details.append(f"  Starting at: {next_meeting['start_display']}\n")
            else:
                details.append("")

        # Issue #497: Show urgent issues if available
        urgent_count = focus_recommendation.get("urgent_items", 0)
        if focus_recommendation.get("priority_source_failed"):
            details.append(f"*{self._PRIORITY_SOURCE_FAILED_NOTE}*")
            details.append("")
        elif urgent_count > 0 and priority_metadata:
            high_priority_issues = priority_metadata.get("high_priority_issues", [])
            details.append(f"**Urgent Items ({urgent_count})**:")
            # #1762 (epic-6 sweep): every issue we hold — see
            # _format_standard_priorities. Sharper here because the header
            # states `urgent_count` and then rendered three: the count and the
            # list disagreed inside one block (m-44 within the turn).
            for issue in high_priority_issues:
                number = issue.get("number", "?")
                # #1628: degenerate GitHub titles never render verbatim
                title = display_title(issue.get("title"), f"(untitled issue #{number})")
                details.append(f"  - #{number}: {markdown_literal(title)}")
            details.append("")

        details.append(f"**Today's Key Focus**:")
        details.append(f"  - Primary priority: {priority_text}")
        if user_context and user_context.priorities and len(user_context.priorities) > 1:
            details.append(f"  - Secondary priorities:")
            # #1762 (epic-6 sweep): the a5 twin — `_format_standard_priorities`
            # had the identical `[1:N]` shape over the same PIPER.md list and
            # was fixed to `[1:]` on 2026-09-13. This one was silent, so the
            # census's marker grep never saw it.
            for priority in user_context.priorities[1:]:
                details.append(f"    - {markdown_literal(priority)}")

        details.append(f"\n**This Week**:")
        details.append(f"  - Continue work on {org_text}")
        if user_context and user_context.projects:
            details.append(f"  - Active projects:")
            # #1762 (epic-6 sweep): every project. Same hand-authored PIPER.md
            # set that #1738 and the class-(a) sweep already render whole at
            # five sibling sites; this one was silent and was missed.
            for project in user_context.projects:
                # Issue #497: Add issue count from project metadata
                meta = (project_metadata or {}).get(project, {})
                issues_count = meta.get("open_issues_count")
                if issues_count is not None:
                    details.append(f"    - {markdown_literal(project)} ({issues_count} issues)")
                else:
                    details.append(f"    - {markdown_literal(project)}")

        details.append(f"\n**Strategic Direction**:")
        details.append(
            f"  - Deliver on your priorities while maintaining progress across all projects"
        )
        details.append(f"  - Balance deep focus work with collaboration and coordination")
        details.append(f"  - Maintain quality standards throughout implementation")

        # Issue #497: Add integration tips if missing
        missing = focus_recommendation.get("missing_integrations", [])
        if missing:
            tip = suggestions[-1] if suggestions and "Tip:" in suggestions[-1] else None
            if tip:
                details.append(f"\n*{tip}*")

        return "\n".join(details)

    def _format_consolidated_guidance(
        self,
        current_hour: int,
        user_context,
        calendar_context: Optional[Dict] = None,
        focus_recommendation: Optional[Dict] = None,
    ) -> str:
        """EMBEDDED: Brief guidance suitable for embedded context.

        Issue #497: Uses synthesized focus recommendation when available.
        """
        focus_recommendation = focus_recommendation or {}
        suggestions = focus_recommendation.get("suggestions", [])

        # Issue #497: Use synthesized recommendation if available
        if suggestions:
            # Get first actionable suggestion (not a tip)
            for suggestion in suggestions:
                if not suggestion.startswith("Tip:"):
                    # Shorten for embedded context
                    if len(suggestion) > 50:
                        return f"Focus: {suggestion[:47]}..."
                    return f"Focus: {suggestion}"

        # Fallback to time-based focus
        focus = self._get_immediate_focus(current_hour, user_context)

        # Extract just the key action from the focus
        if "Morning development" in focus:
            return "Focus: Deep work"
        elif "Collaboration" in focus:
            return "Focus: Team coordination"
        elif "Project execution" in focus or "Execution time" in focus:
            return "Focus: Task execution"
        elif "Documentation" in focus:
            return "Focus: Wrap-up and handoff"
        else:
            return "Focus: Strategic planning"

    def _format_standard_guidance(
        self,
        current_hour: int,
        user_context,
        calendar_context: Optional[Dict] = None,
        priority_metadata: Optional[Dict] = None,
        focus_recommendation: Optional[Dict] = None,
    ) -> str:
        """
        DEFAULT: Moderate detail for standard guidance queries.
        Issue #495: Includes calendar context when available.
        Issue #497: Enhanced with synthesized focus recommendation.
        """
        focus = self._get_immediate_focus(current_hour, user_context)
        priority_text = (
            user_context.priorities[0]
            if user_context and user_context.priorities
            else "your key priorities"
        )
        org_text = (
            user_context.organization
            if user_context and user_context.organization
            else "your projects"
        )

        focus_recommendation = focus_recommendation or {}
        message = []

        # Issue #497: Show synthesized recommendation first if available
        suggestions = focus_recommendation.get("suggestions", [])
        if suggestions:
            # Get actionable suggestions (not tips)
            actionable = [s for s in suggestions if not s.startswith("Tip:")]
            if actionable:
                message.append(f"**Recommended**: {actionable[0]}\n")

        message.append(f"Based on your current priorities and the time of day:\n")
        message.append(f"**Right Now**: {focus}\n")

        # Issue #495: Add meeting context if available
        if calendar_context and calendar_context.get("next_meeting"):
            next_meeting = calendar_context["next_meeting"]
            meeting_title = next_meeting.get("title", "Upcoming meeting")
            time_available = focus_recommendation.get("time_available")
            message.append(next_meeting_note(meeting_title, time_available))

        # Issue #497: Show urgent items if available
        urgent_count = focus_recommendation.get("urgent_items", 0)
        if focus_recommendation.get("priority_source_failed"):
            message.append(f"*{self._PRIORITY_SOURCE_FAILED_NOTE}*\n")
        elif urgent_count > 0:
            message.append(
                f"**Urgent**: {urgent_count} high-priority GitHub issue(s) need attention.\n"
            )

        message.append(f"**Today's Key Focus**: {priority_text}\n")
        message.append(f"**This Week**: Continue work on {org_text}\n")
        message.append(
            f"**Strategic Direction**: Deliver on your priorities while maintaining progress across all projects."
        )

        # Issue #497: Add integration tips if missing
        tips = [s for s in suggestions if s.startswith("Tip:")]
        if tips:
            message.append(f"\n*{tips[0]}*")

        return "\n".join(message)

    def _detect_setup_request(self, intent: Intent) -> Optional[str]:
        """
        Issue #498: Detect if the intent is asking about setting up or configuring something.

        Returns the setup topic if detected, None otherwise.
        Recognizes common setup patterns:
        - "help me set up my projects"
        - "set up my project portfolio"
        - "configure my projects"
        - "set up integrations"
        """
        if not intent:
            return None
        # #1460 idiom B: attribute first, dict fallback — dict-only writers
        # (unbackfilled paths like the pre-fix detect_multiple route) must
        # still gate correctly. This detector guards the #814 setup flow.
        original_message = intent.original_message or (intent.context or {}).get(
            "original_message", ""
        )
        if not original_message:
            return None

        raw_input = original_message.lower()

        # Setup patterns with their topics
        setup_patterns = [
            # Project setup
            (["set up", "setup", "configure"], ["project", "projects", "portfolio"], "projects"),
            # Integration setup
            (
                ["set up", "setup", "configure", "connect"],
                ["integration", "integrations", "github", "slack", "calendar", "notion"],
                "integrations",
            ),
            # General setup
            (
                ["set up", "setup", "configure", "get started"],
                ["piper", "everything", "system"],
                "general",
            ),
        ]

        for verbs, nouns, topic in setup_patterns:
            has_verb = any(verb in raw_input for verb in verbs)
            has_noun = any(_names_setup_target(raw_input, noun) for noun in nouns)
            if has_verb and has_noun:
                return topic

        return None

    def _format_project_setup_guidance(self) -> Dict:
        """
        Issue #498: Format guidance response for project setup requests.

        Returns structured guidance with link to settings page.

        #1775: the has-projects branch was deleted here — both production
        callers always passed a static "no projects" case (the N>0 case is
        handled inline by `_handle_project_setup_request` per #814 Option C,
        below), so the branch was provably unreachable. This is the
        no-projects path only now.
        """
        # No projects yet - guide through setup
        message = """I'd be happy to help you set up your projects!

To configure your project portfolio:
1. Visit the **Projects** settings page: [Settings → Projects](/settings/projects)
2. Click "Add Project" to create a new project
3. Optionally link it to a GitHub repository for issue tracking

**What to include for each project:**
- **Name**: A clear, descriptive project name
- **Description**: Brief summary of the project's purpose
- **Repository**: (Optional) GitHub repo for issue integration

Ask me how project context works any time. Are you ready to set up your first project?"""
        # #2024 (Arch ruling + CXO copy, 2026-10-15): an armed offer is ONE
        # yes/no question, stored as rendered. The old either/or ("explain
        # more ..., or are you ready ...?") had no yes-answer; the
        # explanation half is now a statement with no offer.
        # #2035 (Arch's rule, CXO's shape B): its "yes" leads to a WRITE, so
        # it arms the #846 store with the offer_add_project landing ("yes"
        # asks the name), never the #852 contextual hint it was. This
        # method has no offer-store access: the record rides the result as
        # "write_offer" and IntentService._arm_write_offer arms it.
        from services.intent_service.add_project_clarify import build_add_project_offer

        write_offer = build_add_project_offer(
            question="Are you ready to set up your first project?"
        )

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.GUIDANCE.value,
                "action": "provide_setup_guidance",
                "confidence": 1.0,
                "context": {
                    "setup_topic": "projects",
                    "has_existing_projects": False,
                    "settings_link": "/settings/projects",
                },
            },
            "setup_type": "projects",
            "requires_clarification": False,
            "write_offer": write_offer,  # #2035: armed at the seam (#846)
        }

    async def _handle_project_setup_request(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Issue #814: Handle explicit project setup requests with interactive routing.

        0 projects: Start interactive portfolio onboarding conversation
        N>0 projects: Acknowledge existing + offer to add more (CXO Option C)
        No user_id: Fall back to static guidance
        """
        from services.personality.formality import DEFAULT_WARMTH, formality_label

        # If no user_id, fall back to static guidance
        if not user_id:
            return self._format_project_setup_guidance()

        # Fetch user context (same service already used in this code path)
        user_context = None
        try:
            user_context = await user_context_service.get_user_context(session_id, user_id)
        except Exception as e:
            logger.warning(f"Could not fetch user context for setup routing: {e}")

        has_projects = user_context and user_context.projects
        project_names = user_context.projects if has_projects else []
        project_count = len(project_names)

        # ADR-059: Interactive onboarding disabled (on ice).
        # Instead of launching onboarding workflow, give helpful guidance.
        if project_count == 0:
            return self._format_project_setup_guidance()

        # Case 2: N>0 projects — state-aware response (CXO Option C)
        label = formality_label(DEFAULT_WARMTH)

        # #2024 (Arch ruling + CXO copy, 2026-10-15): an armed offer is ONE
        # yes/no question, stored as rendered. The warm/balanced either/or
        # outros became one question plus a review statement. The
        # professional outro is a statement: it arms nothing, because a
        # statement binds no "yes".
        # #2035 (Arch's rule, CXO's shape B): "yes" leads to a WRITE, so the
        # question arms the #846 store with the offer_add_project landing
        # (via "write_offer", armed by IntentService._arm_write_offer),
        # never the #852 contextual hint it was.
        offer_text: Optional[str] = "Want to add another?"
        if label == "warm":
            intro = f"You've already got {project_count} project{'s' if project_count != 1 else ''} set up"
            outro = "Say 'list my projects' to review what you have. Want to add another?"
        elif label == "professional":
            intro = f"You currently have {project_count} active project{'s' if project_count != 1 else ''}"
            outro = "I can help you add a new project or review your existing portfolio."
            offer_text = None
        else:  # balanced
            intro = f"You have {project_count} project{'s' if project_count != 1 else ''} in your portfolio"
            outro = "Say 'list my projects' to review what you have. Want to add another?"

        # #1762: the intro above states project_count; the list must match it.
        # Bounded user-owned set (PIPER.md), render == data (GatherOutcome §5b).
        project_list = ""
        for project in project_names:
            project_list += f"- {markdown_literal(project)}\n"

        message = f"""{intro}!

**Your Projects:**
{project_list}
{outro}"""

        result: Dict[str, Any] = {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.GUIDANCE.value,
                "action": "provide_setup_guidance",
                "confidence": 1.0,
                "context": {
                    "setup_topic": "projects",
                    "has_existing_projects": True,
                    "project_count": project_count,
                    "triggered_by": "explicit_setup_request",
                },
            },
            "setup_type": "projects",
            "requires_clarification": False,
        }
        if offer_text is not None:
            from services.intent_service.add_project_clarify import build_add_project_offer

            result["write_offer"] = build_add_project_offer(question=offer_text, user_id=user_id)
        return result

    # #2093: which single integration a question names. A word set, not a regex
    # (Arch 2026-10-19: word sets are binders too, covered by review); a message
    # naming two or none is the general ask.
    _INTEGRATION_WORDS: Dict[str, Tuple[str, ...]] = {
        "github": ("github",),
        "slack": ("slack",),
        "calendar": ("calendar", "gcal"),
        "notion": ("notion",),
    }

    @classmethod
    def _asked_integration(cls, original_message: Optional[str]) -> Optional[str]:
        text = (original_message or "").lower()
        hits = [
            name for name, words in cls._INTEGRATION_WORDS.items() if any(w in text for w in words)
        ]
        return hits[0] if len(hits) == 1 else None

    async def _format_integration_setup_guidance(
        self, user_id: Optional[str] = None, original_message: Optional[str] = None
    ) -> Dict:
        """
        Issue #498: Format guidance response for integration setup requests.

        #1547: the connected/not-connected split is read live from
        IntegrationStatusService per-user — the plugin registry's `configured`
        bit was constant-false for all four real plugins (#784), so this
        guidance told CONNECTED users everything was "Not connected" and
        enumerated Demo beside real integrations (#1534). The canonical set
        excludes Demo structurally.

        #2093 (CXO's words, 2026-10-19): a yes/no question about ONE integration
        gets one sentence; the general ask leads with Connected and shows
        "Not connected yet:" plus setup guidance only for what is missing. When
        all four are connected there is no opener and no "Popular integrations"
        block: the list is the answer. Facts (connected, tested, failed) come
        from the status service, never from the text.
        """
        # Check which integrations are configured (user-scoped, binding-first)
        statuses: Dict[str, Dict[str, Any]] = {}
        status_check_failed = False
        try:
            from services.integrations.integration_status_service import (
                ALTERNATIVE_CONNECT,
                ALTERNATIVE_RECONNECT,
                DISPLAY_NAMES,
                KNOWN_INTEGRATIONS,
                IntegrationStatusService,
                needs_reconnecting,
                not_offered_alternative,
                not_offered_message,
                offered_connectors,
            )

            BETA_OFFERED_CONNECTORS = offered_connectors()  # #2238: this host's offered set

            raw = await IntegrationStatusService().get_all(user_id)
            for name in KNOWN_INTEGRATIONS:
                st = dict(raw.get(name) or {})
                st["needs_reconnecting"] = needs_reconnecting(st)
                statuses[name] = st
        except Exception as e:  # silent-ok: #1423 — guidance still renders without live status, but the failure is now WARN-logged with traceback (was debug) AND the message honestly says the status check failed instead of silently omitting connection state
            status_check_failed = True
            DISPLAY_NAMES = {}
            KNOWN_INTEGRATIONS = ("github", "slack", "calendar", "notion")
            logger.warning(f"Could not check integration status: {e}", exc_info=True)

        def _display(name: str) -> str:
            return DISPLAY_NAMES.get(name, name.title())

        def _state(st: Dict[str, Any]) -> str:
            if st.get("check_failed"):
                return "check_failed"  # #2151 ISS-STATUS: never "not connected"
            if not st.get("configured"):
                return "not_connected"
            if st.get("needs_reconnecting"):
                return "needs_reconnecting"
            if st.get("healthy") is True:
                return "connected_ok"
            if st.get("healthy") is False:
                return "connected_failed"
            return "connected_untested"

        needs_reconnect = [n for n, st in statuses.items() if _state(st) == "needs_reconnecting"]
        configured = [
            n
            for n, st in statuses.items()
            if _state(st) in ("connected_ok", "connected_untested", "connected_failed")
        ]
        # #2237 (CXO 2026-10-30 20:5x): the general "Not connected yet" list follows the
        # offered set, the same source as the Integrations page's cards and the
        # capability block (BETA_OFFERED_CONNECTORS). A connector the beta doesn't offer
        # is never listed as "not connected yet": that invites a connect the page and
        # the server refuse. Asked about by name, it gets the not-offered sentence above.
        not_configured = [
            n
            for n, st in statuses.items()
            if _state(st) == "not_connected" and n in BETA_OFFERED_CONNECTORS
        ]
        unchecked = [n for n, st in statuses.items() if _state(st) == "check_failed"]
        asked = self._asked_integration(original_message)

        def _settings_path(name: str) -> str:
            return f"Settings → Integrations → {_display(name)}"

        if asked and not status_check_failed:
            st = statuses.get(asked, {})
            state = _state(st)
            disp = _display(asked)
            if state == "check_failed":
                # #2151 (CXO's template, 10-23): a failed check is said as one.
                message = (
                    f"I couldn't check {disp} just now, so I can't say whether it's connected. "
                    "Try again in a moment; if it keeps failing, tell us."
                )
            elif state == "not_connected" and asked not in BETA_OFFERED_CONNECTORS:
                # #2237 (CXO 10-30): a connect ask for a connector outside the offered set.
                # Issue 2696 (CXO 2026-12-17): the second sentence reads this person's
                # state for each offered connector: "connect" when it is not connected,
                # "reconnect" when it needs reconnecting, left out when it is connected
                # or its check failed (nothing is claimed about it).
                verbs = {
                    n: {
                        "not_connected": ALTERNATIVE_CONNECT,
                        "needs_reconnecting": ALTERNATIVE_RECONNECT,
                    }.get(_state(statuses.get(n, {})))
                    for n in BETA_OFFERED_CONNECTORS
                }
                alternative = not_offered_alternative(verbs)
                message = not_offered_message(asked) + (f" {alternative}" if alternative else "")
            elif state == "not_connected":
                # CXO 10-23 21:22: "No," answers a yes/no ask ("is Notion connected?");
                # opening a how-ask ("how do I connect Google Calendar?") with it reads
                # like an answer to a different question.
                first_word = (original_message or "").strip().split(" ", 1)[0].lower()
                if first_word in ("is", "are", "am", "do", "does", "did", "has", "have"):
                    message = (
                        f"No, {disp} isn't connected. You can connect it in "
                        f"{_settings_path(asked)}."
                    )
                else:
                    message = f"{disp} isn't connected yet. Connect it in {_settings_path(asked)}."
            elif state == "needs_reconnecting":
                # Issue 2687 (CXO, 2026-12-15): the same connection state gets the same
                # reply on a setup ask as on a list ask (issue 2681). GitHub gets one of
                # the two existing lines, chosen by the stored reason; another connector
                # gets the same sentence with its own name.
                if asked == "github":
                    from services.integrations.integration_status_service import (
                        github_stale_binding_reason,
                    )
                    from services.mcp.consumer.github_adapter import github_reconnect_line

                    message = github_reconnect_line(await github_stale_binding_reason(user_id))
                else:
                    message = (
                        f"{disp} no longer accepts your connection. "
                        "Reconnect it in Settings, under Integrations."
                    )
            elif state == "connected_ok":
                message = f"Yes, {disp} is connected."
            elif state == "connected_failed":
                reason = st.get("last_error")
                message = (
                    f"{disp} is connected, but the last check failed"
                    + (f": {reason}" if reason else "")
                    + ". Press Test in Settings → Integrations to try again."
                )
            else:
                message = f"Yes, {disp} is connected (not tested yet)."
        else:
            lines: List[str] = []
            if status_check_failed:
                lines.append(
                    "I couldn't check your current connection status just now, so I can't say "
                    "which of these are already connected."
                )
                lines.append("")
                lines.append(
                    "You can connect integrations in **Settings → Integrations** (/settings/integrations):"
                )
                for name in KNOWN_INTEGRATIONS:
                    if name not in BETA_OFFERED_CONNECTORS:  # #2237: offered set only
                        continue
                    lines.append(f"  - {_display(name)}")
            else:
                if configured:
                    lines.append("✅ **Connected:**")
                    for name in configured:
                        state = _state(statuses[name])
                        mark = ""
                        if state == "connected_untested":
                            mark = " (not tested yet)"
                        elif state == "connected_failed":
                            reason = statuses[name].get("last_error")
                            mark = " (last check failed" + (f": {reason}" if reason else "") + ")"
                        lines.append(f"  - {_display(name)}{mark}")
                # #2072 follow-up (CXO's words, 2026-10-17): its own group between
                # Connected and Not connected, only when it has members.
                if needs_reconnect:
                    lines.append("")
                    lines.append("🟡 **Needs reconnecting:**")
                    for name in needs_reconnect:
                        lines.append(f"  - {_display(name)}")
                    # CXO's 10-17 words, kept verbatim (pinned by test_stale_binding_renderers_2072).
                    lines.append(f"Reconnect it in {_settings_path(needs_reconnect[0])}.")
                if unchecked:
                    # #2151: the checks that worked are still shown above; this names
                    # the ones that couldn't run (CXO's partial form, 10-23).
                    lines.append("")
                    lines.append(
                        "I couldn't check "
                        + ", ".join(_display(n) for n in unchecked)
                        + " just now, so the list above doesn't include "
                        + ("it" if len(unchecked) == 1 else "them")
                        + ". Try again in a moment; if it keeps failing, tell us."
                    )
                if not_configured:
                    lines.append("")
                    lines.append("⚪ **Not connected yet:**")
                    for name in not_configured:
                        lines.append(
                            f"  - {_display(name)} — connect it in {_settings_path(name)}."
                        )
                    lines.append("")
                    # #852/#2035 contextual offer and #814 continuity, both verbatim: the
                    # question arms as a contextual offer (test_write_offers_846_2035).
                    lines.append(
                        "Each integration has its own setup process. "
                        "Would you like guidance on setting up a specific integration?"
                    )
                    lines.append("")
                    lines.append(
                        "Once you've connected an integration, let me know and I'll help test the connection."
                    )
                if not lines:
                    # Issue 2479 (Arch 01M8J1EQB0): the names come from the one offered
                    # set, never a typed list.
                    lines.append(nothing_connected_line())
            message = "\n".join(lines)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.GUIDANCE.value,
                "action": "provide_setup_guidance",
                "confidence": 1.0,
                "context": {
                    "setup_topic": "integrations",
                    "asked_integration": asked,
                    "configured_integrations": configured,
                    "needs_reconnecting_integrations": needs_reconnect,
                    "available_integrations": not_configured,
                    "settings_link": "/settings",
                },
            },
            "setup_type": "integrations",
            "requires_clarification": False,
            # Issue #852: Track contextual offer for continuation
            "offer_hint": {
                "continuation_hint": "provide guidance on setting up a specific integration",
                "offer_text": "Would you like guidance on setting up a specific integration?",
            },
        }

    def _format_general_setup_guidance(self) -> Dict:
        """
        Issue #498: Format guidance response for general setup requests.

        Returns overview of all setup options.
        """
        # Issue 2479 (CXO): the checklist named a connector this beta does not offer,
        # and told a hosted person to edit a file on the server. The connector lines
        # come from ``offered_connectors()`` (the one predicate, 2475), and the
        # PIPER.md step is said only where the person runs Piper and can edit it.
        connector_lines = "\n".join(f"   - {line}" for line in setup_checklist_connector_lines())
        priorities_step = (
            ""
            if is_hosted_deployment()
            else """
4. **Define your priorities** 🎯
   Edit your PIPER.md file to set daily priorities
"""
        )
        message = f"""I'd be happy to help you get set up with Piper!

**Getting Started Checklist:**

1. **Configure your profile** ⚙️
   → [Settings](/settings)
   Set your name, timezone, and preferences

2. **Set up your projects** 📁
   → [Settings → Projects](/settings/projects)
   Add the projects you're working on

3. **Connect integrations** 🔗
   → [Settings](/settings)
{connector_lines}
{priorities_step}
**Quick Tips:**
- Ask "What can you help me with?" to see my capabilities
- Ask "What am I working on?" to see your project status
- Ask "What should I focus on?" for personalized guidance

What would you like to set up first?"""

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.GUIDANCE.value,
                "action": "provide_setup_guidance",
                "confidence": 1.0,
                "context": {
                    "setup_topic": "general",
                    "settings_link": "/settings",
                },
            },
            "setup_type": "general",
            "requires_clarification": False,
        }

    def _detect_agenda_request(self, intent: Intent) -> bool:
        """
        Issue #499: Detect if the intent is asking about today's agenda or schedule.

        Returns True if agenda request detected, False otherwise.
        Recognizes patterns like:
        - "What's on the agenda for today?"
        - "What's my schedule today?"
        - "What do I have today?"
        - "Show me today's agenda"
        """
        if not intent:
            return False
        # #1460 idiom B: attribute first, dict fallback (see _detect_setup_request).
        original_message = intent.original_message or (intent.context or {}).get(
            "original_message", ""
        )
        if not original_message:
            return False

        raw_input = original_message.lower()

        # Agenda/schedule keywords combined with today reference
        agenda_patterns = [
            # Direct agenda questions
            ("agenda", "today"),
            ("schedule", "today"),
            ("on for today", None),
            ("have today", None),
            ("have on today", None),
            ("today's agenda", None),
            ("today's schedule", None),
            ("today's plan", None),
            ("planned for today", None),
            ("lined up for today", None),
            ("coming up today", None),
        ]

        for pattern, required_suffix in agenda_patterns:
            if pattern in raw_input:
                if required_suffix is None or required_suffix in raw_input:
                    return True

        return False

    async def _get_todays_todos(self, user_id, limit: int = 10) -> Tuple[Optional[List[Dict]], int]:
        """
        Issue #499: Fetch today's pending todos for agenda aggregation.

        Principal-audit F1 (2026-08-08): this took session_id and queried
        get_todos_by_owner(owner_id=session_id) — but todos are WRITTEN with
        owner_id=user_id, so the agenda's Tasks section was structurally empty
        for every authenticated user. Sessions are not owners; principals are.
        Anonymous callers own no todos: honest [].

        #1776 (m-44): returns ``(todos, total_pending)``. ``limit`` is a GATHER
        cap — it truncates before any render exists — so ``len(todos)`` is the
        CAP, not a measurement, and the formatters used to print it as
        "**Total**: N pending tasks". The pre-LIMIT row count rides the same
        query (``COUNT(*) OVER ()``, the #1645 idiom), so the total costs no
        extra round trip and cannot disagree with the page it describes. The
        tuple is deliberate: a caller that ignores the count now has to say so
        in code rather than by omission.

        Returns ``(None, 0)`` on a source failure — the #1425 sentinel is
        preserved exactly, so the formatters still render "couldn't check"
        rather than "no tasks".
        """
        if not user_id:
            return [], 0
        try:
            from services.database.models import TodoPriority, TodoStatus
            from services.database.session_factory import AsyncSessionFactory
            from services.repositories.todo_repository import TodoRepository

            async with AsyncSessionFactory.session_scope() as session:
                todo_repo = TodoRepository(session)

                # Get pending todos ordered by priority, plus the true count
                # of pending rows this owner has (pre-LIMIT).
                todos, total_pending = await todo_repo.get_todos_by_owner_with_total(
                    owner_id=str(user_id),
                    status=TodoStatus.PENDING,
                    limit=limit,
                )

                # #1436 (B12 family): domain.Todo carries `.text` (not `.title`)
                # and a plain-str `.priority` — the old attribute reads raised
                # AttributeError into the swallow below, so the agenda's Tasks
                # section ALWAYS reported source-failed. Dict key stays "title"
                # (the formatters' contract).
                return [
                    {
                        "title": todo.text,
                        "priority": todo.priority or "medium",
                        "due_date": todo.due_date.isoformat() if todo.due_date else None,
                        "context": todo.context,
                    }
                    for todo in todos
                ], total_pending
        except Exception as e:  # silent-ok: None sentinel -> formatters render honest "couldn't check", never "no tasks" (#1425)
            logger.warning(f"Could not fetch todos for agenda (source failed): {e}")
            return None, 0

    @staticmethod
    def _true_todo_total(todos: Optional[List[Dict]], total_pending: Optional[int]) -> int:
        """The denominator an agenda render may state (#1776, m-44).

        ``total_pending`` is the gather's own pre-LIMIT row count. When it is
        absent (a caller that never had one — e.g. a direct formatter call in
        a test), ``len(todos)`` is genuinely all that is known AND is then
        true, because nothing was capped away by a gather that never ran.
        Never the other way round: a supplied count always wins over the
        slice length.
        """
        if total_pending is not None:
            return total_pending
        return len(todos or [])

    def _format_agenda_embedded(
        self,
        calendar_context: Optional[Dict],
        todos: Optional[List[Dict]],
        priorities: List[str],
        total_pending: Optional[int] = None,
    ) -> str:
        """Issue #499: Format minimal agenda for EMBEDDED spatial pattern."""
        parts = []

        # Calendar summary (brief)
        if calendar_context:
            if calendar_context.get("current_meeting"):
                parts.append(
                    f"In meeting: {calendar_context['current_meeting'].get('title', 'Meeting')}"
                )
            elif calendar_context.get("next_meeting"):
                # #1576 (audit F2, site 1 of 3): read `start_time` from a dict
                # built with `start` — always "TBD" in production.
                next_time = calendar_context["next_meeting"].get(
                    "start_display", self._NO_TIME_FACE
                )
                parts.append(f"Next: {next_time}")

        # Todo count (None = lookup failed, never claim zero — #1425)
        if todos is None:
            parts.append("tasks unavailable")
        elif todos:
            # #1776: EMBEDDED renders a bare count and NO list, so the count is
            # the ENTIRE claim — `len(todos)` here was the gather cap (10)
            # announced as the user's task total.
            parts.append(f"{self._true_todo_total(todos, total_pending)} tasks")

        # Top priority
        if priorities:
            parts.append(f"Focus: {priorities[0][:30]}...")

        return " | ".join(parts) if parts else "No agenda items"

    def _format_agenda_standard(
        self,
        calendar_context: Optional[Dict],
        todos: Optional[List[Dict]],
        priorities: List[str],
        total_pending: Optional[int] = None,
    ) -> str:
        """Issue #499: Format standard agenda response."""
        message = "Here's your agenda for today:\n\n"

        # Calendar section
        if calendar_context:
            if calendar_context.get("current_meeting"):
                meeting = calendar_context["current_meeting"]
                message += f"**Now**: {meeting.get('title', 'Meeting')}\n"
            if calendar_context.get("next_meeting"):
                next_meeting = calendar_context["next_meeting"]
                # #1576 (audit F2, site 2 of 3).
                next_time = next_meeting.get("start_display", self._NO_TIME_FACE)
                message += (
                    f"**Next Meeting**: {next_meeting.get('title', 'Meeting')} " f"at {next_time}\n"
                )
            if calendar_context.get("meeting_count"):
                message += f"**Total Meetings**: {calendar_context['meeting_count']} today\n"
            message += "\n"

        # Tasks section (None = lookup failed, never claim "no pending" — #1425)
        if todos is None:
            message += "**Tasks**: I couldn't check your tasks just now — the to-do lookup failed. Try again shortly.\n"
        elif todos:
            message += "**Tasks**:\n"
            # #1762: every gathered todo. The render is the only per-turn record
            # reaching next-turn context (build_recent_history, #1122), so an
            # elided task is one the assistant cannot name when asked "what else
            # is on my list?" — it can only describe its own render (#1738).
            # The user's todo list is theirs and bounded; §5b. (The gather above
            # is separately capped at limit=10 in _get_todays_todos — a GATHER
            # cap, a different defect, tracked in the #1762 census.)
            for todo in todos:
                priority_icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                    todo["priority"], "⚪"
                )
                message += f"- {priority_icon} {markdown_literal(todo['title'])}\n"
            # #1776: STANDARD states no total at all, so a capped gather here
            # is SILENT rather than false — m-44's purest form, since an
            # unannounced subset reads as a measurement. Stated only when the
            # gather actually truncated; the complete case renders as before.
            _total = self._true_todo_total(todos, total_pending)
            if _total > len(todos):
                message += f"\n(Showing the first {len(todos)} of {_total} pending tasks.)\n"
        else:
            message += "**Tasks**: No pending tasks\n"

        # Priorities section
        if priorities:
            message += f"\n**Focus Priority**: {priorities[0]}\n"

        return message

    def _format_agenda_granular(
        self,
        calendar_context: Optional[Dict],
        todos: Optional[List[Dict]],
        priorities: List[str],
        total_pending: Optional[int] = None,
    ) -> str:
        """Issue #499: Format detailed agenda for GRANULAR spatial pattern."""
        message = "# Today's Full Agenda\n\n"

        # Calendar section with full details
        message += "## 📅 Calendar\n"
        if calendar_context:
            if calendar_context.get("current_meeting"):
                meeting = calendar_context["current_meeting"]
                message += f"**Currently In**: {meeting.get('title', 'Meeting')}\n"
                if meeting.get("duration"):
                    message += f"  Duration: {meeting['duration']}\n"

            if calendar_context.get("next_meeting"):
                next_meeting = calendar_context["next_meeting"]
                message += f"\n**Next Up**: {next_meeting.get('title', 'Meeting')}\n"
                # #1576 (audit F2, site 3 of 3).
                message += f"  Time: {next_meeting.get('start_display', self._NO_TIME_FACE)}\n"

            if calendar_context.get("free_blocks"):
                message += "\n**Focus Time Available**:\n"
                # #1880 render-whole: the header states the count, the list
                # must match it. Same bounded, user-owned free-block set as
                # the GRANULAR-agenda site above (§5b).
                for block in calendar_context["free_blocks"]:
                    # #1576: `start` here is now an instant, never a face.
                    block_face = block.get("start_display", self._NO_TIME_FACE)
                    message += f"  - {block.get('duration_minutes', 0)} min at {block_face}\n"

            if calendar_context.get("meeting_count"):
                message += f"\n**Meeting Load**: {calendar_context['meeting_count']} meetings"
                if calendar_context.get("meeting_hours"):
                    message += f" ({calendar_context['meeting_hours']:.1f} hours)"
                message += "\n"
        else:
            message += "Calendar data not available.\n"

        # Tasks section with priority grouping (None = lookup failed — #1425)
        message += "\n## ✅ Tasks\n"
        if todos is None:
            message += (
                "I couldn't check your tasks just now — the to-do lookup failed. "
                "Try again shortly.\n"
            )
        elif todos:
            # Group by priority
            high = [t for t in todos if t["priority"] == "high"]
            medium = [t for t in todos if t["priority"] == "medium"]
            low = [t for t in todos if t["priority"] == "low"]

            if high:
                message += "**High Priority**:\n"
                for todo in high:
                    message += f"  - 🔴 {todo['title']}\n"

            # #1762: the `high` band above already rendered in full — the
            # medium/low caps were arbitrary asymmetry inside one function, and
            # the "**Total**: N" line below counts the WHOLE list, so the render
            # was contradicting its own total. All three bands now render the
            # set the total claims (GatherOutcome §5b; #1738's mechanism).
            if medium:
                message += "**Medium Priority**:\n"
                for todo in medium:
                    message += f"  - 🟡 {todo['title']}\n"

            if low:
                message += "**Low Priority**:\n"
                for todo in low:
                    message += f"  - 🟢 {todo['title']}\n"

            # #1776 (m-44): `len(todos)` was the GATHER cap presented as the
            # truth — a user with 25 pending todos was told "**Total**: 10
            # pending tasks". Not a missing denominator but a false one; the
            # count now comes from the gather's own pre-LIMIT row count, and
            # the shown subset is named so the true total is not read as a
            # claim about what was listed.
            _total = self._true_todo_total(todos, total_pending)
            message += f"\n**Total**: {_total} pending tasks"
            if _total > len(todos):
                message += f" (showing the first {len(todos)} above)"
            message += "\n"
        else:
            message += "No pending tasks - great day for deep work!\n"

        # Priorities section
        message += "\n## 🎯 Priorities\n"
        if priorities:
            # #1762: GRANULAR is the MOST detailed mode and this cap was
            # SILENT — no "...and N more" at all, so the render read as the
            # complete list while dropping priorities 4+. Bounded PIPER.md
            # set; render == data (§5b).
            for i, priority in enumerate(priorities, 1):
                message += f"{i}. {markdown_literal(priority)}\n"
        else:
            message += "No priorities configured.\n"

        return message

    async def _handle_agenda_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Issue #499: Handle "What's on the agenda today?" queries.

        Aggregates calendar, todos, and priorities into a unified agenda view.
        Uses spatial awareness patterns for response granularity.
        """
        # Get spatial pattern
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # #1576: the zone this response reports is the USER's, not the config
        # file's (audit F2, "config-tz labeled"). Same getter the faces below
        # use, so the label and the faces cannot disagree.
        user_tz = await datetime_utils.user_timezone_name(user_id)
        timezone_short = zone_label(now_in_zone(user_tz))

        # 1. Get calendar context (reuse existing helper)
        # Issue #849: Thread user_id for user-scoped calendar auth
        calendar_context = await self._get_calendar_context(user_id=user_id)

        # 2. Get todos — #1776: the gather's own pre-LIMIT row count rides
        # along, so the formatters state a denominator the gather produced
        # instead of counting their own capped input.
        todos, total_pending = await self._get_todays_todos(user_id)

        # 3. Get priorities from user context
        priorities = []
        try:
            # Principal-audit F2 (2026-08-08): user_id was omitted here — the ONLY
            # session-only get_user_context call in this file — so priorities came
            # from generic PIPER.md, never the user's preferences/portfolio.
            user_context = await user_context_service.get_user_context(session_id, user_id=user_id)
            priorities = user_context.priorities if user_context else []
        except Exception as e:
            logger.warning(f"Could not get user context for agenda: {e}")

        # Format based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_agenda_embedded(
                calendar_context, todos, priorities, total_pending=total_pending
            )
        elif spatial_pattern == "GRANULAR":
            message = self._format_agenda_granular(
                calendar_context, todos, priorities, total_pending=total_pending
            )
        else:
            message = self._format_agenda_standard(
                calendar_context, todos, priorities, total_pending=total_pending
            )

        # Issue #790: When calendar is not connected on an explicit agenda query,
        # surface guidance regardless of prior offer state — the user just asked.
        if not calendar_context:
            offer_text = await self._apply_calendar_offer(
                user_id=user_id, user_intent_mentions_calendar=True
            )
            if offer_text:
                message = f"{message}\n\n{offer_text}" if message else offer_text

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.TEMPORAL.value,
                "action": "provide_agenda",
                "confidence": 1.0,
                "context": {
                    "timezone": timezone_short,
                    "has_calendar": bool(calendar_context),
                    # #1425 sentinel: todos is None when the lookup FAILED —
                    # never claim a count (len(None) crashed the whole agenda
                    # response once #1460 made this path reachable).
                    # #1776: when the read SUCCEEDED, the count is the gather's
                    # pre-LIMIT row count, not the length of its capped page —
                    # this field is a denominator, and `len(todos)` made it the
                    # cap. `todos_shown` carries the page size separately.
                    "todo_count": total_pending if todos is not None else None,
                    "todos_shown": len(todos) if todos is not None else None,
                    "has_priorities": bool(priorities),
                },
            },
            "spatial_pattern": spatial_pattern,
            "agenda_sources": {
                "calendar": bool(calendar_context),
                # #1776 discovered-work (#1777): this was a bare `len(todos)`
                # while the sibling field two lines up guarded the #1425 None
                # sentinel explicitly — so a todo-source FAILURE raised
                # TypeError here and took down the whole agenda response, the
                # exact crash that guard exists to prevent.
                # #1777 sweep: the guard that stopped the crash reported the
                # failed source as `0` — the SAME false claim the sentinel
                # exists to prevent, one layer down, and indistinguishable from
                # a user who genuinely has no pending todos. `None` is what
                # `todo_count` two lines up already says for this condition;
                # the three fields must not drift apart again.
                "todos": len(todos) if todos is not None else None,
                "priorities": len(priorities),
            },
            "requires_clarification": False,
        }

    def _detect_retrospective_request(self, intent: Intent) -> bool:
        """
        Issue #501: Detect if the intent is asking about past accomplishments.

        Returns True if retrospective request detected, False otherwise.
        Patterns recognized:
        - "What did we accomplish yesterday?"
        - "What did we do yesterday?"
        - "What got done yesterday?"
        - "Yesterday's accomplishments"
        """
        if not intent:
            return False
        # #1460 idiom B: attribute first, dict fallback (see _detect_setup_request).
        original_message = intent.original_message or (intent.context or {}).get(
            "original_message", ""
        )
        if not original_message:
            return False

        raw_input = original_message.lower()

        # Retrospective patterns
        retrospective_patterns = [
            "accomplish",
            "accomplished",
            "did we do yesterday",
            "did i do yesterday",
            "got done yesterday",
            "finished yesterday",
            "completed yesterday",
            "yesterday's accomplishments",
            "yesterday's progress",
            "what happened yesterday",
        ]

        return any(pattern in raw_input for pattern in retrospective_patterns)

    async def _get_completed_todos_for_date(
        self, session_id: str, target_date: datetime, limit: int = 20
    ) -> Optional[List[Dict]]:
        """
        Issue #501: Fetch todos completed on a specific date.

        Returns a list of completed todo dictionaries, or ``None`` on a source
        failure — the #1425 sentinel, so the formatters render "couldn't check"
        rather than "no completed tasks".

        #1777: the annotation said ``List[Dict]`` while the except branch
        returned ``None``, so every consumer's type-checked contract promised a
        value the function does not always produce. That is the same defect as
        the unguarded ``len()`` this sweep fixed, expressed in the type system
        instead of the payload: mypy reported it (``[return-value]``) and the
        gate's aggregate ceiling absorbed it.
        """
        try:
            from sqlalchemy import and_, select

            from services.database.models import TodoDB, TodoStatus
            from services.database.session_factory import AsyncSessionFactory
            from services.repositories.todo_repository import TodoRepository

            # Calculate date range for target date
            start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = target_date.replace(hour=23, minute=59, second=59, microsecond=999999)

            async with AsyncSessionFactory.session_scope() as session:
                # Query todos completed on target date
                query = (
                    select(TodoDB)
                    .where(
                        and_(
                            TodoDB.owner_id == session_id,
                            # #1472: String column — bind .value, never the raw
                            # enum (asyncpg DataError -> #1425 None sentinel)
                            TodoDB.status == TodoStatus.COMPLETED.value,
                            TodoDB.completed_at >= start_of_day,
                            TodoDB.completed_at <= end_of_day,
                        )
                    )
                    .order_by(TodoDB.completed_at.desc())
                    .limit(limit)
                )

                result = await session.execute(query)
                db_todos = result.scalars().all()

                # #1472 (B12 family, same shape as #1436): these are TodoDB
                # rows — text (not .title; only DOMAIN Todo has that property)
                # and a plain-str priority (String column, no .value). The old
                # reads raised AttributeError into the swallow below, so the
                # retrospective ALWAYS reported source-failed. Dict key stays
                # "title" (the formatters' contract).
                return [
                    {
                        "title": todo.text,
                        "priority": todo.priority or "medium",
                        "completed_at": (
                            todo.completed_at.isoformat() if todo.completed_at else None
                        ),
                        "context": todo.context,
                    }
                    for todo in db_todos
                ]
        except Exception as e:  # silent-ok: None sentinel -> formatters render honest "couldn't check", never "no completed tasks" (#1425)
            logger.warning(
                f"Could not fetch completed todos for retrospective (source failed): {e}"
            )
            return None

    def _format_retrospective_embedded(
        self, completed_todos: Optional[List[Dict]], target_date: datetime
    ) -> str:
        """Issue #501: Format minimal retrospective for EMBEDDED spatial pattern."""
        date_str = target_date.strftime("%B %d")
        if completed_todos is None:  # #1425: lookup failed is not "none completed"
            return f"{date_str}: I couldn't check completed tasks just now — the lookup failed. Try again shortly."
        if completed_todos:
            return f"{date_str}: {len(completed_todos)} tasks completed"
        return f"{date_str}: No completed tasks"

    def _format_retrospective_standard(
        self, completed_todos: Optional[List[Dict]], target_date: datetime
    ) -> str:
        """Issue #501: Format standard retrospective response."""
        date_str = target_date.strftime("%A, %B %d, %Y")

        if completed_todos is None:  # #1425: lookup failed is not "none completed"
            return f"**Yesterday's Accomplishments** ({date_str})\n\nI couldn't check completed tasks just now — the lookup failed. Try again shortly."
        if not completed_todos:
            return f"**Yesterday's Accomplishments** ({date_str})\n\nNo completed tasks found for yesterday. Keep up the momentum today!"

        message = f"**Yesterday's Accomplishments** ({date_str})\n\n"
        message += f"✅ **Completed Tasks** ({len(completed_todos)}):\n"

        # #1762: the header claims len(completed_todos) and the summary below
        # repeats it — the [:8] cap made both counts things the render itself
        # refuted, and the elided tasks never reached next-turn context
        # (#1738's mechanism). One day's completed todos is a bounded,
        # user-owned set; render == data (GatherOutcome §5b).
        for todo in completed_todos:
            priority_icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(todo["priority"], "⚪")
            message += f"  - {priority_icon} {markdown_literal(todo['title'])}\n"

        message += f"\n📊 **Summary**: Productive day with {len(completed_todos)} tasks completed!"
        return message

    def _format_retrospective_granular(
        self, completed_todos: Optional[List[Dict]], target_date: datetime
    ) -> str:
        """Issue #501: Format detailed retrospective for GRANULAR spatial pattern."""
        date_str = target_date.strftime("%A, %B %d, %Y")

        if completed_todos is None:  # #1425: lookup failed is not "none completed"
            return f"# Yesterday's Accomplishments\n**Date**: {date_str}\n\n📋 I couldn't check completed tasks just now — the lookup failed. Try again shortly."
        if not completed_todos:
            return f"# Yesterday's Accomplishments\n**Date**: {date_str}\n\n📋 No completed tasks found.\n\n*Consider reviewing your task list to ensure work is being tracked.*"

        message = f"# Yesterday's Accomplishments\n**Date**: {date_str}\n\n"

        # Group by priority
        high = [t for t in completed_todos if t["priority"] == "high"]
        medium = [t for t in completed_todos if t["priority"] == "medium"]
        low = [t for t in completed_todos if t["priority"] == "low"]

        if high:
            message += "## 🔴 High Priority Completed\n"
            for todo in high:
                message += f"  - {markdown_literal(todo['title'])}\n"
            message += "\n"

        if medium:
            message += "## 🟡 Medium Priority Completed\n"
            for todo in medium:
                message += f"  - {markdown_literal(todo['title'])}\n"
            message += "\n"

        if low:
            message += "## 🟢 Low Priority Completed\n"
            for todo in low:
                message += f"  - {markdown_literal(todo['title'])}\n"
            message += "\n"

        # Summary stats
        message += "---\n"
        message += f"## 📊 Summary\n"
        message += f"- **Total Completed**: {len(completed_todos)} tasks\n"
        message += f"- **High Priority**: {len(high)} tasks\n"
        message += f"- **Medium Priority**: {len(medium)} tasks\n"
        message += f"- **Low Priority**: {len(low)} tasks\n"

        return message

    async def _handle_retrospective_query(self, intent: Intent, session_id: str) -> Dict:
        """
        Issue #501: Handle "What did we accomplish yesterday?" queries.

        Returns a summary of completed todos from the previous day.
        """
        from datetime import timedelta

        # Get spatial pattern
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # Calculate yesterday's date
        today = datetime.now()
        yesterday = today - timedelta(days=1)

        # Fetch completed todos from yesterday
        completed_todos = await self._get_completed_todos_for_date(session_id, yesterday)

        # Format based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_retrospective_embedded(completed_todos, yesterday)
        elif spatial_pattern == "GRANULAR":
            message = self._format_retrospective_granular(completed_todos, yesterday)
        else:
            message = self._format_retrospective_standard(completed_todos, yesterday)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.TEMPORAL.value,
                "action": "provide_retrospective",
                "confidence": 1.0,
                "context": {
                    "target_date": yesterday.strftime("%Y-%m-%d"),
                    # #1777 sweep: this was `len(completed_todos or [])`. The
                    # `or []` cannot raise, which is exactly why it survived the
                    # #1425 rounds that fixed the three formatters above — it
                    # reads as a guard and is a DEFAULT, and the default it
                    # supplies is a claim about the user's day. A failed lookup
                    # is not "you completed nothing"; it is `None`, the value
                    # the agenda's `todo_count` uses for the same condition.
                    "completed_count": (
                        len(completed_todos) if completed_todos is not None else None
                    ),
                },
            },
            "spatial_pattern": spatial_pattern,
            "retrospective": {
                "date": yesterday.strftime("%Y-%m-%d"),
                # #1777 sweep: the second half of the same pair. Fixing one and
                # leaving its twin four lines away is the shape that produced
                # this issue in the first place.
                "completed_tasks": (len(completed_todos) if completed_todos is not None else None),
            },
            "requires_clarification": False,
        }

    def _detect_last_activity_request(self, intent: Intent) -> Optional[str]:
        """
        Issue #504: Detect if this is a 'when did we last work on X' query.
        Returns project name if detected, None otherwise.
        """
        import re

        if not intent:
            return None
        # #1460 idiom B: attribute first, dict fallback (see _detect_setup_request).
        original_message = intent.original_message or (intent.context or {}).get(
            "original_message", ""
        )
        if not original_message:
            return None

        query = original_message.lower()

        # Patterns for last activity queries
        patterns = [
            r"last\s+time.*work(?:ed)?\s+on\s+(.+?)(?:\?|$)",
            r"when\s+did\s+we.*work\s+on\s+(.+?)(?:\?|$)",
            r"last\s+work(?:ed)?\s+on\s+(.+?)(?:\?|$)",
            r"when.*last.*touch(?:ed)?\s+(.+?)(?:\?|$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return None

    async def _handle_temporal_last_activity(
        self, intent: Intent, session_id: str, project_name: str
    ) -> Dict:
        """
        Issue #504: Handle 'When did we last work on X?' queries.
        Query GitHub for last project activity.
        """
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # Try to get GitHub activity for the project
        activity_data = None
        try:
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )

            github = GitHubIntegrationRouter()
            # Issue #891: pass user_id for token lookup
            _user_id = (intent.context or {}).get("user_id")
            await github.initialize(user_id=_user_id)

            # Get recent activity (last 30 days)
            activity = await github.get_recent_activity(days=30)

            # Find most recent activity
            all_activities = []
            for activity_type, items in activity.items():
                for item in items:
                    all_activities.append(
                        {
                            "type": activity_type,
                            "date": item.get("created_at") or item.get("updated_at"),
                            "title": item.get("title") or item.get("message", ""),
                            **item,
                        }
                    )

            if all_activities:
                # Sort by date descending
                all_activities.sort(key=lambda x: x.get("date", ""), reverse=True)
                activity_data = all_activities[0]

        except Exception as e:
            logger.warning(f"Could not get GitHub activity: {e}")

        # Format response based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_last_activity_embedded(project_name, activity_data)
        elif spatial_pattern == "GRANULAR":
            message = self._format_last_activity_granular(project_name, activity_data)
        else:
            message = self._format_last_activity_standard(project_name, activity_data)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.TEMPORAL.value,
                "action": "provide_last_activity",
                "confidence": 1.0,
                "context": {
                    "project_name": project_name,
                    "activity": activity_data,
                },
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    async def _handle_spatial_project_landscape(
        self, intent: Intent, session_id: str, user_context, spatial_pattern: Optional[str]
    ) -> Dict:
        """
        Issue #510: Handle 'Show me the project landscape' queries.
        Provides portfolio health view with projects grouped by health status.
        """
        projects = user_context.projects if user_context else []

        if not projects:
            return {
                "message": "You don't have any projects configured yet. "
                "Visit /settings/projects to add your project portfolio.",
                "intent": {
                    "category": IntentCategoryEnum.STATUS.value,
                    "action": "provide_landscape",
                    "confidence": 1.0,
                },
                "requires_clarification": False,
            }

        # Fetch GitHub metadata for all projects (#1547: user-scoped gate)
        project_metadata = await self._get_project_metadata(
            projects, user_id=getattr(user_context, "user_id", None)
        )

        # Calculate health for each project
        health_groups = {"healthy": [], "at-risk": [], "stalled": [], "unknown": []}

        for project in projects:
            github_data = project_metadata.get(project, {})
            health = self._calculate_project_health(project, github_data)
            status = health["status"]
            health_groups[status].append(
                {"name": project, "reason": health["reason"], "github_data": github_data}
            )

        # Format response based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_landscape_embedded(health_groups)
        elif spatial_pattern == "GRANULAR":
            message = self._format_landscape_granular(health_groups)
        else:
            message = self._format_landscape_standard(health_groups)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.STATUS.value,
                "action": "provide_landscape",
                "confidence": 1.0,
                "context": {
                    "health_summary": {
                        "healthy": len(health_groups["healthy"]),
                        "at-risk": len(health_groups["at-risk"]),
                        "stalled": len(health_groups["stalled"]),
                        "unknown": len(health_groups["unknown"]),
                    }
                },
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    async def _handle_status_report(
        self, intent: Intent, session_id: str, user_context, spatial_pattern: Optional[str]
    ) -> Dict:
        """
        Issue #513: Handle 'Give me a status report' queries.
        Provides aggregated status including projects and todos.
        """
        projects = user_context.projects if user_context else []

        # Fetch GitHub metadata for all projects (#1547: user-scoped gate)
        project_metadata = await self._get_project_metadata(
            projects, user_id=getattr(user_context, "user_id", None)
        )

        # Calculate health for each project
        health_summary = {"healthy": 0, "at-risk": 0, "stalled": 0, "unknown": 0}

        for project in projects:
            github_data = project_metadata.get(project, {})
            health = self._calculate_project_health(project, github_data)
            status = health["status"]
            health_summary[status] += 1

        # Try to get open todos count. #1777: annotated Optional because the
        # except branch below assigns the #1425 None sentinel — the bare `= 0`
        # made mypy infer `int` and report the sentinel as [assignment] drift.
        open_todos_count: Optional[int] = 0
        try:
            from services.database.models import TodoStatus
            from services.database.session_factory import AsyncSessionFactory
            from services.repositories.todo_repository import TodoRepository

            async with AsyncSessionFactory.session_scope() as session:
                todo_repo = TodoRepository(session)

                # Get user_id from user_context
                user_id = user_context.user_id if hasattr(user_context, "user_id") else None

                if user_id:
                    # Get all pending todos for the user
                    from sqlalchemy import select

                    from services.database.models import TodoDB

                    result = await session.execute(
                        select(TodoDB).where(
                            # #1472: String column — bind .value, never the raw enum
                            TodoDB.owner_id == user_id,
                            TodoDB.status == TodoStatus.PENDING.value,
                        )
                    )
                    todos = result.scalars().all()
                    open_todos_count = len(todos)
        except Exception as e:  # silent-ok: None sentinel -> formatters render honest "couldn't check", never "0 todos" (#1425)
            logger.warning(f"Could not fetch todos count (source failed): {e}")
            open_todos_count = None

        # Build report data
        report_data = {
            "total_projects": len(projects),
            "health_summary": health_summary,
            "open_todos": open_todos_count,
        }

        # Format response based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_status_report_embedded(report_data)
        elif spatial_pattern == "GRANULAR":
            message = self._format_status_report_granular(report_data)
        else:
            message = self._format_status_report_standard(report_data)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.STATUS.value,
                "action": "provide_status_report",
                "confidence": 1.0,
                "context": report_data,
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    async def _handle_spatial_priority_recommendation(
        self, intent: Intent, session_id: str, user_context, spatial_pattern: Optional[str]
    ) -> Dict:
        """
        Issue #511: Handle 'Which project should I focus on?' queries.
        Provides intelligent priority recommendation based on project health and activity.
        """
        projects = user_context.projects if user_context else []

        if not projects:
            return {
                "message": "You don't have any projects configured yet. "
                "Visit /settings/projects to add your project portfolio.",
                "intent": {
                    "category": IntentCategoryEnum.PRIORITY.value,
                    "action": "provide_priority_recommendation",
                    "confidence": 1.0,
                },
                "requires_clarification": False,
            }

        # Fetch GitHub metadata for all projects (#1547: user-scoped gate)
        project_metadata = await self._get_project_metadata(
            projects, user_id=getattr(user_context, "user_id", None)
        )

        # Calculate priority score for each project
        ranked_projects = []
        for project in projects:
            github_data = project_metadata.get(project, {})
            priority_score = self._calculate_priority_score(project, github_data)
            ranked_projects.append(
                {
                    "name": project,
                    "score": priority_score["score"],
                    "top_reason": priority_score["top_reason"],
                    "breakdown": priority_score["breakdown"],
                    "github_data": github_data,
                }
            )

        # Sort by priority score (highest first)
        ranked_projects.sort(key=lambda x: x["score"], reverse=True)

        # Format response based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_priority_embedded(ranked_projects)
        elif spatial_pattern == "GRANULAR":
            message = self._format_priority_granular(ranked_projects)
        else:
            message = self._format_priority_standard(ranked_projects)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.PRIORITY.value,
                "action": "provide_priority_recommendation",
                "confidence": 1.0,
                "context": {
                    "top_recommendation": ranked_projects[0]["name"] if ranked_projects else None,
                    "ranked_projects": [
                        {"name": p["name"], "score": p["score"]} for p in ranked_projects
                    ],
                },
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    def _calculate_priority_score(
        self, project: str, github_data: Optional[Dict], calendar_context: Optional[Dict] = None
    ) -> Dict:
        """
        Issue #511: Calculate priority score (0-100) for a project.

        Scoring criteria:
        - Staleness (0-40 points): Longer gap since last activity = higher priority
        - Issue count (0-30 points): More open issues = higher priority
        - Urgency (0-30 points): High-priority/critical labels = higher priority

        Returns:
        - score: int (0-100)
        - top_reason: str (main reason for this score)
        - breakdown: dict (detailed scoring)
        """
        from datetime import datetime

        score = 0
        breakdown = {"staleness": 0, "issue_count": 0, "urgency": 0}
        reasons = []

        if not github_data:
            return {
                "score": 0,
                "top_reason": "No GitHub data available",
                "breakdown": breakdown,
            }

        # Staleness factor (0-40 points)
        last_activity = github_data.get("updated_at")
        if last_activity:
            try:
                dt = datetime.fromisoformat(last_activity.replace("Z", "+00:00"))
                days_since_activity = (datetime.now(dt.tzinfo) - dt).days

                if days_since_activity > 14:
                    staleness_score = min(40, days_since_activity)
                    breakdown["staleness"] = staleness_score
                    score += staleness_score
                    reasons.append(f"{days_since_activity} days since last activity")
            except Exception:
                pass

        # Issue count factor (0-30 points)
        open_issues = github_data.get("open_issues_count", 0)
        if open_issues > 0:
            issue_score = min(30, open_issues * 3)
            breakdown["issue_count"] = issue_score
            score += issue_score
            reasons.append(f"{open_issues} open issues")

        # Urgency factor (0-30 points) - Check for high-priority issues
        # This would require labels data from issues_preview
        issues_preview = github_data.get("issues_preview", [])
        high_priority_count = 0
        from services.integrations.github.priority_labels import is_high_priority

        for issue in issues_preview:
            # #2458: the one rule for "high priority", not a third label list.
            if is_high_priority(issue.get("labels", [])):
                high_priority_count += 1

        if high_priority_count > 0:
            urgency_score = min(30, high_priority_count * 10)
            breakdown["urgency"] = urgency_score
            score += urgency_score
            reasons.append(f"{high_priority_count} high-priority issues")

        # Determine top reason
        if not reasons:
            top_reason = "Active and low issue count"
        else:
            top_reason = reasons[0]

        return {"score": score, "top_reason": top_reason, "breakdown": breakdown}

    def _format_priority_embedded(self, ranked_projects: List[Dict]) -> str:
        """Issue #511: Brief format for embedded contexts."""
        if not ranked_projects:
            return "No projects to prioritize"

        top_project = ranked_projects[0]
        return f"Focus on: {top_project['name']}"

    def _format_priority_standard(self, ranked_projects: List[Dict]) -> str:
        """Issue #511: Standard format — the ranked portfolio, highest first.

        #1762: was "top 3 plus a count". The count of items shown is not what
        makes STANDARD less detailed than GRANULAR — the detail PER item is
        (GRANULAR adds the score breakdown). Dropping the cap keeps the mode
        distinction and stops the render from deciding what the model knows.
        """
        if not ranked_projects:
            return "No projects to prioritize"

        lines = ["## Priority Recommendation\n"]

        # #1762 (epic-6 sweep): every ranked project, and the "_Plus N more
        # projects_" marker is gone with the cap. Two things made this the
        # sharpest of the sites the 2026-09-13 census missed:
        #   1. Its marker said "Plus N more", not "…and N more", so the
        #      census's own grep could not see it — a denominator gap in the
        #      census, recorded here rather than left to be re-derived.
        #   2. It is an EXPLICIT claim the turn could not cash: the render is
        #      the only per-turn record reaching next-turn context
        #      (build_recent_history, #1122), so the 4th-ranked project was
        #      one the model believed it had never been shown, while its own
        #      text asserted the project existed.
        # `ranked_projects` is derived from `user_context.projects` — the
        # hand-authored PIPER.md portfolio — so this is the same bounded,
        # user-owned set the class-(a) ruling already renders whole at six
        # sibling sites, not an epic-6 cashable-offer case (GatherOutcome §5b).
        for i, proj in enumerate(ranked_projects, 1):
            lines.append(f"{i}. **{proj['name']}** (Score: {proj['score']})")
            lines.append(f"   - {proj['top_reason']}")
            lines.append("")

        return "\n".join(lines)

    def _format_priority_granular(self, ranked_projects: List[Dict]) -> str:
        """Issue #511: Detailed format with full priority analysis."""
        if not ranked_projects:
            return "No projects to prioritize"

        lines = ["## Full Priority Analysis\n"]
        lines.append(f"**Total Projects Analyzed**: {len(ranked_projects)}\n")

        for i, proj in enumerate(ranked_projects, 1):
            lines.append(f"### {i}. {markdown_literal(proj['name'])}")
            lines.append(f"**Priority Score**: {proj['score']}/100")
            lines.append(f"**Top Reason**: {proj['top_reason']}")
            lines.append("\n**Score Breakdown**:")
            breakdown = proj["breakdown"]
            lines.append(f"  - Staleness: {breakdown['staleness']}/40 points")
            lines.append(f"  - Issue Count: {breakdown['issue_count']}/30 points")
            lines.append(f"  - Urgency: {breakdown['urgency']}/30 points")

            github_data = proj.get("github_data", {})
            if github_data:
                lines.append(f"\n**GitHub Data**:")
                lines.append(f"  - Open Issues: {github_data.get('open_issues_count', 0)}")
                last_update = github_data.get("updated_at", "Unknown")
                lines.append(f"  - Last Updated: {last_update}")

            lines.append("")

        return "\n".join(lines)

    def _format_last_activity_embedded(self, project_name: str, activity: Optional[Dict]) -> str:
        """Issue #504: Brief format for embedded contexts."""
        if not activity:
            return f"{markdown_literal(project_name)}: no recent activity"

        from datetime import datetime

        activity_date = activity.get("date", "")
        if activity_date:
            try:
                dt = datetime.fromisoformat(activity_date.replace("Z", "+00:00"))
                days_ago = (datetime.now(dt.tzinfo) - dt).days
                if days_ago == 0:
                    return f"{markdown_literal(project_name)}: today"
                elif days_ago == 1:
                    return f"{markdown_literal(project_name)}: yesterday"
                else:
                    return f"{markdown_literal(project_name)}: {days_ago} days ago"
            except Exception:
                pass
        return f"{markdown_literal(project_name)}: recently"

    def _format_last_activity_standard(self, project_name: str, activity: Optional[Dict]) -> str:
        """Issue #504: Standard format with context."""
        if not activity:
            return f"I don't have recent activity data for {markdown_literal(project_name)}. The GitHub integration may need to be configured."

        from datetime import datetime

        activity_type = activity.get("type", "activity")
        title = activity.get("title", "")[:50]
        activity_date = activity.get("date", "")

        date_str = "recently"
        if activity_date:
            try:
                dt = datetime.fromisoformat(activity_date.replace("Z", "+00:00"))
                date_str = dt.strftime("%B %d, %Y")
            except Exception:
                pass

        return f'Last activity on **{markdown_literal(project_name)}**: {activity_type} on {date_str}\n\n"{markdown_literal(title)}"'

    def _format_last_activity_granular(self, project_name: str, activity: Optional[Dict]) -> str:
        """Issue #504: Detailed format with full activity breakdown."""
        if not activity:
            return f"No recent activity found for **{markdown_literal(project_name)}**.\n\nThis could mean:\n- No commits, issues, or PRs in the last 30 days\n- GitHub integration not configured for this project"

        from datetime import datetime

        result = f"**Last Activity on {markdown_literal(project_name)}**\n\n"

        activity_type = activity.get("type", "activity")
        title = activity.get("title", "")
        activity_date = activity.get("date", "")

        if activity_date:
            try:
                dt = datetime.fromisoformat(activity_date.replace("Z", "+00:00"))
                result += f"**Date**: {dt.strftime('%A, %B %d, %Y at %I:%M %p')}\n"
                days_ago = (datetime.now(dt.tzinfo) - dt).days
                result += f"**Time Since**: {days_ago} days ago\n"
            except Exception:
                result += f"**Date**: {activity_date}\n"

        result += f"**Type**: {activity_type}\n"
        if title:
            result += f"**Description**: {markdown_literal(title)}\n"

        return result

    def _format_landscape_embedded(self, health_groups: Dict[str, list]) -> str:
        """Issue #510: Brief format for embedded contexts."""
        healthy = len(health_groups["healthy"])
        at_risk = len(health_groups["at-risk"])
        stalled = len(health_groups["stalled"])

        parts = []
        if healthy > 0:
            parts.append(f"{healthy} healthy")
        if at_risk > 0:
            parts.append(f"{at_risk} at-risk")
        if stalled > 0:
            parts.append(f"{stalled} stalled")

        if not parts:
            return "Portfolio: No projects configured"

        return f"Portfolio: {', '.join(parts)}"

    def _format_landscape_standard(self, health_groups: Dict[str, list]) -> str:
        """Issue #510: Standard format with project lists."""
        lines = ["## Portfolio Health Overview\n"]

        total = sum(len(group) for group in health_groups.values())
        lines.append(f"**Total Projects**: {total}\n")

        # Healthy projects
        if health_groups["healthy"]:
            lines.append(f"✅ **Healthy** ({len(health_groups['healthy'])}):")
            for proj in health_groups["healthy"]:
                lines.append(f"  - {markdown_literal(proj['name'])}")
            lines.append("")

        # At-risk projects
        if health_groups["at-risk"]:
            lines.append(f"⚠️ **At Risk** ({len(health_groups['at-risk'])}):")
            for proj in health_groups["at-risk"]:
                lines.append(f"  - {markdown_literal(proj['name'])} ({proj['reason']})")
            lines.append("")

        # Stalled projects
        if health_groups["stalled"]:
            lines.append(f"🛑 **Stalled** ({len(health_groups['stalled'])}):")
            for proj in health_groups["stalled"]:
                lines.append(f"  - {markdown_literal(proj['name'])} ({proj['reason']})")
            lines.append("")

        # Unknown status
        if health_groups["unknown"]:
            lines.append(f"❓ **Unknown** ({len(health_groups['unknown'])}):")
            for proj in health_groups["unknown"]:
                lines.append(f"  - {markdown_literal(proj['name'])} (No GitHub data)")
            lines.append("")

        return "\n".join(lines)

    def _format_landscape_granular(self, health_groups: Dict[str, list]) -> str:
        """Issue #510: Detailed format with full health analysis."""
        lines = ["## Project Portfolio - Full Health Analysis\n"]

        total = sum(len(group) for group in health_groups.values())
        lines.append(f"**Total Projects**: {total}")
        lines.append(
            f"**Health Summary**: "
            f"{len(health_groups['healthy'])} healthy, "
            f"{len(health_groups['at-risk'])} at-risk, "
            f"{len(health_groups['stalled'])} stalled"
        )
        lines.append("")

        # Detailed breakdown by health status
        for status_name, emoji in [
            ("healthy", "✅"),
            ("at-risk", "⚠️"),
            ("stalled", "🛑"),
            ("unknown", "❓"),
        ]:
            projects = health_groups[status_name]
            if not projects:
                continue

            lines.append(f"### {emoji} {status_name.replace('-', ' ').title()} Projects\n")

            for proj in projects:
                lines.append(f"**{proj['name']}**")
                lines.append(f"  - Status: {status_name}")
                lines.append(f"  - Reason: {proj['reason']}")

                github_data = proj.get("github_data", {})
                if github_data:
                    open_issues = github_data.get("open_issues_count", 0)
                    lines.append(f"  - Open Issues: {open_issues}")
                    last_update = github_data.get("updated_at", "Unknown")
                    lines.append(f"  - Last Updated: {last_update}")

                lines.append("")

        return "\n".join(lines)

    def _format_status_report_embedded(self, report_data: Dict) -> str:
        """Issue #513: Brief format for embedded contexts."""
        total = report_data["total_projects"]
        health = report_data["health_summary"]
        todos = report_data["open_todos"]

        parts = []
        if total > 0:
            healthy = health["healthy"]
            at_risk = health["at-risk"]
            if healthy > 0:
                parts.append(f"{healthy} healthy")
            if at_risk > 0:
                parts.append(f"{at_risk} at-risk")

        if todos is None:  # #1425: count lookup failed, never claim zero
            parts.append("to-dos unavailable")
        elif todos > 0:
            parts.append(f"{todos} open to-dos")

        if not parts:
            return "Status: No projects or to-dos"

        return f"Status: {', '.join(parts)}"

    def _format_status_report_standard(self, report_data: Dict) -> str:
        """Issue #513: Standard format with project and todo summary."""
        lines = ["## Status Report\n"]

        total = report_data["total_projects"]
        health = report_data["health_summary"]
        todos = report_data["open_todos"]

        # Project summary
        lines.append(f"**Projects**: {total} total")
        if total > 0:
            lines.append(f"  - ✅ Healthy: {health['healthy']}")
            if health["at-risk"] > 0:
                lines.append(f"  - ⚠️ At Risk: {health['at-risk']}")
            if health["stalled"] > 0:
                lines.append(f"  - 🛑 Stalled: {health['stalled']}")
        lines.append("")

        # Todo summary (#1425: None = lookup failed)
        lines.append(
            "**Open To-dos**: couldn't check just now"
            if todos is None
            else f"**Open To-dos**: {todos}"
        )
        lines.append("")

        return "\n".join(lines)

    def _format_status_report_granular(self, report_data: Dict) -> str:
        """Issue #513: Detailed format with full breakdown."""
        lines = ["## Detailed Status Report\n"]

        total = report_data["total_projects"]
        health = report_data["health_summary"]
        todos = report_data["open_todos"]

        # Overview section
        lines.append("### Overview\n")
        lines.append(f"**Total Projects**: {total}")
        lines.append(
            "**Open To-dos**: couldn't check just now"
            if todos is None
            else f"**Open To-dos**: {todos}"
        )
        lines.append("")

        # Project health breakdown
        if total > 0:
            lines.append("### Project Health Breakdown\n")
            lines.append(f"✅ **Healthy**: {health['healthy']} projects")
            lines.append(f"⚠️ **At Risk**: {health['at-risk']} projects")
            lines.append(f"🛑 **Stalled**: {health['stalled']} projects")
            if health["unknown"] > 0:
                lines.append(f"❓ **Unknown**: {health['unknown']} projects")
            lines.append("")

        # Summary
        lines.append("### Summary\n")
        if health["healthy"] == total and total > 0:
            lines.append("All projects are healthy!")
        elif health["stalled"] > 0:
            lines.append(f"⚠️ Attention needed: {health['stalled']} stalled project(s)")
        elif health["at-risk"] > 0:
            lines.append(f"⚠️ Watch: {health['at-risk']} project(s) at risk")
        lines.append("")

        return "\n".join(lines)

    def _detect_priority_recommendation_request(self, intent: Intent) -> bool:
        """
        Issue #511: Detect if this is a priority recommendation request.
        Returns True if priority recommendation pattern detected.

        Patterns recognized:
        - "which project should I focus on"
        - "what project should I work on"
        - "what should I prioritize"
        - "what's most important"
        - "what should I focus on"
        """
        import re

        if not intent:
            return False
        # #1460 idiom B: attribute first, dict fallback (see _detect_setup_request).
        # 6th site per the #1460 audit — not currently live-broken (its only
        # callers set the attribute) but one wiring change from live.
        original_message = intent.original_message or (intent.context or {}).get(
            "original_message", ""
        )
        if not original_message:
            return False

        query = original_message.lower()

        # Patterns for priority recommendation
        patterns = [
            r"which\s+project.*(?:focus|work|prioritize)",
            r"what\s+project.*(?:focus|work|prioritize)",
            r"what.*should.*(?:focus|prioritize)",
            r"what.*most\s+important",
            r"where.*should.*(?:focus|attention)",
        ]

        for pattern in patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return True

        return False

    def _detect_duration_request(self, intent: Intent) -> Optional[str]:
        """
        Detect if this is a 'how long have we been working on X' query.
        Returns project name if detected, None otherwise.
        Issue #505: Project duration temporal query.
        """
        import re

        if not intent:
            return None
        # #1460 idiom B: attribute first, dict fallback (see _detect_setup_request).
        original_message = intent.original_message or (intent.context or {}).get(
            "original_message", ""
        )
        if not original_message:
            return None

        query = original_message.lower()

        # Patterns for duration queries
        patterns = [
            r"how\s+long.*work(?:ing|ed)?\s+on\s+(.+?)(?:\?|$)",
            r"how\s+long.*been\s+on\s+(.+?)(?:\?|$)",
            r"(?:project|how\s+old\s+is)\s+(.+?)\s+duration",
            r"when\s+did\s+(?:we\s+)?start\s+(.+?)(?:\?|$)",
            r"how\s+long.*this\s+project",  # Generic "this project"
        ]

        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                project_name = match.group(1).strip() if match.lastindex else "this project"
                return project_name

        return None

    async def _handle_temporal_project_duration(
        self, intent: Intent, session_id: str, project_name: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle 'How long have we been working on X?' queries.
        Issue #505: Calculate project duration from created_at.

        Bug fix (found during ADR-075 Component B, #1366): this previously
        called `piper_config_loader.get_user_context()`, a method that has
        never existed on that class (would raise AttributeError any time this
        handler was actually reached). Repointed to the already-correct,
        already-user-scoped `user_context_service.get_user_context()` used by
        every other user-context call site in this file.
        """
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # Try to find project in user_context
        try:
            user_context = await user_context_service.get_user_context(session_id, user_id)
        except Exception as e:
            logger.error(f"Failed to load user context for duration query: {e}")
            user_context = None

        project_data = None
        created_at = None

        # Search for matching project
        if user_context and user_context.projects:
            project_name_lower = project_name.lower()
            for project in user_context.projects:
                if project_name_lower in project.get("name", "").lower():
                    project_data = project
                    created_at = project.get("created_at")
                    break

        # Calculate duration if we have a date
        duration_data = None
        if created_at:
            duration_data = self._calculate_duration(created_at)

        # Format response based on spatial pattern
        if spatial_pattern == "EMBEDDED":
            message = self._format_duration_embedded(project_name, duration_data)
        elif spatial_pattern == "GRANULAR":
            message = self._format_duration_granular(project_name, duration_data, created_at)
        else:
            message = self._format_duration_standard(project_name, duration_data, created_at)

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.TEMPORAL.value,
                "action": "provide_project_duration",
                "confidence": 1.0,
                "context": {
                    "project_name": project_name,
                    "duration": duration_data,
                    "created_at": created_at,
                },
            },
            "spatial_pattern": spatial_pattern,
            "requires_clarification": False,
        }

    def _calculate_duration(self, created_at: str) -> Optional[Dict]:
        """Calculate human-readable duration from a date string."""
        from datetime import datetime

        try:
            if isinstance(created_at, str):
                # Handle ISO format
                dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            else:
                dt = created_at

            now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
            delta = now - dt

            total_days = delta.days
            months = total_days // 30
            remaining_days = total_days % 30
            weeks = remaining_days // 7
            days = remaining_days % 7

            return {
                "total_days": total_days,
                "months": months,
                "weeks": weeks,
                "days": days,
                "start_date": dt,
            }
        except Exception as e:
            logger.warning(f"Could not calculate duration: {e}")
            return None

    def _format_duration_embedded(self, project_name: str, duration: Optional[Dict]) -> str:
        """Brief format for embedded contexts."""
        if not duration:
            return f"{markdown_literal(project_name)}: unknown duration"

        months = duration.get("months", 0)
        if months > 0:
            return f"{markdown_literal(project_name)}: {months} month{'s' if months != 1 else ''}"

        total_days = duration.get("total_days", 0)
        if total_days > 0:
            return f"{markdown_literal(project_name)}: {total_days} day{'s' if total_days != 1 else ''}"

        return f"{markdown_literal(project_name)}: just started"

    def _format_duration_standard(
        self, project_name: str, duration: Optional[Dict], created_at: str
    ) -> str:
        """Standard format with context."""
        if not duration:
            return f"I don't have start date information for **{markdown_literal(project_name)}**. Check if the project is configured in your settings."

        # Build human-readable duration
        parts = []
        months = duration.get("months", 0)
        weeks = duration.get("weeks", 0)
        days = duration.get("days", 0)

        if months > 0:
            parts.append(f"{months} month{'s' if months != 1 else ''}")
        if weeks > 0:
            parts.append(f"{weeks} week{'s' if weeks != 1 else ''}")
        if days > 0:
            parts.append(f"{days} day{'s' if days != 1 else ''}")

        duration_str = " and ".join(parts) if parts else "just started"

        # Format start date
        start_date = duration.get("start_date")
        date_str = ""
        if start_date:
            date_str = f" (started {start_date.strftime('%B %d, %Y')})"

        return f"You've been working on **{markdown_literal(project_name)}** for {duration_str}{date_str}."

    def _format_duration_granular(
        self, project_name: str, duration: Optional[Dict], created_at: str
    ) -> str:
        """Detailed format with full timeline."""
        if not duration:
            return f"**{markdown_literal(project_name)}** duration unknown.\n\nThe project may not be configured with a start date. Check Settings → Projects to add project details."

        result = f"**Project Duration: {markdown_literal(project_name)}**\n\n"

        start_date = duration.get("start_date")
        if start_date:
            result += f"**Started**: {start_date.strftime('%A, %B %d, %Y')}\n"

        total_days = duration.get("total_days", 0)
        result += f"**Total Days**: {total_days}\n"

        # Detailed breakdown
        months = duration.get("months", 0)
        weeks = duration.get("weeks", 0)
        days = duration.get("days", 0)

        result += "\n**Breakdown**:\n"
        result += f"- Months: {months}\n"
        result += f"- Weeks: {weeks}\n"
        result += f"- Days: {days}\n"

        return result

    async def _handle_guidance_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle 'What should I focus on?' queries with spatial awareness.

        GREAT-4C Phase 1: Adds spatial intelligence for guidance granularity.
        GREAT-4C Phase 2: Adds error handling with fallback guidance.
        Issue #495: Adds calendar context for meeting-aware guidance.
        Issue #497: Synthesizes calendar + projects + priorities for personalized focus.
        Issue #498: Detects and routes setup requests to appropriate guidance.
        Issue #582: Added user_id parameter to enable database project lookup.
        """
        # Issue #498: Check if this is a setup request first
        setup_topic = self._detect_setup_request(intent)
        if setup_topic:
            # Route to appropriate setup guidance
            if setup_topic == "projects":
                # Issue #814: Route to interactive onboarding or state-aware response
                return await self._handle_project_setup_request(intent, session_id, user_id)
            elif setup_topic == "integrations":
                # #1547: thread user_id — integration status is user-scoped
                # #2093: the asked integration (if one) comes from the message.
                _msg = intent.original_message or (intent.context or {}).get("original_message", "")
                return await self._format_integration_setup_guidance(user_id, original_message=_msg)
            else:  # general
                return self._format_general_setup_guidance()

        # One user-clock instant drives both the day-part bucket and the printed
        # face (#1868) — never the server's hour under a config-file label.
        user_tz = await datetime_utils.user_timezone_name(user_id)
        now_user = now_in_zone(user_tz)
        current_hour = now_user.hour
        timezone_short = zone_label(now_user)

        # Try to get user-specific context with fallback to generic guidance
        # Issue #582: Pass user_id to enable loading projects from database
        user_context = None
        try:
            user_context = await user_context_service.get_user_context(session_id, user_id)
        except Exception as e:
            logger.warning(f"Using generic guidance, user context unavailable: {e}")

        # Issue #495: Try to get calendar context for meeting-aware guidance
        # Issue #849: Thread user_id for user-scoped calendar auth
        calendar_context = await self._get_calendar_context(user_id=user_id)

        # Issue #497: Gather project and priority metadata for rich context
        projects = user_context.projects if user_context else []
        project_metadata = (
            await self._get_project_metadata(projects, user_id=user_id) if projects else {}
        )
        priority_metadata = await self._get_priority_metadata(user_id=user_id)

        # Issue #497: Synthesize focus recommendation from all context
        focus_recommendation = self._synthesize_focus_recommendation(
            current_hour, user_context, calendar_context, project_metadata, priority_metadata
        )

        # Get spatial pattern (GREAT-4C Phase 1: Spatial intelligence)
        spatial_pattern = None
        if hasattr(intent, "spatial_context") and intent.spatial_context:
            spatial_pattern = intent.spatial_context.get("pattern")

        # Adjust response detail based on spatial pattern
        # Issue #497: Pass focus_recommendation to format methods
        if spatial_pattern == "GRANULAR":
            message = self._format_detailed_guidance(
                current_hour,
                user_context,
                calendar_context,
                project_metadata,
                priority_metadata,
                focus_recommendation,
            )
        elif spatial_pattern == "EMBEDDED":
            message = self._format_consolidated_guidance(
                current_hour, user_context, calendar_context, focus_recommendation
            )
        else:
            message = self._format_standard_guidance(
                current_hour,
                user_context,
                calendar_context,
                priority_metadata,
                focus_recommendation,
            )

        # Extract guidance context components for API response
        focus = self._get_immediate_focus(current_hour, user_context)
        priority_text = (
            user_context.priorities[0]
            if user_context and user_context.priorities
            else "your key priorities"
        )
        org_text = (
            user_context.organization
            if user_context and user_context.organization
            else "your projects"
        )

        guidance_context = {
            "immediate_focus": focus,
            "daily_goal": priority_text,
            "weekly_focus": f"Continue work on {org_text}",
            "strategic_direction": "Deliver on your priorities while maintaining progress across all projects",
            "time_context": format_user_time(now_user, user_tz),
            "focus_recommendation": focus_recommendation,  # Issue #497
        }

        # Issue #495: Add calendar context if available
        if calendar_context:
            guidance_context["calendar"] = calendar_context

        # Issue #497: Add project and priority metadata
        if project_metadata:
            guidance_context["project_metadata"] = project_metadata
        if priority_metadata:
            guidance_context["priority_metadata"] = priority_metadata

        return {
            "message": message,
            "intent": {
                "category": IntentCategoryEnum.GUIDANCE.value,
                "action": "provide_contextual_guidance",
                "confidence": 1.0,
                "context": guidance_context,
            },
            "spatial_pattern": spatial_pattern,
            "personalized": bool(user_context),
            "fallback_guidance": not user_context,
            "calendar_aware": bool(calendar_context),  # Issue #495
            "context_level": focus_recommendation.get("context_level", "minimal"),  # Issue #497
            "requires_clarification": False,
        }

    async def _handle_portfolio_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle PORTFOLIO category intents - project management operations.

        Issue #675: MUX-WIRE-PORTFOLIO - Wire PortfolioService to chat interface.

        Routes to PortfolioService from services.onboarding for:
        - "Archive my project X" → PortfolioService.archive_project()
        - "Delete my project X" → NOT supported from chat yet (#1930, CXO's
          2026-10-04 ruling). PortfolioService.delete_project() exists but
          has no live caller — this docstring previously claimed otherwise.
          The branch resolves the project and offers to archive it instead;
          see the ``operation == "delete"`` branch below.
        - "Restore project X" → PortfolioService.restore_project()
        - "Search projects for Y" → PortfolioService.search_projects()
        - "Show my projects" → PortfolioService.list_active_projects()
        - "Edit/update my project X" → NOT supported from chat (#1930, CXO's
          2026-10-04 ruling §2). Detected FIRST, before every other
          operation sniff below, so an edit/update ask can't be misrouted
          by a co-occurring add/archive/etc. keyword; see the
          ``operation == "update"`` branch below.
        """
        # Delegate repo management to dedicated handler (Issue #862)
        if intent.action == "manage_repos":
            return await self._handle_repo_management(intent, session_id, user_id)

        import re

        from services.database.repositories import ProjectRepository
        from services.database.session_factory import AsyncSessionFactory
        from services.onboarding.portfolio_service import (
            ARCHIVE_PATTERNS,
            DELETE_PATTERNS,
            RESTORE_PATTERNS,
            PortfolioService,
            clean_project_name,
        )

        try:
            # Get original message for pattern matching
            original_message = intent.context.get("original_message", "")
            message_lower = original_message.lower().strip()

            # Name normalization (trailing politeness/punctuation, quotes,
            # 'called X', adjective-position) is shared: see
            # clean_project_name in services.onboarding.portfolio_service
            # (hoisted from a nested helper here — Issue #1492).

            # Determine operation type by matching against patterns
            # (This doesn't require DB access)
            operation = None
            project_name = None

            # Check for update/edit operations FIRST — CXO's 2026-10-04
            # ruling (#1930 §2, cc Arch/PPM) requires this sniff to claim
            # the turn BEFORE the archive/delete/restore/list/add/search
            # checks below. Reason: a message like "edit my project and add
            # a note" contains BOTH an edit verb and the literal "add" — the
            # add check used to run first (this block used to sit last,
            # after list/add/search) and would win, misrouting an edit ask
            # into the add flow. Every check below is guarded by
            # "if not operation", so claiming the operation here means none
            # of them can override it once set.
            #
            # Leading-verb heuristic, not bare substring: a bare
            # `"update"/"edit" in message_lower` also fires on "add a
            # project to update later" — a genuine ADD request that merely
            # mentions "update" downstream of its real verb. Requiring the
            # edit/update word to be the FIRST token of the message avoids
            # that false positive while still catching every case this
            # handler needs to claim: "edit my project description",
            # "update my project name to Atlas", "edit my project and add a
            # note", "update my project", "edit the project" — all lead with
            # edit/update. Tested and confirmed NOT to match: "add a project
            # called Foo" (no edit/update word present at all), "archive my
            # project Foo" (no edit/update word present), "add a project to
            # update later" (leads with "add", so it falls through
            # unaffected to the add check below).
            # (TestExtractionPatternRatchet unaffected: this is an in-handler
            # string check, same shape as the list/add/search checks below —
            # no new pre_classifier regex.)
            # Lead 2026-10-04: skip a short run of leading courtesy words first,
            # so "please edit my project" / "can you update my project name"
            # also get the honest reply instead of the generic help menu. Still
            # "the edit/update verb leads the request", so "add a project to
            # update later" keeps falling through to add.
            _courtesy = {
                "please",
                "can",
                "could",
                "would",
                "will",
                "you",
                "hey",
                "hi",
                "piper",
                "ok",
                "okay",
            }
            _leading_tokens = [t.strip(",.!?") for t in message_lower.split()]
            while _leading_tokens and _leading_tokens[0] in _courtesy:
                _leading_tokens.pop(0)
            # CXO 2026-10-04 residual (measured: all three reached the add sniff):
            # an intent-prefix ("i want to", "let me", "i'd like to", "i need to")
            # before the verb doesn't change which verb leads the request.
            _intent_prefixes = (
                ("i", "want", "to"),
                ("i", "wanna"),
                ("let", "me"),
                ("i'd", "like", "to"),
                ("i", "would", "like", "to"),
                ("i", "need", "to"),
            )
            for _prefix in _intent_prefixes:
                if tuple(_leading_tokens[: len(_prefix)]) == _prefix:
                    _leading_tokens = _leading_tokens[len(_prefix) :]
                    break
            if (
                _leading_tokens
                and _leading_tokens[0] in ("update", "edit")
                and "project" in message_lower
            ):
                operation = "update"

            # Check archive patterns
            if not operation:
                for pattern in ARCHIVE_PATTERNS:
                    match = re.search(pattern, message_lower, re.IGNORECASE)
                    if match:
                        operation = "archive"
                        project_name = (
                            clean_project_name(match.group(1).strip()) if match.groups() else None
                        )
                        break

            # Check delete patterns
            if not operation:
                for pattern in DELETE_PATTERNS:
                    match = re.search(pattern, message_lower, re.IGNORECASE)
                    if match:
                        operation = "delete"
                        project_name = (
                            clean_project_name(match.group(1).strip()) if match.groups() else None
                        )
                        break

            # Check restore patterns
            if not operation:
                for pattern in RESTORE_PATTERNS:
                    match = re.search(pattern, message_lower, re.IGNORECASE)
                    if match:
                        operation = "restore"
                        project_name = (
                            clean_project_name(match.group(1).strip()) if match.groups() else None
                        )
                        break

            # Check for list/show operations
            if not operation:
                if any(word in message_lower for word in ["show", "list", "view", "my projects"]):
                    # #1431 (reopened 2026-08-09): "list my archived projects"
                    # answered the ACTIVE list. The pre-classifier's portfolio
                    # list pattern already claims the archived variant
                    # ("(show|list|view) ... (archived )?projects"), but this
                    # branch discarded the archived token. Narrow the dispatch
                    # HERE, inside the already-claiming handler — seam work
                    # under the routing moratorium, not a new routing pattern.
                    # ("archived" only: bare "archive <name>" phrasings were
                    # already claimed by ARCHIVE_PATTERNS above.)
                    if re.search(r"\barchived\b", message_lower):
                        operation = "list_archived"
                    else:
                        operation = "list"

            # Check for add/create operations
            if not operation:
                if any(word in message_lower for word in ["add", "create", "new project"]):
                    operation = "add"

            # Check for search operations
            if not operation:
                if any(word in message_lower for word in ["search", "find project"]):
                    operation = "search"

            # Handle no user_id (doesn't need DB)
            if not user_id:
                return {
                    "message": (
                        "I can help you manage your projects once you're signed in. "
                        "You'll be able to add, archive, restore, and organize projects."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "portfolio_no_user",
                        "confidence": 0.8,
                        "context": {"original_message": original_message},
                    },
                    "requires_clarification": False,
                }

            # #2048 follow-up (Arch, ADR-080 D4, comment 6219111038; CXO's
            # copy 2026-10-16): an ADOPTED category (the classifier did not
            # say PORTFOLIO) runs READ operations only. A sniffed write does
            # not execute this turn: an imperative gets a yes/no confirm
            # armed on #846 with the rail op's landing; anything else gets
            # the phrase to type.
            from services.intent_service.adopted_category_reads_only import (
                ADOPTED_WRITE_RAIL_ACTIONS,
                adopted_from,
                adopted_write_how_to,
                build_adopted_write_confirm_offer,
                display_name_for,
                is_imperative,
                legacy_write_rail_dispatch,
            )

            if operation in ADOPTED_WRITE_RAIL_ACTIONS and adopted_from(intent):
                adopted_context = {
                    "original_message": original_message,
                    "adopted_from": adopted_from(intent),
                    "held_operation": operation,
                }
                display_name = display_name_for(
                    operation,
                    original_message,
                    (intent.context or {}).get("inversion_args"),
                )
                if display_name and is_imperative(operation, _leading_tokens):
                    write_offer = build_adopted_write_confirm_offer(operation, display_name, intent)
                    return {
                        "message": write_offer["question"],
                        "intent": {
                            "category": IntentCategoryEnum.PORTFOLIO.value,
                            "action": "adopted_write_confirm",
                            "confidence": 1.0,
                            "context": adopted_context,
                        },
                        "requires_clarification": True,
                        "write_offer": write_offer,
                    }
                return {
                    "message": adopted_write_how_to(operation, display_name),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "adopted_write_how_to",
                        "confidence": 1.0,
                        "context": adopted_context,
                    },
                    "requires_clarification": False,
                }

            # #2057 (Arch's ruling 2026-10-16, comment 6219485412; #1595
            # Phase 3 tail): the legacy add/archive/restore branches no
            # longer write. A classified PORTFOLIO turn whose sniff lands on
            # a write is handed to its rail op (add_project /
            # archive_project / restore_project) so the #1509/#1510 consent
            # gate decides, whichever surface claimed the turn; the
            # canonical seam (IntentService._process_intent_internal)
            # re-dispatches it through _dispatch_action_rail. A caller that
            # cannot dispatch the rail (the multi-intent orchestrator) shows
            # the record's statement, which writes nothing.
            if operation in ADOPTED_WRITE_RAIL_ACTIONS:
                return legacy_write_rail_dispatch(operation, original_message)

            # #1933 (Arch's 2026-10-04 ruling §2, option (a) — CXO/PPM already
            # agree this copy is truthful): the update/edit literals stay
            # LIVE (see the operation-detection block above, which now runs
            # FIRST per CXO's #1930 §2 precedence ruling), and their turn
            # gets an honest, non-arming reply instead of the generic
            # "portfolio_help" menu. #1932 tracks building the real
            # capability; nothing here pretends it exists. Imperative,
            # non-interrogative copy — no new TestUnarmedAskSiteRatchet row.
            # Copy is CXO's verbatim (#1930 §2, no "yet" — unlike the
            # earlier draft, this capability has no stated roadmap in the
            # copy itself); action renamed edit_unavailable ->
            # edit_project_unavailable per CXO's ruling, to read
            # unambiguously in logs/analytics (not "edit" of some other
            # object).
            if operation == "update":
                return {
                    "message": (
                        "I can't edit a project's details from chat. I can "
                        "show, add, archive, restore, and search your "
                        "projects."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "edit_project_unavailable",
                        "confidence": 1.0,
                        "context": {"original_message": original_message},
                    },
                    "requires_clarification": False,
                }

            # #1595 Phase 3 (Arch's 2026-10-04 ruling §1: "list_projects:
            # reuse the LIVE QUERY entry and add search_projects to
            # read_portfolio, with no re-home"): SEARCH is hoisted into its
            # own method — the READ fourth of manage_portfolio's split,
            # same hoist shape as archive/restore directly above.
            # Early-returning here (before the session scope below opens)
            # is behaviour-preserving: the hoisted method's own body is
            # unchanged from the branch it replaces, only its location
            # moved (TestUnarmedAskSiteRatchet's count for THIS holder
            # shrinks accordingly — see that test's KNOWN_UNARMED_ASK_SITES
            # entry for this holder, updated in the same commit).
            if operation == "search":
                return await self._handle_search_projects(intent, session_id, user_id)

            # #1595 Phase 3 (Arch's 2026-10-04 ruling §2, question 4): retire
            # this in-handler branch in favour of the EXISTING
            # list_archived_projects rail entry (#1570) — "one source, no
            # second READ adapter." Delegates to the SAME function the rail
            # op calls (run_archived_projects_query_workflow), converting its
            # IntentProcessingResult back into this handler's Dict shape;
            # the rendered message/intent-action/requires_clarification are
            # unchanged from before this refactor (pinned in
            # test_archived_list_1431.py / test_truncated_render_
            # provenance_1738.py), since both call paths now run the exact
            # same code.
            if operation == "list_archived":
                from services.intent_service.workflow_entries import (
                    run_archived_projects_query_workflow,
                )

                archived_result = await run_archived_projects_query_workflow(
                    session_id=session_id, user_id=user_id
                )
                return {
                    "message": archived_result.message,
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "list_archived_projects",
                        "confidence": 1.0,
                        "context": (archived_result.intent_data or {}).get("context", {}),
                    },
                    "requires_clarification": archived_result.requires_clarification,
                }

            # All remaining operations need DB access - wrap in session scope
            async with AsyncSessionFactory.session_scope() as session:
                project_repo = ProjectRepository(session)
                portfolio_service = PortfolioService(project_repo)

                # Handle list operation
                if operation == "list":
                    projects = await portfolio_service.list_active_projects(user_id=user_id)
                    if projects:
                        # #1738: render the FULL set — turn.response (this
                        # string) is the only per-turn record that reaches
                        # next-turn context (build_recent_history), so a
                        # `[:5]` render cap here silently became the model's
                        # data: "the list I got back only showed five names"
                        # (PM live 2026-09-09 v70). GatherOutcome contract
                        # §5b: a render cap may shorten what the user sees;
                        # it must never change what the system believes it
                        # has. Display treatment for very long lists belongs
                        # to a renderer that consumes structured outcomes
                        # (epic 6), never to a data-destroying slice here.
                        project_names = [p.name for p in projects]
                        response = (
                            f"You have {len(projects)} active project{'s' if len(projects) != 1 else ''}:\n\n"
                            + "\n".join(  # #2129
                                f"- {markdown_literal(name)}" for name in project_names
                            )
                        )
                    else:
                        from services.consciousness.files_consciousness import (
                            empty_projects_message,
                        )

                        response = empty_projects_message()  # one source (#2010)
                    result_dict = {
                        "message": response,
                        "intent": {
                            "category": IntentCategoryEnum.PORTFOLIO.value,
                            "action": "list_projects",
                            "confidence": 1.0,
                            "context": {"project_count": len(projects)},
                        },
                        "requires_clarification": False,
                    }
                    # #2010 / #2035: the empty state's "Would you like to add
                    # a project?" leads to a WRITE, so it arms the #846 store with
                    # the offer_add_project landing (never the #852 hint).
                    # This method has no offer-store access: the record rides
                    # the result as "write_offer", armed at the canonical
                    # seam (IntentService._arm_write_offer).
                    if not projects:
                        from services.consciousness.files_consciousness import (
                            empty_projects_offer,
                        )

                        result_dict["write_offer"] = empty_projects_offer(user_id)
                    return result_dict

                # Handle delete operation — #1930 (CXO's 2026-10-04 ruling,
                # step 1 of the two-step: "stop promising a delete nothing
                # executes"). The live prompt used to say "This action
                # cannot be undone" and then NOTHING ever consumed the
                # answer on a later turn — no caller of
                # PortfolioService.delete_project(confirmed=True) exists
                # anywhere (verified by the #1595 Phase 3 inventory,
                # dev/2026/10/04/manage-portfolio-effect-inventory-2026-10-04.md
                # §2 row 4). That is the product misreporting its own
                # capability, so this is an honesty fix, not a feature:
                # resolve the project first, then tell the truth about what
                # isn't wired yet and point at the one thing that IS wired
                # (archive). Arms NOTHING — no awaiting_confirmation, no
                # delete_confirm action, requires_clarification False.
                # Step 2 (wiring delete through the #1190 DESTRUCTIVE tier)
                # is tracked separately (#1930 step 2) and not built here.
                if operation == "delete" and project_name:
                    project = await portfolio_service.find_project_by_name(
                        name=project_name, user_id=user_id, include_archived=True
                    )
                    if project:
                        if project.is_archived:
                            # Already archived — say so, don't offer to
                            # archive it again (CXO's ruling, explicit).
                            return {
                                "message": (
                                    f"'{markdown_literal(project.name)}' is already archived — it's off "
                                    "your active list. I still can't delete it from "
                                    f"chat. Say 'restore {project.name}' if you'd like "
                                    "it back as active."
                                ),
                                "intent": {
                                    "category": IntentCategoryEnum.PORTFOLIO.value,
                                    "action": "delete_unavailable",
                                    "confidence": 1.0,
                                    "context": {
                                        "project_id": str(project.id),
                                        "project_name": project.name,
                                        "already_archived": True,
                                    },
                                },
                                "requires_clarification": False,
                            }
                        # CXO's exact copy (2026-10-04 ruling §2, "found"
                        # case).
                        return {
                            "message": (
                                f"I can't delete projects from chat yet. I can "
                                f"archive '{markdown_literal(project.name)}' instead: it leaves your "
                                "active list and you can say "
                                f"'restore {project.name}' to bring it back. Say "
                                f"'archive {project.name}' if you'd like that."
                            ),
                            "intent": {
                                "category": IntentCategoryEnum.PORTFOLIO.value,
                                "action": "delete_unavailable",
                                "confidence": 1.0,
                                "context": {
                                    "project_id": str(project.id),
                                    "project_name": project.name,
                                    "already_archived": False,
                                },
                            },
                            "requires_clarification": False,
                        }
                    else:
                        # Not found — keeps today's copy, unchanged (CXO's
                        # ruling: "Not found keeps today's copy").
                        return {
                            "message": (
                                f"I couldn't find a project called '{markdown_literal(project_name)}'. "
                                "Would you like me to list your projects?"
                            ),
                            "intent": {
                                "category": IntentCategoryEnum.PORTFOLIO.value,
                                "action": "project_not_found",
                                "confidence": 0.8,
                                "context": {"searched_name": project_name},
                            },
                            "requires_clarification": True,
                            # Issue #852: Track contextual offer
                            "offer_hint": {
                                "continuation_hint": "list all projects",
                                "offer_text": "Would you like me to list your projects?",
                            },
                        }

            # Fallback for unrecognized portfolio operations (outside session - no DB needed)
            return {
                "message": (
                    "I can help you manage your projects. You can ask me to:\n"
                    "- Show your projects\n"
                    "- Archive a project\n"
                    "- Restore an archived project\n"
                    "- Search for projects\n"
                    # CXO's 2026-10-04 ruling §2 (optional item): "Add a
                    # project" was missing from this menu even though add
                    # is wired (_handle_add_project, #1856) — appended as
                    # the LAST bullet, not reordered in, so the ratchet's
                    # fingerprint (normalized text's first 60 chars, which
                    # this literal is part of) stays unchanged — verified:
                    # the prefix through "- Sh" is identical before/after.
                    "- Add a project\n"
                    "\nWhat would you like to do?"
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "portfolio_help",
                    "confidence": 0.7,
                    "context": {"original_message": original_message},
                },
                "requires_clarification": True,
            }

        except Exception as e:
            logger.error(f"Portfolio handler error: {e}")
            return {
                "message": (
                    "I'm having trouble managing projects right now. "
                    "Please try again in a moment."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "portfolio_error",
                    "confidence": 0.5,
                    "context": {"error": str(e)},
                },
                "requires_clarification": False,
            }

    # -----------------------------------------------------------------
    # #1595 Phase 3: archive_project / restore_project, hoisted
    # (Arch's 2026-10-04 ruling §2 — manage_portfolio splits by effect
    # class; these are the two WRITE thirds, separate ops since inverse
    # verbs read clearer to the router)
    # -----------------------------------------------------------------

    async def _handle_archive_project(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """Archive (soft-delete) a project by name — the archive third of
        manage_portfolio's split (#1595 Phase 3, Arch's 2026-10-04 ruling,
        mailboxes/lead/read/rule-arch-to-lead-cc-cxo-ppm-exec-execute-vocab-
        coverage-portfolio-split-file-reference-2026-10-04.md §2).

        Hoisted from the ARCHIVE branch of ``_handle_portfolio_query``
        (#675) — this is now the ONLY place the archive response is built.
        #2057: the legacy branch no longer calls this; it hands the turn to
        the ``archive_project`` rail op (consent gate first), whose adapter
        does. The sentences below describe the pre-#2057 delegation.
        ``_handle_portfolio_query``'s own ARCHIVE case early-returns here
        unchanged, so the legacy canonical dispatch (``manage_portfolio``)
        produces byte-identical output to before this refactor. The new
        WRITE rail entry (``archive_project``, workflow_entries.py, no
        flip_group — non-READ keys never carry one) calls this SAME method
        directly.

        Reuses the EXISTING ``ARCHIVE_PATTERNS`` project-name extraction
        (``services.onboarding.portfolio_service``) the legacy operation
        sniff already ran — no new extraction pattern
        (TestExtractionPatternRatchet); it's just relocated to the one
        place that now needs it directly (the rail's entry point has no
        pre-computed ``operation``/``project_name`` the way the canonical
        dispatcher's local variables did).

        #2271 (Arch 11-06 12:51, ruling (b)): name resolution and copy now live
        in ``project_archive_pick.archive_by_name`` — exact name archives, a near
        match is offered (armed yes/no), several ask an armed pick, an archived
        exact name points at restore. The tolerant lookup no longer acts alone.

        Effect: WRITE, never DESTRUCTIVE — ``PortfolioService.
        archive_project`` (portfolio_service.py:269-273) sets
        ``is_archived=True`` on the existing row; ``restore_project``
        (below) reverses it. Reversible status flip.
        """
        import re

        from services.database.repositories import ProjectRepository
        from services.database.session_factory import AsyncSessionFactory
        from services.onboarding.portfolio_service import (
            ARCHIVE_PATTERNS,
            PortfolioService,
            clean_project_name,
        )

        if not user_id:
            return {
                "message": (
                    "I can help you manage your projects once you're signed in. "
                    "You'll be able to add, archive, restore, and organize projects."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "portfolio_no_user",
                    "confidence": 0.8,
                    "context": {},
                },
                "requires_clarification": False,
            }

        original_message = intent.context.get("original_message", "")
        message_lower = original_message.lower().strip()

        from services.intent_service.write_confirm_words import bound_write_values

        # #2304 (Arch 11-06 13:23): a confirmed "yes" writes the name its question
        # showed, bound at ask time; no second extraction.
        project_name = bound_write_values(intent, "archive_project").get("name")
        capture_span = None
        for pattern in ARCHIVE_PATTERNS if project_name is None else ():
            match = re.search(pattern, message_lower, re.IGNORECASE)
            if match:
                project_name = (
                    clean_project_name(match.group(1).strip()) if match.groups() else None
                )
                capture_span = match.span(1) if match.groups() else None
                break

        if not project_name:
            # #1766 (ask-only-when-armed): the ORIGINAL fallback here was the
            # generic "portfolio_help" menu, which ends in an unarmed "What
            # would you like to do?" — fine as ONE occurrence inside
            # _handle_portfolio_query (already pinned, unarmed-but-KNOWN),
            # but duplicating that same literal into THIS new holder would
            # register as a brand-new unarmed-ask site
            # (TestUnarmedAskSiteRatchet — "KNOWN_UNARMED_ASK_SITES only
            # shrinks," never grows). Imperative, non-interrogative copy
            # instead — the SAME fix #1856 already applied to add_project's
            # own no-name case ("not an ask at all"). No test pins the old
            # text for this specific archive-no-name path (grep-verified);
            # this is the one deliberate copy deviation from byte-identical
            # in this build, and it is required by this ratchet, not a style
            # choice.
            return {
                "message": (
                    "I didn't catch which project to archive — try 'archive [project name]'."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "archive_project_needs_name",
                    "confidence": 0.7,
                    "context": {"original_message": original_message},
                },
                "requires_clarification": True,
            }

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            portfolio_service = PortfolioService(project_repo)

            # #2271 (Arch 11-06 12:51, ruling (b); CXO's words): every archive turn,
            # whatever rail name reached the entry, archives only an EXACT-name
            # match; a near match from the find_by_name ladder is OFFERED (armed
            # yes/no, bound by id), never acted on. See project_archive_pick. The
            # capture is the same match, sliced from the original message so the
            # name keeps the user's case (when lower-casing kept the length).
            from services.intent_service.project_archive_pick import archive_by_name

            stripped = original_message.strip()
            capture = project_name
            if capture_span and len(stripped) == len(message_lower):
                capture = stripped[capture_span[0] : capture_span[1]].strip()
            return await archive_by_name(
                capture=capture,
                lookup_name=project_name,
                user_id=user_id,
                original_message=original_message,
                portfolio_service=portfolio_service,
            )

    async def _handle_restore_project(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """Restore a previously archived project by name — the restore
        third of manage_portfolio's split (#1595 Phase 3, Arch's 2026-10-04
        ruling §2). Mirrors ``_handle_archive_project`` directly above:
        same hoist shape, same byte-identical-output guarantee for the
        legacy canonical dispatch, same reused extraction (``RESTORE_
        PATTERNS``, no new pattern).

        Effect: WRITE — ``PortfolioService.restore_project``
        (portfolio_service.py:328-331) sets ``is_archived=False``,
        ``archive_project``'s exact inverse.
        """
        import re

        from services.database.repositories import ProjectRepository
        from services.database.session_factory import AsyncSessionFactory
        from services.onboarding.portfolio_service import (
            RESTORE_PATTERNS,
            PortfolioService,
            clean_project_name,
        )

        if not user_id:
            return {
                "message": (
                    "I can help you manage your projects once you're signed in. "
                    "You'll be able to add, archive, restore, and organize projects."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "portfolio_no_user",
                    "confidence": 0.8,
                    "context": {},
                },
                "requires_clarification": False,
            }

        original_message = intent.context.get("original_message", "")
        message_lower = original_message.lower().strip()

        from services.intent_service.write_confirm_words import bound_write_values

        # #2304 (Arch 11-06 13:23): a confirmed "yes" writes the name its question
        # showed, bound at ask time; no second extraction.
        project_name = bound_write_values(intent, "restore_project").get("name")
        for pattern in RESTORE_PATTERNS if project_name is None else ():
            match = re.search(pattern, message_lower, re.IGNORECASE)
            if match:
                project_name = (
                    clean_project_name(match.group(1).strip()) if match.groups() else None
                )
                break

        if not project_name:
            # #1766 (ask-only-when-armed): same reasoning as
            # _handle_archive_project's no-name branch directly above —
            # imperative, non-interrogative copy instead of the generic
            # "portfolio_help" menu, which would otherwise duplicate an
            # unarmed ask literal into this new holder.
            return {
                "message": (
                    "I didn't catch which project to restore — try 'restore [project name]'."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "restore_project_needs_name",
                    "confidence": 0.7,
                    "context": {"original_message": original_message},
                },
                "requires_clarification": True,
            }

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            portfolio_service = PortfolioService(project_repo)

            project = await portfolio_service.find_project_by_name(
                name=project_name, user_id=user_id, include_archived=True
            )
            if project:
                result = await portfolio_service.restore_project(
                    project_id=str(project.id), user_id=user_id
                )
                return {
                    "message": result.message,
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "restore_project",
                        "confidence": 1.0,
                        "context": {
                            "project_name": project_name,
                            "status": result.status.value,
                        },
                    },
                    "requires_clarification": False,
                }
            else:
                # #1766: same reasoning as _handle_archive_project's
                # not-found branch — imperative phrasing instead of
                # duplicating an unarmed-ask literal into this new holder.
                # #2024: and, like it, no offer_hint (a directive binds no "yes").
                return {
                    "message": (
                        f"I couldn't find an archived project called '{markdown_literal(project_name)}'. "
                        "Say 'list my archived projects' to see what you have."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "project_not_found",
                        "confidence": 0.8,
                        "context": {"searched_name": project_name},
                    },
                    "requires_clarification": True,
                }

    async def _handle_search_projects(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """Search the user's projects by name substring — the READ fourth
        of manage_portfolio's split (#1595 Phase 3, Arch's 2026-10-04
        ruling §1: "list_projects: reuse the LIVE QUERY entry and add
        search_projects to read_portfolio, with no re-home").

        Hoisted from the SEARCH branch of ``_handle_portfolio_query``
        (#675, render-fix #1762) — this is now the ONLY place the search
        response is built. ``_handle_portfolio_query``'s own SEARCH case
        early-returns here unchanged, so the legacy canonical dispatch
        (``manage_portfolio``) produces the SAME search behaviour as
        before this refactor. The new READ rail entry (``search_projects``,
        workflow_entries.py, flip_group ``read_portfolio`` — joining
        ``list_repos`` in that group) calls this SAME method directly.

        One deliberate copy change, not byte-identical (same #1856/#1766
        reasoning ``_handle_archive_project``'s and ``_handle_restore_
        project``'s own not-found branches document): the old "no
        results" copy ended "Would you like to see all your projects?",
        an interrogative literal that would have registered as a NEW
        unarmed-ask holder if re-housed unchanged
        (TestUnarmedAskSiteRatchet forbids adding a row). Rewritten as
        imperative, non-interrogative copy instead — and REMOVED from
        ``_handle_portfolio_query``'s own count in the same commit (its
        KNOWN_UNARMED_ASK_SITES row shrinks from 7 to 5, see that test).

        Effect: READ — ``PortfolioService.search_projects``
        (portfolio_service.py:188-224) is a substring query; no write
        anywhere in this method's body (verified:
        `grep -n '\\.save(\\|\\.create(\\|\\.update(\\|\\.delete(\\|
        session\\.add\\|session\\.commit\\|\\.persist(\\|INSERT'` over it
        returns nothing).
        """
        from services.database.repositories import ProjectRepository
        from services.database.session_factory import AsyncSessionFactory
        from services.onboarding.portfolio_service import PortfolioService

        if not user_id:
            return {
                "message": (
                    "I can help you manage your projects once you're signed in. "
                    "You'll be able to add, archive, restore, and organize projects."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "portfolio_no_user",
                    "confidence": 0.8,
                    "context": {},
                },
                "requires_clarification": False,
            }

        original_message = intent.context.get("original_message", "")
        message_lower = original_message.lower().strip()

        # Extract search terms (unchanged from the branch this replaces)
        search_terms = message_lower
        for prefix in ["search projects for", "find project", "search for"]:
            if prefix in search_terms:
                search_terms = search_terms.split(prefix)[-1].strip()
                break

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            portfolio_service = PortfolioService(project_repo)

            results = await portfolio_service.search_projects(query=search_terms, user_id=user_id)
            if results:
                # #1762 (#1738's class): render the FULL set — see
                # list/list_archived's identical reasoning directly above
                # in this file; a render cap here silently became the
                # model's data once (GatherOutcome §5b).
                project_names = [p.name for p in results]
                response = (
                    f"Found {len(results)} projects matching '{markdown_literal(search_terms)}':\n\n"
                    + "\n".join(f"- {markdown_literal(name)}" for name in project_names)
                )
            else:
                # #1766: imperative, non-interrogative copy — see this
                # method's own docstring for why (TestUnarmedAskSiteRatchet).
                response = (
                    f"I couldn't find any projects matching '{markdown_literal(search_terms)}'. "
                    "Say 'list my projects' to see what you have."
                )
            result_dict = {
                "message": response,
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "search_projects",
                    "confidence": 1.0,
                    "context": {
                        "query": search_terms,
                        "result_count": len(results),
                    },
                },
                "requires_clarification": len(results) == 0,
            }
            # #2024 (Arch 2026-10-15): the no-results reply is a directive,
            # not an offer, so it builds no offer_hint (was #852's hint here).
            return result_dict

    # -----------------------------------------------------------------
    # #1856: add-project, argument-consuming
    # -----------------------------------------------------------------

    # The imperative the user can satisfy in ONE line. Square brackets, not
    # angle brackets: #1738 established that the web render swallows `<name>`
    # as an unknown HTML tag and PM saw an empty slot.
    _ADD_PROJECT_IMPERATIVE = "add project [name] with repo [owner/repo]"

    _ADD_PROJECT_ASK = (
        "I can add a project — I just need its name in the same message. Say: "
        + _ADD_PROJECT_IMPERATIVE
        + " (the repo part is optional). Or say cancel to drop it."
    )

    # #2069 (Arch 2026-10-16, the #1943 shape): the router names the slots.
    # The CXO interim line for a description the router asked for but this
    # turn did not store (CXO 2026-10-16 18:56, verbatim after the name).
    _ADD_PROJECT_NO_DESCRIPTION = "I can't set a description yet."

    @staticmethod
    def _router_add_project_args(router_args: Any, message: str) -> Dict[str, Optional[str]]:
        """#2069: the router's args through the honesty guard. Delegates to
        ``portfolio_service.router_add_project_args`` (the one implementation
        the shared resolver uses; kept here for existing callers)."""
        from services.onboarding.portfolio_service import router_add_project_args

        return router_add_project_args(router_args, message)

    async def _handle_add_project(
        self,
        original_message: str,
        session_id: str,
        user_id: Optional[str] = None,
        intent_service=None,
        router_args: Optional[Dict[str, Any]] = None,
        bound_name: Optional[str] = None,
    ) -> Dict:
        """Add a project, consuming whatever the initiating utterance carried.

        Issue #1856, carrier rewrite #1886 (Architect's ruling 2026-10-06,
        binding). Two outcomes now, not three:

        1. The utterance names a project → create it (and link the repo if it
           named one). Ask for nothing the user already supplied.
        2. No name → ask ONCE, imperatively, and ARM a durable per-turn
           carrier (services/intent_service/add_project_clarify.py — the
           #846/#1190 pending-offer idiom, mirroring the reminder-task
           clarify exactly) so the NEXT turn's answer binds regardless of
           what words it contains.

        The old third branch ("no name, and we already asked") doesn't live
        here any more: that state used to be a PortfolioOnboardingManager
        session this method read back via a private ``_pending_ask()``
        helper gated on the next turn's text containing an "add"/"create"/
        "new project" token — the #1867 finding: a bare-name reply carried
        none of those tokens, so it never re-entered this method and the ask
        silently orphaned. The carrier's own turn handler
        (``add_project_clarify.handle_add_project_name_turn``) now owns the
        "we already asked" case entirely, including the one BARE-restatement
        edge case that still needs to avoid asking twice in a row — see that
        module's docstring.

        #1595 Phase 3 (Arch's 2026-10-04 ruling §2): also the entry point for
        the ``add_project`` WRITE rail op (workflow_entries.py), which has no
        earlier no-user_id guard of its own the way
        ``_handle_portfolio_query``'s "add" dispatch did — so this method now
        carries that guard itself (the exact same fallback dict
        ``_handle_portfolio_query`` used to return before ever calling here;
        behaviour-preserving for the legacy path, which never reached this
        method with a falsy user_id either way).

        ``intent_service`` (optional, back-compat default None, #1886):
        when provided (the rail path, which always has it in context), the
        no-name ask arms the carrier directly via
        ``intent_service.workflow_offer_service.set_pending_offer``. The
        OTHER caller — the legacy canonical dispatch path
        (``_handle_portfolio_query``) — has no offer-store access (the same
        gap the #1688 FTUX interview greeting has), so when
        ``intent_service`` is None this method instead embeds the UNARMED
        offer in the result under ``add_project_name_offer``; the
        intent_service canonical seam (services/intent/intent_service.py,
        beside the existing ``ftux_interview_offer`` arming block) arms it
        from there.

        ``router_args`` (#2069, Arch 2026-10-16): the router's
        ``inversion_args`` on the rail path. A ``name`` arg that passes the
        honesty guard is the name; a ``description`` is stored ONLY from the
        router's ``description`` arg, never parsed from the utterance. With
        no usable router ``name`` the #1856 extractor is the fallback,
        unchanged and not widened (a new phrasing is a corpus row).
        """
        if not user_id:
            return {
                "message": (
                    "I'd be happy to help you add a new project! "
                    "Please sign in first so I can save it to your portfolio."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "add_project_no_user",
                    "confidence": 1.0,
                    "context": {},
                },
                "requires_clarification": False,
            }

        from services.onboarding.portfolio_service import resolve_add_project_slots

        # #2069 (Arch's condition, 2026-10-16): ONE resolver — the router's
        # honesty-guarded name first, the #1856 extractor as the fallback —
        # shared with the consent line (consent_gate._summary_for via
        # display_name_for), so the check names what this writes.
        slots = resolve_add_project_slots(original_message, router_args)
        # #2304 (Arch 11-06 13:23): a confirmed "yes" adds the name its question
        # showed, bound at ask time (``bound_name``); never a second extraction.
        name = bound_name or slots["name"]
        repo_name = slots["repo"]
        description: Optional[str] = slots["description"]
        description_asked = bool(slots["description_asked"])

        # ---- (2): nothing to create — ask once, arm the carrier --------
        if not name:
            from services.intent_service.add_project_clarify import (
                build_add_project_name_offer,
            )

            offer = build_add_project_name_offer(
                original_message, user_id, question=self._ADD_PROJECT_ASK
            )
            armed = False
            if intent_service is not None and session_id:
                try:
                    intent_service.workflow_offer_service.set_pending_offer(
                        session_id, offer, user_id=str(user_id) if user_id else None
                    )
                    armed = True
                except Exception as exc:  # silent-ok: #1886 — arming is additive; the honest ask must go out regardless; logged ERROR
                    logger.error("add_project_name_question_arm_failed", error=str(exc))

            logger.info(
                "portfolio_add_name_requested",
                user_id=user_id,
                session_id=session_id,
                armed_directly=armed,
            )
            result = {
                "message": self._ADD_PROJECT_ASK,
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "add_project_needs_name",
                    "confidence": 1.0,
                    "context": {"needs": "project_name"},
                },
                "requires_clarification": True,
            }
            if not armed:
                # #1886: this caller (the canonical dispatch path) has no
                # offer-store access — mirrors the #1688 FTUX pattern.
                result["add_project_name_offer"] = offer
            return result

        # ---- (1): the utterance named a project -----------------------
        return await self._create_or_report_project(
            name=name,
            repo_name=repo_name,
            session_id=session_id,
            user_id=user_id,
            description=description,
            description_asked=description_asked,
        )

    async def _create_or_report_project(
        self,
        name: str,
        repo_name: Optional[str],
        session_id: str,
        user_id: str,
        description: Optional[str] = None,
        description_asked: bool = False,
    ) -> Dict:
        """The actual write #1856's branch (1) always did — now its own
        method (#1886) so both ``_handle_add_project`` (the utterance
        already named a project) and the add-project name-clarify carrier's
        ANSWER turn (``add_project_clarify.handle_add_project_name_turn``)
        share ONE creation path instead of two.

        #2069 (Arch 2026-10-16, ADR-080: reports are code's): the reply is
        built from the CREATED ROW, not the utterance. It names the stored
        name, mentions a description only if one was stored, and the repo
        how-to uses the stored name. ``description_asked`` (the router sent
        a description that was not stored) gets CXO's interim line."""
        from services.database.repositories import ProjectRepository, RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)

            existing = await project_repo.find_by_name(name=name, owner_id=user_id)
            # #2314 (PA, served on 06c71d53e2): a duplicate is the SAME name (CXO's #2297
            # rule), exact or #1857-normalized ("the One Job project" = "One Job"). The
            # lookup's prefix/substring tier is for finding a project the person meant,
            # not for refusing to create one: "zz link test" is not "zz share-hide project".
            from services.database.repositories import normalize_project_name

            if existing is not None and normalize_project_name(
                str(existing.name)
            ) != normalize_project_name(name):
                existing = None
            if existing is not None:
                return {
                    "message": (
                        f"You already have a project called {markdown_literal(existing.name)}, so I "
                        f"have not created a second one. Say 'show my projects' to "
                        f"see the list."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "add_project",
                        "confidence": 1.0,
                        "context": {
                            "project_name": existing.name,
                            "status": "already_exists",
                        },
                    },
                    "requires_clarification": False,
                }

            created = await project_repo.create(
                name=name,
                description=description or "",
                owner_id=user_id,
            )
            # #2069: report what the row holds (a non-string column value,
            # e.g. NULL, is "nothing stored").
            row_name = getattr(created, "name", None)
            row_desc = getattr(created, "description", None)
            stored_name = row_name if isinstance(row_name, str) and row_name else name
            stored_desc = row_desc.strip() if isinstance(row_desc, str) else ""
            if stored_desc:
                desc_note = f' with the description "{markdown_literal(stored_desc)}"'
            else:
                desc_note = ""
            no_desc_line = (
                f"Added {markdown_literal(stored_name)}. {self._ADD_PROJECT_NO_DESCRIPTION} "
                if description_asked and not stored_desc
                else ""
            )

            repo_note = ""
            repo_linked = False
            if repo_name:
                repo_repo = RepositoryRepository(session)
                repo_linked, repo_note = await self._link_repo_to_new_project(
                    repo_repo=repo_repo,
                    repo_name=repo_name,
                    project_id=created.id,
                    user_id=user_id,
                )

            if no_desc_line:
                # CXO's interim wording, verbatim, then the repo outcome.
                if repo_linked:
                    message = f"{no_desc_line}I linked {markdown_literal(str(repo_name))} to it.{repo_note}"
                elif repo_name:
                    message = (
                        f"{no_desc_line}I could not link {markdown_literal(repo_name)} just now"
                        f"{repo_note} — say 'link {markdown_literal(repo_name)} to {markdown_literal(stored_name)}' to retry."
                    )
                else:
                    message = (
                        f"{no_desc_line}If you want a GitHub repo on it, say: "
                        f"link [owner/repo] to {markdown_literal(stored_name)}."
                    )
            elif repo_linked:
                message = (
                    f"Added {markdown_literal(stored_name)} to your portfolio{desc_note} and linked "
                    f"{markdown_literal(str(repo_name))} to it.{repo_note}"
                )
            elif repo_name:
                message = (
                    f"Added {markdown_literal(stored_name)} to your portfolio{desc_note}. I could not link "
                    f"{markdown_literal(repo_name)} just now{repo_note} — say "
                    f"'link {markdown_literal(repo_name)} to {markdown_literal(stored_name)}' to retry."
                )
            else:
                # Ask ONLY for what is missing, and make it optional.
                message = (
                    f"Added {markdown_literal(stored_name)} to your portfolio{desc_note}. If you want a "
                    f"GitHub repo on it, say: link [owner/repo] to {markdown_literal(stored_name)}."
                )

            logger.info(
                "portfolio_add_project_created",
                user_id=user_id,
                session_id=session_id,
                project_name=name,
                repo_linked=repo_linked,
            )

            return {
                "message": message,
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "add_project",
                    "confidence": 1.0,
                    # #2095 (ADR-078 D1 amendment): the ledger row for this create.
                    "created_activity": {
                        "action_type": "project_created",
                        "target_ref": f"project:{created.id}",
                        "target_title": stored_name,
                    },
                    "context": {
                        "project_name": stored_name,
                        "project_id": created.id,
                        "project_description": stored_desc,
                        "repo_name": repo_name,
                        "repo_linked": repo_linked,
                    },
                },
                "requires_clarification": False,
            }

    async def _link_repo_to_new_project(
        self,
        repo_repo,
        repo_name: str,
        project_id: str,
        user_id: str,
    ) -> tuple:
        """Link a repo supplied in an add-project utterance (#1856).

        Mirrors the LINK arm of _handle_repo_management (soft GitHub
        validation via #867, Repository row via the #866 M2M model) for the
        case where the project was just created by name. Returns
        ``(linked: bool, note: str)``. Never raises into the user's turn — a
        repo that will not link must not lose them the project they asked for.
        """
        from services.domain import models as domain

        try:
            repo = await repo_repo.get_by_full_name(
                full_name=repo_name, provider="github", owner_id=user_id
            )
            note = ""
            if not repo:
                from services.infrastructure.github_repo_validator import (
                    apply_validation_metadata,
                    validate_github_repo_for_account,
                )

                validation = await validate_github_repo_for_account(repo_name, user_id)
                if validation.validated and not validation.exists:
                    note = (
                        " (Note: I could not verify this repo on GitHub — "
                        "check the name in Settings if needed.)"
                    )
                repo_domain = domain.Repository(
                    owner_id=user_id,
                    provider="github",
                    full_name=repo_name,
                    display_name=repo_name.split("/")[-1],
                    url=f"https://github.com/{repo_name}",
                )
                apply_validation_metadata(repo_domain, validation)
                repo = await repo_repo.create_repository(repo_domain)

            for link in await repo_repo.get_project_links(repo.id):
                if link.project_id == project_id:
                    return True, note

            await repo_repo.link_to_project(
                repository_id=repo.id,
                project_id=project_id,
                linked_by=user_id,
            )
            return True, note
        except Exception as exc:  # silent-ok: the project is already created; report honestly
            logger.warning(
                "add_project_repo_link_failed",
                repo_name=repo_name,
                project_id=project_id,
                error=str(exc),
            )
            return False, ""

    async def _handle_repo_management(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle repository management intents — link, unlink, list repos for projects.

        Issue #862: Conversational handler for 'link repo to project'.
        Uses #866 RepositoryRepository APIs (not ProjectIntegration).
        """
        import re

        try:
            original_message = intent.context.get("original_message", "")
            message_lower = original_message.lower().strip()

            if not user_id:
                return {
                    "message": (
                        "I need to know who you are to manage repositories. "
                        "Please sign in first."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "manage_repos",
                        "confidence": 1.0,
                        "context": {},
                    },
                    "requires_clarification": False,
                }

            # Detect operation and extract entities
            operation = None
            repo_name = None
            project_name = None

            # Extract repo name (owner/repo format) from original message
            repo_match = re.search(r"([\w.-]+/[\w.-]+)", original_message)
            if repo_match:
                repo_name = repo_match.group(1)

            # Link patterns
            link_patterns = [
                r"\b(?:link|connect|add)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?\s+)?(?:[\w.-]+/[\w.-]+)\s+to\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
                r"\b(?:link|connect|add)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+to\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
            ]
            for pattern in link_patterns:
                match = re.search(pattern, message_lower, re.IGNORECASE)
                if match:
                    operation = "link"
                    project_name = self._clean_trailing_words(match.group(1).strip())
                    break

            # Unlink patterns
            if not operation:
                unlink_patterns = [
                    r"\b(?:unlink|disconnect|remove)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?\s+)?(?:[\w.-]+/[\w.-]+)\s+from\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
                    r"\b(?:unlink|disconnect|remove)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+from\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
                ]
                for pattern in unlink_patterns:
                    match = re.search(pattern, message_lower, re.IGNORECASE)
                    if match:
                        operation = "unlink"
                        project_name = self._clean_trailing_words(match.group(1).strip())
                        break

            # List patterns
            if not operation:
                list_patterns = [
                    r"\b(?:show|list|view|which)\s+(?:(?:my|the)\s+)?(?:linked\s+)?repos\b",
                    r"\bwhich\s+repos?\s+(?:are\s+)?(?:linked|connected)\b",
                    r"\bshow\s+(?:project\s+)?repositories\b",
                ]
                for pattern in list_patterns:
                    if re.search(pattern, message_lower, re.IGNORECASE):
                        operation = "list"
                        # #1595 Phase 3: the project-name-mentioned extraction
                        # that used to live here is hoisted into
                        # _handle_list_repos (below) — it's the SAME regex,
                        # just moved to the one place that now produces the
                        # list response, so this detection block only needs
                        # to decide "is this a list op" (no new regex; see
                        # _handle_list_repos's docstring).
                        break

            # Fallback: detect unlink/disconnect verb even without "from <project>"
            if not operation:
                if re.search(
                    r"\b(?:unlink|disconnect)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)",
                    message_lower,
                ):
                    operation = "unlink"

            # Default to list if no operation detected
            if not operation:
                operation = "list"

            # #1595 Phase 3 (Arch's 2026-10-03 ruling §2): LIST is hoisted
            # out to _handle_list_repos — the SAME method the new READ rail
            # entry (list_repos, workflow_entries.py) calls directly. This
            # early return makes _handle_list_repos the ONLY place the list
            # response is built; the legacy canonical dispatch (manage_repos)
            # produces byte-identical output to before this refactor (see
            # the pin in test_repo_management.py). Returning here also
            # means the LIST case never opens the session block below (no
            # behaviour change: the old LIST branch didn't use repo_name,
            # the only variable not shared with link/unlink).
            if operation == "list":
                return await self._handle_list_repos(intent, session_id, user_id)

            # #2048 follow-up (Arch, ADR-080 D4): an ADOPTED category runs
            # READ operations only, so a sniffed link/unlink does not execute
            # this turn; the reply names the phrase to type (a statement,
            # arms nothing). Classified PORTFOLIO is untouched.
            from services.intent_service.adopted_category_reads_only import (
                adopted_from,
                adopted_repo_how_to,
            )

            if operation in ("link", "unlink") and adopted_from(intent):
                return {
                    "message": adopted_repo_how_to(operation, repo_name),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "adopted_write_how_to",
                        "confidence": 1.0,
                        "context": {
                            "original_message": original_message,
                            "adopted_from": adopted_from(intent),
                            "held_operation": operation,
                        },
                    },
                    "requires_clarification": False,
                }

            # #2057 (Arch's ruling 2026-10-16; #1595 Phase 3 tail): the
            # legacy LINK / UNLINK branches no longer write. The turn is
            # handed to its rail op (link_repo, WRITE: the #1509 consent
            # gate; unlink_repo, DESTRUCTIVE: the #1190 name-bound confirm),
            # re-dispatched by the canonical seam. _handle_link_repo /
            # _handle_unlink_repo stay the only places those responses are
            # built (the rail ops call them).
            from services.intent_service.adopted_category_reads_only import (
                legacy_write_rail_dispatch,
            )

            return legacy_write_rail_dispatch(operation, original_message)

        except Exception as e:
            logger.error(f"Repo management handler error: {e}")
            return {
                "message": (
                    "I'm having trouble managing repositories right now. "
                    "Please try again in a moment."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "manage_repos_error",
                    "confidence": 0.5,
                    "context": {"error": str(e)},
                },
                "requires_clarification": False,
            }

    async def _handle_list_repos(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """List the repositories linked to a project (or all of the user's
        registered repos if no project is named) — the READ half of
        manage_repos (#1595 Phase 3, Arch's 2026-10-03 ruling,
        mailboxes/lead/read/rule-arch-to-lead-cc-cxo-exec-phase3-rail-shapes-
        one-entry-per-effect-class-wave2-and-writes-2026-10-03.md §2:
        manage_repos splits into list [READ] / link [WRITE] / unlink
        [DESTRUCTIVE] by effect class).

        Hoisted from the LIST branch of ``_handle_repo_management`` (issue
        #862) — this is now the ONLY place the list response is built.
        ``_handle_repo_management``'s own LIST case early-returns here
        unchanged, so the legacy canonical dispatch (``manage_repos``)
        produces byte-identical output to before this refactor (pinned in
        tests/unit/services/intent_service/test_repo_management.py). The
        new READ rail entry (``list_repos``, workflow_entries.py,
        flip_group ``read_portfolio``) calls this SAME method directly.

        Reuses the exact project-name extraction regex the legacy
        handler's list_patterns sub-case used to apply inline
        (``(?:for|of|on)\\s+...``) — no new extraction pattern
        (TestExtractionPatternRatchet); it's just relocated to the one
        method that now needs it.

        session_id is accepted (and unused) for signature parity with the
        rail's dispatch convention (``(intent, session_id, user_id)``, the
        same shape _handle_repo_management already uses) — never read, so
        no behaviour depends on it.
        """
        import re

        from services.database.repositories import ProjectRepository, RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        if not user_id:
            return {
                "message": (
                    "I need to know who you are to manage repositories. " "Please sign in first."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "list_repos",
                    "confidence": 1.0,
                    "context": {},
                },
                "requires_clarification": False,
            }

        original_message = intent.context.get("original_message", "")
        message_lower = original_message.lower().strip()

        project_name = None
        proj_match = re.search(
            r"(?:for|of|on)\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
            message_lower,
        )
        if proj_match:
            project_name = self._clean_trailing_words(proj_match.group(1).strip())

        # Echo the name back to the user in the casing they typed it in
        # (CXO rule, 2026-10-05: "piper morgan" lowercased when the user
        # wrote "Piper Morgan" reads as the system not having heard them).
        # Lookup above stays case-insensitive via message_lower; this is
        # display-only. Re-running the SAME pattern against the ORIGINAL
        # message with re.IGNORECASE — not slicing message_lower's match
        # span — because .lower() can change string length for a few
        # characters (e.g. German ß), so a span found in the lowercased
        # copy isn't safe to reuse against the original string.
        project_name_display = project_name
        proj_match_display = re.search(
            r"(?:for|of|on)\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
            original_message.strip(),
            re.IGNORECASE,
        )
        if proj_match_display:
            project_name_display = self._clean_trailing_words(proj_match_display.group(1).strip())

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            repo_repo = RepositoryRepository(session)

            if project_name:
                # List repos for a specific project
                project = await project_repo.find_by_name(name=project_name, owner_id=user_id)
                if not project:
                    # Not found: say so truthfully, but don't dead-end —
                    # still answer the underlying list ask (CXO rule,
                    # 2026-10-05, mailboxes/lead/inbox/rule-cxo-to-lead-
                    # cc-arch-list-repos-not-found-keeps-the-lookup-
                    # answer-with-all-your-repos-corpus-rows-too-
                    # 2026-10-05.md §2). Scope: list_repos only — link/
                    # unlink/archive not-found behaviour is untouched.
                    all_repos = await repo_repo.list_by_owner(owner_id=user_id)
                    if all_repos:
                        repo_lines = []
                        for r in all_repos:
                            icon = {
                                "github": "🐙",
                                "gitlab": "🦊",
                                "bitbucket": "🪣",
                            }.get(r.provider, "📦")
                            repo_lines.append(
                                f"- {icon} {markdown_literal(r.full_name)} ({r.provider})"
                            )
                        # CXO 2026-10-05: "all 1 of your repository" read like a
                        # bug; "only" does the same job "all" does for n>=2 (stops
                        # the one listed repo reading as the missing project's).
                        if len(all_repos) == 1:
                            preface = "The only repository you have registered is:"
                        else:
                            preface = (
                                f"Here are all {len(all_repos)} of your registered repositories:"
                            )
                        response = (
                            f"I couldn't find a project called '{markdown_literal(str(project_name_display))}'. "
                            f"{preface}\n\n"
                            + "\n".join(repo_lines)
                            + "\n\nTo see which project a repo is linked to, "
                            "ask 'show repos for [project name]'."
                        )
                    else:
                        response = (
                            f"I couldn't find a project called '{markdown_literal(str(project_name_display))}', "
                            "and you don't have any registered repositories yet. "
                            "You can register one by saying 'link owner/repo to [project]'."
                        )
                    return {
                        "message": response,
                        "intent": {
                            "category": IntentCategoryEnum.PORTFOLIO.value,
                            "action": "list_repos",
                            "confidence": 1.0,
                            "context": {"error": "project_not_found"},
                        },
                        "requires_clarification": False,
                    }

                repos = await repo_repo.list_by_project(project.id)
                if repos:
                    repo_lines = []
                    for r in repos:
                        icon = {"github": "🐙", "gitlab": "🦊", "bitbucket": "🪣"}.get(
                            r.provider, "📦"
                        )
                        repo_lines.append(
                            f"- {icon} {markdown_literal(r.full_name)} ({r.provider})"
                        )
                    response = (
                        f"**{markdown_literal(project.name)}** has {len(repos)} linked "
                        f"{'repository' if len(repos) == 1 else 'repositories'}:\n\n"
                        + "\n".join(repo_lines)
                    )
                else:
                    # #2272 (CXO 11-06 15:58): no chat phrase while #2271's link loop
                    # exists; a sibling phrasing declined served on 7ffd460640.
                    response = (
                        f"{markdown_literal(project.name)} has no repository linked yet. "
                        "You can link one on its project page."
                    )

                return {
                    "message": response,
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "list_repos",
                        "confidence": 1.0,
                        "context": {
                            "project_name": project.name,
                            "repo_count": len(repos) if repos else 0,
                        },
                    },
                    "requires_clarification": False,
                }
            else:
                # List all user's repos
                repos = await repo_repo.list_by_owner(owner_id=user_id)
                if repos:
                    repo_lines = []
                    for r in repos:
                        icon = {"github": "🐙", "gitlab": "🦊", "bitbucket": "🪣"}.get(
                            r.provider, "📦"
                        )
                        repo_lines.append(
                            f"- {icon} {markdown_literal(r.full_name)} ({r.provider})"
                        )
                    response = (
                        f"You have {len(repos)} registered "
                        f"{'repository' if len(repos) == 1 else 'repositories'}:\n\n"
                        + "\n".join(repo_lines)
                        + "\n\nTo see which project a repo is linked to, "
                        "ask 'show repos for [project name]'."
                    )
                else:
                    response = (
                        "You don't have any registered repositories yet. "
                        "You can register one by saying 'link owner/repo to [project]'."
                    )

                return {
                    "message": response,
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "list_repos",
                        "confidence": 1.0,
                        "context": {"repo_count": len(repos) if repos else 0},
                    },
                    "requires_clarification": False,
                }

    async def _handle_link_repo(
        self,
        intent: Intent,
        session_id: str,
        user_id: Optional[str] = None,
        intent_service: Any = None,
    ) -> Dict:
        """Link a GitHub repository to a project — the WRITE third of
        manage_repos (#1595 Phase 3, Arch's 2026-10-03 ruling,
        mailboxes/lead/read/rule-arch-to-lead-cc-cxo-exec-phase3-rail-shapes-
        one-entry-per-effect-class-wave2-and-writes-2026-10-03.md §2:
        manage_repos splits into list [READ] / link [WRITE] / unlink
        [DESTRUCTIVE] by effect class).

        Hoisted from the LINK branch of ``_handle_repo_management`` (issue
        #862) — this is now the ONLY place the link response is built.
        ``_handle_repo_management``'s own LINK case early-returns here
        unchanged, so the legacy canonical dispatch (``manage_repos``)
        produces byte-identical output to before this refactor (pinned in
        tests/unit/services/intent_service/test_repo_management.py). The
        new WRITE rail entry (``link_repo``, workflow_entries.py,
        allowlisted via FLIP_WRITE_ALLOWLIST) calls this SAME method
        directly.

        Reuses the exact repo-name (``([\\w.-]+/[\\w.-]+)``) and
        link-pattern project-name extraction regexes the legacy handler's
        LINK sub-case used to apply inline — no new extraction pattern
        (TestExtractionPatternRatchet); they're just relocated to the one
        method that now needs them for this operation. ``_handle_repo_
        management`` keeps its OWN copy of the repo-name regex (unlink
        still needs it) — this is a relocation, not a shared helper, same
        shape as _handle_list_repos's project-name extraction.

        #2308: that parse now lives in ONE function,
        ``link_repo_ask.resolve_link_repo_request`` (moved, not copied), which the
        held write ask (``write_confirm_words.link_repo_write_ask``) reads too. A
        confirmed held ask carries its values bound; they are written as shown.

        Writes via ``RepositoryRepository.link_to_project`` with
        ``is_primary`` left at its default (False) — unchanged from the
        legacy behaviour. CXO's note that a chat-driven link always writes
        ``is_primary=False`` (never promoting a repo to primary) is
        carried forward as-is here, not altered by this hoist.

        session_id is accepted (and unused) for signature parity with the
        rail's dispatch convention (``(intent, session_id, user_id)``),
        same shape _handle_list_repos uses — never read, so no behaviour
        depends on it.
        """
        from services.database.repositories import ProjectRepository, RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory
        from services.domain import models as domain
        from services.intent_service.link_repo_ask import PROJECT_NOT_FOUND_LINE
        from services.intent_service.write_confirm_words import bound_write_values

        if not user_id:
            return {
                "message": (
                    "I need to know who you are to manage repositories. " "Please sign in first."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "link_repo",
                    "confidence": 1.0,
                    "context": {},
                },
                "requires_clarification": False,
            }

        original_message = intent.context.get("original_message", "")

        # #2308 (Arch 11-06 13:23, 15:59 (4)(b)): a confirmed held ask carries the
        # values its question showed (write_ask_bound); write exactly those, never a
        # second extraction. Unbound (a direct imperative turn): the handler's own
        # parse, now the one shared resolver the ask reads too.
        bound = bound_write_values(intent, "link_repo")
        repo_name: Optional[str]
        project_name: Optional[str]
        if bound.get("repo_name") and bound.get("project_name"):
            repo_name = str(bound["repo_name"])
            project_name = str(bound["project_name"])
        else:
            repo_name, project_name = resolve_link_repo_request(original_message)

        if not repo_name:
            # Issue 2526 (2026-12-05, Arch's 11-06 15:59 (4)(b) carried to this path):
            # the handler used to ask "Which repository would you like to link?" here
            # with no carrier, so the answer on the next turn went nowhere (local
            # measure, both providers: nothing linked 4 of 4, and one reply then said
            # GitHub had to be connected first). An explicit imperative skips the
            # consent ask (1510), so the armed question in ``link_repo_write_ask``
            # never ran for "link a repo to Launch". Now this branch does what that ask
            # does, through the same module: the project found, CXO's question ARMED on
            # its own carrier; a named project that doesn't exist, the not-found line;
            # no project named, or nowhere to arm, the not-sure statement. A question
            # that cannot be armed is not asked (the #1730 rule).
            from services.intent_service import link_repo_ask as _lra
            from services.intent_service.write_confirm_words import NOT_SURE_STATEMENT

            def _reply(message: str, context: Dict, clarify: bool) -> Dict:
                return {
                    "message": message,
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "link_repo",
                        "confidence": 1.0,
                        "context": context,
                    },
                    "requires_clarification": clarify,
                }

            if not project_name:
                return _reply(NOT_SURE_STATEMENT, {"needs": "repo_name"}, False)
            project = await _lra.find_link_project(project_name, str(user_id))
            if project is None:
                return _reply(
                    PROJECT_NOT_FOUND_LINE.format(name=markdown_literal(project_name)),
                    {"project_name": project_name, "error": "project_not_found"},
                    False,
                )
            asked = _lra.arm_which_repository(
                getattr(intent_service, "workflow_offer_service", None),
                session_id,
                str(user_id),
                project,
                original_message,
            )
            if asked is None:
                return _reply(NOT_SURE_STATEMENT, {"needs": "repo_name"}, False)
            return _reply(
                asked,
                {"needs": "repo_name", _lra.REPOSITORY_PENDING_FLAG: True},
                True,
            )

        if not project_name:
            # Issue 2539 (Arch reversing his 2526 statement for this branch; CXO's
            # words, 2026-12-05). With only a statement here nothing listened for the
            # person's next turn, and a bare project name went to the floor, which on
            # OpenAI made up "GitHub isn't connected" 2 of 3. Now the which-project
            # question is ARMED with the repository bound as typed; the answer arms the
            # bound yes/no. When nothing can be armed (no session, no offer service) the
            # 2526 statement stands, so this branch is never a question with no listener.
            from services.intent_service import link_repo_ask as _lrp

            asked = _lrp.arm_which_project(
                getattr(intent_service, "workflow_offer_service", None),
                session_id,
                str(user_id),
                repo_name,
                original_message,
            )
            if asked is not None:
                return {
                    "message": asked,
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "link_repo",
                        "confidence": 1.0,
                        "context": {
                            "repo_name": repo_name,
                            "needs": "project_name",
                            _lrp.PROJECT_PENDING_FLAG: True,
                        },
                    },
                    "requires_clarification": True,
                }
            return {
                "message": LINK_REPO_NEEDS_PROJECT_LINE.format(repo=repo_name),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "link_repo",
                    "confidence": 1.0,
                    "context": {
                        "repo_name": repo_name,
                        "needs": "project_name",
                    },
                },
                "requires_clarification": False,
            }

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            repo_repo = RepositoryRepository(session)

            # Find project
            project = await project_repo.find_by_name(name=project_name, owner_id=user_id)
            if not project:
                return {
                    "message": PROJECT_NOT_FOUND_LINE.format(name=markdown_literal(project_name)),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "link_repo",
                        "confidence": 1.0,
                        "context": {
                            "repo_name": repo_name,
                            "project_name": project_name,
                            "error": "project_not_found",
                        },
                    },
                    "requires_clarification": False,
                }

            # Find or create repo
            repo = await repo_repo.get_by_full_name(
                full_name=repo_name, provider="github", owner_id=user_id
            )
            validation_note = ""
            if not repo:
                # Issue #867: Soft-validate via GitHub API
                from services.infrastructure.github_repo_validator import (
                    apply_validation_metadata,
                    validate_github_repo_for_account,
                )

                validation = await validate_github_repo_for_account(repo_name, user_id)
                if validation.validated and not validation.exists:
                    validation_note = (
                        " (Note: I couldn't verify this repo on GitHub"
                        " — check the name in Settings if needed.)"
                    )

                repo_domain = domain.Repository(
                    owner_id=user_id,
                    provider="github",
                    full_name=repo_name,
                    display_name=repo_name.split("/")[-1],
                    url=f"https://github.com/{repo_name}",
                )
                apply_validation_metadata(repo_domain, validation)
                repo = await repo_repo.create_repository(repo_domain)

            # Check if already linked
            existing_links = await repo_repo.get_project_links(repo.id)
            for link in existing_links:
                if link.project_id == project.id:
                    return {
                        "message": (
                            f"{markdown_literal(repo_name)} is already linked to {markdown_literal(project.name)}. "
                            "No changes needed."
                        ),
                        "intent": {
                            "category": IntentCategoryEnum.PORTFOLIO.value,
                            "action": "link_repo",
                            "confidence": 1.0,
                            "context": {
                                "repo_name": repo_name,
                                "project_name": project.name,
                                "status": "already_linked",
                            },
                        },
                        "requires_clarification": False,
                    }

            # Create the link (is_primary defaults to False — unchanged
            # legacy behaviour, see docstring)
            await repo_repo.link_to_project(
                repository_id=repo.id,
                project_id=project.id,
                linked_by=user_id,
            )

            # #2308 (CXO 11-06 16:33) and the direct path too (CXO 17:52): one sentence
            # names what was linked. A link records that the repo belongs to the
            # project; it does not change which repository Piper reads (#2272), so no
            # "I can now help you track …" tail.
            linked_message = f"Linked {markdown_literal(repo_name)} to {markdown_literal(project.name)}.{validation_note}"
            return {
                "message": linked_message,
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "link_repo",
                    "confidence": 1.0,
                    "context": {
                        "repo_name": repo_name,
                        "project_name": project.name,
                        "project_id": project.id,
                        "repository_id": repo.id,
                    },
                },
                "requires_clarification": False,
            }

    async def _resolve_unlink_repo_target(
        self, intent: Intent, user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Resolve repo + project for an unlink_repo turn — the SAME
        slot-extraction + lookup the legacy ``_handle_repo_management``
        UNLINK branch always used, hoisted here (#1926, #1595 Phase 3,
        Arch's 2026-10-03 ruling §2, CXO's 2026-10-03 ruling).

        Used by BOTH ``_handle_unlink_repo`` (below, execute-time) and the
        #1190 confirm gate's ``_resolve_unlink_repo_confirmation`` (arm-time,
        via ``destructive_confirm.build_unlink_repo_confirmation``) — one
        shared extraction + lookup, so the confirm question and the actual
        unlink pull their identifying detail from the SAME path (Arch's
        DESTRUCTIVE build condition for the #1677 allowlist). No new
        extraction pattern (TestExtractionPatternRatchet) — the repo-name
        and unlink-pattern project-name regexes are the EXACT two the
        legacy branch applied inline.

        Deliberately does NOT check link existence — that stays
        ``unlink_from_project``'s own atomic SELECT-then-DELETE at execute
        time (unchanged legacy behaviour, see ``_handle_unlink_repo``).
        Link-existence + ``is_primary`` is a SEPARATE, confirm-gate-only
        read (``_resolve_unlink_repo_confirmation``) — CXO's constraint 2
        needs it before arming; execute time doesn't need a second read of
        something ``unlink_from_project`` itself already proves.

        Returns one of:
          ``{"ok": True, "repo": domain.Repository, "project": domain.Project,
          "repo_name": str, "project_name": str}``
          ``{"ok": False, "result": <dict ready to return as the turn's
          response, byte-identical to the pre-hoist legacy copy>}``
        """
        import re

        from services.database.repositories import ProjectRepository, RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        if not user_id:
            return {
                "ok": False,
                "result": {
                    "message": (
                        "I need to know who you are to manage repositories. "
                        "Please sign in first."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "unlink_repo",
                        "confidence": 1.0,
                        "context": {},
                    },
                    "requires_clarification": False,
                },
            }

        original_message = intent.context.get("original_message", "")
        message_lower = original_message.lower().strip()

        repo_name = None
        repo_match = re.search(r"([\w.-]+/[\w.-]+)", original_message)
        if repo_match:
            repo_name = repo_match.group(1)

        project_name = None
        unlink_patterns = [
            r"\b(?:unlink|disconnect|remove)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?\s+)?(?:[\w.-]+/[\w.-]+)\s+from\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
            r"\b(?:unlink|disconnect|remove)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+from\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
        ]
        for pattern in unlink_patterns:
            match = re.search(pattern, message_lower, re.IGNORECASE)
            if match:
                project_name = self._clean_trailing_words(match.group(1).strip())
                break

        if not repo_name or not project_name:
            return {
                "ok": False,
                "result": {
                    "message": (
                        "To unlink a repository, tell me both the repo name "
                        "(owner/repo) and the project name. For example: "
                        "'unlink octocat/hello-world from My Project'"
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "unlink_repo",
                        "confidence": 1.0,
                        "context": {"needs": "both"},
                    },
                    "requires_clarification": True,
                },
            }

        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            repo_repo = RepositoryRepository(session)

            project = await project_repo.find_by_name(name=project_name, owner_id=user_id)
            if not project:
                return {
                    "ok": False,
                    "result": {
                        "message": f"I couldn't find a project called '{markdown_literal(project_name)}'.",
                        "intent": {
                            "category": IntentCategoryEnum.PORTFOLIO.value,
                            "action": "unlink_repo",
                            "confidence": 1.0,
                            "context": {"error": "project_not_found"},
                        },
                        "requires_clarification": False,
                    },
                }

            repo = await repo_repo.get_by_full_name(
                full_name=repo_name, provider="github", owner_id=user_id
            )
            if not repo:
                return {
                    "ok": False,
                    "result": {
                        "message": f"I couldn't find a repository called '{markdown_literal(repo_name)}'.",
                        "intent": {
                            "category": IntentCategoryEnum.PORTFOLIO.value,
                            "action": "unlink_repo",
                            "confidence": 1.0,
                            "context": {"error": "repo_not_found"},
                        },
                        "requires_clarification": False,
                    },
                }

            return {
                "ok": True,
                "repo": repo,
                "project": project,
                "repo_name": repo_name,
                "project_name": project.name,
            }

    async def _resolve_unlink_repo_confirmation(
        self, intent: Intent, user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Full resolve-BEFORE-arming for the #1190 confirm gate (#1926,
        CXO's 2026-10-03 ruling, constraint 2: "Resolve before arming,
        never after the yes" — the question must name both the repo and
        the project, and if either can't be found, OR the repo isn't
        linked to that project, the user gets the existing clarification /
        not-found copy BEFORE any confirm is armed).

        Delegates slot/project/repo resolution to
        ``_resolve_unlink_repo_target`` (the SAME method
        ``_handle_unlink_repo`` uses at execute time) and adds the ONE
        extra read that method deliberately skips: does a link between
        this repo and this project actually exist, and if so, is it
        primary (so the confirm copy can carry CXO's is_primary clause).

        Returns one of:
          ``{"ok": True, "repo_name": str, "project_name": str,
          "is_primary": bool}``
          ``{"ok": False, "result": <dict — passed straight through to the
          turn, nothing armed>}``
        """
        from services.database.repositories import RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        resolution = await self._resolve_unlink_repo_target(intent, user_id)
        if not resolution["ok"]:
            return resolution

        repo = resolution["repo"]
        project = resolution["project"]
        repo_name = resolution["repo_name"]
        project_name = resolution["project_name"]

        async with AsyncSessionFactory.session_scope() as session:
            repo_repo = RepositoryRepository(session)
            links = await repo_repo.get_project_links(repo.id)
        matching_link = next((link for link in links if link.project_id == project.id), None)

        if matching_link is None:
            return {
                "ok": False,
                "result": {
                    "message": (
                        f"{markdown_literal(repo_name)} wasn't linked to {markdown_literal(project_name)}. Nothing to remove."
                    ),
                    "intent": {
                        "category": IntentCategoryEnum.PORTFOLIO.value,
                        "action": "unlink_repo",
                        "confidence": 1.0,
                        "context": {"status": "not_linked"},
                    },
                    "requires_clarification": False,
                },
            }

        return {
            "ok": True,
            "repo_name": repo_name,
            "project_name": project_name,
            "is_primary": bool(matching_link.is_primary),
        }

    async def _handle_unlink_repo(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """Unlink a GitHub repository from a project — the DESTRUCTIVE third
        of manage_repos (#1926 / #1595 Phase 3, CXO's 2026-10-03 ruling,
        Arch's 2026-10-03 ruling §2: manage_repos splits into list [READ] /
        link [WRITE] / unlink [DESTRUCTIVE] by effect class).

        Hoisted from the UNLINK branch of ``_handle_repo_management`` (issue
        #862) — this is now the ONLY place the unlink response is built.
        ``_handle_repo_management``'s own UNLINK case early-returns here
        unchanged, so the legacy canonical dispatch (``manage_repos``)
        produces byte-identical output to before this refactor (pinned in
        tests/unit/services/intent_service/test_repo_management.py).

        The new DESTRUCTIVE rail entry (``unlink_repo``, workflow_entries.py,
        FLIP_WRITE_ALLOWLIST) reaches this SAME method only via the #1190
        confirm gate's "yes" re-dispatch (``run_confirm_pending_action_
        workflow`` -> ``dispatch_workflow``) — never unconfirmed, on the
        flipped path. This unit does not flip anything live; the gate exists
        so a future flip (or a direct rail consult) is never unconfirmed.

        Reuses ``_resolve_unlink_repo_target`` (above) for the project/repo
        lookup — the SAME extraction + lookup the #1190 confirm gate
        consults before arming. The actual unlink call
        (``unlink_from_project``) is UNCHANGED from the legacy branch: its
        own SELECT-then-DELETE is still the sole "is this linked" check at
        execute time (no new query here beyond what the legacy UNLINK
        branch always ran).

        session_id is accepted (and unused) for signature parity with the
        rail's dispatch convention, same shape _handle_list_repos/
        _handle_link_repo use.
        """
        from services.database.repositories import RepositoryRepository
        from services.database.session_factory import AsyncSessionFactory

        resolution = await self._resolve_unlink_repo_target(intent, user_id)
        if not resolution["ok"]:
            return resolution["result"]

        repo = resolution["repo"]
        project = resolution["project"]
        repo_name = resolution["repo_name"]

        async with AsyncSessionFactory.session_scope() as session:
            repo_repo = RepositoryRepository(session)
            removed = await repo_repo.unlink_from_project(repo.id, project.id)

        if not removed:
            return {
                "message": (
                    f"{markdown_literal(repo_name)} wasn't linked to {markdown_literal(project.name)}. Nothing to remove."
                ),
                "intent": {
                    "category": IntentCategoryEnum.PORTFOLIO.value,
                    "action": "unlink_repo",
                    "confidence": 1.0,
                    "context": {"status": "not_linked"},
                },
                "requires_clarification": False,
            }

        return {
            "message": (
                f"Done! I've unlinked {markdown_literal(repo_name)} from {markdown_literal(project.name)}."
            ),
            "intent": {
                "category": IntentCategoryEnum.PORTFOLIO.value,
                "action": "unlink_repo",
                "confidence": 1.0,
                "context": {
                    "repo_name": repo_name,
                    "project_name": project.name,
                },
            },
            "requires_clarification": False,
        }

    @staticmethod
    def _clean_trailing_words(name: str) -> str:
        """Remove common trailing filler words from extracted names."""
        if not name:
            return name
        trailing_words = [
            "please",
            "now",
            "thanks",
            "thank you",
            "asap",
            "for me",
            "right now",
            "immediately",
            "today",
        ]
        cleaned = name.strip()
        for word in trailing_words:
            if cleaned.lower().endswith(f" {word}"):
                cleaned = cleaned[: -(len(word) + 1)].strip()
        return cleaned

    async def _handle_conversation_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """
        Handle CONVERSATION category intents (Tier 1 bypass).

        Issue #286: Moved to canonical section for architectural consistency.
        CONVERSATION is a canonical category like IDENTITY, TEMPORAL, etc.

        Phase 3D: Conversation handling without full orchestration.
        """
        # Initialize conversation handler (#1759: the session_manager parameter
        # was deleted with the dead clarify-carrier machinery)
        conversation_handler = ConversationHandler()

        # Get conversation response
        # Issue #849: Thread user_id for user-scoped calendar auth
        result = await conversation_handler.respond(intent, session_id, user_id=user_id)

        # Return in canonical format (Dict).
        # #1754: the requires_clarification/clarification_type passthrough was
        # deleted — ConversationHandler.respond has never returned those keys
        # (constant False/None vestige of the pre-#1759 clarify carrier). The
        # sole envelope reader (intent_service.py, canonical_result.get(
        # "requires_clarification", False)) defaults identically on absence;
        # nothing reads clarification_type from canonical result dicts.
        canonical = {
            "message": result["message"],
            "intent": result["intent"],
            "workflow_id": result.get("workflow_id"),
        }
        # #1688: the cold-greeting interview's #846 carrier rides through to
        # the intent_service canonical seam, which owns the offer store.
        if result.get("ftux_interview_offer"):
            canonical["ftux_interview_offer"] = result["ftux_interview_offer"]
        return canonical

    # Issue #1030 R4: human-readable phrases per provenance key. Used by
    # _handle_provenance_query to convert structured provenance dict into
    # colleague-prose citation (PM Q2 disposition (b)).
    _PROVENANCE_PHRASES = {
        "calendar": "your Google Calendar (your scheduled meetings + free blocks at the time)",
        "pending_todos": "your open to-dos from the to-do manager",
        "completed_todos": "your recently-completed to-dos",
        "blocked_items": "the GitHub issues you have labeled `status:blocked`",
        "active_milestones": "the open milestones on your tracked GitHub repos",
        "recent_activity": "the cross-source activity feed (GitHub + calendar + Slack, merged)",
        "user_projects": "the projects in your user profile",
        "organization": "your organization profile",
        "recent_topics": "the recent topics from our conversation",
        "session_turn_count": "how many turns we've taken this session",
        "priorities": "your stated priorities + GitHub high-priority items",
        "urgent_items": "the high-priority GitHub items at the time",
        "user_priorities": "your stated priorities from your profile",
        "conversation_history_summary": "our conversation history",
        "persistent_memory": "what I remember about our prior conversations",
        "capabilities": "what I know I can do (workflow + plugin registries)",
        "integrations": "your active integrations (plugin registry)",
        "trust_profile": "your trust profile + stage",
        "insights": "the composted insights I've drawn from our work together",
        "reminders": "your due reminders",
        "projects": "your tracked projects",
    }

    async def _handle_provenance_query(
        self, intent: Intent, session_id: str, user_id: Optional[str] = None
    ) -> Dict:
        """Issue #1030 R4: handle 'why did you suggest that?' queries.

        Looks up the most recent assistant turn's provenance in the
        ConversationContext sidecar. Formats a colleague-prose citation per
        PM Q2 disposition (b): natural language, five-pillar voice, not terse.

        Honest empty-state: if no prior turn has provenance (out-of-window,
        first turn of session, or floor route without context), respond
        plainly that we don't have a record. Never fabricate.
        """
        try:
            from services.intent_service.conversation_context import get_or_create_context

            conv_ctx = get_or_create_context(session_id, user_id=user_id)
            prov = conv_ctx.get_last_turn_provenance()
            fallback_source = "sidecar"

            # Issue #1030 R4 Step 11: cross-session GUARANTEED (PM Q1).
            # When in-memory sidecar misses (turn aged out of 30-min/10-turn
            # window, or process restarted), fall back to ConversationRepository
            # which queries turn_metadata['provenance'] from ConversationTurnDB.
            if not prov:
                try:
                    from services.database.repositories import ConversationRepository
                    from services.database.session_factory import AsyncSessionFactory

                    async with AsyncSessionFactory.session_scope() as db_session:
                        repo = ConversationRepository(db_session)
                        prov = await repo.get_most_recent_turn_provenance(session_id)
                    if prov:
                        fallback_source = "db"
                        logger.info(
                            "provenance_query_db_fallback_hit",
                            session_id=session_id,
                            user_id=user_id,
                        )
                except Exception as db_err:
                    logger.warning(
                        "provenance_db_fallback_error",
                        session_id=session_id,
                        error=str(db_err),
                    )

            if not prov:
                # Honest no-record response
                message = (
                    "I don't have a clear record of what I was drawing on for that — "
                    "either it's been long enough that the context aged out, or I "
                    "didn't have specific facts in hand when I said it. If you can "
                    "point me at what you're asking about ('the meeting?' / "
                    "'the priority?'), I can try to reconstruct from what I know now."
                )
                logger.info(
                    "provenance_query_no_record",
                    session_id=session_id,
                    user_id=user_id,
                )
                return {
                    "message": message,
                    "intent": {
                        "category": IntentCategoryEnum.PROVENANCE.value,
                        "action": "explain_suggestion",
                        "confidence": intent.confidence,
                        "context": intent.context or {},
                    },
                    "requires_clarification": False,
                    "provenance_hit": False,  # Telemetry per Step 10
                    "keys_cited": 0,
                }

            # Format colleague-prose citation
            phrases = []
            for key in prov.keys():
                if key in _PROVENANCE_INSTRUMENTATION_KEYS:
                    # #2042 (Arch 2026-10-29): measurement records ride the same
                    # provenance dict but are not sources; never cite them.
                    continue
                phrase = self._PROVENANCE_PHRASES.get(key)
                if phrase:
                    phrases.append(phrase)
                else:
                    # Unknown key — name it plainly rather than skip
                    phrases.append(f"{key.replace('_', ' ')}")

            # Special-case push_insight (added in Step 8)
            push_phrase = None
            if "push_insight" in prov:
                push_phrase = "an insight I composted from our prior work that seemed relevant"

            if push_phrase and push_phrase not in phrases:
                # push_insight is already in PROVENANCE_PHRASES? add only if missing
                pass  # already added via map lookup

            if not phrases:
                message = (
                    "I had context available when I composed that, but I'm not "
                    "able to name the specific sources right now. If you can be "
                    "more specific about what you're asking about, I can try to "
                    "track it down."
                )
            elif len(phrases) == 1:
                message = (
                    f"When I said that, I was drawing on {phrases[0]}. "
                    "Let me know if you want me to walk through it more concretely."
                )
            elif len(phrases) == 2:
                message = (
                    f"When I said that, I was drawing on {phrases[0]} and "
                    f"{phrases[1]}. Happy to walk through either more concretely."
                )
            else:
                # Use Oxford comma for 3+
                lead = ", ".join(phrases[:-1])
                message = (
                    f"When I said that, I was drawing on {lead}, and "
                    f"{phrases[-1]}. Happy to walk through any of those more concretely."
                )

            logger.info(
                "provenance_query_hit",
                session_id=session_id,
                user_id=user_id,
                provenance_hit=True,
                keys_cited=len(phrases),
                provenance_keys=list(prov.keys()),
                fallback_source=fallback_source,  # "sidecar" or "db"
            )
            return {
                "message": message,
                "intent": {
                    "category": IntentCategoryEnum.PROVENANCE.value,
                    "action": "explain_suggestion",
                    "confidence": intent.confidence,
                    "context": intent.context or {},
                },
                "requires_clarification": False,
                "provenance_hit": True,  # Telemetry per Step 10
                "keys_cited": len(phrases),
                "fallback_source": fallback_source,  # Step 11 telemetry
            }
        except Exception as e:
            logger.error(
                "provenance_query_error",
                error=str(e),
                session_id=session_id,
                user_id=user_id,
            )
            return {
                "message": (
                    "I ran into a snag retrieving what I was drawing on for that. "
                    "Could you ask again, or be more specific about which part?"
                ),
                "intent": {
                    "category": IntentCategoryEnum.PROVENANCE.value,
                    "action": "explain_suggestion",
                    "confidence": intent.confidence,
                    "context": intent.context or {},
                },
                "requires_clarification": False,
                "provenance_hit": False,
                "keys_cited": 0,
                "error": str(e),
            }


# Global instance
_canonical_handlers = None


# Issue 2526 (CXO, 2026-12-05, verbatim). A statement: no question mark, nothing armed.
# ``{repo}`` is the owner/name exactly as the person typed it; the square brackets match
# the status reply's hint ("link [owner/repo] to Launch").
LINK_REPO_NEEDS_PROJECT_LINE = (
    'To link {repo}, I also need the project. Say: "link {repo} to [project name]".'
)


def resolve_link_repo_request(message: str) -> Tuple[Optional[str], Optional[str]]:
    """link_repo's parse: ``(owner/name as typed, project name)``, either None.

    #2308: lifted unchanged out of ``CanonicalHandlers._handle_link_repo`` (#862's
    LINK branch) so the held write ask (``write_confirm_words.link_repo_write_ask``,
    ``link_repo_ask``) reads the SAME parse the handler writes from: the owner/name
    from the message as typed, the project name by the two link patterns (case
    ignored in the match, the name returned as typed since issue 2526), trailing
    filler words dropped. Moved, not copied; same file,
    so TestBinderFileRatchet's per-file count is unchanged.
    """
    import re

    original_message = message or ""

    repo_name = None
    repo_match = re.search(r"([\w.-]+/[\w.-]+)", original_message)
    if repo_match:
        repo_name = repo_match.group(1)

    project_name = None
    link_patterns = [
        r"\b(?:link|connect|add)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?\s+)?(?:[\w.-]+/[\w.-]+)\s+to\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
        r"\b(?:link|connect|add)\s+(?:(?:my|the|a)\s+)?(?:repo(?:sitory)?)\s+to\s+(?:(?:my|the)\s+)?(?:project\s+)?(.+)",
    ]
    for pattern in link_patterns:
        # Issue 2526 (Arch, 2026-12-05; CXO's 2520 rule: a reply quotes the person's own
        # word): the patterns carry IGNORECASE, so they run on the message as typed and
        # the captured name keeps its case ("I couldn't find a project called 'Harbor'",
        # not 'harbor'). The project lookup is case-insensitive, so what resolves is
        # unchanged. The same two patterns; nothing new is matched.
        match = re.search(pattern, original_message.strip(), re.IGNORECASE)
        if match:
            project_name = CanonicalHandlers._clean_trailing_words(match.group(1).strip())
            break
    return repo_name, project_name


def get_canonical_handlers() -> CanonicalHandlers:
    """Get singleton CanonicalHandlers instance"""
    global _canonical_handlers
    if _canonical_handlers is None:
        _canonical_handlers = CanonicalHandlers()
    return _canonical_handlers
