import os
import tempfile
from typing import Optional

import cv2
import numpy as np

from app.core.config import ALLOWED_IMAGE_FORMATS, MAX_UPLOAD_SIZE_BYTES
from app.core.logging import logger
from app.schemas.common import ImageValidationResponse


class ImageValidationError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def validate_image_file(
    filename: str,
    content_type: str,
    file_bytes: bytes,
) -> ImageValidationResponse:
    if not file_bytes:
        raise ImageValidationError("EMPTY_FILE", "Uploaded file is empty")

    if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise ImageValidationError(
            "FILE_TOO_LARGE",
            f"File size exceeds maximum allowed size of {MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB",
        )

    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    if ext not in ALLOWED_IMAGE_FORMATS:
        raise ImageValidationError(
            "UNSUPPORTED_FORMAT",
            f"Unsupported image format '{ext}'. Allowed formats: {', '.join(ALLOWED_IMAGE_FORMATS)}",
        )

    try:
        nparr = np.frombuffer(file_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception as exc:
        logger.warning("Failed to decode image: %s", exc)
        raise ImageValidationError("INVALID_IMAGE", "Unable to decode image bytes") from exc

    if image is None:
        raise ImageValidationError("INVALID_IMAGE", "Uploaded file is not a valid image")

    height, width = image.shape[:2]

    logger.info(
        "Image validated: filename=%s format=%s size_bytes=%d width=%d height=%d",
        filename,
        ext,
        len(file_bytes),
        width,
        height,
    )

    return ImageValidationResponse(
        valid=True,
        filename=filename,
        content_type=content_type,
        size_bytes=len(file_bytes),
        format=ext,
        width=width,
        height=height,
        message="Image is valid",
    )


def cleanup_temp_file(file_path: Optional[str]) -> None:
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            logger.warning("Failed to cleanup temporary file: %s", file_path)
