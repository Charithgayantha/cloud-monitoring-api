import os
os.environ['DATABASE_URL'] = 'sqlite:///:memory:'

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import OperationalError
from app.database import Base, get_db
from app.main import app

@pytest.fixture
def client():
    engine = create_engine('sqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)
    def override():
        with session() as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

def test_root(client):
    assert client.get('/').status_code == 200

def test_health(client):
    assert client.get('/health').json() == {'status': 'healthy'}

def test_readiness(client):
    assert client.get('/ready').json() == {'status': 'ready', 'database': 'connected'}

def test_create_service(client):
    response = client.post('/services', json={'name': 'Test API', 'status': 'healthy'})
    assert response.status_code == 201
    assert response.json()['name'] == 'Test API'

def test_invalid_status(client):
    assert client.post('/services', json={'name': 'Invalid API', 'status': 'invalid'}).status_code == 422

def test_service_not_found(client):
    assert client.get('/services/999999').status_code == 404

def test_update_service(client):
    created = client.post('/services', json={'name': 'Update Test API'}).json()
    response = client.patch(f"/services/{created['id']}", json={'status': 'degraded'})
    assert response.status_code == 200
    assert response.json()['status'] == 'degraded'

def test_delete_service(client):
    created = client.post('/services', json={'name': 'Delete Test API'}).json()
    url = f"/services/{created['id']}"
    assert client.delete(url).status_code == 200
    assert client.get(url).status_code == 404

def test_list_and_summary(client):
    client.post('/services', json={'name': 'API'})
    client.post('/services', json={'name': 'DB', 'status': 'unhealthy'})
    assert len(client.get('/services').json()) == 2
    assert client.get('/summary').json() == {'total': 2, 'healthy': 1, 'unhealthy': 1, 'degraded': 0}

def test_database_unavailable(client):
    class BrokenSession:
        def execute(self, *args):
            raise OperationalError('SELECT 1', {}, Exception('offline'))
    app.dependency_overrides[get_db] = lambda: BrokenSession()
    assert client.get('/ready').status_code == 503
    assert client.get('/health').status_code == 200
