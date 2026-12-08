import numpy as np
import pytest

from app.core.config import EMBEDDING_DIMENSION
from app.services.face_matching import (
    EMBEDDING_MODEL_NAME,
    EMBEDDING_MODEL_VERSION,
    EMBEDDING_VERSION,
    FaceMatchingError,
    FaceMatchingService,
)


def make_vector(values=None):
    if values is None:
        values = [0.5] * EMBEDDING_DIMENSION
    return values


class TestFaceMatchingServiceValidation:
    def test_match_with_empty_enrolled_embedding_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=[],
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "INVALID_EMBEDDING"

    def test_match_with_empty_probe_embedding_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=make_vector(),
                probe_embedding=[],
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "INVALID_EMBEDDING"

    def test_match_with_none_embedding_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=None,
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "INVALID_EMBEDDING"

    def test_match_with_wrong_dimension_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=[0.1] * 64,
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "EMBEDDING_DIMENSION_MISMATCH"

    def test_match_with_nan_embedding_raises(self):
        service = FaceMatchingService()

        bad = [float("nan")] * EMBEDDING_DIMENSION

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=bad,
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "INVALID_EMBEDDING_VALUES"

    def test_match_with_zero_vector_raises(self):
        service = FaceMatchingService()

        zero = [0.0] * EMBEDDING_DIMENSION

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=zero,
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "INVALID_EMBEDDING_VALUES"

    def test_match_with_wrong_model_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=make_vector(),
                probe_embedding=make_vector(),
                model="wrong-model",
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "MODEL_VERSION_MISMATCH"

    def test_match_with_wrong_model_version_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=make_vector(),
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version="wrong-version",
                embedding_version=EMBEDDING_VERSION,
            )

        assert exc.value.code == "MODEL_VERSION_MISMATCH"

    def test_match_with_wrong_embedding_version_raises(self):
        service = FaceMatchingService()

        with pytest.raises(FaceMatchingError) as exc:
            service.match(
                enrolled_embedding=make_vector(),
                probe_embedding=make_vector(),
                model=EMBEDDING_MODEL_NAME,
                model_version=EMBEDDING_MODEL_VERSION,
                embedding_version=99,
            )

        assert exc.value.code == "EMBEDDING_VERSION_MISMATCH"


class TestFaceMatchingServiceCosineSimilarity:
    def test_identical_vectors_produce_similarity_one(self):
        service = FaceMatchingService()
        vec = make_vector()

        result = service.match(
            enrolled_embedding=vec,
            probe_embedding=list(vec),
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result["match"] is True
        assert result["similarity"] == pytest.approx(1.0, abs=1e-9)
        assert result["threshold"] == 0.363
        assert result["model"] == EMBEDDING_MODEL_NAME
        assert result["modelVersion"] == EMBEDDING_MODEL_VERSION
        assert result["embeddingVersion"] == EMBEDDING_VERSION

    def test_opposite_vectors_produce_similarity_minus_one(self):
        service = FaceMatchingService()
        vec = make_vector([0.5] * EMBEDDING_DIMENSION)
        opp = make_vector([-0.5] * EMBEDDING_DIMENSION)

        result = service.match(
            enrolled_embedding=vec,
            probe_embedding=opp,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result["match"] is False
        assert result["similarity"] == pytest.approx(-1.0, abs=1e-9)

    def test_orthogonal_vectors_produce_similarity_zero(self):
        service = FaceMatchingService()
        vec_a = make_vector([1.0] + [0.0] * (EMBEDDING_DIMENSION - 1))
        vec_b = make_vector([0.0] + [1.0] + [0.0] * (EMBEDDING_DIMENSION - 2))

        result = service.match(
            enrolled_embedding=vec_a,
            probe_embedding=vec_b,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result["match"] is False
        assert result["similarity"] == pytest.approx(0.0, abs=1e-9)

    def test_similarity_at_threshold_is_match(self):
        service = FaceMatchingService()
        # Two vectors with cosine similarity exactly at threshold
        threshold = 0.363
        vec_a = [1.0] + [0.0] * (EMBEDDING_DIMENSION - 1)
        # Construct vec_b so that dot(a,b) = threshold * |a| * |b|
        # Since |a| = 1, we need dot = threshold * |b|
        # Let b = [threshold, sqrt(1-threshold^2), 0, ...]
        import math
        b0 = threshold
        b1 = math.sqrt(1.0 - threshold * threshold)
        vec_b = [b0, b1] + [0.0] * (EMBEDDING_DIMENSION - 2)

        result = service.match(
            enrolled_embedding=vec_a,
            probe_embedding=vec_b,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result["match"] is True
        assert result["similarity"] == pytest.approx(threshold, abs=1e-6)

    def test_similarity_below_threshold_is_not_match(self):
        service = FaceMatchingService()
        vec_a = [1.0] + [0.0] * (EMBEDDING_DIMENSION - 1)
        vec_b = [0.0, 1.0] + [0.0] * (EMBEDDING_DIMENSION - 2)

        result = service.match(
            enrolled_embedding=vec_a,
            probe_embedding=vec_b,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result["match"] is False
        assert result["similarity"] == pytest.approx(0.0, abs=1e-9)
        assert result["similarity"] < result["threshold"]

    def test_comparison_is_symmetric(self):
        service = FaceMatchingService()
        vec_a = [0.3, 0.7] + [0.0] * (EMBEDDING_DIMENSION - 2)
        vec_b = [0.8, 0.2] + [0.0] * (EMBEDDING_DIMENSION - 2)

        result_ab = service.match(
            enrolled_embedding=vec_a,
            probe_embedding=vec_b,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )
        result_ba = service.match(
            enrolled_embedding=vec_b,
            probe_embedding=vec_a,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result_ab["similarity"] == pytest.approx(result_ba["similarity"], abs=1e-9)
        assert result_ab["match"] == result_ba["match"]

    def test_non_unit_vectors_are_normalized_for_similarity(self):
        service = FaceMatchingService()
        vec_a = [2.0, 0.0] + [0.0] * (EMBEDDING_DIMENSION - 2)
        vec_b = [1.0, 0.0] + [0.0] * (EMBEDDING_DIMENSION - 2)

        result = service.match(
            enrolled_embedding=vec_a,
            probe_embedding=vec_b,
            model=EMBEDDING_MODEL_NAME,
            model_version=EMBEDDING_MODEL_VERSION,
            embedding_version=EMBEDDING_VERSION,
        )

        assert result["similarity"] == pytest.approx(1.0, abs=1e-9)
        assert result["match"] is True

    def test_get_matching_service_returns_singleton(self):
        from app.services.face_matching import get_matching_service

        s1 = get_matching_service()
        s2 = get_matching_service()
        assert s1 is s2
