from fastapi.testclient import TestClient
from backend.gateway.main import app


def test_health_and_trace_id():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Trace-Id"]
