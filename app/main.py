from fastapi import FastAPI

from app.api.routes import faces as faces_routes
from app.api.routes import face_verification as face_verification_routes
from app.api.routes import health as health_routes
from app.api.routes import images as images_routes
from app.api.routes import liveness as liveness_routes
from app.core.config import API_V1_PREFIX, settings
from app.core.logging import configure_logging

configure_logging(settings.log_level)

app = FastAPI(
    title="MASHCOD Face Verification Service",
    description="Face verification microservice",
    version="1.0.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "UP",
        "service": "mashcod-face-verification",
    }


app.include_router(
    health_routes.router,
    prefix=f"{API_V1_PREFIX}/face-service",
    tags=["face-service"],
)

app.include_router(
    images_routes.router,
    prefix=f"{API_V1_PREFIX}/face-service",
    tags=["face-service"],
)

app.include_router(
    faces_routes.router,
    prefix=f"{API_V1_PREFIX}/face-service",
    tags=["face-service"],
)

app.include_router(
    face_verification_routes.router,
    prefix=f"{API_V1_PREFIX}/face-service",
    tags=["face-service"],
)

app.include_router(
    liveness_routes.router,
    prefix=f"{API_V1_PREFIX}/face-service",
    tags=["face-service"],
)
