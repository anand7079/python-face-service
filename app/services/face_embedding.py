import math

import cv2
import numpy as np

from app.core.config import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_MODEL_PATH,
    EMBEDDING_MODEL_VERSION,
    EMBEDDING_NORMALIZATION,
    EMBEDDING_VERSION,
)
from app.core.logging import logger


class FaceEmbeddingError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class FaceEmbeddingService:
    """Face embedding generation using OpenCV SFace model.

    SFace is a lightweight face recognition model bundled with opencv-contrib.
    Produces a 128-dimensional embedding from a 112x112 BGR face crop.
    """

    INPUT_SIZE = (112, 112)

    def __init__(self):
        self._recognizer = None
        self._model_path = None
        self._loaded = False

    def load(self) -> None:
        """Load the SFace embedding model once at startup."""
        if self._loaded:
            return

        self._model_path = self._resolve_model_path()
        if not self._model_path:
            raise FaceEmbeddingError(
                "MODEL_LOAD_FAILED",
                f"Embedding model not found: {EMBEDDING_MODEL_NAME}",
            )

        try:
            self._recognizer = cv2.FaceRecognizerSF_create(
                self._model_path, ""
            )
            if self._recognizer is None:
                raise FaceEmbeddingError(
                    "MODEL_LOAD_FAILED",
                    f"Failed to create SFace recognizer from: {self._model_path}",
                )
            self._loaded = True
            logger.info(
                "Face embedding model loaded: model=%s path=%s dimension=%d normalization=%s",
                EMBEDDING_MODEL_NAME,
                self._model_path,
                EMBEDDING_DIMENSION,
                EMBEDDING_NORMALIZATION,
            )
        except FaceEmbeddingError:
            raise
        except Exception as exc:
            logger.exception("Unexpected error loading embedding model: %s", exc)
            raise FaceEmbeddingError(
                "MODEL_LOAD_FAILED",
                "Unexpected error loading face embedding model",
            ) from exc

    def _resolve_model_path(self) -> str:
        """Resolve the path to the SFace ONNX model file."""
        import os

        candidates = [
            os.path.join(EMBEDDING_MODEL_PATH, EMBEDDING_MODEL_NAME),
            EMBEDDING_MODEL_NAME,
        ]
        for candidate in candidates:
            if candidate and os.path.exists(candidate):
                return candidate
        return ""

    def is_loaded(self) -> bool:
        return self._loaded

    def generate_embedding(self, face_crop: np.ndarray) -> list:
        """Generate an L2-normalized embedding from a face crop.

        Args:
            face_crop: BGR uint8 numpy array (H, W, 3) from Milestone 7 preprocessing.

        Returns:
            List of float embedding values (L2-normalized).
        """
        if not self._loaded:
            raise FaceEmbeddingError(
                "MODEL_NOT_LOADED", "Face embedding model is not loaded"
            )

        if face_crop is None or face_crop.size == 0:
            raise FaceEmbeddingError(
                "INVALID_INPUT", "Face crop is empty or None"
            )

        # Resize to SFace input size (112x112) using area interpolation
        resized = cv2.resize(
            face_crop, self.INPUT_SIZE, interpolation=cv2.INTER_AREA
        )

        # Run inference - SFace expects BGR uint8
        try:
            raw_embedding = self._recognizer.feature(resized)
        except Exception as exc:
            logger.exception("Embedding inference failed: %s", exc)
            raise FaceEmbeddingError(
                "FACE_EMBEDDING_FAILED", "Face embedding inference failed"
            ) from exc

        if raw_embedding is None:
            raise FaceEmbeddingError(
                "FACE_EMBEDDING_FAILED", "Embedding model returned None"
            )

        # Flatten to 1D array
        embedding = np.asarray(raw_embedding, dtype=np.float64).flatten()

        # Validate dimension
        if embedding.shape[0] != EMBEDDING_DIMENSION:
            raise FaceEmbeddingError(
                "EMBEDDING_DIMENSION_MISMATCH",
                f"Embedding dimension {embedding.shape[0]} does not match expected {EMBEDDING_DIMENSION}",
            )

        # Validate finite values
        if not np.all(np.isfinite(embedding)):
            raise FaceEmbeddingError(
                "INVALID_EMBEDDING_VALUES",
                "Embedding contains NaN or infinity values",
            )

        # Validate non-zero vector
        norm = float(np.linalg.norm(embedding))
        if norm == 0.0:
            raise FaceEmbeddingError(
                "INVALID_EMBEDDING_VALUES",
                "Embedding is a zero vector",
            )

        # Apply L2 normalization
        if EMBEDDING_NORMALIZATION.lower() == "l2":
            embedding = embedding / norm

        # Final validation after normalization
        if not np.all(np.isfinite(embedding)):
            raise FaceEmbeddingError(
                "INVALID_EMBEDDING_VALUES",
                "Normalized embedding contains NaN or infinity values",
            )

        result = embedding.tolist()
        logger.info(
            "Embedding generated: dimension=%d normalization=%s norm=%.6f",
            EMBEDDING_DIMENSION,
            EMBEDDING_NORMALIZATION,
            float(np.linalg.norm(embedding)),
        )
        return result


# Module-level singleton
embedding_service = FaceEmbeddingService()


def get_embedding_service() -> FaceEmbeddingService:
    return embedding_service


def ensure_embedding_service_loaded() -> None:
    embedding_service.load()
