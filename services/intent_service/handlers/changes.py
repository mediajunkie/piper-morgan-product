"""What-changed handler for chat (issue 2580, step 3): "what changed since yesterday?".

Arch's sorting note (issue comment 7841696996), group B: the changes handler, its render helpers
and its time-window helpers. Moved out of ``services/intent/intent_service.py`` without a change to
any body. The handler and the window helpers were ``IntentService`` methods; each method is now a
one-line delegator that passes itself as ``svc``, and a function reads from ``svc`` only what the
method read from ``self``. The render helpers were module-level functions of the chat module and
moved whole. ``_parse_time_expression`` and ``_parse_hours`` followed later in step 3 (Arch's
ruling, mail 01MA5ZND6QD93J1ZBPZGVEADCC), with their regex binders and the binder ratchet's row;
the window helpers still call them through ``svc``, and each keeps a delegator on the class.

For a test: the names imported below are bound here at import. To replace one for these
functions, patch it on this module (``services.intent_service.handlers.changes``), not on the chat
module (Arch, 2026-12-14).
"""

from __future__ import annotations

import re
from datetime import timedelta, timezone
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional, Tuple

from sqlalchemy import and_, func, or_, select

from services.database.session_factory import AsyncSessionFactory
from services.domain.models import Intent
from services.intent.intent_service import (
    _CHANGES_ATTEMPT_LINES,
    CHANGES_ACTION_DONE_REPEATED,
    CHANGES_ACTIONS_HEADLINE,
    CHANGES_ACTIONS_MAX_NAMED,
    CHANGES_ACTIONS_READ_FAILED_BESIDE_ROWS,
    CHANGES_ACTIONS_SOURCE,
    CHANGES_AUDITED_CLAIM,
    CHANGES_FOUND_OPENER,
    CHANGES_FOUND_OPENER_ACTIONS_ONLY,
    CHANGES_FOUND_OPENER_ACTIONS_READ_FAILED,
    CHANGES_NOTHING_NEW,
    CHANGES_READ_FAILED_ALL,
    CHANGES_READ_FAILED_BESIDE_ROWS,
    CHANGES_SOME_FAILED_EMPTY_FAILED_ACTIONS,
    CHANGES_SOME_FAILED_EMPTY_FAILED_SOURCES,
    CHANGES_SOME_FAILED_EMPTY_FAILED_SOURCES_AND_ACTIONS,
    CHANGES_SOME_FAILED_EMPTY_OK,
    CHANGES_SOURCES,
    CHANGES_TRY_AGAIN,
    CHANGES_WINDOW_PAST_24_HOURS,
    CHANGES_WINDOW_SINCE_YESTERDAY,
    IntentProcessingResult,
)
from services.intent_service.chat_helpers import _principal_from_intent
from services.intent_service.reminder_copy import markdown_literal
from services.security.consequential_sites import (
    CONSEQUENTIAL_EVENT_TYPE,
    action_line,
    person_visible_site_keys,
)

# Issue 2852: the zone getter is read through the module at call time, never bound here.
from services.utils import datetime_utils
from services.utils.datetime_utils import now_in_zone

if TYPE_CHECKING:
    from datetime import datetime

    from services.intent.intent_service import IntentService


def _visible_actions_statement(owner_id: Any, since_time: Any) -> Any:
    """The changes query's read of the actions Piper took (#2258; Arch 2026-11-03 07:10).

    ``person_visible_action``'s parts run in SQL (event type consequential, ``action``
    in the registry's user-visible keys, no ``details.nested_in``) and the rows are
    grouped and counted there by (site, resource, status), most recent group first.
    No row limit: a limit applied before the filter let hidden rows (placeholders,
    logins) push an older visible action out of the window and undercount the
    headline (#2151's false empty at the extreme); grouping bounds the result by the
    distinct resources touched, so none is needed. ``person_visible_action`` stays the
    one definition; the key set is derived from it and pinned equal."""
    from services.database.models import AuditLog

    return (
        select(
            AuditLog.action,
            AuditLog.resource_id,
            AuditLog.status,
            func.count().label("n"),
            func.max(AuditLog.created_at).label("last_at"),
        )
        .where(
            and_(
                AuditLog.user_id == owner_id,
                AuditLog.created_at >= since_time,
                AuditLog.event_type == CONSEQUENTIAL_EVENT_TYPE,
                AuditLog.action.in_(sorted(person_visible_site_keys())),
                AuditLog.details["nested_in"].as_string().is_(None),
            )
        )
        .group_by(AuditLog.action, AuditLog.resource_id, AuditLog.status)
        .order_by(func.max(AuditLog.created_at).desc())
    )


