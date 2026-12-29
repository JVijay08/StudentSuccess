"""Browser regression checks using fictional users and an in-memory database."""
import json
import logging
from pathlib import Path
import sys
import threading

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from playwright.sync_api import sync_playwright, expect
from tests.account_helpers import create
from werkzeug.serving import make_server


def main():
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://',
                      'SESSION_COOKIE_SECURE': False, 'AI_ENABLED': False})
    first = app.test_client()
    second = app.test_client()
    create(first)
    create(second)
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    output = Path('.test-page-guides-browser')
    output.mkdir(exist_ok=True)
    errors = []
    checks = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome', headless=True)
            anonymous = browser.new_context()
            page = anonymous.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            for width in [390, 1440]:
                page.set_viewport_size({'width': width, 'height': 900})
                page.goto(origin + '/')
                expect(page.get_by_role('link', name='Create an account', exact=True)).to_be_visible()
                assert page.locator('.landing-notebook').count() == 0
                assert page.get_by_text('Start tutorial', exact=True).count() == 0
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.screenshot(path=str(output / f'landing-{width}.png'), full_page=True)
            checks.append('Calm landing page at 390px and 1440px without horizontal overflow')

            context = browser.new_context(viewport={'width': 390, 'height': 844})
            context.add_cookies([{'name': app.config['SESSION_COOKIE_NAME'], 'value': first.get_cookie('session').value, 'url': origin}])
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(origin + '/dashboard')
            dialog = page.locator('#page-guide')
            expect(dialog).to_be_visible()
            expect(page.locator('#page-guide-title')).to_be_focused()
            page.keyboard.press('Tab')
            assert page.evaluate("document.querySelector('#page-guide').contains(document.activeElement)")
            page.screenshot(path=str(output / 'today-welcome-390.png'), full_page=True)
            for theme in ['dark', 'high-contrast']:
                page.evaluate("theme => {document.documentElement.dataset.theme=theme; document.documentElement.dataset.textScale='200';}", theme)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert dialog.evaluate('el => el.scrollWidth <= el.clientWidth + 1')
                page.screenshot(path=str(output / f'welcome-{theme}-200.png'), full_page=True)
            page.keyboard.press('Escape')
            expect(dialog).not_to_be_visible()
            expect(page.locator('#page-guide-open')).to_be_focused()
            page.reload()
            expect(dialog).not_to_be_visible()
            page.goto(origin + '/tasks')
            expect(dialog).to_be_visible()
            page.get_by_role('button', name='Close for now').click()
            expect(dialog).not_to_be_visible()
            page.reload()
            expect(dialog).not_to_be_visible()
            page.goto(origin + '/dashboard?view=insights')
            expect(dialog).to_be_visible()
            page.get_by_role('button', name='Got it', exact=True).click()
            page.reload()
            expect(dialog).not_to_be_visible()
            checks.append('First-visit cards dismiss once per page and remain manually available')

            page.goto(origin + '/courses/plan')
            expect(dialog).to_be_visible()
            page.route('**/help/guides/course-plan/dismiss', lambda route: route.fulfill(status=503, body='Unavailable'))
            page.get_by_role('button', name='Got it', exact=True).click()
            expect(page.locator('#page-guide-status')).to_contain_text('could not be saved')
            page.unroute('**/help/guides/course-plan/dismiss')
            page.get_by_role('button', name='Close for now').click()
            page.reload()
            expect(dialog).not_to_be_visible()
            checks.append('Guide save errors remain recoverable')

            other = browser.new_context()
            other.add_cookies([{'name': 'session', 'value': second.get_cookie('session').value, 'url': origin}])
            other_page = other.new_page()
            other_page.goto(origin + '/dashboard')
            expect(other_page.locator('#page-guide')).to_be_visible()
            other_page.get_by_role('button', name='Close for now').click()
            expect(other_page.locator('#page-guide')).not_to_be_visible()
            other_page.reload()
            expect(other_page.locator('#page-guide')).not_to_be_visible()
            other_page.goto(origin + '/tasks')
            expect(other_page.locator('#page-guide')).to_be_visible()
            checks.append('One account dismissing a guide does not affect another')

            no_js = browser.new_context(java_script_enabled=False)
            no_js.add_cookies([{'name': 'session', 'value': first.get_cookie('session').value, 'url': origin}])
            plain_page = no_js.new_page()
            plain_page.goto(origin + '/dashboard')
            expect(plain_page.get_by_role('link', name="Read this page's guide")).to_be_visible()
            plain_page.goto(origin + '/help')
            expect(plain_page.get_by_role('heading', name='Quick Guide', exact=True)).to_be_visible()
            checks.append('Quick Guide and fallback link work without JavaScript')
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
    result = {'checks': checks, 'javascript_errors': errors, 'screenshots': str(output)}
    (output / 'checks.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
