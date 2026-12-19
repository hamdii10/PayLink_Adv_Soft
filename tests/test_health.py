from fastapi.testclient import TestClient
from app.main import create_app
from app.db import Database

def test_health(tmp_path):
    with TestClient(create_app(Database(str(tmp_path / "test.db")))) as client:
        assert client.get("/health").json()["status"] == "ok"
