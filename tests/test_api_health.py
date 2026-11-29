from fastapi.testclient import TestClient

from api.index import app


def test_health_ok():
    res = TestClient(app).get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert body["index_loaded"] is False


def test_swagger_served_under_api_prefix():
    res = TestClient(app).get("/api/openapi.json")
    assert res.status_code == 200
    assert "/api/health" in res.json()["paths"]
