import time

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.config import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_MODEL_VERSION,
    EMBEDDING_VERSION,
    MAX_UPLOAD_SIZE_BYTES,
    ONE_FACE_POLICY,
)
from app.core.logging import logger
from app.core.security import verify_api_key
from app.schemas.common import ErrorResponse
from app.schemas.liveness import (
    CombinedVerificationResponse,
    LivenessCheckResponse,
    LivenessResultSchema,
)
from app.services.face_detector import FaceDetectorError, ensure_detector_loaded, get_detector
from app.services.face_embedding import (
    FaceEmbeddingError,
    ensure_embedding_service_loaded,
    get_embedding_service,
)
from app.services.image_validation import ImageValidationError, validate_image_file
from app.services.image_quality import run_quality_checks
from app.services.liveness_detector import (
    LivenessResult,
    ensure_liveness_detector_loaded,
    get_liveness_detector,
)
from app.services.face_preprocessing import PreprocessingError, preprocess_face

router = APIRouter()


def _build_liveness_schema(result: LivenessResult) -> LivenessResultSchema:
    return LivenessResultSchema(
        status=result.state,
        score=result.score,
        method=result.method,
        model_version=result.model_version,
        duration_ms=result.duration_ms,
        reason_code=result.reason_code,
    )


async def _read_and_validate_image(file: UploadFile, filename: str, content_type: str):
    """Read and validate an uploaded image file. Returns (image_array, file_bytes)."""
    try:
        file_bytes = await file.read()
    except Exception as exc:
        logger.warning("Failed to read uploaded file: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="READ_FAILED",
                message="Failed to read uploaded file",
            ).model_dump(),
        ) from exc

    if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
        logger.warning("Upload too large: %d bytes", len(file_bytes))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="UPLOAD_TOO_LARGE",
                message=f"Upload exceeds {MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB limit",
            ).model_dump(),
        )

    try:
        validate_image_file(filename, content_type, file_bytes)
    except ImageValidationError as exc:
        logger.warning("Image validation failed: %s - %s", exc.code, exc.message)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc

    try:
        nparr = np.frombuffer(file_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("OpenCV could not decode image")
    except Exception as exc:
        logger.warning("Failed to decode image: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="INVALID_IMAGE",
                message="Unable to decode image bytes",
            ).model_dump(),
        ) from exc

    return image, file_bytes


async def _detect_and_validate_face(image: np.ndarray, filename: str):
    """Detect faces and enforce quality. Returns detections list."""
    try:
        ensure_detector_loaded()
        detector = get_detector()
        detections = detector.detect(image)
    except FaceDetectorError as exc:
        logger.exception("Face detection failed: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during face detection: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="DETECTION_FAILED",
                message="Unexpected error during face detection",
            ).model_dump(),
        ) from exc

    face_count = len(detections)

    if face_count == 0:
        logger.info("No face detected in image: %s", filename)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="FACE_NOT_DETECTED",
                message="No face detected in the uploaded image",
            ).model_dump(),
        )

    if ONE_FACE_POLICY and face_count > 1:
        logger.info(
            "Multiple faces detected (%d) in image: %s", face_count, filename
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="MULTIPLE_FACES_DETECTED",
                message="Please submit an image containing only one face.",
            ).model_dump(),
        )

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    quality_result = run_quality_checks(image, detections, gray)

    if not quality_result.accepted:
        logger.info(
            "Image rejected due to quality checks: %s - %s",
            filename,
            quality_result.failure_reason,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="FACE_QUALITY_FAILED",
                message=f"Image quality check failed: {quality_result.failure_reason}",
            ).model_dump(),
        )

    return detections, quality_result


@router.post(
    "/liveness/check",
    response_model=LivenessCheckResponse,
    status_code=status.HTTP_200_OK,
    summary="Run liveness / presentation attack detection on an uploaded image",
    description="Validate an uploaded image, run Milestone 7 detection/quality "
    "checks, require exactly one acceptable face, run PAD liveness inference, "
    "and return the liveness state and score. Does not persist the image.",
)
async def liveness_check(
    file: UploadFile = File(...),
    api_key: str = Depends(verify_api_key),
):
    _ = api_key
    filename = file.filename or "unknown"
    content_type = file.content_type or "application/octet-stream"
    start_time = time.perf_counter()

    logger.info(
        "Received liveness check request: filename=%s content_type=%s",
        filename,
        content_type,
    )

    image, _ = await _read_and_validate_image(file, filename, content_type)
    detections, quality_result = await _detect_and_validate_face(image, filename)

    # Run liveness detection
    try:
        ensure_liveness_detector_loaded()
        liveness_detector_instance = get_liveness_detector()
        liveness_result = liveness_detector_instance.predict(image)
    except Exception as exc:
        logger.exception("Liveness detection failed: %s", exc)
        liveness_result = LivenessResult(
            state="UNAVAILABLE",
            score=0.0,
            method="demo_texture_pad",
            model_version="1.0.0-demo",
            duration_ms=0.0,
            reason_code="PAD_MODEL_UNAVAILABLE",
        )

    total_duration_ms = (time.perf_counter() - start_time) * 1000.0
    liveness_passed = liveness_result.state == "PASS"

    return LivenessCheckResponse(
        success=liveness_passed,
        liveness=_build_liveness_schema(liveness_result),
        processing={
            "duration_ms": round(total_duration_ms, 2),
            "face_count": len(detections),
            "quality_accepted": quality_result.accepted,
        },
    )


