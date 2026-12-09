import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

load_dotenv()


class Settings(BaseModel):
    app_name: str = Field(default="MASHCOD Face Verification Service")
    app_env: str = Field(default="local")
    api_v1_prefix: str = Field(default="/api/v1")
    max_upload_size_mb: int = Field(default=10)
    allowed_image_formats: str = Field(default="jpeg,jpg,png")
    log_level: str = Field(default="INFO")

    # Face detection settings
    face_detector_provider: str = Field(default="opencv_haar")
    face_model_name: str = Field(default="haarcascade_frontalface_default")
    face_model_path: str = Field(default="model_files")
    min_image_width: int = Field(default=200)
    min_image_height: int = Field(default=200)
    min_face_size: int = Field(default=80)
    # Temporarily permissive demo blur gate; review after capture-quality calibration.
    blur_threshold: float = Field(default=30.0)
    brightness_min: int = Field(default=30)
    brightness_max: int = Field(default=220)
    crop_margin: float = Field(default=0.3)
    one_face_policy: bool = Field(default=True)

    # Face embedding settings
    embedding_model_path: str = Field(default="model_files")
    embedding_model_name: str = Field(default="face_recognition_sface_2021dec.onnx")
    embedding_dimension: int = Field(default=128)
    embedding_normalization: str = Field(default="l2")
    embedding_model_version: str = Field(default="2021dec")
    embedding_version: int = Field(default=1)

    # Face matching settings
    # Temporary demo cutoff: reject the observed impostor score 0.422; calibrate with consented samples.
    matching_threshold: float = Field(default=0.5)
    matching_metric: str = Field(default="cosine")

    # Liveness / PAD settings
    liveness_enabled: bool = Field(default=True)
    liveness_model_path: str = Field(default="model_files")
    liveness_model_name: str = Field(default="demo_texture_pad")
    liveness_model_version: str = Field(default="1.0.0-demo")
    # Temporary demo bypass: keep the score for diagnostics, but do not block attendance on this unvalidated heuristic.
    # Revisit after evaluating a real multi-frame PAD approach such as blink/action detection.
    liveness_threshold: float = Field(default=0.0)
    liveness_method: str = Field(default="demo_texture_pad")

    # Upload and processing limits
    max_video_seconds: int = Field(default=10)
    max_frames: int = Field(default=30)
    processing_timeout_seconds: int = Field(default=30)
    max_concurrent_requests: int = Field(default=10)

    # Service-to-service security
    service_api_key: str = Field(default="dev-api-key-change-me")

    @field_validator("max_upload_size_mb")
    @classmethod
    def validate_max_upload_size(cls, value):
        if value <= 0:
            raise ValueError("MAX_UPLOAD_SIZE_MB must be positive")
        return value

    @field_validator("blur_threshold")
    @classmethod
    def validate_blur_threshold(cls, value):
        if value <= 0:
            raise ValueError("FACE_BLUR_THRESHOLD must be positive")
        return value

    @field_validator("crop_margin")
    @classmethod
    def validate_crop_margin(cls, value):
        if value < 0 or value > 1:
            raise ValueError("FACE_CROP_MARGIN must be between 0 and 1")
        return value

    @field_validator("matching_threshold")
    @classmethod
    def validate_matching_threshold(cls, value):
        if value < 0 or value > 1:
            raise ValueError("MATCHING_THRESHOLD must be between 0 and 1")
        return value

    model_config = {"env_prefix": "", "extra": "ignore"}


settings = Settings()

API_V1_PREFIX = settings.api_v1_prefix
MAX_UPLOAD_SIZE_BYTES = settings.max_upload_size_mb * 1024 * 1024
ALLOWED_IMAGE_FORMATS = [f.strip().lower() for f in settings.allowed_image_formats.split(",") if f.strip()]
LOG_LEVEL = settings.log_level

FACE_DETECTOR_PROVIDER = settings.face_detector_provider
FACE_MODEL_NAME = settings.face_model_name
FACE_MODEL_PATH = settings.face_model_path
MIN_IMAGE_WIDTH = settings.min_image_width
MIN_IMAGE_HEIGHT = settings.min_image_height
MIN_FACE_SIZE = settings.min_face_size
BLUR_THRESHOLD = settings.blur_threshold
BRIGHTNESS_MIN = settings.brightness_min
BRIGHTNESS_MAX = settings.brightness_max
CROP_MARGIN = settings.crop_margin
ONE_FACE_POLICY = settings.one_face_policy

EMBEDDING_MODEL_PATH = settings.embedding_model_path
EMBEDDING_MODEL_NAME = settings.embedding_model_name
EMBEDDING_DIMENSION = settings.embedding_dimension
EMBEDDING_NORMALIZATION = settings.embedding_normalization
EMBEDDING_MODEL_VERSION = settings.embedding_model_version
EMBEDDING_VERSION = settings.embedding_version

MATCHING_THRESHOLD = settings.matching_threshold
MATCHING_METRIC = settings.matching_metric

# Liveness / PAD settings
LIVENESS_ENABLED = settings.liveness_enabled
LIVENESS_MODEL_PATH = settings.liveness_model_path
LIVENESS_MODEL_NAME = settings.liveness_model_name
LIVENESS_MODEL_VERSION = settings.liveness_model_version
LIVENESS_THRESHOLD = settings.liveness_threshold
LIVENESS_METHOD = settings.liveness_method

# Upload and processing limits
MAX_VIDEO_SECONDS = settings.max_video_seconds
MAX_FRAMES = settings.max_frames
PROCESSING_TIMEOUT_SECONDS = settings.processing_timeout_seconds
MAX_CONCURRENT_REQUESTS = settings.max_concurrent_requests

# Service-to-service security
SERVICE_API_KEY = settings.service_api_key

FACE_SERVICE_INFO = {
    "service": "mashcod-face-verification",
    "version": "1.0.0",
    "description": "Face verification microservice for MASHCOD Face Attendance",
}
