import os

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

load_dotenv()


class Settings(BaseModel):
    app_name: str = Field(default="MASHCOD Face Verification Service")
    app_env: str = Field(default="local")
    api_v1_prefix: str = Field(default="/api/v1")
    max_upload_size_mb: int = Field(default=5)
    allowed_image_formats: str = Field(default="jpeg,jpg,png")
    log_level: str = Field(default="INFO")

    @field_validator("max_upload_size_mb")
    @classmethod
    def validate_max_upload_size(cls, value):
        if value <= 0:
            raise ValueError("MAX_UPLOAD_SIZE_MB must be positive")
        return value

    model_config = {"env_prefix": "", "extra": "ignore"}


settings = Settings()

API_V1_PREFIX = settings.api_v1_prefix
MAX_UPLOAD_SIZE_BYTES = settings.max_upload_size_mb * 1024 * 1024
ALLOWED_IMAGE_FORMATS = [f.strip().lower() for f in settings.allowed_image_formats.split(",") if f.strip()]
LOG_LEVEL = settings.log_level

FACE_SERVICE_INFO = {
    "service": "mashcod-face-verification",
    "version": "1.0.0",
    "description": "Face verification microservice for MASHCOD Face Attendance",
}
