# Homepage and contextual page guides

The public homepage now keeps the headline, one sentence, Create an account and a secondary Sign in link. Three short feature cards replace the repetitive overview. The interactive preview, its JavaScript include, the public welcome dialog and tutorial promotion are removed from that page. The About section and policy links remain. The public Features FAQ describes where signed-in help lives.

Signed-in, onboarded accounts get short welcome cards on their first unacknowledged visit to the main workspaces: Today, Tasks, task details/project steps, task editing, Courses, course details, course plan, comparisons, Terms, Colleges, Insights, Settings, Calendar, calendar import and AI drafts. Related detail/edit pages share a guide key, so opening every task does not trigger another card. Tutorial sessions do not show competing welcome cards. Account setup and destructive confirmation screens keep their existing focused flows.

Each card has a short introduction and a numbered, connected step diagram. **Got it** persists a dismissal for that account and guide. **Close for now** and Escape close temporarily, allowing the card to return next time. **Page guide** reopens it regardless of saved state. **Quick Guide** in the settings menu contains all instructions and a link to the existing isolated practice tutorial. Without JavaScript, a page-specific link leads to Quick Guide, whose dismissal forms still work.

Persistence uses the new `page_guide_dismissals` table, with a composite key `(user_id, guide_key)`. No task content or browsing history is recorded. Preferences belong to the authenticated user; clients cannot specify a different account. Dismissal POSTs use existing authentication, CSRF and cross-site protections, are idempotent, and tolerate simultaneous acknowledgments. Account deletion removes preferences through the User relationship. Normal startup's existing `db.create_all()` creates this additive table; no existing column is modified. Deployments with `AUTO_MIGRATE=False` must create the table as part of their schema rollout before serving the new code. No live database or deployment was accessed during implementation.

Native dialog behavior handles focus containment. Opening focuses the title; closing returns focus to Page guide. At large text sizes the card scrolls within the viewport. A failed save remains visible with an explanation and a Close for now option; the UI does not claim dismissal was saved. Preferences persist across browsers/devices for the same account. Existing users also receive each card once because historical page visits were not tracked.

Content and endpoint mappings: `services/page_guides.py`. Authenticated endpoints: `routes/help_routes.py`. Shared card and full guide: `templates/_page_guide.html`, `templates/help.html`. Persistence: `models/page_guide.py`. The Today empty state now offers a direct next action, and a keyboard-accessible explanation describes the recommendation order.

Validation commands (isolated test databases only):

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_page_guides.py tests/test_routes.py tests/test_feedback_overhaul.py tests/test_tutorial.py -q
.\.venv\Scripts\python.exe scripts/check_page_guides.py
```

The browser check uses fictional accounts in an in-memory database. It checks mobile/desktop landing layouts, keyboard dismissal/focus return, persistent acknowledgment, account isolation, independent page preferences, failure recovery, dark/high-contrast at 200% text, and no-JavaScript help. Screenshots go to `.test-page-guides-browser/`. Legacy research folders are unrelated and were not modified.
