import pytest
from fastapi.testclient import TestClient

from app.core.config import EMBEDDING_DIMENSION


class TestLivenessAPI:
    def test_liveness_check_missing_api_key(self, client: TestClient, valid_large_image_bytes: bytes):
        """Liveness check without API key should return 401."""
        response = client.post(
            "/api/v1/face-service/liveness/check",
            files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "MISSING_API_KEY"

    def test_liveness_check_invalid_api_key(self, client: TestClient, valid_large_image_bytes: bytes):
        """Liveness check with invalid API key should return 401."""
        response = client.post(
            "/api/v1/face-service/liveness/check",
            files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
            headers={"X-API-Key": "wrong-key"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["detail"]["code"] == "INVALID_API_KEY"

    def test_liveness_check_with_api_key_no_face(self, client: TestClient, valid_large_image_bytes: bytes):
        """Liveness check with valid API key but no face should return 400."""
        response = client.post(
            "/api/v1/face-service/liveness/check",
            files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
            headers={"X-API-Key": "dev-api-key-change-me"},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "FACE_NOT_DETECTED"

    def test_liveness_check_empty_file(self, client: TestClient, empty_bytes: bytes):
        """Empty file should be rejected."""
        response = client.post(
            "/api/v1/face-service/liveness/check",
            files={"file": ("empty.jpg", empty_bytes, "image/jpeg")},
            headers={"X-API-Key": "dev-api-key-change-me"},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "EMPTY_FILE"

    def test_liveness_check_invalid_image(self, client: TestClient):
        """Invalid image bytes should be rejected."""
        response = client.post(
            "/api/v1/face-service/liveness/check",
            files={"file": ("test.jpg", b"\x00\x01\x02\x03not_an_image", "image/jpeg")},
            headers={"X-API-Key": "dev-api-key-change-me"},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_IMAGE"

    def test_combined_verify_missing_api_key(self, client: TestClient, valid_large_image_bytes: bytes):
        """Combined verify without API key should return 401."""
        response = client.post(
            "/api/v1/face-service/verify/combined",
            files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
        )
        assert response.status_code == 401

    def test_combined_verify_with_api_key_no_face(self, client: TestClient, valid_large_image_bytes: bytes):
        """Combined verify with valid API key but no face should return 400."""
        response = client.post(
            "/api/v1/face-service/verify/combined",
            files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
            headers={"X-API-Key": "dev-api-key-change-me"},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "FACE_NOT_DETECTED"

    def test_combined_verify_empty_file(self, client: TestClient, empty_bytes: bytes):
        """Combined verify with empty file should return 400."""
        response = client.post(
            "/api/v1/face-service/verify/combined",
            files={"file": ("empty.jpg", empty_bytes, "image/jpeg")},
            headers={"X-API-Key": "dev-api-key-change-me"},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "EMPTY_FILE"
