"""Calendar handlers for chat (issue 2580, step 2).

Moved out of ``services/intent/intent_service.py`` without a change to any body: each function here
was an ``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from services.domain.models import Intent
from services.intent.intent_service import (
    CALENDAR_READ_FAILED_LINES,
    IntentProcessingResult,
)
from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed
from services.intent_service.reminder_copy import markdown_literal

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


def calendar_read_failed_line(error_class: Optional[str]) -> str:
    return CALENDAR_READ_FAILED_LINES.get(
        error_class or "error", CALENDAR_READ_FAILED_LINES["error"]
    )


async def handle_meeting_time_query(
    svc: "IntentService", intent: Intent, workflow_id: str, user_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "How much time in meetings?" query.

    Issue #518: Canonical Query #34 - Calendar Cluster
    Issue #586: Added user_id for timezone-aware queries
    Issue #588: Added support for tomorrow/this week/next week via temporal parsing
    Returns total meeting duration for the requested date range.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        user_id: Optional user ID for timezone-aware queries

    Returns:
        IntentProcessingResult with meeting time summary or graceful fallback
    """
    svc.logger.info(f"Processing meeting time query: {intent.action}")

    try:
        # Use CalendarIntegrationRouter (CORE-QUERY-1 pattern)
        from services.integrations.calendar.calendar_integration_router import (
            CalendarIntegrationRouter,
        )

        # Issue #588: Parse temporal modifiers (today, tomorrow, this week, etc.)
        from services.intent_service.temporal_utils import parse_relative_date

        # Initialize router with user_id for timezone awareness (Issue #586)
        calendar_router = CalendarIntegrationRouter(user_id=user_id)

        # Check if calendar is configured by attempting authentication
        is_configured = await calendar_router.authenticate()

        if not is_configured:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    # #2155 (CXO 10-24 14:24): no tail promising meeting-time analysis;
                    # the connect offer is the line's own.
                    "Google Calendar isn't connected yet, so I can't see your meetings. "
                    'Ask me "how do I connect Google Calendar?" and I\'ll walk you through it.'
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Issue #588: Parse date range from original message
        # Note: original_message may be in intent.original_message OR intent.context["original_message"]
        original_message = intent.original_message or intent.context.get("original_message", "")

        # #2091 (CXO, 2026-10-19): a day the parser cannot read ("Thursday",
        # "October 23") must refuse, never fall back to today's answer. The
        # full fix resolves the router's ``when`` argument in code (Arch).
        from services.intent_service.temporal_utils import (
            UNRESOLVED_DAY_REFUSAL,
            unresolved_day_reference,
        )

        unresolved = unresolved_day_reference(original_message)
        if unresolved:
            svc.logger.info("calendar_day_unresolved", word=unresolved)
            return IntentProcessingResult(
                success=True,
                message=UNRESOLVED_DAY_REFUSAL,
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "unresolved_day_reference": unresolved,
                },
                workflow_id=workflow_id,
                requires_clarification=True,
                implemented=False,
            )

        start_date, end_date, date_label = parse_relative_date(original_message)

        # Get events for the requested date range
        events = await calendar_router.get_events_in_range(start_date, end_date)

        # #2092: an empty list from a FAILED read is not "no meetings".
        if not events and getattr(calendar_router, "last_read_error", None):
            return IntentProcessingResult(
                success=True,
                message=calendar_read_failed_line(calendar_router.last_read_error),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "calendar_read_error": calendar_router.last_read_error,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,
            )

        # Filter to meetings only (exclude all-day events)
        meetings = [e for e in events if not e.get("is_all_day", False)]

        # Issue #588: Use date_label in response (today, tomorrow, this week, etc.)
        date_label_title = date_label.title()  # "today" -> "Today"

        if not meetings:
            message = f"You have no meetings scheduled for {date_label}."
            total_minutes = 0
            meeting_count = 0
        else:
            # Calculate total meeting time
            total_minutes = sum(e.get("duration_minutes", 0) for e in meetings)
            meeting_count = len(meetings)

            # Format time summary
            hours = total_minutes // 60
            minutes = total_minutes % 60

            if hours > 0 and minutes > 0:
                time_str = f"{hours} hour{'s' if hours != 1 else ''} {minutes} minute{'s' if minutes != 1 else ''}"
            elif hours > 0:
                time_str = f"{hours} hour{'s' if hours != 1 else ''}"
            else:
                time_str = f"{minutes} minute{'s' if minutes != 1 else ''}"

            message = f"**Meeting Time {date_label_title}**: {time_str} across {meeting_count} meeting{'s' if meeting_count != 1 else ''}\n\n"

            # Add meeting list
            message += "Meetings:\n"
            for meeting in meetings:
                summary = meeting.get("summary", "Untitled")
                duration = meeting.get("duration_minutes", 0)
                message += f"- {markdown_literal(summary)} ({duration} min)\n"

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "total_minutes": total_minutes,
                "meeting_count": meeting_count,
                "meetings": meetings,
            },
            # Issue #588: Direct response - no workflow polling needed
            workflow_id=None,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Calendar meeting time query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="looking up meeting times",
            error_type="CalendarMeetingTimeQueryError",
        )


