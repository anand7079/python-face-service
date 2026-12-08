import io

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def jpeg_bytes():
    """Create a small valid JPEG image in memory."""
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    image[:] = (50, 100, 150)  # BGR color
    success, encoded = cv2.imencode(".jpg", image)
    assert success, "Failed to encode test JPEG"
    return encoded.tobytes()


@pytest.fixture
def png_bytes():
    """Create a small valid PNG image in memory."""
    image = np.zeros((50, 50, 3), dtype=np.uint8)
    image[:] = (200, 100, 50)  # BGR color
    success, encoded = cv2.imencode(".png", image)
    assert success, "Failed to encode test PNG"
    return encoded.tobytes()


@pytest.fixture
def empty_bytes():
    return b""


@pytest.fixture
def invalid_image_bytes():
    return b"\x00\x01\x02\x03\x04\x05not_a_real_image"
