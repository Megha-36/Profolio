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


def test_user_can_register_login_and_logout(app):
    client = app.test_client()

    response = client.post('/auth/register', data={
        'name': 'Alice',
        'username': 'alice',
        'email': 'alice@example.com',
        'password': 'password123',
    })
    assert response.status_code == 302

    response = client.post('/auth/login', data={
        'username': 'alice',
        'password': 'password123',
    })
    assert response.status_code == 302
    assert response.headers['Location'].endswith('/chat')

    response = client.get('/auth/logout')
    assert response.status_code == 302
    assert client.get('/resumes/dashboard').status_code == 302


def test_registration_rejects_invalid_email_and_short_password(app):
    client = app.test_client()

    response = client.post('/auth/register', data={
        'name': 'Alice',
        'username': 'alice',
        'email': 'invalid',
        'password': 'short',
    })

    assert response.status_code == 200
    assert b'at least 8 characters' in response.data

    response = client.post('/auth/register', data={
        'name': 'Alice',
        'username': 'alice',
        'email': 'invalid',
        'password': 'password123',
    })
    assert response.status_code == 200
    assert b'valid email' in response.data
