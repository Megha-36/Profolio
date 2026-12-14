from app import create_app


def test_root_landing_page_and_about_render():
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SECRET_KEY': 'test-secret',
    })
    client = app.test_client()

    response = client.get('/')
    assert response.status_code == 200
    assert b'Your Next Opportunity' in response.data
    assert client.get('/about').status_code == 200
    assert client.get('/health').get_json() == {'status': 'ok'}
