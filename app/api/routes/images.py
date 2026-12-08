from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.config import MAX_UPLOAD_SIZE_BYTES
from app.core.logging import logger
from app.schemas.common import ErrorResponse, ImageValidationResponse
from app.services.image_validation import ImageValidationError, validate_image_file

router = APIRouter()


@router.post(
    "/images/validate",
    response_model=ImageValidationResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate an uploaded image",
    description="Accept one image and validate file format, size and decodability. "
    "Does not perform face detection or verification.",
)
async def validate_image(file: UploadFile = File(...)):
    filename = file.filename or "unknown"
    content_type = file.content_type or "application/octet-stream"

    logger.info("Received image upload: filename=%s content_type=%s", filename, content_type)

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
        return validate_image_file(filename, content_type, file_bytes)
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
    except Exception as exc:
        logger.exception("Unexpected error during image validation: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                code="INTERNAL_ERROR",
                message="An unexpected error occurred",
            ).model_dump(),
        ) from exc
