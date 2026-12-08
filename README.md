# MASHCOD Face Verification Service

Python FastAPI microservice for face processing in the MASHCOD Face Attendance system.

## Project Structure

```text
python-face-service/
│
├── .venv/                         # Local only; never commit
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app creation and router registration
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py          # /health, /info routes
│   │       ├── images.py          # /images/validate route (Milestone 6)
│   │       └── faces.py           # /faces/detect route (Milestone 7)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Environment-based settings (pydantic)
│   │   └── logging.py             # Structured logging
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py              # ErrorResponse, HealthResponse, ServiceInfoResponse, ImageValidationResponse
│   │   └── face.py                # Face detection request/response schemas
│   ├── services/
│   │   ├── __init__.py
│   │   ├── image_validation.py    # Image validation logic (Milestone 6)
│   │   ├── face_detector.py       # OpenCV Haar cascade face detector (Milestone 7)
│   │   ├── image_quality.py       # Image quality checks (Milestone 7)
│   │   ├── face_preprocessing.py  # Face crop and preprocessing (Milestone 7)
│   └── utils/
│       └── __init__.py
│
├── model_files/          # Model files (Haar cascade XML); do not commit
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # TestClient fixture, synthetic image fixtures
│   ├── test_health.py          # Health and service info tests
│   ├── test_image_validation.py# Image validation tests (Milestone 6)
│   ├── test_face_detection.py  # Face detection API tests (Milestone 7)
│   ├── test_image_quality.py   # Image quality check tests (Milestone 7)
│   └── test_preprocessing.py   # Face preprocessing tests (Milestone 7)
│
├── .env.example                   # Copy to .env for local development
├── .gitignore
├── requirements.txt
└── README.md
```

## Prerequisites

- Python 3.14.7
- Virtual environment (`.venv`)

## Setup

```cmd
cd D:\workstation\python-face-service
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

## Run the Service

```cmd
.venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

## Run Tests

```cmd
.venv\Scripts\activate
python -m pytest -v
```

## Endpoints

| Method | Endpoint | Purpose | Milestone |
|--------|----------|---------|-----------|
| GET | `/health` | Liveness/health check | 6 |
| GET | `/api/v1/face-service/info` | Service name and API version | 6 |
| POST | `/api/v1/face-service/images/validate` | Validate image file format, size and decodability | 6 |
| POST | `/api/v1/face-service/faces/detect` | Detect faces, assess quality, return structured detection info | 7 |

## Model Files

The face detector uses OpenCV's Haar cascade classifier (`haarcascade_frontalface_default.xml`).
- Source: OpenCV GitHub repository (Intel License / BSD-compatible)
- Location: `model_files/haarcascade_frontalface_default.xml`
- Not committed to Git (see `.gitignore`)

## Important Notes

- Do not commit `.env`, `.venv/`, `__pycache__/`, `model_files/`, or uploaded images.
- `.env` is generated from `.env.example` locally and is in `.gitignore`.
- Face detection is **not** identity recognition — this milestone does not determine who the person is.
- Detection confidence is **not** identity confidence.
- Image-quality checks do **not** prove liveness or anti-spoofing.
- Face embeddings, identity matching, enrollment, and liveness are handled in later milestones (8-10).
- The Python service does not connect to Neon PostgreSQL directly.

## Configuration

See `.env.example` for all available settings including:
- `FACE_DETECTOR_PROVIDER`, `FACE_MODEL_NAME`, `FACE_MODEL_PATH`
- `MIN_IMAGE_WIDTH`, `MIN_IMAGE_HEIGHT`, `MIN_FACE_SIZE`
- `BLUR_THRESHOLD`, `BRIGHTNESS_MIN`, `BRIGHTNESS_MAX`
- `CROP_MARGIN`, `ONE_FACE_POLICY`
