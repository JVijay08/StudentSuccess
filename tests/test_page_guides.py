from flask.testing import FlaskClient
from datetime import timedelta
from extensions import db
from models import PageGuideDismissal, User
from services.page_guides import PAGE_GUIDE_ROLLOUT_AT
from tests.account_helpers import create, csrf, login


def raw_client(app):
    return FlaskClient(app, app.response_class)


def test_guides_are_private_and_absent_from_landing(app):
    client = raw_client(app)
    html = client.get('/').get_data(as_text=True)
    for removed in ['Start tutorial', 'Start tutorial', 'landing-notebook', 'preview-steps', 'preview-courses', 'id="page-guide"']:
        assert removed not in html
    assert 'Create an account' in html and 'Sign in' in html
    assert 'landing-task-form' in html and 'js/landing.js' in html
    assert html.count('class="feature-sketch"') == 3
    assert client.get('/help').status_code == 302


def test_dismissal_persists_per_account_and_page(app):
    client = raw_client(app)
    credentials, _ = create(client)
    assert 'data-first-visit="true"' in client.get('/dashboard').get_data(as_text=True)
    token = csrf(client, '/dashboard')
    response = client.post('/help/guides/today/dismiss', data={'csrf_token': token}, headers={'Accept': 'application/json'})
    assert response.json == {'saved': True}
    assert 'data-first-visit="false"' in client.get('/dashboard').get_data(as_text=True)
    assert 'data-first-visit="true"' in client.get('/tasks').get_data(as_text=True)
    assert 'data-first-visit="true"' in client.get('/dashboard?view=insights').get_data(as_text=True)
    # A separate browser session for the same account observes the saved preference.
    second_device = raw_client(app)
    login(second_device, credentials)
    assert 'data-first-visit="false"' in second_device.get('/dashboard').get_data(as_text=True)
    other = raw_client(app)
    create(other)
    assert 'data-first-visit="true"' in other.get('/dashboard').get_data(as_text=True)
    assert client.post('/help/guides/today/dismiss', data={'csrf_token': token}).status_code == 302
    with app.app_context():
        assert PageGuideDismissal.query.count() == 1


def test_accounts_that_precede_guide_rollout_do_not_get_automatic_popups(app):
    client = raw_client(app)
    credentials, _ = create(client)
    with app.app_context():
        user = User.query.filter_by(username=credentials['username']).one()
        user.created_at = PAGE_GUIDE_ROLLOUT_AT - timedelta(seconds=1)
        db.session.commit()
    for path in ['/dashboard', '/tasks', '/courses/plan']:
        body = client.get(path).get_data(as_text=True)
        assert 'id="page-guide"' in body
        assert 'data-first-visit="false"' in body
    assert 'id="page-guide-open"' in client.get('/tasks').get_data(as_text=True)


def test_dismissal_requires_csrf_and_accepts_only_known_guides(app):
    client = raw_client(app)
    create(client)
    token = csrf(client, '/dashboard')
    assert client.post('/help/guides/today/dismiss').status_code == 400
    assert client.post('/help/guides/unknown/dismiss', data={'csrf_token': token}).status_code == 404
    assert client.get('/help/guides/today/dismiss').status_code == 405
    with app.app_context():
        assert PageGuideDismissal.query.count() == 0


def test_quick_guide_and_page_coverage(app):
    client = raw_client(app)
    create(client)
    for path in ['/dashboard', '/tasks', '/courses', '/courses/plan', '/courses/compare', '/terms', '/colleges', '/settings', '/calendar', '/updates', '/help', '/dashboard?view=insights']:
        response = client.get(path, follow_redirects=True)
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert 'id="page-guide"' in body, path
        assert 'id="page-guide-open"' in body
        assert 'Quick Guide' in body
        assert '<noscript>' in body
    help_page = client.get('/help')
    assert help_page.status_code == 200
    assert b'Prefer a hands-on walkthrough?' in help_page.data
    # GET alone does not acknowledge a card; the user chooses when to dismiss it.
    with app.app_context():
        assert PageGuideDismissal.query.count() == 0


def test_tutorial_does_not_receive_competing_popups(app):
    client = raw_client(app)
    create(client)
    client.post('/tutorial/start', data={'csrf_token': csrf(client, '/help')})
    body = client.get('/dashboard').get_data(as_text=True)
    assert 'id="page-guide"' not in body


def test_guide_preferences_deleted_with_account(app):
    client = raw_client(app)
    credentials, _ = create(client)
    client.post('/help/guides/today/dismiss', data={'csrf_token': csrf(client, '/dashboard')})
    with app.app_context():
        user = User.query.filter_by(username=credentials['username']).one()
        db.session.delete(user)
        db.session.commit()
        assert PageGuideDismissal.query.count() == 0


def test_additive_guide_table_creation_preserves_existing_account(app):
    client = raw_client(app)
    credentials, _ = create(client)
    with app.app_context():
        user = User.query.filter_by(username=credentials['username']).one()
        user_id = user.id
        user.settings.theme = 'dark'
        db.session.commit()
        # Simulate an existing installation before the guide table was introduced.
        PageGuideDismissal.__table__.drop(db.engine)
        db.create_all()
        db.create_all()
        db.session.expire_all()
        existing = db.session.get(User, user_id)
        assert existing.username == credentials['username']
        assert existing.settings.theme == 'dark'
        assert existing.profile is not None
        assert PageGuideDismissal.query.count() == 0


def test_signin_has_no_automatic_page_guide(app):
    body = raw_client(app).get('/login').get_data(as_text=True)
    assert 'id="page-guide"' not in body
    assert 'class="signin-password-wrap"' in body
    assert "Can't remember your password?" in body
