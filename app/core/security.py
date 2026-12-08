from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.core.config import SERVICE_API_KEY
from app.core.logging import logger


api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(api_key_header)):
    """Validate the service-to-service API key.

    Returns the API key on success, raises 401 on missing or invalid key.
    Never logs the key value.
    """
    if api_key is None:
        logger.warning("Missing X-API-Key header")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MISSING_API_KEY", "message": "Service authentication required"},
        )

    if api_key != SERVICE_API_KEY:
        logger.warning("Invalid X-API-Key provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_API_KEY", "message": "Invalid service authentication key"},
        )

    return api_key
