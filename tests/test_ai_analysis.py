import pytest

from app import create_app
from app.extensions import db
from app.models.ats_analysis import ATSAnalysis
from app.models.chat_message import ChatMessage
from app.models.job_description import JobDescription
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


def _create_resume(app):
    with app.app_context():
        user = User(username='analyst', name='Analyst', email='analyst@example.com')
        user.set_password('password')
        db.session.add(user)
        db.session.flush()
        resume = Resume(
            title='Analyst Resume',
            student_id=user.id,
            summary='Built Python automation.',
            content_json={
                'personal': {
                    'name': 'Analyst',
                    'professional_headline': 'Python Developer',
                    'email': 'analyst@example.com',
                    'phone': '',
                    'location': '',
                    'linkedin': '',
                    'github': '',
                    'website': '',
                },
                'summary': 'Built Python automation.',
                'education': [],
                'skills': [{'skill_name': 'Python', 'skill_category': 'Technical', 'proficiency_level': 'Advanced'}],
                'projects': [],
                'experience': [],
                'certifications': [],
                'achievements': [],
            },
            section_order=['personal', 'summary', 'skills'],
            design_json={},
        )
        db.session.add(resume)
        db.session.commit()
        return user.id, resume.id


def _login(client, user_id):
    with client.session_transaction() as session:
        session['user_id'] = user_id


def test_job_description_analysis_is_persisted(app):
    user_id, resume_id = _create_resume(app)
    client = app.test_client()
    _login(client, user_id)

    response = client.post(f'/analysis/resumes/{resume_id}', json={
        'title': 'Python Engineer',
        'company': 'Example',
        'content': 'We need a Python engineer with SQL and Docker experience.',
    })

    assert response.status_code == 201
    payload = response.get_json()
    assert 'python' in payload['analysis']['matched_keywords']
    assert 'sql' in payload['analysis']['missing_keywords']
    assert 'sql' in payload['analysis']['required_keywords']
    assert 'not a guarantee' in payload['disclaimer']

    with app.app_context():
        assert db.session.query(JobDescription).filter_by(resume_id=resume_id).count() == 1
        assert db.session.query(ATSAnalysis).filter_by(resume_id=resume_id).count() == 1


def test_ai_suggestion_requires_explicit_approval(app, monkeypatch):
    user_id, resume_id = _create_resume(app)
    client = app.test_client()
    _login(client, user_id)

    monkeypatch.setattr(
        'app.chat.routes.optimize_resume_content',
        lambda data, task, section: {
            'suggestion': 'Built repeatable Python automation.',
            'rationale': 'Improves clarity.',
            'missing_information': [],
            'editable': True,
        },
    )

    response = client.post('/chat/optimize', json={
        'resume_id': resume_id,
        'task': 'summary',
    })
    assert response.status_code == 200
    assert response.get_json()['saved'] is False
    with app.app_context():
        assert db.session.query(ChatMessage).filter_by(student_id=user_id).count() == 1

    with app.app_context():
        assert db.session.get(Resume, resume_id).summary == 'Built Python automation.'

    response = client.post('/chat/approve', json={
        'resume_id': resume_id,
        'approved': True,
        'patches': [{
            'section': 'summary',
            'key': 'summary',
            'value': 'Built repeatable Python automation.',
        }],
    })
    assert response.status_code == 200

    with app.app_context():
        assert db.session.get(Resume, resume_id).summary == 'Built repeatable Python automation.'


def test_ai_approval_without_confirmation_is_rejected(app):
    user_id, resume_id = _create_resume(app)
    client = app.test_client()
    _login(client, user_id)

    response = client.post('/chat/approve', json={
        'resume_id': resume_id,
        'patches': [{
            'section': 'summary',
            'key': 'summary',
            'value': 'A changed summary',
        }],
    })

    assert response.status_code == 400
