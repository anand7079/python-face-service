import pytest
from fastapi.testclient import TestClient

from app.core.config import EMBEDDING_DIMENSION, EMBEDDING_MODEL_NAME, EMBEDDING_MODEL_VERSION, EMBEDDING_VERSION


class TestVerifyEndpoint:
    def test_verify_identical_vectors_returns_match(self, client: TestClient):
        vec = [0.5] * EMBEDDING_DIMENSION
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": vec,
                "probeEmbedding": list(vec),
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["match"] is True
        assert data["similarity"] == pytest.approx(1.0, abs=1e-9)
        assert data["threshold"] == 0.363
        assert data["model"] == EMBEDDING_MODEL_NAME
        assert data["modelVersion"] == EMBEDDING_MODEL_VERSION
        assert data["embeddingVersion"] == EMBEDDING_VERSION

    def test_verify_different_vectors_returns_no_match(self, client: TestClient):
        vec_a = [1.0] + [0.0] * (EMBEDDING_DIMENSION - 1)
        vec_b = [0.0, 1.0] + [0.0] * (EMBEDDING_DIMENSION - 2)
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": vec_a,
                "probeEmbedding": vec_b,
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["match"] is False
        assert data["similarity"] == pytest.approx(0.0, abs=1e-9)

    def test_verify_wrong_dimension_returns_400(self, client: TestClient):
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": [0.1] * 64,
                "probeEmbedding": [0.1] * EMBEDDING_DIMENSION,
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "EMBEDDING_DIMENSION_MISMATCH"

    def test_verify_wrong_model_returns_400(self, client: TestClient):
        vec = [0.1] * EMBEDDING_DIMENSION
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": "wrong-model",
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": vec,
                "probeEmbedding": list(vec),
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "MODEL_VERSION_MISMATCH"

    def test_verify_wrong_model_version_returns_400(self, client: TestClient):
        vec = [0.1] * EMBEDDING_DIMENSION
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": "wrong-version",
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": vec,
                "probeEmbedding": list(vec),
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "MODEL_VERSION_MISMATCH"

    def test_verify_wrong_embedding_version_returns_400(self, client: TestClient):
        vec = [0.1] * EMBEDDING_DIMENSION
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": 99,
                "enrolledEmbedding": vec,
                "probeEmbedding": list(vec),
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "EMBEDDING_VERSION_MISMATCH"

    def test_verify_zero_vector_returns_400(self, client: TestClient):
        zero = [0.0] * EMBEDDING_DIMENSION
        vec = [0.1] * EMBEDDING_DIMENSION
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": zero,
                "probeEmbedding": vec,
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_EMBEDDING_VALUES"

    def test_verify_empty_embedding_returns_400(self, client: TestClient):
        vec = [0.1] * EMBEDDING_DIMENSION
        response = client.post(
            "/api/v1/face-service/verify",
            json={
                "model": EMBEDDING_MODEL_NAME,
                "modelVersion": EMBEDDING_MODEL_VERSION,
                "embeddingVersion": EMBEDDING_VERSION,
                "enrolledEmbedding": [],
                "probeEmbedding": vec,
            },
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_EMBEDDING"


class TestEmbeddingsEndpoint:
    def test_embeddings_no_face_returns_400(self, client: TestClient, valid_large_image_bytes: bytes):
        """A synthetic image without a face should return NO_FACE_DETECTED."""
        response = client.post(
            "/api/v1/face-service/embeddings",
            files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "NO_FACE_DETECTED"

    def test_embeddings_empty_file_returns_400(self, client: TestClient, empty_bytes: bytes):
        response = client.post(
            "/api/v1/face-service/embeddings",
            files={"file": ("empty.jpg", empty_bytes, "image/jpeg")},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "EMPTY_FILE"

    def test_embeddings_invalid_image_returns_400(self, client: TestClient):
        response = client.post(
            "/api/v1/face-service/embeddings",
            files={"file": ("test.jpg", b"\x00\x01\x02\x03not_an_image", "image/jpeg")},
        )
        assert response.status_code == 400
        data = response.json()
        assert data["detail"]["code"] == "INVALID_IMAGE"
