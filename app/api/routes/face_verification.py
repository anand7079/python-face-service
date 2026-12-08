import cv2
import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.config import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL_NAME,
    EMBEDDING_MODEL_VERSION,
    EMBEDDING_NORMALIZATION,
    EMBEDDING_VERSION,
    ONE_FACE_POLICY,
)
from app.core.logging import logger
from app.schemas.common import ErrorResponse
from app.schemas.face_verification import (
    EnrollmentEmbeddingResponse,
    VerifyRequest,
    VerifyResponse,
)
from app.services.face_detector import FaceDetectorError, ensure_detector_loaded, get_detector
from app.services.face_embedding import (
    FaceEmbeddingError,
    ensure_embedding_service_loaded,
    get_embedding_service,
)
from app.services.face_matching import FaceMatchingError, get_matching_service
from app.services.image_validation import ImageValidationError, validate_image_file
from app.services.image_quality import run_quality_checks
from app.services.face_preprocessing import PreprocessingError, preprocess_face

router = APIRouter()


@router.post(
    "/embeddings",
    response_model=EnrollmentEmbeddingResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate an enrollment embedding from an uploaded image",
    description="Validate an uploaded image, run Milestone 7 detection/quality "
    "checks, require exactly one acceptable face, generate an embedding, and "
    "return the vector and metadata. Does not persist the image or embedding.",
)
async def generate_embedding(file: UploadFile = File(...)):
    filename = file.filename or "unknown"
    content_type = file.content_type or "application/octet-stream"

    logger.info(
        "Received embedding request: filename=%s content_type=%s",
        filename,
        content_type,
    )

    # Step 1: Validate the uploaded image (Milestone 6 validation)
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

    # Step 2: Decode image bytes to OpenCV array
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

    # Step 3: Ensure detector is loaded
    try:
        ensure_detector_loaded()
    except FaceDetectorError as exc:
        logger.exception("Face detector unavailable: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ErrorResponse(
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc

    # Step 4: Detect faces
    try:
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

    # Step 5: Handle zero faces
    if face_count == 0:
        logger.info("No face detected in image: %s", filename)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code="NO_FACE_DETECTED",
                message="No face detected in the uploaded image",
            ).model_dump(),
        )

    # Step 6: Enforce one-face policy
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

    # Step 7: Run quality checks on the single detected face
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
                code=quality_result.failure_reason.upper(),
                message=f"Image quality check failed: {quality_result.failure_reason}",
            ).model_dump(),
        )

    # Step 8: Preprocess (crop with margin)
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

    # Step 9: Ensure embedding service is loaded
    try:
        ensure_embedding_service_loaded()
    except FaceEmbeddingError as exc:
        logger.exception("Embedding model unavailable: %s", exc.message)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=ErrorResponse(
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc

    # Step 10: Generate embedding
    try:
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

    # Step 11: Return enrollment embedding response
    logger.info(
        "Embedding generated successfully: %s - dimension=%d",
        filename,
        EMBEDDING_DIMENSION,
    )

    return EnrollmentEmbeddingResponse(
        model=EMBEDDING_MODEL_NAME,
        modelVersion=EMBEDDING_MODEL_VERSION,
        embeddingVersion=EMBEDDING_VERSION,
        dimension=EMBEDDING_DIMENSION,
        normalization=EMBEDDING_NORMALIZATION,
        embedding=embedding_vector,
    )


@router.post(
    "/verify",
    response_model=VerifyResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify two embeddings match (one-to-one)",
    description="Compare an enrolled template embedding with a probe embedding "
    "using cosine similarity. Returns match decision, similarity score, and "
    "configured threshold.",
)
async def verify_embeddings(request: VerifyRequest):
    logger.info(
        "Received verify request: model=%s modelVersion=%s embeddingVersion=%d",
        request.model,
        request.modelVersion,
        request.embeddingVersion,
    )

    try:
        matching_service = get_matching_service()
        result = matching_service.match(
            enrolled_embedding=request.enrolledEmbedding,
            probe_embedding=request.probeEmbedding,
            model=request.model,
            model_version=request.modelVersion,
            embedding_version=request.embeddingVersion,
        )
    except FaceMatchingError as exc:
        logger.warning("Matching failed: %s - %s", exc.code, exc.message)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                status=status.HTTP_400_BAD_REQUEST,
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error during verification: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="VERIFICATION_FAILED",
                message="Unexpected error during verification",
            ).model_dump(),
        ) from exc

    return VerifyResponse(
        match=result["match"],
        similarity=result["similarity"],
        threshold=result["threshold"],
        model=result["model"],
        modelVersion=result["modelVersion"],
        embeddingVersion=result["embeddingVersion"],
    )
