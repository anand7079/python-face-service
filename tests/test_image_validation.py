from fastapi.testclient import TestClient


def test_valid_jpeg_accepted(client: TestClient, jpeg_bytes: bytes):
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["filename"] == "test.jpg"
    assert data["format"] == "jpg"
    assert data["size_bytes"] == len(jpeg_bytes)
    assert data["width"] > 0
    assert data["height"] > 0
    assert data["message"] == "Image is valid"


def test_valid_png_accepted(client: TestClient, png_bytes: bytes):
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("test.png", png_bytes, "image/png")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["filename"] == "test.png"
    assert data["format"] == "png"
    assert data["size_bytes"] == len(png_bytes)
    assert data["width"] > 0
    assert data["height"] > 0


def test_empty_file_rejected(client: TestClient, empty_bytes: bytes):
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("empty.jpg", empty_bytes, "image/jpeg")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "EMPTY_FILE"


def test_unsupported_format_rejected(client: TestClient):
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("test.bmp", b"\x00\x01\x02\x03", "image/bmp")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "UNSUPPORTED_FORMAT"


def test_invalid_image_bytes_rejected(client: TestClient):
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("test.jpg", b"\x00\x01\x02\x03not_an_image", "image/jpeg")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "INVALID_IMAGE"


def test_incorrect_mime_type_does_not_bypass(client: TestClient, jpeg_bytes: bytes):
    """A JPEG file with wrong MIME type should still be validated by content."""
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("test.jpg", jpeg_bytes, "image/png")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["format"] == "jpg"


def test_oversized_file_rejected(client: TestClient, jpeg_bytes: bytes, monkeypatch):
    """An oversized file should be rejected before decoding."""
    import app.services.image_validation as iv

    monkeypatch.setattr(iv, "MAX_UPLOAD_SIZE_BYTES", 10)
    response = client.post(
        "/api/v1/face-service/images/validate",
        files={"file": ("test.jpg", jpeg_bytes, "image/jpeg")},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["detail"]["code"] == "FILE_TOO_LARGE"
