import time

import cv2
import numpy as np

from app.core.config import (
    LIVENESS_ENABLED,
    LIVENESS_METHOD,
    LIVENESS_MODEL_NAME,
    LIVENESS_MODEL_PATH,
    LIVENESS_MODEL_VERSION,
    LIVENESS_THRESHOLD,
)
from app.core.logging import logger


class LivenessState:
    PASS = "PASS"
    FAIL = "FAIL"
    RETRY = "RETRY"
    UNAVAILABLE = "UNAVAILABLE"


class LivenessError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class LivenessResult:
    def __init__(
        self,
        state: str,
        score: float,
        method: str,
        model_version: str,
        duration_ms: float,
        reason_code: str | None = None,
    ):
        self.state = state
        self.score = score
        self.method = method
        self.model_version = model_version
        self.duration_ms = duration_ms
        self.reason_code = reason_code

    def to_dict(self) -> dict:
        return {
            "status": self.state,
            "score": self.score,
            "method": self.method,
            "model_version": self.model_version,
            "duration_ms": self.duration_ms,
            "reason_code": self.reason_code,
        }


class LivenessDetector:
    """Base class for presentation attack detection (PAD).

    Substitue with a production PAD model (e.g. OpenCV DNN-based PAD,
    a dedicated anti-spoofing SDK) when available. The demo implementation
    below is texture-based and is NOT production-grade.
    """

    def __init__(self):
        self._loaded = False
        self._load_time_ms = 0.0

    def load(self) -> None:
        """Load the PAD model once. Override in subclasses."""
        raise NotImplementedError

    def is_loaded(self) -> bool:
        return self._loaded

    def predict(self, image: np.ndarray) -> LivenessResult:
        """Run liveness inference on a BGR image.

        Returns a LivenessResult with state PASS/FAIL/RETRY/UNAVAILABLE.
        """
        raise NotImplementedError


class DemoTexturePAD(LivenessDetector):
    """Demo/provisional texture-based PAD detector.

    Uses Laplacian variance and local texture contrast as crude spoof
    indicators. Printed photos and screen replays often show different
    high-frequency texture characteristics than live skin, but this is
    unreliable and must not be used for production attendance decisions.

    Marked explicitly as demo. Replace with a validated PAD model before
    any real enrollment or verification.
    """

    def __init__(self):
        super().__init__()
        self._model_path = None

    def load(self) -> None:
        if self._loaded:
            return

        start = time.perf_counter()
        self._model_path = self._resolve_model_path()
        self._loaded = True
        self._load_time_ms = (time.perf_counter() - start) * 1000.0
        logger.info(
            "Demo texture PAD loaded: model=%s load_time_ms=%.2f",
            LIVENESS_MODEL_NAME,
            self._load_time_ms,
        )

    def _resolve_model_path(self) -> str:
        import os

        candidates = [
            os.path.join(LIVENESS_MODEL_PATH, LIVENESS_MODEL_NAME),
            LIVENESS_MODEL_NAME,
        ]
        for candidate in candidates:
            if candidate and os.path.exists(candidate):
                return candidate
        return ""

    def predict(self, image: np.ndarray) -> LivenessResult:
        if not LIVENESS_ENABLED:
            return LivenessResult(
                state=LivenessState.UNAVAILABLE,
                score=0.0,
                method=LIVENESS_METHOD,
                model_version=LIVENESS_MODEL_VERSION,
                duration_ms=0.0,
                reason_code="PAD_MODEL_UNAVAILABLE",
            )

        if not self._loaded:
            return LivenessResult(
                state=LivenessState.UNAVAILABLE,
                score=0.0,
                method=LIVENESS_METHOD,
                model_version=LIVENESS_MODEL_VERSION,
                duration_ms=0.0,
                reason_code="PAD_MODEL_UNAVAILABLE",
            )

        start = time.perf_counter()

        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # Laplacian variance - printed/screen images often differ
            laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

            # Local texture contrast via standard deviation of local patches
            h, w = gray.shape
            if h < 16 or w < 16:
                texture_score = 0.0
            else:
                patches = []
                step = max(1, min(h, w) // 8)
                for i in range(0, h - 7, step):
                    for j in range(0, w - 7, step):
                        patch = gray[i : i + 8, j : j + 8]
                        patches.append(float(patch.std()))
                texture_score = float(np.mean(patches)) if patches else 0.0

            # Combined heuristic score in [0, 1] - higher = more likely live
            # This is a demo heuristic, not a validated PAD metric
            laplacian_component = min(1.0, laplacian_var / 500.0)
            texture_component = min(1.0, texture_score / 40.0)
            score = float(np.clip(0.6 * laplacian_component + 0.4 * texture_component, 0.0, 1.0))

            duration_ms = (time.perf_counter() - start) * 1000.0

            if score >= LIVENESS_THRESHOLD:
                state = LivenessState.PASS
                reason_code = None
            else:
                state = LivenessState.FAIL
                reason_code = "LIVENESS_FAILED"

            logger.info(
                "Liveness demo: state=%s score=%.4f threshold=%.3f laplacian_var=%.2f texture=%.2f duration_ms=%.2f",
                state,
                score,
                LIVENESS_THRESHOLD,
                laplacian_var,
                texture_score,
                duration_ms,
            )

            return LivenessResult(
                state=state,
                score=score,
                method=LIVENESS_METHOD,
                model_version=LIVENESS_MODEL_VERSION,
                duration_ms=duration_ms,
                reason_code=reason_code,
            )

        except Exception as exc:
            logger.exception("Liveness inference failed: %s", exc)
            duration_ms = (time.perf_counter() - start) * 1000.0
            return LivenessResult(
                state=LivenessState.FAIL,
                score=0.0,
                method=LIVENESS_METHOD,
                model_version=LIVENESS_MODEL_VERSION,
                duration_ms=duration_ms,
                reason_code="LIVENESS_FAILED",
            )


# Module-level singleton
liveness_detector = DemoTexturePAD()


def get_liveness_detector() -> LivenessDetector:
    return liveness_detector


def ensure_liveness_detector_loaded() -> None:
    liveness_detector.load()
