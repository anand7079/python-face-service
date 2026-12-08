from fastapi.testclient import TestClient


def test_detect_no_face(client: TestClient, valid_large_image_bytes: bytes):
    """A synthetic image without a face should return NO_FACE_DETECTED."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("test.jpg", valid_large_image_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REJECTED"
    assert data["face_count"] == 0
    assert data["code"] == "NO_FACE_DETECTED"
    assert data["face"] is None
    assert data["preprocessing"] is None


def test_detect_empty_file(client: TestClient, empty_bytes: bytes):
    """An empty file should be rejected."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("empty.jpg", empty_bytes, "image/jpeg")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "EMPTY_FILE"


def test_detect_unsupported_format(client: TestClient):
    """An unsupported format should be rejected."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("test.bmp", b"\x00\x01\x02\x03", "image/bmp")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "UNSUPPORTED_FORMAT"


def test_detect_invalid_image(client: TestClient):
    """Invalid image bytes should be rejected."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("test.jpg", b"\x00\x01\x02\x03not_an_image", "image/jpeg")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "INVALID_IMAGE"


def test_detect_small_image_no_face(client: TestClient, small_image_bytes: bytes):
    """A small image without a face returns NO_FACE_DETECTED."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("small.jpg", small_image_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REJECTED"
    assert data["face_count"] == 0
    assert data["code"] == "NO_FACE_DETECTED"


def test_detect_blurry_image_no_face(client: TestClient, blurry_image_bytes: bytes):
    """A blurry image without a face returns NO_FACE_DETECTED."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("blurry.jpg", blurry_image_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REJECTED"
    assert data["face_count"] == 0
    assert data["code"] == "NO_FACE_DETECTED"


def test_detect_dark_image_no_face(client: TestClient, dark_image_bytes: bytes):
    """A dark image without a face returns NO_FACE_DETECTED."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("dark.jpg", dark_image_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REJECTED"
    assert data["face_count"] == 0
    assert data["code"] == "NO_FACE_DETECTED"


def test_detect_bright_image_no_face(client: TestClient, bright_image_bytes: bytes):
    """A bright image without a face returns NO_FACE_DETECTED."""
    response = client.post(
        "/api/v1/face-service/faces/detect",
        files={"file": ("bright.jpg", bright_image_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "REJECTED"
    assert data["face_count"] == 0
    assert data["code"] == "NO_FACE_DETECTED"
