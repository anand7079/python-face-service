import cv2
import numpy as np

from app.core.config import (
    BLUR_THRESHOLD,
    BRIGHTNESS_MAX,
    BRIGHTNESS_MIN,
    MIN_FACE_SIZE,
    MIN_IMAGE_HEIGHT,
    MIN_IMAGE_WIDTH,
)
from app.core.logging import logger


class QualityCheckResult:
    def __init__(self):
        self.checks = {}
        self.accepted = True
        self.failure_reason = None

    def add(self, name: str, passed: bool, detail: str = None):
        self.checks[name] = {"passed": passed, "detail": detail}
        if not passed:
            self.accepted = False
            if self.failure_reason is None:
                self.failure_reason = name

    def to_dict(self) -> dict:
        return {
            "accepted": self.accepted,
            "checks": {k: v["passed"] for k, v in self.checks.items()},
            "failure_reason": self.failure_reason,
        }


def check_image_dimensions(image: np.ndarray) -> tuple:
    """Check that image meets minimum dimensions.

    Returns (passed: bool, detail: str).
    """
    height, width = image.shape[:2]
    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
        return False, (
            f"Image dimensions {width}x{height} below minimum "
            f"{MIN_IMAGE_WIDTH}x{MIN_IMAGE_HEIGHT}"
        )
    return True, None


def check_face_size(face_width: int, face_height: int) -> tuple:
    """Check that detected face meets minimum size.

    Returns (passed: bool, detail: str).
    """
    if face_width < MIN_FACE_SIZE or face_height < MIN_FACE_SIZE:
        return False, (
            f"Face size {face_width}x{face_height} below minimum "
            f"{MIN_FACE_SIZE}x{MIN_FACE_SIZE}"
        )
    return True, None


def check_blur(gray: np.ndarray) -> tuple:
    """Check image blur using variance of Laplacian.

    Returns (passed: bool, detail: str).
    """
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    if laplacian_var < BLUR_THRESHOLD:
        return False, (
            f"Image too blurry: Laplacian variance {laplacian_var:.2f} "
            f"below threshold {BLUR_THRESHOLD}"
        )
    return True, None


def check_brightness(face_crop: np.ndarray) -> tuple:
    """Check face crop brightness (mean pixel intensity).

    Returns (passed: bool, detail: str).
    """
    mean_brightness = float(np.mean(face_crop))
    if mean_brightness < BRIGHTNESS_MIN:
        return False, (
            f"Face too dark: mean brightness {mean_brightness:.1f} "
            f"below minimum {BRIGHTNESS_MIN}"
        )
    if mean_brightness > BRIGHTNESS_MAX:
        return False, (
            f"Face too bright: mean brightness {mean_brightness:.1f} "
            f"above maximum {BRIGHTNESS_MAX}"
        )
    return True, None


def check_crop_bounds(
    x: int, y: int, w: int, h: int, img_width: int, img_height: int
) -> tuple:
    """Check that face crop is within image boundaries.

    Returns (passed: bool, detail: str).
    """
    if x < 0 or y < 0 or x + w > img_width or y + h > img_height:
        return False, (
            f"Face box ({x},{y},{w},{h}) out of image bounds "
            f"({img_width}x{img_height})"
        )
    return True, None


def run_quality_checks(
    image: np.ndarray,
    faces: list,
    gray: np.ndarray,
) -> QualityCheckResult:
    """Run all configured quality checks.

    Returns a QualityCheckResult with accepted flag and per-check details.
    """
    result = QualityCheckResult()

    img_height, img_width = image.shape[:2]

    # Check image dimensions
    dims_passed, dims_detail = check_image_dimensions(image)
    result.add("minimum_image_size", dims_passed, dims_detail)

    if not faces:
        result.add("face_detected", False, "No face detected")
        return result

    # Use the first (largest) face for quality checks
    face = faces[0]
    x, y, w, h = face["x"], face["y"], face["width"], face["height"]

    # Check face box is within bounds
    bounds_passed, bounds_detail = check_crop_bounds(x, y, w, h, img_width, img_height)
    result.add("crop_bounds", bounds_passed, bounds_detail)

    if not bounds_passed:
        result.add("minimum_face_size", False, "Face box out of bounds")
        result.add("blur", False, "Face box out of bounds")
        result.add("brightness", False, "Face box out of bounds")
        return result

    # Check minimum face size
    size_passed, size_detail = check_face_size(w, h)
    result.add("minimum_face_size", size_passed, size_detail)

    # Extract face crop for blur and brightness checks
    face_crop = image[y : y + h, x : x + w]
    if face_crop.size == 0:
        result.add("blur", False, "Empty face crop")
        result.add("brightness", False, "Empty face crop")
        return result

    face_crop_gray = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)

    # Check blur
    blur_passed, blur_detail = check_blur(face_crop_gray)
    result.add("blur", blur_passed, blur_detail)

    # Check brightness
    brightness_passed, brightness_detail = check_brightness(face_crop_gray)
    result.add("brightness", brightness_passed, brightness_detail)

    return result
