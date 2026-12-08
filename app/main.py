
from fastapi import FastAPI

app = FastAPI(
    title="MASHCOD Face Verification Service",
    description="Face verification microservice",
    version="1.0.0"
)


@app.get("/health")
def health_check():
    return {
        "status": "UP",
        "service": "mashcod-face-verification"
    }
