import os
import importlib
import tempfile
from fastapi.testclient import TestClient


def test_export_csv(tmp_path, monkeypatch):
    # create a fresh DB for the dashboard app
    db_path = str(tmp_path / "test.db")
    monkeypatch.setenv('DASHBOARD_DB', db_path)
    # import/reload the app module so it picks up env var
    appmod = importlib.import_module('services.dashboard.app')
    importlib.reload(appmod)
    # initialize DB
    appmod.init_db()
    cur = appmod._db_conn.cursor()
    # insert a sample event
    cur.execute("INSERT INTO events (event_type,channel_id,ts,raw) VALUES (?,?,?,?)",
                ('transcript', 'chan-test', 1.0, '{"text":"hello","sentiment":{"score":0.1}}'))
    appmod._db_conn.commit()

    client = TestClient(appmod.app)
    r = client.get('/export')
    assert r.status_code == 200
    text = r.text
    assert 'chan-test' in text
    assert 'transcript' in text
