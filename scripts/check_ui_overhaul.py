"""Responsive browser smoke checks for the shared StudentSuccess UI."""
import json
import logging
import sys
import threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from browser_test_support import start_demo


def main():
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
    server = make_server('127.0.0.1', 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{server.server_port}'
    failures, errors = [], []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome', headless=True)
            context = browser.new_context(viewport={'width': 1366, 'height': 768})
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(origin + '/')
            for width, height in [(1366, 768), (1440, 900), (390, 844)]:
                page.set_viewport_size({'width': width, 'height': height})
                page.goto(origin + '/')
                if page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'):
                    failures.append(f'landing horizontal overflow at {width}')
                if width >= 1366 and page.evaluate('document.documentElement.scrollHeight > innerHeight + 2'):
                    failures.append(f'landing scrolls at {width}x{height}')
                if not page.get_by_text('Finish biology lab questions', exact=True).is_visible():
                    failures.append(f'landing demo is not prepopulated at {width}')
            page.get_by_label('What do you need to do?').fill('Read chapter five')
            page.get_by_role('button', name='Add to sample day').click()
            if not page.get_by_text('Read chapter five', exact=True).is_visible():
                failures.append('landing sample task did not appear')
            if page.get_by_role('link', name='About').get_attribute('href') != '/about':
                failures.append('About does not open its own page')
            page.goto(origin + '/about')
            if not page.get_by_role('heading', name='About the Developer').is_visible():
                failures.append('About page did not render')

            start_demo(context.request, origin)
            for width, height in [(1366, 768), (1440, 900), (390, 844)]:
                page.set_viewport_size({'width': width, 'height': height})
                for path in ['/dashboard', '/tasks', '/courses/plan', '/courses', '/dashboard?view=insights', '/settings', '/calendar', '/help', '/updates']:
                    response = page.goto(origin + path)
                    if response.status != 200:
                        failures.append(f'{path} returned {response.status} at {width}')
                    if page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'):
                        failures.append(f'{path} horizontal overflow at {width}')
                if width >= 1366:
                    page.goto(origin + '/dashboard')
                    if page.locator('.app-bar').evaluate('(el) => getComputedStyle(el).position') != 'fixed':
                        failures.append('desktop workspace rail is not fixed')
                    if page.locator('#main-content').evaluate('(el) => el.getBoundingClientRect().left') < 240:
                        failures.append('workspace content is underneath the rail')
                for theme in ['light','dark','high-contrast']:
                    for target in ['/dashboard','/tasks','/terms','/courses/plan','/courses','/dashboard?view=insights','/tasks/ai/new','/settings','/help','/updates','/privacy','/cookies','/accessibility','/data-deletion','/terms-of-service','/calendar']:
                        response = page.goto(origin + target)
                        if response.status >= 400: failures.append(target)
                        page.evaluate('(theme) => document.documentElement.dataset.theme=theme', theme)
                        if page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'):
                            failures.append(f'{target} overflow {theme} {width}')
                    page.goto(origin + '/dashboard')
                    if page.locator('#page-guide[open]').count(): page.keyboard.press('Escape')
                    page.locator('#workspace-tools summary').first.click(timeout=3500)
                    assert page.locator('.utility-panel').is_visible()
                    page.keyboard.press('Escape')
                    assert not page.locator('.utility-panel').is_visible()
                page.goto(origin + '/tasks')
                if page.evaluate('document.documentElement.scrollWidth > innerWidth + 1'):
                    failures.append(f'dark tasks horizontal overflow at {width}')
            page.goto(origin + '/help')
            page.get_by_label('Find a page or task').fill('calendar')
            if page.locator('[data-guide-topic]:visible').count() != 1:
                failures.append('Quick Guide does not focus one matching topic')
            browser.close()
        print(json.dumps({'failures': failures, 'javascript_errors': errors}, indent=2))
        assert not failures and not errors
    finally:
        server.shutdown()


if __name__ == '__main__':
    main()
