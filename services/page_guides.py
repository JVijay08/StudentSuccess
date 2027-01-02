"""Short, contextual introductions shared by the page cards and Quick Guide."""
from datetime import datetime, timezone
from flask import g, request, session
from extensions import db
from models import PageGuideDismissal


GUIDES = {
    "today": {"title": "Welcome to your Today queue", "intro": "Start small: add one assignment, then choose what to work on next.",
              "steps": [("Add an assignment", "Open Tasks and enter a deadline and time estimate."), ("Choose a starting point", "Review the suggested order; the task menu explains why each item is recommended."), ("Make a little progress", "Press Start when you begin and Complete when you finish.")], "endpoint": "tasks.tasks", "action": "Add your first assignment"},
    "tasks": {"title": "Keep your assignments together", "intro": "Add your real coursework here, then take it one task at a time.",
              "steps": [("Capture the basics", "Give the task a title, deadline and estimated minutes."), ("Find your work", "Use the filters to switch between active and completed tasks."), ("Break it down", "Open a task to add project steps or smaller work blocks.")]},
    "steps": {"title": "Turn a project into small steps", "intro": "This is the place to plan the work inside one assignment.",
              "steps": [("Check the deadline", "Review the parent assignment before splitting the work."), ("Add a doable step", "Use a clear action such as collect sources or draft an introduction."), ("Track each step", "Complete steps as you go; keep the remaining work visible.")]},
    "edit-task": {"title": "Adjust your assignment", "intro": "Update the plan when your workload or deadline changes.",
                  "steps": [("Review the details", "Check the deadline, estimated time and course."), ("Save your changes", "Use Save to apply your edits; going back leaves them unsaved.")]},
    "courses": {"title": "Find your first course", "intro": "Browse course references and build a plan that fits your school year.",
                "steps": [("Choose a catalog", "Start with the course catalog that matches your school or program."), ("Compare your options", "Check the description, prerequisites and workload."), ("Add to your plan", "Choose a school year; confirm requirements with your counselor.")]},
    "course-detail": {"title": "Look beyond the course name", "intro": "Use this reference to decide whether a course fits your plan.",
                      "steps": [("Read the details", "Review prerequisites and estimated workload."), ("Check availability", "Your school decides which courses and credits are available."), ("Plan the year", "Add the course to the year you intend to take it.")]},
    "course-plan": {"title": "Build a manageable course load", "intro": "Keep your courses together and review the balance before adding more.",
                    "steps": [("Add a course", "Browse courses to choose your first class."), ("Place it in a year", "Review the year and move courses as your plans change."), ("Check the workload", "Treat estimates as a starting point for a conversation with your counselor.")], "endpoint": "courses.course_explorer", "action": "Browse courses"},
    "compare": {"title": "Compare courses side by side", "intro": "Look at what changes when you choose one course over another.",
                "steps": [("Choose your options", "Select up to three courses from the course list."), ("Compare the details", "Review prerequisites, workload and topics before adding a course.")]},
    "terms": {"title": "Plan your college term", "intro": "Keep courses, credits and study time in one place.",
              "steps": [("Choose the term", "Use the term you are planning for."), ("Add your courses", "Enter each course and its college, including dual enrollment."), ("Check the total", "Review credits and study hours against your available time.")]},
    "colleges": {"title": "Find a college reference", "intro": "Use the directory to find institutions for your course plan.",
                 "steps": [("Search the directory", "Use a name or location to narrow the list."), ("Check the institution", "Confirm details with the college before planning enrollment.")]},
    "insights": {"title": "Learn from your recent work", "intro": "Patterns appear as you complete assignments; an empty chart is normal at first.",
                 "steps": [("Complete a few tasks", "Your saved task history supplies these summaries."), ("Review your estimates", "If you record actual minutes, compare them with planned time."), ("Adjust your next plan", "Use the patterns as feedback, not a grade.")]},
    "settings": {"title": "Make the planner work for you", "intro": "Choose the appearance, time settings and planning preferences you need.",
                 "steps": [("Check your timezone", "This controls how dates and times appear."), ("Choose your preferences", "Adjust contrast, text size, spacing and reminders."), ("Save when ready", "Review account export and deletion separately before using them.")]},
    "calendar": {"title": "Bring deadlines to your calendar", "intro": "Choose how you want your task deadlines to appear outside the planner.",
                 "steps": [("Choose a method", "Review a Google Calendar event, export a file or use a subscription."), ("Know what updates", "One-time exports are copies; subscriptions update when your calendar refreshes.")]},
    "import": {"title": "Review deadlines before importing", "intro": "Preview the incoming assignments before deciding what to save.",
               "steps": [("Provide a calendar", "Use a supported calendar URL or file."), ("Review the preview", "Select only the assignments and changes you want."), ("Confirm the import", "Nothing in the preview is saved until you confirm.")]},
    "ai-draft": {"title": "Start with a draft you control", "intro": "Suggested assignments and steps always need your review.",
                 "steps": [("Describe the work", "Use assignment instructions without private information."), ("Check the draft", "Edit titles, estimates and deadlines for your situation."), ("Save your choices", "A suggestion does not become a task until you confirm it.")]},
    "updates": {"title": "See what changed", "intro": "Release notes focus on changes that affect your planner.",
                "steps": [("Scan the highlights", "The newest release appears first."), ("Find a feature", "Search by a task, course or setting."), ("Open the full record", "Technical history is available when you want more detail.")]},
    "help": {"title": "Find a quick answer", "intro": "Use the search or pick one page guide to focus on a single topic.",
             "steps": [("Search a topic", "Try a page name or action such as calendar or deadline."), ("Choose one guide", "Only the selected matching guide stays open."), ("Return to your work", "Use the workspace navigation when you are ready.")]},
}

ENDPOINT_GUIDES = {
    "main.dashboard": "today", "main.updates": "updates", "help.index": "help",
    "tasks.tasks": "tasks", "tasks.task_detail": "steps",
    "tasks.edit_task": "edit-task", "courses.course_explorer": "courses",
    "courses.course_detail": "course-detail", "courses.course_plan": "course-plan",
    "courses.course_compare": "compare", "terms.plan": "terms", "terms.edit": "terms",
    "colleges.browse": "colleges", "settings.settings": "settings",
    "settings.calendar_help": "calendar", "tasks.import_calendar": "import",
    "ai.new_assignment": "ai-draft", "ai.plan": "ai-draft", "ai.review": "ai-draft",
}

# Accounts that existed before page guides launched already know the planner.
# Only accounts created after this rollout date receive automatic first-visit cards.
# Existing accounts should not get surprise guides after this interface update.
PAGE_GUIDE_ROLLOUT_AT = datetime(2027, 1, 2, 2, 59, tzinfo=timezone.utc)


def _created_after_guide_rollout(user):
    created_at = getattr(user, "created_at", None)
    if created_at is None:
        return False
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return created_at >= PAGE_GUIDE_ROLLOUT_AT


def guide_context():
    user = getattr(g, "current_user", None)
    if not user or not user.onboarding_completed or session.get("tutorial_mode") or request.method != "GET":
        return {"page_guide": None}
    key = ENDPOINT_GUIDES.get(request.endpoint)
    if request.endpoint == "main.dashboard" and request.args.get("view") in {"full", "insights"}:
        key = "insights"
    if not key:
        return {"page_guide": None}
    # A new account sees each contextual guide once. Existing accounts retain manual help.
    dismissed = db.session.get(PageGuideDismissal, (user.id, key)) is not None
    return {"page_guide": dict(GUIDES[key], key=key),
            "page_guide_dismissed": not _created_after_guide_rollout(user) or dismissed}
