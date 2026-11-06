import os
from starlette.testclient import TestClient
from hkm_task_hub.auth import Principal
from hkm_task_hub.store import TaskStore
from hkm_task_hub.dashboard import make_app


def test_board_requires_token_and_filters_cloud(monkeypatch):
    monkeypatch.setenv("HKM_OPERATOR_TOKEN", "op-" + "o" * 40)
    monkeypatch.setenv("HKM_CLOUD_READER_TOKEN", "cloud-" + "c" * 40)
    db = TaskStore("sqlite+pysqlite:///:memory:")
    op = Principal("operator", "operator")
    db.capture(op, title="private")
    db.capture(op, title="cloud", sensitivity="CLOUD_SAFE")
    with TestClient(make_app(db)) as c:
        assert c.get("/api/tasks").status_code == 401
        assert c.get("/api/tasks", headers={"Authorization": "Bearer wrong"}).status_code == 401
        r = c.get("/api/tasks", headers={"Authorization": "Bearer " + os.environ["HKM_OPERATOR_TOKEN"]})
        assert r.status_code == 200 and len(r.json()["tasks"]) == 2
        r = c.get("/api/tasks", headers={"Authorization": "Bearer " + os.environ["HKM_CLOUD_READER_TOKEN"]})
        assert r.status_code == 200 and len(r.json()["tasks"]) == 1
        assert r.json()["tasks"][0]["title"] == "cloud"
        assert "no-store" in r.headers["cache-control"]
