from datetime import datetime, timedelta, timezone
from services.datetime_util import utc as _as_utc
from zoneinfo import ZoneInfo

from flask import Blueprint, g, redirect, render_template, session, url_for, request

from sqlalchemy.orm import selectinload

from models import StudentProfile, Task
from services import (
    burn_rate_service,
    course_service,
    delay_service,
    suggestion_service,
)
from services.auth_service import login_required
from services.settings_service import get_or_create_settings
from services.recommendation_explanations import explain_recommendations
from services.update_history import get_updates
from services.timing_service import timing_summary
from services.daily_tasks import daily_task_rows


main_bp = Blueprint("main", __name__)

@main_bp.get("/updates")
def updates():
    # Public history stays available anonymously; workspace navigation needs
    # the same validated user context as other signed-in pages.
    if session.get("user_id") is not None:
        return login_required(_render_updates)()
    return _render_updates()


def _render_updates():
    import json
    from pathlib import Path
    from math import ceil
    releases = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'releases.json').read_text(encoding='utf-8'))
    history = request.args.get('history') == '1'
    query = request.args.get('q', '').strip()[:160]
    entries = get_updates() if history else []
    if query:
        entries = [entry for entry in entries if query.casefold() in entry['title'].casefold()]
    pages = max(1, ceil(len(entries) / 20))
    page = min(max(request.args.get('page', 1, type=int), 1), pages)
    return render_template('updates.html', releases=releases, technical_history=history,
        updates=entries[(page-1)*20:page*20], history_count=len(entries),
        query=query, page=page, pages=pages)


def _build_course_load_summary(profile):
    """Summarize the workload of courses planned for the student's current grade."""
    courses = []

    for planned in profile.planned_courses:
        if planned.school_year != profile.grade:
            continue
        try:
            course = course_service.planned_course_details(planned)
        except ValueError:
            course = None
        if course is not None:
            courses.append(course)

    return course_service.summarize_course_load(courses)


@main_bp.get("/")
def home():
    if session.get("user_id") is not None:
        return redirect(url_for("main.dashboard"))
    return render_template("landing.html")


@main_bp.get("/planner")
def local_planner():
    return render_template("local_planner.html")


@main_bp.get("/planner/catalogs.json")
def browser_catalogs():
    # One public bundle: searches and planning selections stay on the device.
    return {"catalogs": [
        {"id": key, "label": catalog["label"], "description": catalog["description"],
         "courses": course_service.load_courses(key)}
        for key, catalog in course_service.get_catalogs().items()
    ]}


def _date_time_format(settings, include_time=False):
    date_formats = {
        "month-first": "%b %d, %Y",
        "day-first": "%d %b %Y",
        "year-first": "%Y-%m-%d",
    }
    value = date_formats.get(settings.date_format, "%b %d, %Y")
    if include_time:
        value += ", %H:%M" if settings.time_format == "24-hour" else ", %I:%M %p"
    return value


def _format_local(value, settings, include_time=False):
    local_value = _as_utc(value).astimezone(ZoneInfo(settings.timezone_name))
    if settings.relative_dates:
        today = datetime.now(timezone.utc).astimezone(
            ZoneInfo(settings.timezone_name)
        ).date()
        difference = (local_value.date() - today).days
        relative = {0: "Today", 1: "Tomorrow", -1: "Yesterday"}.get(difference)
        if relative:
            if include_time:
                clock = local_value.strftime(
                    "%H:%M" if settings.time_format == "24-hour" else "%I:%M %p"
                )
                return f"{relative}, {clock}"
            return relative
    return local_value.strftime(_date_time_format(settings, include_time))


def _build_start_history(profile, settings):
    """Return the profile's most recent completed tasks as display rows.

    Ordered by ``completed_at`` descending, limited to 10. Each row carries the
    title, group label (subject, else task_type, else "ungrouped"), a
    human-readable start delay, and the Eastern-local completion date. An empty
    list is returned when the profile has no completed tasks.
    """
    completed_tasks = (
        Task.query.filter_by(
            student_profile_id=profile.id, status="completed"
        )
        .filter(Task.started_at.isnot(None), Task.planned_start_at.isnot(None),
                Task.timing_excluded.isnot(True))
        .order_by(Task.completed_at.desc())
        .limit(10)
        .all()
    )

    history = []
    for task in completed_tasks:
        completed_at_display = ""
        if task.completed_at is not None:
            completed_at_display = _format_local(task.completed_at, settings)
        history.append(
            {
                "title": task.title,
                "group_label": delay_service.group_key(task),
                "delay_display": delay_service.format_start_delay(
                    delay_service.start_delay(task)
                ),
                "completed_at_display": completed_at_display,
            }
        )
    return history


