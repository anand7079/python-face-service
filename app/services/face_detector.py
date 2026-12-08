import cv2
import numpy as np
import os

from app.core.config import (
    FACE_DETECTOR_PROVIDER,
    FACE_MODEL_NAME,
    FACE_MODEL_PATH,
    MIN_FACE_SIZE,
)
from app.core.logging import logger


class FaceDetectorError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class FaceDetector:
    """Face detector using OpenCV Haar cascades.

    Haar cascades are included with opencv-python and require no
    additional model downloads or dependencies. They run on CPU.
    """

    def __init__(self):
        self._cascade = None
        self._provider = FACE_DETECTOR_PROVIDER
        self._model_name = FACE_MODEL_NAME
        self._model_path = FACE_MODEL_PATH
        self._loaded = False

    def load(self) -> None:
        """Load the face detection model once at startup."""
        if self._loaded:
            return

        if self._provider != "opencv_haar":
            raise FaceDetectorError(
                "MODEL_LOAD_FAILED",
                f"Unsupported face detector provider: {self._provider}",
            )

        cascade_path = self._resolve_cascade_path()
        if not cascade_path or not os.path.exists(cascade_path):
            raise FaceDetectorError(
                "MODEL_LOAD_FAILED",
                f"Haar cascade file not found: {cascade_path}",
            )

        try:
            self._cascade = cv2.CascadeClassifier(cascade_path)
            if self._cascade.empty():
                raise FaceDetectorError(
                    "MODEL_LOAD_FAILED",
                    f"Failed to load Haar cascade from: {cascade_path}",
                )
            self._loaded = True
            logger.info(
                "Face detector loaded: provider=%s model=%s path=%s",
                self._provider,
                self._model_name,
                cascade_path,
            )
        except FaceDetectorError:
            raise
        except Exception as exc:
            logger.exception("Unexpected error loading face detector: %s", exc)
            raise FaceDetectorError(
                "MODEL_LOAD_FAILED",
                "Unexpected error loading face detection model",
            ) from exc

    def _resolve_cascade_path(self) -> str:
        """Resolve the path to the Haar cascade XML file."""
        # 1. Check if a custom model path is configured
        if self._model_path:
            candidate = os.path.join(self._model_path, f"{self._model_name}.xml")
            if os.path.exists(candidate):
                return candidate

        # 2. Check OpenCV's built-in haarcascades directory
        builtin = os.path.join(cv2.data.haarcascades, f"{self._model_name}.xml")
        if os.path.exists(builtin):
            return builtin

        # 3. Fall back to the default frontal face cascade
        fallback = os.path.join(
            cv2.data.haarcascades, "haarcascade_frontalface_default.xml"
        )
        if os.path.exists(fallback):
            return fallback

        return ""

    def is_loaded(self) -> bool:
        return self._loaded

    def detect(self, image: np.ndarray) -> list:
        """Detect faces in a BGR image.

        Returns a list of dicts with keys: x, y, width, height, confidence.
        Coordinates refer to the original image dimensions.
        """
        if not self._loaded:
            raise FaceDetectorError(
                "MODEL_NOT_LOADED", "Face detection model is not loaded"
            )

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # detectMultiScale returns (x, y, w, h) for each detection
        # minNeighbors=5 reduces false positives
        # minSize filters out very small detections
        faces = self._cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(MIN_FACE_SIZE, MIN_FACE_SIZE),
            flags=cv2.CASCADE_SCALE_IMAGE,
        )

        results = []
        for (x, y, w, h) in faces:
            # Haar cascades do not provide a numeric confidence score.
            # We report None; callers should not interpret this as identity confidence.
            results.append(
                {
                    "x": int(x),
                    "y": int(y),
                    "width": int(w),
                    "height": int(h),
                    "confidence": None,
                }
            )

        return results


# Module-level singleton
detector = FaceDetector()


def get_detector() -> FaceDetector:
    return detector


def ensure_detector_loaded() -> None:
    detector.load()
