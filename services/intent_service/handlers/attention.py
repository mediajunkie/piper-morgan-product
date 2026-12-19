"""Attention handler for chat (issue 2580, step 3): "what needs my attention?".

Arch's sorting note (issue comment 7841696996), group B: the attention handler and the helper only
it reads. Moved out of ``services/intent/intent_service.py`` without a change to any body:
``handle_attention_query`` was an ``IntentService`` method, and the method is now a one-line
delegator that passes itself as ``svc``; the handler reads from ``svc`` only what the method read
from ``self``. ``_overdue_age_label`` was a module-level function of the chat module and moved
whole.

For a test: the names imported below are bound here at import. To replace one for this handler,
patch it on this module (``services.intent_service.handlers.attention``), not on the chat module
(Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import and_, select

from services.database.session_factory import AsyncSessionFactory
from services.domain.models import Intent
from services.intent.intent_service import (
    FOCUS_GITHUB_NEEDS_RECONNECTING_LEAD,
    IntentProcessingResult,
)
from services.intent_service.chat_helpers import _principal_from_intent

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


def _overdue_age_label(days: int) -> str:
    """#2001 (CXO, alpha 6e48d9ebb2 2026-10-13): the overdue age in words —
    "1 day overdue", otherwise "N days overdue" — one source for BOTH the
    Today: list line and the attention item's detail, which had disagreed
    ("(1 days overdue)" in the list, "1 day overdue" in the floor prose)."""
    return f"{days} day overdue" if days == 1 else f"{days} days overdue"


async def handle_attention_query(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    session_id: str,
    user_id: Optional[str] = None,
) -> IntentProcessingResult:
    """
    Handle "What needs my attention?" query.

    Issue #521: Canonical Query #30 - Contextual Intelligence
    Aggregates attention items from:
    - High-priority todos
    - Overdue items
    - Calendar urgency (upcoming meetings)
    - Stale projects

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        session_id: User session ID

    Returns:
        IntentProcessingResult with prioritized attention list
    """
    svc.logger.info(f"Processing attention query: {intent.action}")

    try:
        from datetime import datetime, timedelta, timezone

        from services.repositories.todo_repository import TodoRepository

        now = datetime.now(timezone.utc)
        attention_items = []

        # #1985 (alpha c613beabf5, 2026-10-12): both todo reads below
        # filtered by owner_id == SESSION_id while todos are WRITTEN with
        # owner_id = user_id — the #1395 principal-confusion class
        # (ADR-071 D5) left behind when the completion-stats read was
        # fixed. Structurally empty for every real user, so the handler's
        # fallback copy said "nothing urgent" over an overdue todo (a false
        # all-clear, m-44). The principal comes from the sanctioned
        # accessor; the #849-threaded user_id is the second source;
        # session_id stays only as the legacy fallback for principal-less
        # internal calls.
        _owner_id = _principal_from_intent(intent) or user_id or session_id
        todo_reads_failed = False  # #1069: a failed read is never an empty list

        # 1. High-priority todos
        high_priority_todos = []
        try:
            async with AsyncSessionFactory.session_scope() as session:
                todo_repo = TodoRepository(session)
                from services.database.models import TodoDB
                from services.repositories.todo_repository import PRIORITY_RANK

                result = await session.execute(
                    select(TodoDB)
                    .where(
                        and_(
                            TodoDB.owner_id == _owner_id,
                            TodoDB.completed == False,
                            TodoDB.priority.in_(["urgent", "high"]),
                        )
                    )
                    .order_by(PRIORITY_RANK.asc())  # #2293
                    .limit(10)
                )
                todos = result.scalars().all()

                for todo in todos:
                    high_priority_todos.append(
                        {
                            "type": "high_priority_todo",
                            "text": todo.text,
                            "priority": todo.priority,
                            "urgency": "urgent" if todo.priority == "urgent" else "high",
                        }
                    )
                    attention_items.append(
                        {
                            "category": "Priority",
                            "item": todo.text,
                            "urgency": "urgent" if todo.priority == "urgent" else "high",
                            "icon": "🔴" if todo.priority == "urgent" else "🟠",
                        }
                    )
        except Exception as priority_error:
            todo_reads_failed = True
            svc.logger.warning(f"Failed to fetch priority todos: {priority_error}")

        # 1b. Due today (#1985 (b), CXO's reply-shape ruling 2026-10-12):
        # "show today's tasks" lists what is due TODAY first, then what is
        # overdue. The day boundary is the user's clock (#1876 preference,
        # #1572 fallback), never the server's — a todo due at 4pm Pacific
        # is "today" at 1pm Pacific even though UTC has moved on.
        due_today_todos = []
        # #1996: ONE day boundary, on the user's clock, shared by the
        # due-today read, the overdue read and the overdue age. Local
        # MIDNIGHT — not `now` — splits "due today" from "overdue", so an
        # item due earlier today is still today's (never "0 days
        # overdue"), and the age is counted in calendar days, which
        # changes at local midnight rather than whenever 24 more hours
        # happen to elapse mid-conversation (alpha 651756d520: 4 → 5 days
        # within minutes).
        _local_now = now
        try:
            from zoneinfo import ZoneInfo

            from services.utils.datetime_utils import user_timezone_name

            _tz_name = await user_timezone_name(_owner_id)
            _local_now = now.astimezone(ZoneInfo(_tz_name))
        except (
            Exception
        ):  # silent-ok: an unusable or unknown zone degrades to UTC, never a dead turn
            _local_now = now
        _local_day_start = _local_now.replace(hour=0, minute=0, second=0, microsecond=0)
        _day_start = _local_day_start.astimezone(timezone.utc)
        _day_end = (_local_day_start + timedelta(days=1)).astimezone(timezone.utc)
        try:
            async with AsyncSessionFactory.session_scope() as session:
                from services.database.models import TodoDB

                result = await session.execute(
                    select(TodoDB)
                    .where(
                        and_(
                            TodoDB.owner_id == _owner_id,
                            TodoDB.completed == False,
                            TodoDB.due_date.isnot(None),
                            TodoDB.due_date >= _day_start,
                            TodoDB.due_date < _day_end,
                        )
                    )
                    .order_by(TodoDB.due_date.asc())
                    .limit(10)
                )
                for todo in result.scalars().all():
                    due_today_todos.append(
                        {
                            "type": "due_today_todo",
                            "text": todo.text,
                            "due_date": todo.due_date.isoformat() if todo.due_date else None,
                            # #1999 (CXO): an item whose time has passed
                            # today is still today's, said in words.
                            "past_due": bool(
                                todo.due_date
                                and (
                                    todo.due_date
                                    if todo.due_date.tzinfo
                                    else todo.due_date.replace(tzinfo=timezone.utc)
                                )
                                < now
                            ),
                        }
                    )
        except Exception as due_today_error:  # silent-ok: not silent — todo_reads_failed turns the reply into "couldn't check your todos", never an empty list (#1069)
            todo_reads_failed = True
            svc.logger.warning(f"Failed to fetch due-today todos: {due_today_error}")

        # 2. Overdue todos
        overdue_todos = []
        try:
            async with AsyncSessionFactory.session_scope() as session:
                from services.database.models import TodoDB

                result = await session.execute(
                    select(TodoDB)
                    .where(
                        and_(
                            TodoDB.owner_id == _owner_id,
                            TodoDB.completed == False,
                            TodoDB.due_date.isnot(None),
                            TodoDB.due_date < _day_start,
                        )
                    )
                    .order_by(TodoDB.due_date.asc())
                    .limit(10)
                )
                todos = result.scalars().all()

                for todo in todos:
                    # #1996: calendar days on the user's clock, never
                    # elapsed 24-hour periods.
                    days_overdue = 0
                    if todo.due_date:
                        _due = todo.due_date
                        if _due.tzinfo is None:
                            _due = _due.replace(tzinfo=timezone.utc)
                        days_overdue = (
                            _local_now.date() - _due.astimezone(_local_now.tzinfo).date()
                        ).days
                    overdue_todos.append(
                        {
                            "type": "overdue_todo",
                            "text": todo.text,
                            "due_date": todo.due_date.isoformat() if todo.due_date else None,
                            "days_overdue": days_overdue,
                        }
                    )
                    attention_items.append(
                        {
                            "category": "Overdue",
                            "item": todo.text,
                            "urgency": "urgent" if days_overdue > 7 else "high",
                            "icon": "⏰",
                            "detail": _overdue_age_label(days_overdue),  # #2001
                        }
                    )
        except Exception as overdue_error:
            todo_reads_failed = True
            svc.logger.warning(f"Failed to fetch overdue todos: {overdue_error}")

        # 3. Calendar urgency (upcoming meetings in next 2 hours)
        # Issue #518 fix - Use CalendarIntegrationRouter (CORE-QUERY-1 pattern)
        upcoming_meetings = []
        calendar_unchecked: Optional[str] = None  # #2151: "failed" | "not_connected"
        try:
            from services.integrations.calendar.calendar_integration_router import (
                CalendarIntegrationRouter,
            )

            # Issue #849: Thread user_id for user-scoped calendar auth
            calendar_router = CalendarIntegrationRouter(user_id=user_id)
            is_configured = await calendar_router.authenticate()

            if not is_configured:
                calendar_unchecked = "not_connected"  # #2151: not checked, not empty
            if is_configured:
                events = await calendar_router.get_todays_events()
                if not events and getattr(calendar_router, "last_read_error", None):
                    calendar_unchecked = "failed"  # #2151 CAL-SWALLOW (the #2092 signal)
                two_hours_from_now = now + timedelta(hours=2)

                for event in events:
                    if not event.get("is_all_day", False):
                        start_time_str = event.get("start_time")
                        if start_time_str:
                            try:
                                start_time = datetime.fromisoformat(
                                    start_time_str.replace("Z", "+00:00")
                                )
                                if now <= start_time <= two_hours_from_now:
                                    minutes_until = int((start_time - now).total_seconds() / 60)
                                    upcoming_meetings.append(
                                        {
                                            "type": "upcoming_meeting",
                                            "summary": event.get("summary", "Untitled"),
                                            "start_time": start_time_str,
                                            "minutes_until": minutes_until,
                                        }
                                    )
                                    attention_items.append(
                                        {
                                            "category": "Upcoming",
                                            "item": event.get("summary", "Untitled"),
                                            "urgency": "medium",
                                            "icon": "📅",
                                            "detail": f"in {minutes_until} min",
                                        }
                                    )
                            except Exception as parse_error:
                                svc.logger.warning(f"Failed to parse event time: {parse_error}")
        except Exception as calendar_error:
            svc.logger.warning(f"Calendar urgency check unavailable: {calendar_error}")
            calendar_unchecked = "failed"

        # 4. Stale projects (no activity in 7+ days)
        stale_projects = []
        stale_read_failed = False
        try:
            async with AsyncSessionFactory.session_scope() as session:
                from services.database.models import ProjectDB

                week_ago = now - timedelta(days=7)
                result = await session.execute(
                    select(ProjectDB)
                    .where(
                        and_(
                            ProjectDB.owner_id == _owner_id,
                            ProjectDB.is_archived == False,
                            ProjectDB.updated_at < week_ago,
                        )
                    )
                    .order_by(ProjectDB.updated_at.asc())
                    .limit(5)
                )
                projects = result.scalars().all()

                for project in projects:
                    days_stale = (now - project.updated_at).days if project.updated_at else 0
                    stale_projects.append(
                        {
                            "type": "stale_project",
                            "name": project.name,
                            "last_updated": (
                                project.updated_at.isoformat() if project.updated_at else None
                            ),
                            "days_stale": days_stale,
                        }
                    )
                    attention_items.append(
                        {
                            "category": "Stale",
                            "item": project.name,
                            "urgency": "low",
                            "icon": "💤",
                            "detail": f"{days_stale} days inactive",
                        }
                    )
        except Exception as stale_error:
            svc.logger.warning(f"Failed to fetch stale projects: {stale_error}")
            stale_read_failed = True

        # Format response — #1985 (b), CXO's ruling 2026-10-12: the todo
        # list LEADS the reply under a plain "Today:" opening (due today
        # first, then overdue, each marked); the exact empty line when
        # both are empty; the other signals (flagged, meetings, stale
        # projects) FOLLOW the list and never lead it. Never "nothing
        # urgent" over a non-empty list — that line was a false all-clear
        # when the todo reads were session-scoped (#1985), and is gone.
        listed_texts = {d["text"] for d in due_today_todos} | {o["text"] for o in overdue_todos}
        lines: list[str] = ["**Today:**"]
        if not due_today_todos and not overdue_todos:
            if todo_reads_failed:
                # #1069 / m-44: a read that failed is not a verified-empty
                # list; say so instead of the exact empty line.
                lines.append("I couldn't check your todos just now — ask me again in a moment.")
            else:
                lines.append("Nothing due today and nothing overdue.")
        else:
            if due_today_todos:
                for due_item in due_today_todos:
                    _label = "due earlier today" if due_item.get("past_due") else "due today"
                    lines.append(f"📅 {due_item['text']} ({_label})")
            else:
                lines.append("Nothing due today.")
            for late_item in overdue_todos:
                lines.append(
                    f"⏰ {late_item['text']} ({_overdue_age_label(int(late_item.get('days_overdue') or 0))})"
                )  # #2001: "1 day", "N days"
        # Other signals follow the list. A flagged todo already listed
        # above is not repeated (CXO: an item appears once).
        following = [
            item
            for item in attention_items
            if not (item["category"] in ("Priority", "Overdue") and item["item"] in listed_texts)
            and item["category"] != "Overdue"
        ]
        if following:
            urgency_order = {"urgent": 0, "high": 1, "medium": 2, "low": 3}
            following = sorted(following, key=lambda x: urgency_order.get(x["urgency"], 4))
            current_category = None
            for item in following:
                if item["category"] != current_category:
                    current_category = item["category"]
                    lines.append(f"\n**{current_category}:**")
                detail_str = f" ({item['detail']})" if "detail" in item else ""
                lines.append(f"{item['icon']} {item['item']}{detail_str}")
        elif not due_today_todos and not overdue_todos and not todo_reads_failed:
            # #1069 source transparency keeps its place as the SECOND line:
            # name what was checked, never assert a positive state.
            # #2151 (CXO 10-23 19:12): name only the sources actually read; with
            # none read OK beyond the todos' own lines, no "Nothing from…" at all.
            checked = ["your flagged todos"]
            if calendar_unchecked is None:
                checked.append("upcoming meetings")
            if not stale_read_failed:
                checked.append("stale projects")
            if len(checked) == 3:
                lines.append(
                    "Nothing from your flagged todos, upcoming meetings or stale projects either."
                )
            else:
                lines.append("Nothing from " + " or ".join(checked) + " either.")
        # #2151: a source that couldn't be read is said, whatever else was found.
        # CXO 10-24 09:47 (Web read the DOM: the calendar line ran on after "Stale:"):
        # each source sentence is its own paragraph, last, after a blank line.
        source_lines: list[str] = []
        if calendar_unchecked == "failed":
            source_lines.append(
                "I couldn't check your calendar just now, so the list above doesn't "
                "include your meetings. Try again in a moment; if it keeps failing, tell us."
            )
        elif calendar_unchecked == "not_connected":
            # CXO: the same not-connected wording as the calendar handlers.
            source_lines.append(
                "Google Calendar isn't connected yet, so meetings aren't included. "
                'Ask me "how do I connect Google Calendar?" and I\'ll walk you through it.'
            )
        if stale_read_failed:
            source_lines.append(
                "I couldn't check your projects just now, so the list above doesn't "
                "include stale ones. Try again in a moment; if it keeps failing, tell us."
            )
        message = "\n\n".join(["\n".join(lines), *source_lines])
        # #2076 (CXO, ADR-080 / #2033: code adds the fact, never the
        # model): when GitHub needs reconnecting the reply OPENS by saying
        # so, then the reply above byte-for-byte. This path reads no GitHub
        # itself (todos, calendar, projects); CXO reads a focus reply as
        # built over GitHub-fed sources, so without the sentence a revoked
        # grant reads as "nothing to do".
        from services.integrations.integration_status_service import (
            github_needs_reconnecting,
        )

        if await github_needs_reconnecting(_principal_from_intent(intent) or user_id):
            message = f"{FOCUS_GITHUB_NEEDS_RECONNECTING_LEAD}\n\n{message}"

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "total_attention_items": len(attention_items),
                "due_today_todos": due_today_todos,
                "high_priority_todos": high_priority_todos,
                "overdue_todos": overdue_todos,
                "upcoming_meetings": upcoming_meetings,
                "stale_projects": stale_projects,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Attention query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="finding items that need attention",
            error_type="AttentionQueryError",
        )
