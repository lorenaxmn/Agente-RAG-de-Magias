from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_ok():
    r = client.get("/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_echo_response_model():
    r = client.post("/v1/echo", json={"message": "Alohomora", "tags": []})
    data = r.json()
    assert r.status_code == 200
    assert set(data.keys()) == {"message", "length"}  # confere o schema
