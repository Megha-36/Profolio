import pytest

from app import create_app
from app.extensions import db
from app.models.resume import Resume
from app.models.resume_template import ResumeTemplate
from app.models.user import User


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def _login(client, app, username='student'):
    with app.app_context():
        user = User(
            username=username,
            name=username.title(),
            email=f'{username}@example.com',
        )
        user.set_password('password')
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    with client.session_transaction() as session:
        session['user_id'] = user_id
    return user_id


def _payload(summary='A verified summary'):
    return {
        'title': 'Software Resume',
        'data': {
            'personal': {
                'name': 'Test Student',
                'email': 'student@example.com',
                'professional_headline': 'Python Developer',
            },
            'summary': summary,
            'education': [{
                'institution_name': 'Test University',
                'degree': 'B.Tech',
            }],
            'skills': [{'skill_name': 'Python', 'skill_category': 'Technical'}],
            'projects': [],
            'experience': [],
            'certifications': [],
            'achievements': [],
        },
    }


def test_resume_editor_autosaves_and_persists_sections(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    client = app.test_client()
    _login(client, app)

    response = client.post('/resumes', json=_payload())
    assert response.status_code == 201
    resume_id = response.get_json()['resume']['id']

    response = client.put(f'/resumes/{resume_id}', json={
        **_payload('Updated summary'),
        'section_order': ['personal', 'summary', 'skills'],
    })
    assert response.status_code == 200
    assert response.get_json()['resume']['summary'] == 'Updated summary'

    with app.app_context():
        resume = db.session.get(Resume, resume_id)
        assert resume.content_json['summary'] == 'Updated summary'
        assert resume.education[0].institution_name == 'Test University'
        assert resume.skills[0].skill_name == 'Python'


def test_resume_editor_rejects_invalid_contact_without_overwriting(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    client = app.test_client()
    _login(client, app)
    response = client.post('/resumes', json=_payload())
    resume_id = response.get_json()['resume']['id']

    invalid = _payload('Should not persist')
    invalid['data']['personal']['email'] = 'not-an-email'
    response = client.put(f'/resumes/{resume_id}', json=invalid)

    assert response.status_code == 400
    assert 'Personal email is invalid.' in response.get_json()['details']
    with app.app_context():
        assert db.session.get(Resume, resume_id).summary == 'A verified summary'


def test_student_cannot_access_another_students_resume(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    client = app.test_client()
    owner_id = _login(client, app, 'owner')
    response = client.post('/resumes', json=_payload())
    resume_id = response.get_json()['resume']['id']

    other_id = _login(client, app, 'other')
    assert other_id != owner_id
    response = client.get(f'/resumes/{resume_id}')

    assert response.status_code == 403


def test_student_can_rename_and_duplicate_resume(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    client = app.test_client()
    _login(client, app)
    response = client.post('/resumes', json=_payload())
    resume_id = response.get_json()['resume']['id']

    response = client.patch(f'/resumes/{resume_id}/rename', json={'title': 'Renamed Resume'})
    assert response.status_code == 200
    assert response.get_json()['resume']['title'] == 'Renamed Resume'

    response = client.post(f'/resumes/{resume_id}/duplicate')
    assert response.status_code == 201
    assert response.get_json()['resume']['title'] == 'Renamed Resume (Copy)'


def test_profile_type_and_target_role_persist_and_validate(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    client = app.test_client()
    _login(client, app)
    payload = _payload()
    payload.update(resume_type='intern', target_role='Backend Engineer')

    response = client.post('/resumes', json=payload)
    assert response.status_code == 201
    resume_id = response.get_json()['resume']['id']
    assert response.get_json()['resume']['resume_type'] == 'intern'
    assert response.get_json()['resume']['target_role'] == 'Backend Engineer'

    response = client.put(f'/resumes/{resume_id}', json={'data': payload['data']})
    assert response.status_code == 200
    assert response.get_json()['resume']['resume_type'] == 'intern'
    assert response.get_json()['resume']['target_role'] == 'Backend Engineer'

    response = client.put(f'/resumes/{resume_id}', json={
        'data': payload['data'],
        'resume_type': 'invented',
    })
    assert response.status_code == 400
    assert 'Profile type is invalid.' in response.get_json()['details']


def test_editor_uses_template_layout_for_preview_styles(app, monkeypatch):
    monkeypatch.setattr(
        'app.resume.routes._generate_initial_exports',
        lambda resume, data: (None, None),
    )
    with app.app_context():
        template = ResumeTemplate(
            slug='executive-pro',
            name='Executive Pro',
            description='Executive layout',
            layout='executive',
            config_json={'accent': '#123b5d', 'font': 'Georgia'},
            is_active=True,
        )
        db.session.add(template)
        db.session.commit()
        template_id = template.id

    client = app.test_client()
    _login(client, app)
    payload = _payload()
    payload['template_id'] = template_id
    response = client.post('/resumes', json=payload)
    assert response.status_code == 201
    resume_id = response.get_json()['resume']['id']

    editor = client.get(f'/resumes/{resume_id}/editor')
    assert editor.status_code == 200
    assert b"data-template='executive'" in editor.data
    assert b'data-layout="executive"' in editor.data
