from fastapi import APIRouter

from app.core.config import FACE_SERVICE_INFO
from app.schemas.common import ServiceInfoResponse

router = APIRouter()


@router.get(
    "/info",
    response_model=ServiceInfoResponse,
    summary="Get face service information",
    description="Return service name and API version; no sensitive configuration",
)
def get_service_info():
    return ServiceInfoResponse(**FACE_SERVICE_INFO)
