from io import BytesIO

import pytest
from PIL import Image

from app import create_app
from app.extensions import db
from app.models.resume import Resume
from app.models.resume_version import ResumeVersion
from app.models.user import User


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def _login(client, app, username='remaining'):
    with app.app_context():
        user = User(username=username, name=username.title(), email=f'{username}@example.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.flush()
        resume = Resume(
            title='Versioned Resume',
            student_id=user.id,
            summary='Original summary',
            content_json={
                'personal': {
                    'name': username.title(),
                    'professional_headline': '',
                    'email': f'{username}@example.com',
                    'phone': '',
                    'location': '',
                    'linkedin': '',
                    'github': '',
                    'website': '',
                },
                'summary': 'Original summary',
                'education': [],
                'skills': [],
                'projects': [],
                'experience': [],
                'certifications': [],
                'achievements': [],
            },
            section_order=['personal', 'summary'],
            design_json={},
        )
        db.session.add(resume)
        db.session.commit()
        ids = user.id, resume.id
    with client.session_transaction() as session:
        session['user_id'] = ids[0]
    return ids


def test_profile_photo_upload_and_removal(app, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    client = app.test_client()
    user_id, _ = _login(client, app)

    image_bytes = BytesIO()
    Image.new('RGB', (80, 80), 'teal').save(image_bytes, format='PNG')
    image_bytes.seek(0)
    response = client.post(
        '/auth/profile/photo',
        data={'photo': (image_bytes, 'profile.png')},
        content_type='multipart/form-data',
    )
    assert response.status_code == 200
    assert response.get_json()['profile_image'].startswith('/static/uploads/profile_images/')

    response = client.delete('/auth/profile/photo')
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(User, user_id).profile_image is None


def test_resume_versions_can_be_saved_and_restored(app):
    client = app.test_client()
    _, resume_id = _login(client, app)

    response = client.post(f'/resumes/{resume_id}/versions')
    assert response.status_code == 201

    response = client.put(f'/resumes/{resume_id}', json={
        'data': {
            'personal': {'name': 'Updated', 'email': 'remaining@example.com'},
            'summary': 'Updated summary',
        },
        'section_order': ['personal', 'summary'],
    })
    assert response.status_code == 200

    response = client.post(f'/resumes/{resume_id}/versions/1/restore')
    assert response.status_code == 200
    assert response.get_json()['resume']['summary'] == 'Original summary'

    with app.app_context():
        assert db.session.query(ResumeVersion).filter_by(resume_id=resume_id).count() == 1


def test_account_data_export_and_deletion(app):
    client = app.test_client()
    user_id, resume_id = _login(client, app)

    response = client.get('/auth/account/export')
    assert response.status_code == 200
    assert response.get_json()['account']['id'] == user_id
    assert len(response.get_json()['resumes']) == 1

    response = client.delete('/auth/account', json={'confirmed': True})
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(User, user_id) is None
        assert db.session.get(Resume, resume_id) is None


def test_missing_product_pages_render(app):
    client = app.test_client()
    assert client.get('/').status_code == 200
    assert client.get('/about').status_code == 200
    assert client.get('/resumes/create').status_code == 302
