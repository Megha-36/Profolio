import pytest

from app import create_app
from app.extensions import db
from app.models.user import User


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def test_student_can_create_and_list_resume(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    client = app.test_client()
    with app.app_context():
        user = User(username='bob', name='Bob', email='bob@example.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    with client.session_transaction() as session:
        session['user_id'] = user_id

    response = client.post('/resumes', json={
        'title': 'Software Engineer Resume',
        'data': {
            'personal': {'name': 'Bob', 'email': 'bob@example.com'},
            'summary': 'Experienced backend engineer',
            'skills': [{'skill_name': 'Python'}],
        },
    })
    assert response.status_code == 201

    response = client.get('/resumes')
    assert response.status_code == 200
    assert len(response.get_json()['resumes']) == 1
