import cv2
import numpy as np

from app.services.face_preprocessing import (
    expand_box_with_margin,
    crop_face,
    preprocess_face,
    PreprocessingError,
)


def test_expand_box_with_margin():
    x, y, w, h = expand_box_with_margin(
        100, 100, 100, 100, 0.3, 300, 300
    )
    assert x == 70  # 100 - 30
    assert y == 70
    assert w == 160  # 100 + 60
    assert h == 160


def test_expand_box_with_margin_clamped():
    # Box near edge should be clamped
    x, y, w, h = expand_box_with_margin(
        10, 10, 100, 100, 0.3, 300, 300
    )
    assert x == 0  # clamped to 0
    assert y == 0
    assert w <= 300
    assert h <= 300


def test_expand_box_with_margin_bottom_right():
    # Box near bottom-right edge should be clamped
    x, y, w, h = expand_box_with_margin(
        200, 200, 100, 100, 0.3, 300, 300
    )
    assert x + w <= 300
    assert y + h <= 300


def test_crop_face():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    image[:] = (50, 100, 150)
    crop = crop_face(image, 10, 10, 50, 50)
    assert crop.shape == (50, 50, 3)


def test_preprocess_face_valid():
    image = np.zeros((300, 300, 3), dtype=np.uint8)
    image[:] = (100, 150, 200)
    face = {"x": 100, "y": 100, "width": 100, "height": 100}
    result = preprocess_face(image, face)
    assert result["completed"] is True
    assert result["margin_applied"] == 0.3
    assert result["format"] == "BGR"
    assert result["dtype"] == "uint8"
    assert result["dimensions"]["width"] > 0
    assert result["dimensions"]["height"] > 0
    assert result["bounding_box"]["x"] >= 0
    assert result["bounding_box"]["y"] >= 0


def test_preprocess_face_clamp_to_bounds():
    # Face near edge should be clamped
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    image[:] = (100, 150, 200)
    face = {"x": 5, "y": 5, "width": 50, "height": 50}
    result = preprocess_face(image, face)
    assert result["bounding_box"]["x"] == 0  # clamped
    assert result["bounding_box"]["y"] == 0  # clamped


def test_preprocess_face_empty_crop():
    # A face box that results in empty crop after clamping
    image = np.zeros((10, 10, 3), dtype=np.uint8)
    image[:] = (100, 150, 200)
    face = {"x": 100, "y": 100, "width": 50, "height": 50}  # outside image
    try:
        preprocess_face(image, face)
        assert False, "Should have raised PreprocessingError"
    except PreprocessingError as exc:
        assert exc.code == "FACE_CROP_EMPTY"