@main_bp.get("/dashboard")
@login_required
def dashboard():
    profile = StudentProfile.query.filter_by(user_id=g.current_user.id).first()
    settings = get_or_create_settings(g.current_user)
    all_tasks = []
    focus_view = request.args.get("view") == "today" or (request.args.get("view") != "full" and settings.dashboard_mode == "focus")
    show_insights = request.args.get("view") in {"insights", "full"}
    prioritized_tasks = []
    start_history = []
    estimate_accuracy = {"groups": [], "overall": None}
    course_load = None
    from services.college_planning import term_summary
    college_summary = term_summary(g.current_user) if show_insights and settings.academic_context == 'college' else None
    reminder_tasks = []
    missed_starts = []

    if profile is not None:
        course_load = _build_course_load_summary(profile) if show_insights and settings.academic_context != "college" else None
        all_tasks = Task.query.options(selectinload(Task.children)).filter_by(
            student_profile_id=profile.id
        ).all()
        prioritized_tasks = suggestion_service.get_suggested_tasks(all_tasks, use_history=settings.time_tracking_enabled)
        explain_recommendations(prioritized_tasks, all_tasks if settings.time_tracking_enabled else [])
        for row in prioritized_tasks:
            row["due_at_display"] = _format_local(
                row["task"].due_at, settings, include_time=True
            )
        start_history = _build_start_history(profile, settings) if show_insights and settings.time_tracking_enabled else []
        estimate_accuracy = {
            "overall": burn_rate_service.overall_burn_rate(all_tasks) if show_insights and settings.time_tracking_enabled else None,
        }

        if settings.reminders_enabled:
            now = datetime.now(timezone.utc)
            local_now = now.astimezone(ZoneInfo(settings.timezone_name))
            current_time = local_now.strftime("%H:%M")
            quiet = (
                settings.quiet_start <= current_time < settings.quiet_end
                if settings.quiet_start < settings.quiet_end
                else current_time >= settings.quiet_start
                or current_time < settings.quiet_end
            )
            if not quiet:
                reminder_limit = now + timedelta(hours=settings.reminder_lead_hours)
                reminder_tasks = [
                    task
                    for task in all_tasks
                    if task.status != "completed"
                    and task.reminder_enabled
                    and _as_utc(task.due_at) <= reminder_limit
                    and (
                        task.reminder_snoozed_until is None
                        or _as_utc(task.reminder_snoozed_until) <= now
                    )
                ]

    today_rows, overdue_rows = daily_task_rows(prioritized_tasks, settings.timezone_name)
    from services.study_insights import study_insights
    planner_zone = ZoneInfo(settings.timezone_name)
    tomorrow = datetime.now(planner_zone).date() + timedelta(days=1)
    tomorrow_rows = [row for row in prioritized_tasks if any(
        value and _as_utc(value).astimezone(planner_zone).date() == tomorrow
        for value in (row['task'].due_at, row['task'].planned_start_at))]
    today = datetime.now(planner_zone).date()
    deadline_counts = {today + timedelta(days=offset): 0 for offset in range(7)}
    for row in prioritized_tasks:
        due_at = row['task'].due_at
        if due_at is None:
            continue
        due_day = _as_utc(due_at).astimezone(planner_zone).date()
        if due_day in deadline_counts:
            deadline_counts[due_day] += 1
    max_deadlines = max(deadline_counts.values(), default=0)
    week_load = [dict(label=day.strftime('%a'), count=count,
                      percent=round(count * 100 / max_deadlines) if max_deadlines else 0)
                 for day, count in deadline_counts.items()]
    if not show_insights and 'overdue' not in settings.hidden_cards:
        listed = {row['task'].id for row in today_rows + overdue_rows}
        now = datetime.now(timezone.utc)
        missed_starts = [row for row in prioritized_tasks
                         if row['task'].id not in listed and row['task'].status == 'not_started'
                         and row['task'].planned_start_at and _as_utc(row['task'].planned_start_at) < now]
    next_event = None
    if not (show_insights or today_rows or overdue_rows or missed_starts):
        next_event = min(
            ((_as_utc(value).astimezone(planner_zone), row['task'], label)
             for row in prioritized_tasks
             for label, value in [('Due', row['task'].due_at), ('Start', row['task'].planned_start_at)]
             if value and _as_utc(value).astimezone(planner_zone).date() >= tomorrow
             and (label == 'Due' or row['task'].status == 'not_started')),
            key=lambda event: event[0], default=None)
    insights = study_insights(all_tasks, settings, profile.study_hours_per_week if profile else 0)
    return render_template(
        "dashboard.html",
        today_rows=today_rows, missed_starts=missed_starts,
        tomorrow_rows=tomorrow_rows, next_event=next_event, insights=insights, week_load=week_load,
        overdue_rows=overdue_rows,
        profile=profile,
        show_insights=show_insights,
        prioritized_tasks=prioritized_tasks,
        start_history=start_history,
        estimate_accuracy=estimate_accuracy,
        course_load=course_load,
        college_summary=college_summary,
        reminder_tasks=reminder_tasks,
        settings=settings,
        timing=timing_summary(all_tasks) if show_insights and settings.time_tracking_enabled else None,
        focus_view=focus_view,
    )
