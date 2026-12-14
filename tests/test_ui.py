import pytest

from app import create_app


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def test_core_pages_render_and_registration_reaches_workspace(app):
    client = app.test_client()

    assert client.get('/auth/login').status_code == 200
    assert client.get('/auth/register').status_code == 200
    assert client.get('/chat').status_code == 200

    response = client.post('/auth/register', data={
        'name': 'UI Student',
        'username': 'ui-student',
        'email': 'ui-student@example.com',
        'password': 'password123',
    })
    assert response.status_code == 302
    assert client.get('/resumes/dashboard').status_code == 200
    assert client.get('/resumes/templates').status_code == 200


def test_security_headers_are_applied(app):
    response = app.test_client().get('/auth/login')
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
    assert 'Content-Security-Policy' in response.headers
