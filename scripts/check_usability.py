"""Check suggestion follow-ups in an isolated browser and disposable database."""
import logging
import sys
import threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from models import Task, TermCourse, User
from extensions import db
from browser_test_support import start_demo
from playwright.sync_api import sync_playwright, expect
from werkzeug.serving import make_server

logging.getLogger('werkzeug').setLevel(logging.ERROR)
app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
server = make_server('127.0.0.1', 0, app, threaded=True)
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
errors = []
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True)
        page = browser.new_page(viewport={'width': 390, 'height': 844})
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(base)
        page.locator('#sample-scenario').click()
        expect(page.locator('#sample-priority-reason')).to_contain_text('overdue')
        start_demo(page.context.request, base)
        page.goto(base + '/dashboard')
        expect(page.locator('.study-insights, .timing-panel, .dashboard-views')).to_have_count(0)
        page.get_by_role('link', name='Insights', exact=True).click()
        expect(page.locator('.completion-donut')).to_be_visible()
        page.goto(base + '/dashboard')
        page.locator('[data-park-open]').first.click()
        page.locator('#park-text').fill('Ask about homework')
        page.locator('#park-form button').first.click()
        expect(page.locator('#park-count')).to_have_text('1 parked thought')
        page.locator('#park-clear').click()
        expect(page.locator('#park-count')).to_have_text('Set distractions aside for later.')
        page.locator('#park-text').fill('Draft from a parked thought')
        with app.app_context():
            count = Task.query.count()
        page.locator('#park-to-task').click()
        expect(page.locator('#task-form [name=title]')).to_have_value('Draft from a parked thought')
        with app.app_context():
            assert Task.query.count() == count
        expect(page.locator('.quick-controls button')).not_to_have_count(1)
        page.locator('.quick-controls button').nth(1).click()
        expect(page.locator('[data-task-search-status]')).to_contain_text('matching task')
        page.goto(base + '/tasks')
        page.locator('.queue-tools select[name=sort]').select_option('due')
        page.wait_for_url('**/*sort=due*')
        expect(page.locator('.queue-tools button')).to_be_hidden()
        page.locator('#completed-tasks > summary').click()
        actions = page.locator('.archive-actions').first
        expect(actions.locator('summary')).to_be_visible()
        expect(actions.locator('form').last).to_be_hidden()
        actions.locator('summary').click()
        expect(actions.locator('form').last).to_be_visible()
        page.goto(base + '/settings')
        for width in (390, 1358):
            page.set_viewport_size({'width': width, 'height': 850})
            page.evaluate('scrollTo(0, 0)')
            page.locator('#workspace-tools > summary').click()
            assert page.evaluate('''() => {
                const panel = document.querySelector('.utility-panel');
                const menu = panel.getBoundingClientRect();
                const bar = document.querySelector('.settings-toolbar').getBoundingClientRect();
                const x = Math.max(menu.left, bar.left) + 10;
                const y = Math.max(menu.top, bar.top) + 10;
                return x < Math.min(menu.right, bar.right) && y < Math.min(menu.bottom, bar.bottom)
                    && panel.contains(document.elementFromPoint(x, y));
            }'''), ('Menu covered by save bar', width)
            page.keyboard.press('Escape')
        search = page.locator('[data-settings-search] input')
        search.fill('timezone')
        expect(page.locator('#workspace-settings > details:visible')).to_have_count(1)
        search.fill('')
        assert page.locator('#workspace-settings > details:visible').count() > 1
        for path in ('/dashboard', '/tasks', '/settings', '/courses/plan', '/privacy', '/cookies'):
            page.goto(base + path)
            assert page.locator('h1').count()
            for width in (390, 1440):
                page.set_viewport_size({'width': width, 'height': 960})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (path, width)
        with app.app_context():
            user = User.query.one()
            user.profile.study_hours_per_week = 42
            for title in ('History', 'Biology', 'English'):
                db.session.add(TermCourse(user_id=user.id, title=title, term='Fall 2026',
                                          weekly_hours=42, school_year=12, enrollment_type='dual'))
            db.session.commit()
        page.goto(base + '/courses')
        budget = page.locator('.course-capacity')
        expect(budget.locator('.capacity-row')).to_be_hidden()
        budget.locator('summary').click()
        expect(budget.locator('.capacity-row')).to_contain_text('126.0 hours / 42.0 hour weekly budget')
        expect(budget.locator('.capacity-row')).to_be_visible()
        budget.locator('summary').click()
        expect(budget.locator('.capacity-row')).to_be_hidden()
        expect(page.locator('.filter-panel [name=subject]')).to_be_visible()
        for width in (390, 1440):
            page.set_viewport_size({'width': width, 'height': 960})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert page.locator('.catalog-results .course-card').first.evaluate("el => getComputedStyle(el).display === 'flex' && getComputedStyle(el).backgroundColor !== 'rgba(0, 0, 0, 0)'")
        page.locator('.filter-panel [name=subject]').select_option(label='Math')
        page.wait_for_url('**/*view=*')
        expect(page.locator('.catalog-results .course-card').first).to_be_visible()
        expect(page.locator('.saved-college-results .course-card')).to_have_count(3)
        catalog = page.locator('.catalog-results:not(.saved-college-results) .course-card .course-meta')
        expect(catalog.first).to_be_visible()
        for subject in catalog.all_text_contents():
            assert 'Math' in subject, subject
        page.goto(base + '/cookies')
        expect(page.locator('#notice-contents')).to_be_visible()
        expect(page.locator('[data-storage-status]')).to_contain_text('No browser plan saved')
        assert not errors, errors
        browser.close()
        print('Usability browser checks passed: sample, charts, draft-only thought transfer, course filters, settings search, legal navigation, storage inspector, mobile/desktop.')
finally:
    server.shutdown()
