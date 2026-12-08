from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class BoundingBox(BaseModel):
    x: int = Field(description="Left coordinate in pixels")
    y: int = Field(description="Top coordinate in pixels")
    width: int = Field(description="Box width in pixels")
    height: int = Field(description="Box height in pixels")

    model_config = ConfigDict(extra="forbid")


class QualityCheck(BaseModel):
    name: str
    passed: bool
    detail: Optional[str] = None

    model_config = ConfigDict(extra="forbid")


class FaceDetection(BaseModel):
    bounding_box: BoundingBox
    detection_confidence: Optional[float] = Field(
        default=None, description="Detector confidence (not identity confidence)"
    )
    quality: dict

    model_config = ConfigDict(extra="forbid")


class PreprocessingResult(BaseModel):
    completed: bool
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None
    margin_applied: Optional[float] = None

    model_config = ConfigDict(extra="forbid")


class FaceDetectResponse(BaseModel):
    status: str
    face_count: int
    face: Optional[FaceDetection] = None
    preprocessing: Optional[PreprocessingResult] = None
    code: Optional[str] = None
    message: Optional[str] = None

    model_config = ConfigDict(extra="forbid")


class FaceDetectError(BaseModel):
    status: str
    code: str
    message: str

    model_config = ConfigDict(extra="forbid")
