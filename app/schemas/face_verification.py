from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict


class EnrollmentEmbeddingResponse(BaseModel):
    status: str = Field(default="SUCCESS")
    model: str
    modelVersion: str
    embeddingVersion: int
    dimension: int
    normalization: str
    embedding: List[float] = Field(description="L2-normalized face embedding vector")

    model_config = ConfigDict(extra="forbid")


class VerifyRequest(BaseModel):
    model: str
    modelVersion: str
    embeddingVersion: int
    enrolledEmbedding: List[float] = Field(description="Enrolled template embedding")
    probeEmbedding: List[float] = Field(description="Probe sample embedding")

    model_config = ConfigDict(extra="forbid")


class VerifyResponse(BaseModel):
    match: bool
    similarity: float
    threshold: float
    model: str
    modelVersion: str
    embeddingVersion: int

    model_config = ConfigDict(extra="forbid")
