import numpy as np
import pytest

from app.services.liveness_detector import (
    DemoTexturePAD,
    LivenessResult,
    LivenessState,
    ensure_liveness_detector_loaded,
    get_liveness_detector,
)


class TestLivenessDetectorService:
    def test_detector_is_not_loaded_initially(self):
        detector = DemoTexturePAD()
        assert detector.is_loaded() is False

    def test_detector_loads_successfully(self):
        detector = DemoTexturePAD()
        detector.load()
        assert detector.is_loaded() is True

    def test_get_liveness_detector_returns_singleton(self):
        d1 = get_liveness_detector()
        d2 = get_liveness_detector()
        assert d1 is d2

    def test_predict_with_unloaded_detector_returns_unavailable(self):
        detector = DemoTexturePAD()
        # Don't load
        image = np.zeros((200, 200, 3), dtype=np.uint8)
        image[:] = (100, 150, 200)

        result = detector.predict(image)

        assert result.state == LivenessState.UNAVAILABLE
        assert result.reason_code == "PAD_MODEL_UNAVAILABLE"
        assert result.score == 0.0

    def test_predict_with_loaded_detector_returns_pass_or_fail(self):
        detector = DemoTexturePAD()
        detector.load()

        # Create a textured image (should pass liveness)
        image = np.zeros((200, 200, 3), dtype=np.uint8)
        for i in range(0, 200, 4):
            for j in range(0, 200, 4):
                image[i:i+2, j:j+2] = (200, 50, 50)

        result = detector.predict(image)

        assert result.state in (LivenessState.PASS, LivenessState.FAIL)
        assert result.reason_code is None or result.reason_code == "LIVENESS_FAILED"
        assert 0.0 <= result.score <= 1.0
        assert result.method == "demo_texture_pad"
        assert result.model_version == "1.0.0-demo"
        assert result.duration_ms >= 0.0

    def test_predict_with_uniform_image_returns_fail(self):
        detector = DemoTexturePAD()
        detector.load()

        # Uniform image - low texture, likely FAIL
        image = np.zeros((200, 200, 3), dtype=np.uint8)
        image[:] = (128, 128, 128)

        result = detector.predict(image)

        assert result.state == LivenessState.FAIL
        assert result.reason_code == "LIVENESS_FAILED"
        assert result.score < 0.5

    def test_liveness_result_to_dict(self):
        result = LivenessResult(
            state=LivenessState.PASS,
            score=0.85,
            method="demo_texture_pad",
            model_version="1.0.0-demo",
            duration_ms=12.5,
        )

        d = result.to_dict()
        assert d["status"] == "PASS"
        assert d["score"] == 0.85
        assert d["method"] == "demo_texture_pad"
        assert d["model_version"] == "1.0.0-demo"
        assert d["duration_ms"] == 12.5
        assert d["reason_code"] is None

    def test_liveness_result_to_dict_with_reason_code(self):
        result = LivenessResult(
            state=LivenessState.FAIL,
            score=0.2,
            method="demo_texture_pad",
            model_version="1.0.0-demo",
            duration_ms=8.3,
            reason_code="LIVENESS_FAILED",
        )

        d = result.to_dict()
        assert d["reason_code"] == "LIVENESS_FAILED"

    def test_ensure_liveness_detector_loaded(self):
        ensure_liveness_detector_loaded()
        assert get_liveness_detector().is_loaded() is True