def _audit_group_row(row: Any) -> Dict[str, Any]:
    """One grouped row of ``_visible_actions_statement`` as the changes query's dict."""
    resource = row.resource_id
    last_at = row.last_at
    return {
        "type": "audit",
        "action": row.action,
        "site": row.action,
        # #2258 (Arch 19:3x, #2151's rule): a failed or unconfirmed row never renders
        # as a change Piper made; status rides the row.
        "status": row.status,
        "resource_id": resource if isinstance(resource, str) else None,
        "count": int(row.n),
        "timestamp": last_at.isoformat() if hasattr(last_at, "isoformat") else str(last_at),
    }


def _grouped(pairs: Iterable[Tuple[str, int]]) -> Dict[str, int]:
    """Identical rendered lines, first seen first, with how many rows each stands for."""
    groups: Dict[str, int] = {}
    for line, n in pairs:
        groups[line] = groups.get(line, 0) + n
    return groups


def _render_changes_actions(audit_activity: List[Dict[str, Any]]) -> List[str]:
    """The "what changed" Actions block (#2258). Rows are the grouped, counted rows of
    ``_visible_actions_statement`` (every one an action Piper took), most recent first.

    Successes: CXO's headline with the row count, then up to
    ``CHANGES_ACTIONS_MAX_NAMED`` grouped lines ("Closed issue #38", "Replied in Slack,
    2 times"), the rest counted in one "and N more" line. Then one line per group of
    attempts that did not go through (#2151's rule: a failed or unconfirmed row never
    reads as done and never counts), failed before unconfirmed. Every line is the
    registry's phrase for the row's site with its resource filled in; the row's
    message is never read."""
    done_rows = [row for row in audit_activity if row.get("status") == "success"]
    lines: List[str] = []
    total = sum(row["count"] for row in done_rows)
    if total:
        groups = _grouped(
            (action_line(row["site"], row.get("resource_id"), done=True), row["count"])
            for row in done_rows
        )
        shown = list(groups.items())[:CHANGES_ACTIONS_MAX_NAMED]
        lines.append(CHANGES_ACTIONS_HEADLINE.format(count=total, s="" if total == 1 else "s"))
        for line, n in shown:
            text = line if n == 1 else CHANGES_ACTION_DONE_REPEATED.format(line=line, n=n)
            lines.append(f"  - {text}")
        rest = total - sum(n for _, n in shown)
        if rest > 0:
            lines.append(f"  - and {rest} more")
    for status, (once, repeated) in _CHANGES_ATTEMPT_LINES.items():
        tried = _grouped(
            (action_line(row["site"], row.get("resource_id"), done=False), row["count"])
            for row in audit_activity
            if row.get("status") == status
        )
        for phrase, n in tried.items():
            lines.append(
                once.format(phrase=phrase) if n == 1 else repeated.format(phrase=phrase, n=n)
            )
    return lines


def _changes_some_failed_empty(read_ok, failed, window: str) -> str:
    """The empty reply when some reads failed (#2140; #2258 words, CXO 2026-11-03 08:2x)."""
    ok_sources = [n for n in read_ok if n != CHANGES_ACTIONS_SOURCE]
    failed_sources = [n for n in failed if n != CHANGES_ACTIONS_SOURCE]
    actions_ok = CHANGES_ACTIONS_SOURCE in read_ok
    if ok_sources:
        first = CHANGES_SOME_FAILED_EMPTY_OK.format(
            sources=_join_sources(ok_sources, "or"), window=window
        )
        first += f", and {CHANGES_AUDITED_CLAIM} in that time." if actions_ok else "."
    else:
        first = f"{CHANGES_AUDITED_CLAIM} {window}."
    if CHANGES_ACTIONS_SOURCE in failed and not failed_sources:
        second = CHANGES_SOME_FAILED_EMPTY_FAILED_ACTIONS.format(window=window)
    elif CHANGES_ACTIONS_SOURCE in failed:
        second = CHANGES_SOME_FAILED_EMPTY_FAILED_SOURCES_AND_ACTIONS.format(
            sources=_join_sources(failed_sources, "or")
        )
    else:
        second = CHANGES_SOME_FAILED_EMPTY_FAILED_SOURCES.format(
            sources=_join_sources(failed_sources, "or")
        )
    return f"{first} {second} {CHANGES_TRY_AGAIN}"


def _join_sources(names, conjunction: str = "and") -> str:
    """'tasks', 'tasks and projects', 'tasks, projects and activity log'."""
    names = list(names)
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + f" {conjunction} " + names[-1]


