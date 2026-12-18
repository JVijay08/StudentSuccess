"""UI checks on disposable data; no production accounts or paid APIs."""
import logging
import sys
import threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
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
        page = browser.new_page(viewport={'width': 1440, 'height': 960})
        page.on('pageerror', lambda error: errors.append(str(error)))
        Path('.test-usability-work').mkdir(exist_ok=True)
        page.goto(base)
        page.locator('#welcome-reopen').click()
        expect(page.locator('#welcome-dialog')).to_be_visible()
        page.locator('#welcome-close').click()
        page.screenshot(path='.test-usability-work/landing-experience.png', full_page=True)
        page.goto(base + '/features')
        page.screenshot(path='.test-usability-work/features-experience.png', full_page=True)
        page.get_by_role('button', name='Accounts', exact=True).click()
        expect(page.locator('.faq-section > details:visible')).to_have_count(1)
        page.get_by_label('Search questions').fill('not-in-this-page')
        expect(page.locator('.faq-section [role=status]')).to_contain_text('No matching')
        page.goto(base + '/privacy')
        page.get_by_role('button', name='Collapse sections').click()
        expect(page.locator('.legal-disclosure[open]')).to_have_count(0)
        page.locator('#notice-contents a').first.click()
        expect(page.locator('.legal-disclosure[open]')).to_have_count(1)
        page.evaluate("window.dispatchEvent(new Event('beforeprint'))")
        assert page.locator('.legal-disclosure[open]').count() > 1
        page.evaluate("window.dispatchEvent(new Event('afterprint'))")
        expect(page.locator('.legal-disclosure[open]')).to_have_count(1)
        page.screenshot(path='.test-usability-work/privacy-experience.png', full_page=True)
        page.goto(base + '/cookies')
        page.get_by_role('group', name='Storage categories').get_by_role('button', name='Local planner', exact=True).click()
        expect(page.locator('.legal-sheet dl > .storage-card:visible')).to_have_count(1)
        page.evaluate("localStorage.setItem('studentsuccess.local-plan.v1', 'keep-me');localStorage.setItem('studentsuccess.welcome.v1', 'yes')")
        page.on('dialog', lambda dialog: dialog.accept())
        page.get_by_role('button', name='Reset guide preferences', exact=True).click()
        assert page.evaluate("localStorage.getItem('studentsuccess.local-plan.v1')") == 'keep-me'
        assert page.evaluate("localStorage.getItem('studentsuccess.welcome.v1')") is None
        page.evaluate("localStorage.removeItem('studentsuccess.local-plan.v1')")
        start_demo(page.context.request, base)
        page.goto(base + '/settings')
        nav = page.get_by_role('group', name='Settings sections')
        nav.get_by_role('button', name='Appearance', exact=True).click()
        expect(page.locator('#workspace-settings > details:visible')).to_have_count(1)
        page.get_by_role('group', name='Theme', exact=True).get_by_role('button', name='High contrast').click()
        expect(page.locator('[name=theme]')).to_have_value('high-contrast')
        page.get_by_role('group', name='Theme', exact=True).get_by_role('button', name='Light', exact=True).click()
        page.locator('[name=text_scale]').select_option('125')
        nav.get_by_role('button', name='Tasks', exact=True).click()
        expect(page.locator('[name=text_scale]')).to_have_value('125')
        nav.get_by_role('button', name='Account', exact=True).click()
        expect(page.locator('#account-privacy')).to_be_visible()
        expect(page.locator('#workspace-settings > details:visible')).to_have_count(0)
        page.locator('[data-settings-search] input').fill('timezone')
        expect(page.locator('#workspace-settings > details:visible')).to_have_count(1)
        page.get_by_role('button', name='Save all settings', exact=True).click()
        page.goto(base + '/settings')
        expect(page.locator('[name=text_scale]')).to_have_value('125')
        page.goto(base + '/data-deletion')
        page.get_by_text('Prepare before deleting', exact=True).click()
        page.locator('.deletion-preparation input').first.check()
        expect(page.locator('.deletion-preparation [role=status]')).to_contain_text('1 of 3')
        page.goto(base + '/calendar')
        page.locator('.calendar-setup > summary').click()
        page.get_by_role('button', name='Apple Calendar', exact=True).click()
        expect(page.locator('.calendar-setup ol')).to_have_count(1)
        expect(page.locator('.calendar-steps ol')).to_contain_text('New Calendar Subscription')
        for path in ('/features', '/login', '/settings', '/calendar', '/dashboard?view=full', '/courses', '/courses/plan', '/privacy', '/terms-of-service', '/cookies', '/data-deletion', '/accessibility', '/updates'):
            page.goto(base + path)
            for width in (390, 1440):
                page.set_viewport_size({'width': width, 'height': 960})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (path, width)
        nojs = browser.new_context(java_script_enabled=False)
        fallback = nojs.new_page()
        for path in ('/features', '/privacy', '/cookies'):
            fallback.goto(base + path)
            expect(fallback.locator('h1')).to_be_visible()
        assert fallback.get_by_text('Browser-only planner', exact=False).count()
        nojs.close()
        assert not errors, errors
        page.goto(base + '/settings')
        Path('.test-usability-work').mkdir(exist_ok=True)
        page.screenshot(path='.test-usability-work/settings-experience.png')
        browser.close()
        print('Experience checks passed: FAQ search/categories, policy navigation/printing, safe preference reset, settings values persist, calendar guidance, mobile/desktop overflow.')
finally:
    server.shutdown()
