import base64
from fastapi.testclient import TestClient
from scholartrace.web import app


def test_local_workflow(tmp_path, monkeypatch):
    monkeypatch.setenv('SCHOLARTRACE_DB', str(tmp_path / 'web.sqlite'))
    client = TestClient(app)
    assert client.get('/').status_code == 200
    raw = base64.b64encode(b'Graph models aggregate node features.').decode()
    assert client.post('/api/import', json={'name':'example.txt','data':raw}).status_code == 200
    assert len(client.get('/api/library').json()) == 1
    r = client.post('/api/draft', json={'query':'graph'})
    assert r.status_code == 200 and r.json()['report']['status']=='EVIDENCE_FOUND'
    assert client.post('/api/draft', json={'query':'unknownzz'}).json()['report']['status']=='INSUFFICIENT_EVIDENCE'
    assert client.post('/api/import', json={'name':'example.exe','data':raw}).status_code==400
