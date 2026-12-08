from typing import Any, Optional
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    status: int
    code: str
    message: str


class HealthResponse(BaseModel):
    status: str
    service: str


class ServiceInfoResponse(BaseModel):
    service: str
    version: str
    description: str


class ImageValidationResponse(BaseModel):
    valid: bool
    filename: Optional[str] = None
    content_type: Optional[str] = None
    size_bytes: Optional[int] = None
    format: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    message: str

    model_config = {"extra": "forbid"}
