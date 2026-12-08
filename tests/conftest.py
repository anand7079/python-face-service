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


@pytest.fixture
def small_image_bytes():
    """Create an image below minimum dimensions (50x50)."""
    image = np.zeros((50, 50, 3), dtype=np.uint8)
    image[:] = (100, 150, 200)
    success, encoded = cv2.imencode(".jpg", image)
    assert success, "Failed to encode test JPEG"
    return encoded.tobytes()


@pytest.fixture
def blurry_image_bytes():
    """Create a very blurry image (large uniform area)."""
    image = np.zeros((200, 200, 3), dtype=np.uint8)
    image[:] = (128, 128, 128)
    success, encoded = cv2.imencode(".jpg", image)
    assert success, "Failed to encode test JPEG"
    return encoded.tobytes()


@pytest.fixture
def dark_image_bytes():
    """Create a very dark image."""
    image = np.zeros((200, 200, 3), dtype=np.uint8)
    image[:] = (10, 10, 10)
    success, encoded = cv2.imencode(".jpg", image)
    assert success, "Failed to encode test JPEG"
    return encoded.tobytes()


@pytest.fixture
def bright_image_bytes():
    """Create a very bright image."""
    image = np.zeros((200, 200, 3), dtype=np.uint8)
    image[:] = (245, 245, 245)
    success, encoded = cv2.imencode(".jpg", image)
    assert success, "Failed to encode test JPEG"
    return encoded.tobytes()


@pytest.fixture
def valid_large_image_bytes():
    """Create a large valid image above minimum dimensions."""
    image = np.zeros((300, 300, 3), dtype=np.uint8)
    image[:] = (100, 150, 200)
    # Add some texture to avoid being flagged as too blurry
    for i in range(0, 300, 10):
        for j in range(0, 300, 10):
            image[i:i+5, j:j+5] = (200, 50, 50)
    success, encoded = cv2.imencode(".jpg", image)
    assert success, "Failed to encode test JPEG"
    return encoded.tobytes()
