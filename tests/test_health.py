from fastapi.testclient import TestClient


def test_health_endpoint_returns_200(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200


def test_health_response_contains_expected_status(client: TestClient):
    response = client.get("/health")
    data = response.json()
    assert data["status"] == "UP"
    assert data["service"] == "mashcod-face-verification"


def test_service_info_endpoint(client: TestClient):
    response = client.get("/api/v1/face-service/info")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "mashcod-face-verification"
    assert data["version"] == "1.0.0"
    assert "description" in data
