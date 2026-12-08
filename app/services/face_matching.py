import math

import numpy as np

from app.core.config import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_MODEL_VERSION,
    EMBEDDING_VERSION,
    MATCHING_METRIC,
    MATCHING_THRESHOLD,
)
from app.core.logging import logger


class FaceMatchingError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class FaceMatchingService:
    """One-to-one face embedding matching service.

    Compares two embeddings using cosine similarity (dot product for
    L2-normalized vectors). Returns similarity score, threshold, and match decision.
    """

    def __init__(self):
        self._threshold = MATCHING_THRESHOLD
        self._metric = MATCHING_METRIC

    def validate_embedding(
        self,
        embedding: list,
        model: str,
        model_version: str,
        embedding_version: int,
        label: str,
    ) -> np.ndarray:
        """Validate an embedding vector and return it as a numpy array.

        Checks:
        - Non-empty
        - Correct dimension
        - Finite values (no NaN/inf)
        - Non-zero vector
        - Model/version compatibility
        """
        if embedding is None or len(embedding) == 0:
            raise FaceMatchingError(
                "INVALID_EMBEDDING",
                f"{label} embedding is empty or None",
            )

        if model != EMBEDDING_MODEL_NAME:
            raise FaceMatchingError(
                "MODEL_VERSION_MISMATCH",
                f"{label} model '{model}' does not match expected '{EMBEDDING_MODEL_NAME}'",
            )

        if model_version != EMBEDDING_MODEL_VERSION:
            raise FaceMatchingError(
                "MODEL_VERSION_MISMATCH",
                f"{label} modelVersion '{model_version}' does not match expected '{EMBEDDING_MODEL_VERSION}'",
            )

        if embedding_version != EMBEDDING_VERSION:
            raise FaceMatchingError(
                "EMBEDDING_VERSION_MISMATCH",
                f"{label} embeddingVersion {embedding_version} does not match expected {EMBEDDING_VERSION}",
            )

        try:
            vector = np.asarray(embedding, dtype=np.float64)
        except (ValueError, TypeError) as exc:
            raise FaceMatchingError(
                "INVALID_EMBEDDING",
                f"{label} embedding contains non-numeric values",
            ) from exc

        if vector.shape[0] != EMBEDDING_DIMENSION:
            raise FaceMatchingError(
                "EMBEDDING_DIMENSION_MISMATCH",
                f"{label} embedding dimension {vector.shape[0]} does not match expected {EMBEDDING_DIMENSION}",
            )

        if not np.all(np.isfinite(vector)):
            raise FaceMatchingError(
                "INVALID_EMBEDDING_VALUES",
                f"{label} embedding contains NaN or infinity values",
            )

        vector_norm = float(np.linalg.norm(vector))
        if vector_norm == 0.0:
            raise FaceMatchingError(
                "INVALID_EMBEDDING_VALUES",
                f"{label} embedding is a zero vector",
            )

        return vector

    def cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors.

        For L2-normalized vectors, this is equivalent to the dot product.
        """
        dot = float(np.dot(a, b))
        norm_a = float(np.linalg.norm(a))
        norm_b = float(np.linalg.norm(b))

        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0

        return dot / (norm_a * norm_b)

    def match(
        self,
        enrolled_embedding: list,
        probe_embedding: list,
        model: str,
        model_version: str,
        embedding_version: int,
    ) -> dict:
        """Compare two embeddings one-to-one.

        Returns a dict with match, similarity, threshold, model, modelVersion, embeddingVersion.
        """
        # Validate both embeddings
        enrolled = self.validate_embedding(
            enrolled_embedding, model, model_version, embedding_version, "enrolled"
        )
        probe = self.validate_embedding(
            probe_embedding, model, model_version, embedding_version, "probe"
        )

        # Compute similarity
        if self._metric.lower() == "cosine":
            similarity = self.cosine_similarity(enrolled, probe)
        else:
            raise FaceMatchingError(
                "UNSUPPORTED_METRIC",
                f"Unsupported matching metric: {self._metric}",
            )

        # Clamp similarity to [-1, 1] for safety
        similarity = max(-1.0, min(1.0, similarity))

        # Make match decision
        is_match = bool(similarity >= self._threshold)

        logger.info(
            "Embedding match: similarity=%.6f threshold=%.3f match=%s metric=%s",
            similarity,
            self._threshold,
            is_match,
            self._metric,
        )

        return {
            "match": is_match,
            "similarity": similarity,
            "threshold": self._threshold,
            "model": EMBEDDING_MODEL_NAME,
            "modelVersion": EMBEDDING_MODEL_VERSION,
            "embeddingVersion": EMBEDDING_VERSION,
        }


# Module-level singleton
matching_service = FaceMatchingService()


def get_matching_service() -> FaceMatchingService:
    return matching_service
