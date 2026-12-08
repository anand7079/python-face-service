from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.config import MAX_UPLOAD_SIZE_BYTES, ONE_FACE_POLICY
from app.core.logging import logger
from app.schemas.common import ErrorResponse
from app.schemas.face import (
    FaceDetectError,
    FaceDetectResponse,
    FaceDetection,
    PreprocessingResult,
)
from app.services.face_detector import FaceDetectorError, ensure_detector_loaded, get_detector
from app.services.image_validation import ImageValidationError, validate_image_file
from app.services.image_quality import run_quality_checks
from app.services.face_preprocessing import PreprocessingError, preprocess_face
import cv2
import numpy as np

router = APIRouter()


@router.post(
    "/faces/detect",
    response_model=FaceDetectResponse,
    status_code=status.HTTP_200_OK,
    summary="Detect faces in an uploaded image",
    description="Validate an uploaded image, detect faces, assess quality and "
    "return structured detection information. Does not perform face recognition.",
)
async def detect_faces(file: UploadFile = File(...)):
    filename = file.filename or "unknown"
    content_type = file.content_type or "application/octet-stream"

    logger.info(
        "Received face detection request: filename=%s content_type=%s",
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
        validation_result = validate_image_file(filename, content_type, file_bytes)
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
        return FaceDetectResponse(
            status="REJECTED",
            face_count=0,
            code="NO_FACE_DETECTED",
            message="No face detected in the uploaded image",
        )

    # Step 6: Enforce one-face policy
    if ONE_FACE_POLICY and face_count > 1:
        logger.info(
            "Multiple faces detected (%d) in image: %s", face_count, filename
        )
        return FaceDetectResponse(
            status="REJECTED",
            face_count=face_count,
            code="MULTIPLE_FACES_DETECTED",
            message="Please submit an image containing only one face.",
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
        return FaceDetectResponse(
            status="REJECTED",
            face_count=face_count,
            code=quality_result.failure_reason.upper(),
            message=f"Image quality check failed: {quality_result.failure_reason}",
            face=FaceDetection(
                bounding_box={
                    "x": detections[0]["x"],
                    "y": detections[0]["y"],
                    "width": detections[0]["width"],
                    "height": detections[0]["height"],
                },
                detection_confidence=detections[0]["confidence"],
                quality=quality_result.to_dict(),
            ),
            preprocessing=None,
        )

    # Step 8: Preprocess (crop with margin)
    try:
        preprocessing = preprocess_face(image, detections[0])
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

    # Step 9: Return success response
    logger.info(
        "Face detection successful: %s - 1 face, quality=accepted",
        filename,
    )
    return FaceDetectResponse(
        status="SUCCESS",
        face_count=face_count,
        face=FaceDetection(
            bounding_box={
                "x": detections[0]["x"],
                "y": detections[0]["y"],
                "width": detections[0]["width"],
                "height": detections[0]["height"],
            },
            detection_confidence=detections[0]["confidence"],
            quality=quality_result.to_dict(),
        ),
        preprocessing=PreprocessingResult(
            completed=preprocessing["completed"],
            width=preprocessing["dimensions"]["width"],
            height=preprocessing["dimensions"]["height"],
            format=preprocessing["format"],
            margin_applied=preprocessing["margin_applied"],
        ),
    )