def _grouped_activity_lines(items: List[Dict[str, Any]]) -> List[str]:
    """#2302: one line per distinct item text, in first-seen order, repeats counted
    as the #2219 todo list counts them ("    - review prs (×3)")."""
    counts: Dict[str, int] = {}
    for item in items:
        counts[item["text"]] = counts.get(item["text"], 0) + 1
    return [
        f"    - {markdown_literal(text)}" + (f" (×{n})" if n > 1 else "")
        for text, n in counts.items()
    ]


async def handle_changes_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: str
) -> IntentProcessingResult:
    """
    Handle "What changed since X?" query.

    Issue #521: Canonical Query #29 - Contextual Intelligence
    Parses time expressions and aggregates activity from:
    - AuditLog table (user actions)
    - Entity timestamps (todos, projects, files)

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        session_id: User session ID

    Returns:
        IntentProcessingResult with activity summary grouped by type
    """
    svc.logger.info(f"Processing changes query: {intent.action}")

    try:
        from datetime import datetime, timedelta, timezone

        from services.repositories.todo_repository import TodoRepository

        # Parse time expression from intent context
        original_message = intent.context.get("original_message", "").lower()

        # Parse time range. #2143: a sub-day window is a real window (the
        # day parser alone made "past hour" 0 days, so since_time was now).
        # #2265: a "yesterday" ask starts at the person's local start of
        # yesterday, and the words come from the bounds (one builder).
        time_range_days = svc._parse_time_expression(original_message)
        now = datetime.now(timezone.utc)
        since_time, time_desc = await svc._changes_window(
            original_message, _principal_from_intent(intent), now
        )
        window = now - since_time

        intent_data_base = {
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "time_range_days": time_range_days,
            "time_window_hours": window.total_seconds() / 3600,
        }

        # #1985: every read here is scoped to the PRINCIPAL (audit log, todos,
        # projects are all user-owned), not the session — the #1395 class.
        # #2140 (Arch 10-23): computed once, before any read (it used to be
        # assigned inside the first read, so that read failing made the other
        # two raise NameError into a false "no activity"); and no principal is
        # not readable (a session id matches no owner row: a false empty).
        _owner_id = _principal_from_intent(intent)
        if not _owner_id:
            return IntentProcessingResult(
                success=False,
                message=CHANGES_READ_FAILED_ALL.format(window=time_desc),
                intent_data={
                    **intent_data_base,
                    "failed_sources": list(CHANGES_SOURCES),
                    "reason": "no_principal",
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )
        failed_sources = set()

        # 1. Get audit log activity
        audit_activity = []
        try:
            async with AsyncSessionFactory.session_scope() as session:
                # #2258 (Arch 21:46, 07:10): the one predicate for "an action
                # Piper took" runs in the SQL, grouped and counted there; a login,
                # an API-key event, a nested row or a user_visible=False site never
                # reaches this list or its count.
                result = await session.execute(_visible_actions_statement(_owner_id, since_time))
                for row in result.all():
                    audit_activity.append(_audit_group_row(row))
        except Exception as audit_error:
            svc.logger.warning(f"Failed to fetch audit logs: {audit_error}")
            failed_sources.add("activity log")

        # 2. Get todo activity (created/updated/completed)
        todo_activity = []
        try:
            async with AsyncSessionFactory.session_scope() as session:
                todo_repo = TodoRepository(session)
                from services.database.models import TodoDB

                # Query for todos created or updated since time range
                result = await session.execute(
                    select(TodoDB)
                    .where(
                        and_(
                            TodoDB.owner_id == _owner_id,
                            or_(
                                TodoDB.created_at >= since_time,
                                TodoDB.updated_at >= since_time,
                                TodoDB.completed_at >= since_time,
                            ),
                        )
                    )
                    .order_by(TodoDB.updated_at.desc())
                    .limit(50)
                )
                todos = result.scalars().all()

                for todo in todos:
                    # Determine activity type
                    if todo.completed_at and todo.completed_at >= since_time:
                        activity_type = "completed"
                        timestamp = todo.completed_at
                    elif todo.updated_at >= since_time and todo.created_at < since_time:
                        activity_type = "updated"
                        timestamp = todo.updated_at
                    else:
                        activity_type = "created"
                        timestamp = todo.created_at

                    todo_activity.append(
                        {
                            "type": "todo",
                            "activity": activity_type,
                            "text": todo.text,
                            "priority": todo.priority,
                            "timestamp": timestamp.isoformat() if timestamp else None,
                        }
                    )
        except Exception as todo_error:
            svc.logger.warning(f"Failed to fetch todo activity: {todo_error}")
            failed_sources.add("tasks")

        # 3. Get project activity (created/updated)
        project_activity = []
        try:
            async with AsyncSessionFactory.session_scope() as session:
                from services.database.models import ProjectDB

                result = await session.execute(
                    select(ProjectDB)
                    .where(
                        and_(
                            ProjectDB.owner_id == _owner_id,
                            or_(
                                ProjectDB.created_at >= since_time,
                                ProjectDB.updated_at >= since_time,
                            ),
                        )
                    )
                    .order_by(ProjectDB.updated_at.desc())
                    .limit(20)
                )
                projects = result.scalars().all()

                for project in projects:
                    activity_type = "created" if project.created_at >= since_time else "updated"
                    project_activity.append(
                        {
                            "type": "project",
                            "activity": activity_type,
                            "name": project.name,
                            "timestamp": (
                                project.updated_at.isoformat() if project.updated_at else None
                            ),
                        }
                    )
        except Exception as project_error:
            svc.logger.warning(f"Failed to fetch project activity: {project_error}")
            failed_sources.add("projects")

        # Format response (#2140: fail-closed per read)
        total_activities = (
            sum(row["count"] for row in audit_activity) + len(todo_activity) + len(project_activity)
        )
        failed = [name for name in CHANGES_SOURCES if name in failed_sources]
        read_ok = [name for name in CHANGES_SOURCES if name not in failed_sources]

        if not read_ok:
            return IntentProcessingResult(
                success=False,
                message=CHANGES_READ_FAILED_ALL.format(window=time_desc),
                intent_data={
                    **intent_data_base,
                    "total_activities": 0,
                    "failed_sources": failed,
                    "reason": "all_reads_failed",
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )

        if total_activities == 0:
            message = (
                _changes_some_failed_empty(read_ok, failed, time_desc)
                if failed
                else CHANGES_NOTHING_NEW.format(window=time_desc)
            )
        else:
            read_sources = [n for n in read_ok if n != CHANGES_ACTIONS_SOURCE]
            if not read_sources:
                opener = CHANGES_FOUND_OPENER_ACTIONS_ONLY.format(window=time_desc)
            elif CHANGES_ACTIONS_SOURCE in read_ok:
                opener = CHANGES_FOUND_OPENER.format(
                    sources=_join_sources(read_sources), window=time_desc
                )
            else:
                opener = CHANGES_FOUND_OPENER_ACTIONS_READ_FAILED.format(
                    sources=_join_sources(read_sources), window=time_desc
                )
            lines = [opener + "\n"]

            # Group and format by type
            if todo_activity:
                lines.append(f"**Tasks** ({len(todo_activity)}):")
                # Group by activity type
                created = [t for t in todo_activity if t["activity"] == "created"]
                updated = [t for t in todo_activity if t["activity"] == "updated"]
                completed = [t for t in todo_activity if t["activity"] == "completed"]

                # #2302 (CXO 11-06): every item the count covers, repeats grouped
                # as the #2219 list groups them ("review prs (×3)"). The old
                # silent first-3 cap read "Tasks (7)" over three names.
                if created:
                    lines.append(f"  Created: {len(created)}")
                    lines.extend(_grouped_activity_lines(created))
                if updated:
                    lines.append(f"  Updated: {len(updated)}")
                if completed:
                    lines.append(f"  Completed: {len(completed)}")
                    lines.extend(_grouped_activity_lines(completed))
                lines.append("")

            if project_activity:
                lines.append(f"**Projects** ({len(project_activity)}):")
                for proj in project_activity:  # #2302: no silent cap under the count
                    lines.append(
                        f"  - {proj['activity'].capitalize()}: {markdown_literal(proj['name'])}"
                    )
                lines.append("")

            if audit_activity:
                lines.extend(_render_changes_actions(audit_activity))

            for name in failed:
                lines.append(
                    CHANGES_ACTIONS_READ_FAILED_BESIDE_ROWS
                    if name == CHANGES_ACTIONS_SOURCE
                    else CHANGES_READ_FAILED_BESIDE_ROWS.format(source=name)
                )
            message = "\n".join(lines).rstrip()

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                **intent_data_base,
                "failed_sources": failed,
                "total_activities": total_activities,
                "todo_activity": todo_activity,
                "project_activity": project_activity,
                "audit_activity": audit_activity,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Changes query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="looking at recent changes",
            error_type="ChangesQueryError",
        )


async def _changes_window(
    svc: "IntentService", message: str, owner_id: Optional[str], now: datetime
) -> Tuple[datetime, str]:
    """#2265: the instant a what-changed ask reads from, and the words for it,
    from one place so they cannot disagree (Arch 2026-11-03 18:52).

    A "yesterday" ask reads from the person's local start of yesterday
    (``user_timezone_name``, the clock the reminder ages use) to now, and
    the words name that day in CXO's form. Every other ask is a rolling
    span (#2143 hours, or days) and says its span.
    """
    if "yesterday" in message.lower():
        tz_name = await datetime_utils.user_timezone_name(owner_id)
        local_now = now.astimezone(now_in_zone(tz_name).tzinfo)
        start = (local_now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        words = CHANGES_WINDOW_SINCE_YESTERDAY.format(
            weekday=start.strftime("%A"), month=start.strftime("%B"), day=start.day
        )
        return start.astimezone(timezone.utc), words
    window, words = svc._parse_time_window(message)
    return now - window, words


def _parse_time_window(svc: "IntentService", message: str) -> Tuple[timedelta, str]:
    """#2143: the window a what-changed ask reads, and the words for it.

    Hours are a real window ("past hour" is one hour, "last 3 hours" three),
    not whole days rounded down to 0; every other form is
    ``_parse_time_expression``'s days. The words always describe the window
    actually read.
    """
    message_lower = message.lower()
    if "hour" in message_lower and "yesterday" not in message_lower:
        hours = svc._parse_hours(message_lower)
        if hours >= 1:
            return (
                timedelta(hours=hours),
                "in the past hour" if hours == 1 else f"in the past {hours} hours",
            )
    days = svc._parse_time_expression(message)
    return timedelta(days=days), svc._format_time_range(days)


def _format_time_range(svc: "IntentService", days: int) -> str:
    """
    Format time range as human-readable string.

    Args:
        days: Number of days

    Returns:
        Formatted string like "since yesterday", "in the past 7 days"
    """
    if days == 0:
        return "in the past hour"
    elif days == 1:
        # #2265: a rolling one-day ask says its span; "yesterday" itself is a
        # calendar window built in _changes_window, not this label.
        return CHANGES_WINDOW_PAST_24_HOURS
    elif days == 7:
        return "in the past week"
    elif days == 30:
        return "in the past month"
    else:
        return f"in the past {days} days"


def _parse_time_expression(svc: "IntentService", message: str) -> int:
    """
    Parse time expression from natural language to days.

    Examples:
        "since yesterday" -> 1
        "since Monday" -> ~days since last Monday
        "in the last hour" -> 0 (partial day)
        "since last week" -> 7

    Args:
        message: Natural language message

    Returns:
        Number of days in the time range
    """
    message_lower = message.lower()

    # Yesterday
    if "yesterday" in message_lower:
        return 1

    # Hours (whole days only here; _parse_time_window reads the hours, #2143)
    if "hour" in message_lower:
        return max(0, svc._parse_hours(message_lower) // 24)

    # Days
    if "day" in message_lower:
        import re

        match = re.search(r"(\d+)\s*days?", message_lower)
        if match:
            return int(match.group(1))
        if "last day" in message_lower or "past day" in message_lower:
            return 1
        return 1

    # Week
    if "week" in message_lower:
        if "last week" in message_lower or "past week" in message_lower:
            return 7
        import re

        match = re.search(r"(\d+)\s*weeks?", message_lower)
        if match:
            return int(match.group(1)) * 7
        return 7

    # Month
    if "month" in message_lower:
        import re

        match = re.search(r"(\d+)\s*months?", message_lower)
        if match:
            return int(match.group(1)) * 30
        return 30

    # Day of week (Monday, Tuesday, etc.)
    days_of_week = [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ]
    for day in days_of_week:
        if day in message_lower:
            # Calculate days since that day
            from datetime import datetime

            today = datetime.now()
            target_day = days_of_week.index(day)
            current_day = today.weekday()

            if current_day >= target_day:
                days_ago = current_day - target_day
            else:
                days_ago = 7 - (target_day - current_day)

            return max(1, days_ago)

    # Default to 1 day if can't parse
    return 1


def _parse_hours(message_lower: str) -> int:
    """Hours named in an hour-window ask: "past hour" is 1, "last 3 hours" 3."""
    if "last hour" in message_lower or "past hour" in message_lower:
        return 1
    match = re.search(r"(\d+)\s*hours?", message_lower)
    return int(match.group(1)) if match else 1
