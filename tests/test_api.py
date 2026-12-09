from fastapi.testclient import TestClient
from app.main import app


def test_health():
    with TestClient(app) as client:
        result = client.get("/health")
        assert result.status_code == 200
        assert result.json()["status"] == "ok"


def test_not_implemented():
    with TestClient(app) as client:
        assert client.get("/api/v1/watch/naruto-bjfend/1/sub").status_code == 501
        assert client.get("/api/v1/resolve/mal/20").status_code == 501
