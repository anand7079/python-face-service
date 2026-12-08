import numpy as np
import pytest

from app.services.face_embedding import (
    EMBEDDING_DIMENSION,
    FaceEmbeddingError,
    FaceEmbeddingService,
)


def make_valid_embedding() -> list:
    return [0.1] * EMBEDDING_DIMENSION


class TestFaceEmbeddingServiceValidation:
    def test_generate_embedding_when_model_not_loaded_raises(self):
        service = FaceEmbeddingService()
        assert service.is_loaded() is False

        with pytest.raises(FaceEmbeddingError) as exc:
            service.generate_embedding(np.zeros((100, 100, 3), dtype=np.uint8))

        assert exc.value.code == "MODEL_NOT_LOADED"

    def test_generate_embedding_with_empty_crop_raises(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        with pytest.raises(FaceEmbeddingError) as exc:
            service.generate_embedding(np.array([], dtype=np.uint8))

        assert exc.value.code == "INVALID_INPUT"

    def test_generate_embedding_with_none_crop_raises(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        with pytest.raises(FaceEmbeddingError) as exc:
            service.generate_embedding(None)

        assert exc.value.code == "INVALID_INPUT"

    def test_generate_embedding_with_wrong_dimension_raises(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        class FakeRecognizer:
            def feature(self, input_array):
                return np.zeros((64,), dtype=np.float32)

        service._recognizer = FakeRecognizer()

        with pytest.raises(FaceEmbeddingError) as exc:
            service.generate_embedding(np.zeros((100, 100, 3), dtype=np.uint8))

        assert exc.value.code == "EMBEDDING_DIMENSION_MISMATCH"

    def test_generate_embedding_with_nan_raises(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        bad = np.full((EMBEDDING_DIMENSION,), np.nan, dtype=np.float32)

        class FakeRecognizer:
            def feature(self, input_array):
                return bad

        service._recognizer = FakeRecognizer()

        with pytest.raises(FaceEmbeddingError) as exc:
            service.generate_embedding(np.zeros((100, 100, 3), dtype=np.uint8))

        assert exc.value.code == "INVALID_EMBEDDING_VALUES"

    def test_generate_embedding_with_zero_vector_raises(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        class FakeRecognizer:
            def feature(self, input_array):
                return np.zeros((EMBEDDING_DIMENSION,), dtype=np.float32)

        service._recognizer = FakeRecognizer()

        with pytest.raises(FaceEmbeddingError) as exc:
            service.generate_embedding(np.zeros((100, 100, 3), dtype=np.uint8))

        assert exc.value.code == "INVALID_EMBEDDING_VALUES"

    def test_generate_embedding_returns_l2_normalized_vector(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        raw = np.array([3.0, 4.0] + [0.0] * (EMBEDDING_DIMENSION - 2), dtype=np.float32)

        class FakeRecognizer:
            def feature(self, input_array):
                return raw

        service._recognizer = FakeRecognizer()

        result = service.generate_embedding(np.zeros((100, 100, 3), dtype=np.uint8))

        assert len(result) == EMBEDDING_DIMENSION
        norm = float(np.linalg.norm(np.array(result, dtype=np.float64)))
        assert abs(norm - 1.0) < 1e-9
        assert abs(result[0] - 0.6) < 1e-6
        assert abs(result[1] - 0.8) < 1e-6

    def test_generate_embedding_returns_finite_values(self, monkeypatch):
        service = FaceEmbeddingService()
        service._loaded = True

        raw = np.random.randn(EMBEDDING_DIMENSION).astype(np.float32)

        class FakeRecognizer:
            def feature(self, input_array):
                return raw

        service._recognizer = FakeRecognizer()

        result = service.generate_embedding(np.zeros((100, 100, 3), dtype=np.uint8))

        assert len(result) == EMBEDDING_DIMENSION
        assert all(np.isfinite(v) for v in result)

    def test_is_loaded_before_load(self):
        service = FaceEmbeddingService()
        assert service.is_loaded() is False

    def test_get_embedding_service_returns_singleton(self):
        from app.services.face_embedding import get_embedding_service

        s1 = get_embedding_service()
        s2 = get_embedding_service()
        assert s1 is s2