async def handle_recurring_meetings_query(
    svc: "IntentService", intent: Intent, workflow_id: str, user_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "Review my recurring meetings" query.

    Issue #518: Canonical Query #35 - Calendar Cluster
    Issue #586: Added user_id for timezone-aware queries
    Returns list of recurring meetings with frequency and time commitment.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        user_id: Optional user ID for timezone-aware queries

    Returns:
        IntentProcessingResult with recurring meetings or graceful fallback
    """
    svc.logger.info(f"Processing recurring meetings query: {intent.action}")

    try:
        # Use CalendarIntegrationRouter (CORE-QUERY-1 pattern)
        from services.integrations.calendar.calendar_integration_router import (
            CalendarIntegrationRouter,
        )

        # Initialize router with user_id for timezone awareness (Issue #586)
        calendar_router = CalendarIntegrationRouter(user_id=user_id)

        # Check if calendar is configured by attempting authentication
        is_configured = await calendar_router.authenticate()

        if not is_configured:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    "Google Calendar isn't connected yet, so I can't see your recurring meetings. "
                    'Ask me "how do I connect Google Calendar?" and I\'ll walk you through it — '
                    "once it's connected I can review what's recurring and how often."
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Get recurring meetings via router (Issue #518 fix - CORE-QUERY-1 pattern)
        recurring_meetings = await calendar_router.get_recurring_events(days_ahead=30)

        # #2151 CAL-SWALLOW: an empty list from a read that failed is not "none".
        if not recurring_meetings and getattr(calendar_router, "last_read_error", None):
            return IntentProcessingResult(
                success=False,
                message=calendar_read_failed_line(calendar_router.last_read_error),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "calendar_read_error": calendar_router.last_read_error,
                },
                workflow_id=workflow_id,
            )

        if not recurring_meetings:
            # #1096 (Pattern-073): the calendar API returned no events;
            # we can only attest to "none found in the queried window".
            message = (
                "I didn't find any recurring meetings in the calendar "
                "events I checked for the next 30 days."
            )
        else:
            message = f"**Recurring Meetings** ({len(recurring_meetings)} found):\n\n"

            for meeting in recurring_meetings:
                summary = meeting["summary"]
                frequency = meeting["frequency"]
                duration = meeting["duration_minutes"]
                message += f"- {markdown_literal(summary)}\n"
                message += f"  Frequency: {frequency}\n"
                if duration > 0:
                    message += f"  Duration: {duration} min per occurrence\n"
                message += "\n"

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "recurring_count": len(recurring_meetings),
                "meetings": recurring_meetings,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Calendar recurring meetings query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="checking recurring meetings",
            error_type="CalendarRecurringMeetingsQueryError",
        )


async def handle_week_calendar_query(
    svc: "IntentService", intent: Intent, workflow_id: str, user_id: Optional[str] = None
) -> IntentProcessingResult:
    """
    Handle "What's my week look like?" query.

    Issue #518: Canonical Query #61 - Calendar Cluster
    Issue #586: Added user_id for timezone-aware queries
    Returns calendar view for the current week (next 7 days).

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        user_id: Optional user ID for timezone-aware queries

    Returns:
        IntentProcessingResult with week calendar view or graceful fallback
    """
    svc.logger.info(f"Processing week calendar query: {intent.action}")

    try:
        # Use CalendarIntegrationRouter (CORE-QUERY-1 pattern)
        from services.integrations.calendar.calendar_integration_router import (
            CalendarIntegrationRouter,
        )

        # Initialize router with user_id for timezone awareness (Issue #586)
        calendar_router = CalendarIntegrationRouter(user_id=user_id)

        # Check if calendar is configured by attempting authentication
        is_configured = await calendar_router.authenticate()

        if not is_configured:
            return IntentProcessingResult(
                success=False,  # #2280: not connected, so not performed
                message=(
                    "Google Calendar isn't connected yet, so I can't show your week. "
                    'Ask me "how do I connect Google Calendar?" and I\'ll walk you through it — '
                    "once it's connected I can lay out what's on your schedule."
                ),
                intent_data={
                    NOT_PERFORMED_KEY: NotPerformed.NOT_CONNECTED,  # #2280
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,  # Graceful degradation
            )

        # Get events for the next 7 days via router (Issue #518 fix - CORE-QUERY-1 pattern)
        from datetime import datetime, timedelta, timezone

        now = datetime.now(timezone.utc)
        end_date = now + timedelta(days=7)
        events = await calendar_router.get_events_in_range(now, end_date)

        # #2092: an empty list from a FAILED read is not "no events this week".
        if not events and getattr(calendar_router, "last_read_error", None):
            return IntentProcessingResult(
                success=True,
                message=calendar_read_failed_line(calendar_router.last_read_error),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                    "calendar_read_error": calendar_router.last_read_error,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
                implemented=False,
            )

        # Process and group events by day
        events_by_day = {}
        for event in events:
            # Get date (not time) from start_time
            start_time = datetime.fromisoformat(event["start_time"])
            date_key = start_time.strftime("%Y-%m-%d")
            day_name = start_time.strftime("%A, %B %d")

            if date_key not in events_by_day:
                events_by_day[date_key] = {"day_name": day_name, "events": []}

            events_by_day[date_key]["events"].append(event)

        # Format response
        if not events_by_day:
            # #1096 (Pattern-073): the calendar API returned zero events;
            # avoid asserting a stronger claim than the data verified.
            message = (
                "I didn't find any events in the calendar for the next "
                "7 days. (If this seems wrong, check that calendar "
                "permissions cover the expected scope.)"
            )
        else:
            message = "**Your Week Ahead**:\n\n"

            # Sort by date
            sorted_days = sorted(events_by_day.items())

            for date_key, day_data in sorted_days:
                day_name = day_data["day_name"]
                day_events = day_data["events"]
                meeting_count = len([e for e in day_events if not e.get("is_all_day", False)])
                total_time = sum(
                    e.get("duration_minutes", 0)
                    for e in day_events
                    if not e.get("is_all_day", False)
                )

                message += f"**{day_name}** ({meeting_count} meeting{'s' if meeting_count != 1 else ''}, {total_time} min)\n"  # #2129

                for event in day_events:
                    summary = event.get("summary", "Untitled")
                    if event.get("is_all_day"):
                        message += f"  - {markdown_literal(summary)} (All day)\n"
                    else:
                        # Format time
                        start_time = datetime.fromisoformat(event["start_time"])
                        time_str = start_time.strftime("%I:%M %p")
                        duration = event.get("duration_minutes", 0)
                        message += f"  - {time_str}: {markdown_literal(summary)} ({duration} min)\n"

                message += "\n"

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "days_count": len(events_by_day),
                "events_by_day": events_by_day,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Calendar week query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="pulling up your week's calendar",
            error_type="CalendarWeekQueryError",
        )
