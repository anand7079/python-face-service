import cv2
import numpy as np

from app.core.config import CROP_MARGIN
from app.core.logging import logger


class PreprocessingError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


def expand_box_with_margin(
    x: int, y: int, w: int, h: int, margin: float, img_width: int, img_height: int
) -> tuple:
    """Expand a bounding box by a margin ratio and clamp to image bounds.

    Returns (x, y, w, h) of the expanded and clamped box.
    """
    margin_w = int(w * margin)
    margin_h = int(h * margin)

    new_x = max(0, x - margin_w)
    new_y = max(0, y - margin_h)
    new_w = min(img_width - new_x, w + 2 * margin_w)
    new_h = min(img_height - new_y, h + 2 * margin_h)

    return new_x, new_y, new_w, new_h


def crop_face(image: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    """Crop a face region from the image.

    Returns the cropped face as a numpy array (BGR, uint8).
    """
    return image[y : y + h, x : x + w]


def preprocess_face(image: np.ndarray, face: dict) -> dict:
    """Preprocess a detected face: crop with margin, clamp to bounds.

    Returns a dict with:
        - face_crop: numpy array (BGR, uint8)
        - bounding_box: dict with x, y, width, height (original image coords)
        - margin_applied: float
        - dimensions: dict with width, height
        - format: str ("BGR")
        - dtype: str ("uint8")
    """
    img_height, img_width = image.shape[:2]

    x = face["x"]
    y = face["y"]
    w = face["width"]
    h = face["height"]

    # Expand with margin and clamp to image bounds
    new_x, new_y, new_w, new_h = expand_box_with_margin(
        x, y, w, h, CROP_MARGIN, img_width, img_height
    )

    # Crop the face
    face_crop = crop_face(image, new_x, new_y, new_w, new_h)

    if face_crop.size == 0:
        raise PreprocessingError(
            "FACE_CROP_EMPTY",
            "Cropped face region is empty after margin expansion",
        )

    crop_height, crop_width = face_crop.shape[:2]

    logger.info(
        "Face preprocessed: box=(%d,%d,%d,%d) crop_size=%dx%d format=BGR dtype=uint8 margin=%.2f",
        new_x, new_y, new_w, new_h,
        crop_width, crop_height,
        CROP_MARGIN,
    )

    return {
        "completed": True,
        "face_crop": face_crop,
        "bounding_box": {
            "x": new_x,
            "y": new_y,
            "width": new_w,
            "height": new_h,
        },
        "margin_applied": CROP_MARGIN,
        "dimensions": {
            "width": crop_width,
            "height": crop_height,
        },
        "format": "BGR",
        "dtype": "uint8",
    }
