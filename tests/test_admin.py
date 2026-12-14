import pytest

from app import create_app
from app.extensions import db
from app.models.admin import Admin
from app.models.resume import Resume
from app.models.user import User


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def _create_users(app):
    with app.app_context():
        admin = User(username='admin', name='Admin', email='admin@example.com', role='admin')
        admin.set_password('password')
        student = User(username='student', name='Student', email='student@example.com')
        student.set_password('password')
        db.session.add_all([admin, student])
        db.session.flush()
        db.session.add(Admin(user_id=admin.id, role='admin', is_active=True))
        resume = Resume(title='Student Resume', student_id=student.id)
        db.session.add(resume)
        db.session.commit()
        return admin.id, student.id, resume.id


def _login(client, user_id):
    with client.session_transaction() as session:
        session['user_id'] = user_id


def test_only_admin_profile_can_access_admin_dashboard(app):
    admin_id, student_id, _ = _create_users(app)
    client = app.test_client()

    _login(client, student_id)
    assert client.get('/admin/dashboard').status_code == 403

    _login(client, admin_id)
    response = client.get('/admin/dashboard')
    assert response.status_code == 200
    assert b'System overview' in response.data


def test_admin_can_delete_a_record(app):
    admin_id, _, resume_id = _create_users(app)
    client = app.test_client()
    _login(client, admin_id)

    response = client.delete(f'/admin/records/resumes/{resume_id}')

    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(Resume, resume_id) is None
