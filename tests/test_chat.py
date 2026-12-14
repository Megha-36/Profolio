import pytest

from app import create_app
from app.extensions import db
from app.models.chat_message import ChatMessage
from app.models.user import User


@pytest.fixture()
def app():
    application = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    yield application


def test_chat_messages_can_be_saved_and_retrieved(app, monkeypatch):
    monkeypatch.setattr('app.chat.routes.retrieve_context', lambda message: None)
    monkeypatch.setattr(
        'app.chat.routes.ask',
        lambda message, history=None, context=None: (
            'I can help with that.',
            {},
            {},
        ),
    )
    client = app.test_client()
    with app.app_context():
        user = User(username='carol', name='Carol', email='carol@example.com')
        user.set_password('password123')
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    with client.session_transaction() as session:
        session['user_id'] = user_id

    response = client.post('/chat/message', json={
        'message': 'I want a software engineering resume',
    })
    assert response.status_code == 200

    response = client.get('/chat/history')
    assert response.status_code == 200
    assert len(response.get_json()) == 2

    with app.app_context():
        assert ChatMessage.query.filter_by(student_id=user_id).count() == 2
