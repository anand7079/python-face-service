from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class LivenessResultSchema(BaseModel):
    status: str = Field(description="PASS, FAIL, RETRY, or UNAVAILABLE")
    score: float = Field(description="Liveness score in [0, 1]")
    method: str = Field(description="PAD method identifier")
    model_version: str = Field(description="PAD model version")
    duration_ms: float = Field(description="Inference duration in milliseconds")
    reason_code: Optional[str] = Field(default=None, description="Machine-readable reason code")

    model_config = ConfigDict(extra="forbid")


class LivenessCheckResponse(BaseModel):
    success: bool
    liveness: LivenessResultSchema
    processing: dict = Field(description="Processing metadata")

    model_config = ConfigDict(extra="forbid")


class CombinedVerificationRequest(BaseModel):
    model: str
    modelVersion: str
    embeddingVersion: int
    enrolledEmbedding: list[float] = Field(description="Enrolled template embedding")
    probeEmbedding: list[float] = Field(description="Probe sample embedding")

    model_config = ConfigDict(extra="forbid")


class CombinedVerificationResponse(BaseModel):
    success: bool
    liveness: LivenessResultSchema
    face: dict = Field(description="Face detection and quality result")
    identity: dict = Field(description="Identity comparison result")
    decision: dict = Field(description="Combined decision with status and reason codes")
    processing: dict = Field(description="Processing metadata")

    model_config = ConfigDict(extra="forbid")