@router.post(
    "/verify/combined",
    response_model=CombinedVerificationResponse,
    status_code=status.HTTP_200_OK,
    summary="Combined enrollment verification: liveness + quality + embedding",
    description="Run the complete enrollment verification pipeline from a single "
    "image upload: face detection, quality check, liveness/PAD, and embedding "
    "generation. Returns an enrollment embedding and combined decision. Does not "
    "persist the image or embedding.",
)
async def combined_verify(
    file: UploadFile = File(...),
    api_key: str = Depends(verify_api_key),
):
    _ = api_key
    filename = file.filename or "unknown"
    content_type = file.content_type or "application/octet-stream"
    start_time = time.perf_counter()

    logger.info(
        "Received combined verify request: filename=%s content_type=%s",
        filename,
        content_type,
    )

    image, _ = await _read_and_validate_image(file, filename, content_type)
    detections, quality_result = await _detect_and_validate_face(image, filename)

    # Liveness detection
    try:
        ensure_liveness_detector_loaded()
        liveness_detector_instance = get_liveness_detector()
        liveness_result = liveness_detector_instance.predict(image)
    except Exception as exc:
        logger.exception("Liveness detection failed: %s", exc)
        liveness_result = LivenessResult(
            state="UNAVAILABLE",
            score=0.0,
            method="demo_texture_pad",
            model_version="1.0.0-demo",
            duration_ms=0.0,
            reason_code="PAD_MODEL_UNAVAILABLE",
        )

    # Preprocess and generate embedding
    try:
        preprocessing = preprocess_face(image, detections[0])
        face_crop = preprocessing["face_crop"]
    except PreprocessingError as exc:
        logger.exception("Face preprocessing failed: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc

    try:
        ensure_embedding_service_loaded()
        embedding_service = get_embedding_service()
        embedding_vector = embedding_service.generate_embedding(face_crop)
    except FaceEmbeddingError as exc:
        logger.exception("Embedding generation failed: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during embedding generation: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="EMBEDDING_FAILED",
                message="Unexpected error during embedding generation",
            ).model_dump(),
        ) from exc

    # Combined decision
    reason_codes = []
    decision_status = "ENROLLMENT_READY"

    if liveness_result.state == "UNAVAILABLE":
        decision_status = "SERVICE_UNAVAILABLE"
        reason_codes.append("PAD_MODEL_UNAVAILABLE")
    elif liveness_result.state == "FAIL":
        decision_status = "VERIFICATION_FAILED"
        reason_codes.append("LIVENESS_FAILED")
    elif liveness_result.state == "RETRY":
        decision_status = "VERIFICATION_FAILED"
        reason_codes.append("LIVENESS_INCONCLUSIVE")

    if decision_status == "ENROLLMENT_READY":
        reason_codes = []

    identity_result = {
        "status": "ENROLLMENT_EMBEDDING_GENERATED",
        "similarity": None,
        "threshold": None,
        "model": EMBEDDING_MODEL_NAME,
        "modelVersion": EMBEDDING_MODEL_VERSION,
        "embeddingVersion": EMBEDDING_VERSION,
        "embedding": embedding_vector,
    }

    total_duration_ms = (time.perf_counter() - start_time) * 1000.0

    return CombinedVerificationResponse(
        success=decision_status == "ENROLLMENT_READY",
        liveness=_build_liveness_schema(liveness_result),
        face={
            "detected": True,
            "count": len(detections),
            "quality_status": "PASS" if quality_result.accepted else "FAIL",
            "quality_checks": quality_result.to_dict(),
        },
        identity=identity_result,
        decision={
            "status": decision_status,
            "reason_codes": reason_codes,
        },
        processing={
            "duration_ms": round(total_duration_ms, 2),
        },
    )
