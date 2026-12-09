# MASHCOD Face Attendance
# Milestone 6 – Python Face Verification Service Foundation

**Implementation sequence:** New milestone sequence (Milestones 1–5 already documented)  
**Component:** Python Face Verification Service  
**Development environment:** Windows, VS Code, Python virtual environment  
**Current local project:** `D:\workstation\python-face-service`  
**Current Python runtime:** Python 3.14.7 (initial API dependencies verified; face-model compatibility is not yet established)

---

## 1. Purpose

Milestone 6 establishes a maintainable, testable Python service that will later perform face detection and face verification for MASHCOD Face Attendance.

The service is separate from the Java Spring Boot backend.

- **Java Spring Boot** remains the system of record for employees, authentication, office configuration, GPS validation and attendance decisions.
- **Python FastAPI** will provide face-processing capabilities and return structured results to Java.
- **Neon PostgreSQL** continues to be managed by the Java backend. The Python service should not connect directly to Neon in this milestone.

The user's local FastAPI health endpoint is already running. This milestone turns that initial skeleton into a structured service foundation.

## 2. Milestone 6 scope

### Included

1. Review the existing local Python project and installed dependencies.
2. Confirm and configure the Python interpreter and virtual environment in VS Code.
3. Establish a clean application package structure.
4. Add environment-based configuration.
5. Add application startup and health endpoints.
6. Add request/response schemas and consistent error responses.
7. Add image-upload endpoint foundation with safe file validation.
8. Add upload size and content-type limits.
9. Add temporary-file or in-memory image handling without persistent biometric storage.
10. Add structured logging without logging uploaded image content or biometric data.
11. Add automated tests using pytest and FastAPI TestClient/httpx.
12. Document local run, test and dependency installation commands.

### Not included

- Face detection or recognition model selection and inference.
- Face alignment or embedding generation.
- Face enrollment or biometric template persistence.
- Face matching or similarity thresholds.
- Liveness/anti-spoofing.
- Java Spring Boot integration.
- Attendance check-in/check-out.
- React UI.
- Production deployment.

Those are handled in later milestones.

## 3. Technology baseline

| Component | Planned technology |
|---|---|
| Language | Python |
| API framework | FastAPI |
| ASGI server | Uvicorn |
| Validation | Pydantic |
| Image upload | python-multipart |
| Image processing foundation | OpenCV and NumPy |
| Automated tests | pytest, FastAPI TestClient/httpx |
| Environment configuration | pydantic-settings or a deliberately selected environment configuration approach |
| Local IDE | VS Code |
| Dependency isolation | `.venv` |
| API testing | Swagger UI and Postman |

### Python version compatibility gate

Python 3.14.7 has already been used successfully for the initial FastAPI, Uvicorn, Pydantic, OpenCV and NumPy setup in the user's local environment.

However, this does **not** prove that a future face-recognition or deep-learning framework supports Python 3.14. Before adding any model dependency, verify:
- Official supported Python versions.
- Windows wheels and installation instructions.
- CPU inference support.
- Compatibility with the selected OpenCV and NumPy versions.
- Model licence and commercial-use conditions.

Do not downgrade or uninstall Python 3.14.7 now. If a later model requires Python 3.12 or another supported version, install it side by side and create this project's virtual environment with that interpreter. Record the chosen version in the project documentation.

## 4. Starting point: current local setup

The following has already been completed and verified:

- Python 3.14.7 installed.
- Virtual environment created at `.venv`.
- Initial packages installed:
  - `fastapi`
  - `uvicorn[standard]`
  - `pydantic`
  - `python-multipart`
  - `opencv-python`
  - `numpy`
  - `pytest`
  - `httpx`
  - `python-dotenv`
- `requirements.txt` generated.
- `app/main.py` created.
- FastAPI server started locally.
- `GET /health` returns:

```json
{
  "status": "UP",
  "service": "mashcod-face-verification"
}
```

Do not recreate the project or blindly overwrite its dependency file. Inspect the existing files first and make incremental changes.

## 5. Target project structure

The structure below is the intended outcome. Add folders incrementally; do not create empty abstractions that are not used.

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
│   │       ├── health.py
│   │       └── images.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Environment-based settings
│   │   └── logging.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── common.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── image_validation.py
│   └── utils/
│       └── __init__.py
│
├── tests/
│   ├── conftest.py
│   ├── test_health.py
│   └── test_image_validation.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 6. API design for this milestone

Use a versioned prefix for application APIs. Health checks may remain unversioned for simple monitoring.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness/health check |
| GET | `/api/v1/face-service/info` | Return service name and API version; no sensitive configuration |
| POST | `/api/v1/face-service/images/validate` | Accept one image and validate file format, size and decodability |

The image-validation endpoint is only an upload and file-integrity check in Milestone 6. It must **not** claim to detect a face or verify identity.

### Image validation rules

- Accept only explicitly supported image formats, initially JPEG and PNG.
- Enforce a configurable maximum upload size.
- Do not trust the filename or client-provided MIME type alone.
- Verify that OpenCV can decode the uploaded bytes.
- Reject empty, malformed, unsupported or oversized files with clear client errors.
- Avoid writing raw uploads to permanent storage.
- Do not log image bytes, face data or other biometric content.
- Do not return uploaded image data in the API response.

Exact size limits and image dimensions should be configurable and documented. Choose sensible initial limits during implementation and test boundary cases.

## 7. Configuration and secrets

Use environment-based settings rather than hardcoding environment-specific values.

Proposed `.env.example`:

```env
APP_NAME=MASHCOD Face Verification Service
APP_ENV=local
API_V1_PREFIX=/api/v1
MAX_UPLOAD_SIZE_MB=10
ALLOWED_IMAGE_FORMATS=jpeg,png
LOG_LEVEL=INFO
```

The values above are proposed starting defaults and should be validated during implementation.

Rules:
- Commit `.env.example`, not `.env`.
- Add `.env` to `.gitignore`.
- Never commit API secrets or credentials.
- Do not put model files, uploaded face images or biometric templates in Git.
- Keep local development configuration separate from deployment configuration.

## 8. Error handling and logging

Use consistent JSON error responses for expected failures, such as:
- Unsupported file type.
- Empty upload.
- File too large.
- Invalid or undecodable image.
- Unexpected internal error.

Do not expose Python stack traces, filesystem paths, environment values or secrets to API clients.

Logging should capture operational events such as request completion, validation failure category and unexpected exceptions. Do not log uploaded images, raw image bytes, face embeddings, authentication secrets or sensitive personal data.

## 9. Automated testing

Use pytest and FastAPI's TestClient (which uses httpx).

Minimum tests:

### Health and service information
- Health endpoint returns HTTP 200.
- Health response contains the expected service status.
- Service information endpoint returns the expected non-sensitive metadata.

### Image upload validation
- Valid JPEG is accepted.
- Valid PNG is accepted.
- Empty file is rejected.
- Unsupported file type is rejected.
- Invalid image bytes are rejected.
- Oversized file is rejected.
- Incorrect MIME type does not bypass content validation.
- Temporary upload resources are cleaned up where applicable.

Tests should create synthetic test images or use non-personal test fixtures. Do not use real employee face images in automated tests.

## 10. Implementation sequence

Work one step at a time. Do not proceed to the next step until the current step is verified.

### Step 1 – Inspect existing project

- Confirm current directory and `.venv` activation.
- Inspect `app/main.py` and `requirements.txt`.
- Confirm VS Code uses `D:\workstation\python-face-service\.venv\Scripts\python.exe`.
- Run the existing health endpoint before changing anything.

### Step 2 – Establish package structure

- Create only the required folders and `__init__.py` files.
- Keep the existing health endpoint working.
- Move health route code into a route module if appropriate.
- Register routers from `main.py`.

### Step 3 – Add settings

- Implement environment-based configuration.
- Add `.env.example` and `.gitignore`.
- Validate configuration values at startup.
- Ensure secrets and local files are excluded from Git.

### Step 4 – Add API schemas and errors

- Define stable response models.
- Add consistent validation and exception handling.
- Ensure unexpected exceptions do not expose internals.

### Step 5 – Implement image validation

- Add upload endpoint.
- Validate size, supported format and actual image decoding.
- Avoid persistent storage.
- Add safe resource cleanup.

### Step 6 – Add tests

- Add health, service-info and image-validation tests.
- Run the full test suite.
- Fix failures before proceeding.

### Step 7 – Documentation and verification

- Update README with setup, run and test commands.
- Confirm `requirements.txt` contains the dependencies actually used.
- Verify health endpoint, Swagger docs and upload validation through Postman.
- Confirm `.env`, `.venv`, temporary uploads and model files are excluded from Git.

## 11. Commands for local development

Activate the environment from the project root:

```cmd
.venv\Scripts\activate
```

Install dependencies from the committed requirements file:

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run the service:

```cmd
uvicorn app.main:app --reload --port 8000
```

Run tests:

```cmd
python -m pytest -v
```

Local endpoints:

- Health: `http://127.0.0.1:8000/health`
- Swagger: `http://127.0.0.1:8000/docs`

Keep the existing health response contract unless there is a documented reason to change it.

## 12. Definition of done

- [x] Existing local project has been reviewed and preserved.
- [x] VS Code uses the correct `.venv` interpreter.
- [x] Structured FastAPI application and router layout are in place.
- [x] Environment-based configuration works.
- [x] Health and service-info endpoints work.
- [x] Image upload validation works without persistent biometric storage.
- [x] File size, file type and image decoding checks are tested.
- [x] Error responses are consistent and do not leak internals.
- [x] Logging avoids biometric data and secrets.
- [x] Automated tests pass (10 tests, 0 failures).
- [x] `requirements.txt`, `.gitignore`, `.env.example` and README are updated.
- [x] Existing `/health` endpoint remains operational.
- [x] Handover notes are complete.

---

## 13. Implementation Handoff Notes

### Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Liveness/health check |
| GET | `/api/v1/face-service/info` | Service name and API version |
| POST | `/api/v1/face-service/images/validate` | Validate image file format, size and decodability |

### Project structure

```
python-face-service/
├── .venv/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app, router registration
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py          # /info route
│   │       └── images.py          # /images/validate route
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # pydantic Settings from .env
│   │   └── logging.py             # structured logging
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── common.py              # ErrorResponse, HealthResponse, ServiceInfoResponse, ImageValidationResponse
│   ├── services/
│   │   ├── __init__.py
│   │   └── image_validation.py    # validate_image_file, cleanup_temp_file
│   └── utils/
│       └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py                # TestClient fixture, synthetic image fixtures
│   ├── test_health.py             # 3 tests
│   └── test_image_validation.py   # 7 tests
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

### Configuration
- `.env.example` committed, `.env` in `.gitignore` (not committed)
- Settings: APP_NAME, APP_ENV, API_V1_PREFIX, MAX_UPLOAD_SIZE_MB, ALLOWED_IMAGE_FORMATS, LOG_LEVEL
- Defaults: max upload 10 MB, allowed formats jpeg/jpg/png, log level INFO

### Image validation rules
- Accepts JPEG (.jpg/.jpeg) and PNG (.png)
- Validates file is non-empty, within size limit, and decodable by OpenCV
- Does not trust client MIME type; validates by file extension and actual decode
- No persistent storage of uploaded images
- No image bytes, face data, or biometric content in logs or responses

### Error handling
- Consistent JSON error responses via `ErrorResponse` schema
- Error codes: EMPTY_FILE, FILE_TOO_LARGE, UNSUPPORTED_FORMAT, INVALID_IMAGE, INTERNAL_ERROR
- No stack traces or internals exposed to clients

### Test results
- 10 tests pass (3 health + 7 image validation), 0 failures

### Known limitations
- Face detection, recognition, embeddings, enrollment, matching, liveness — not in this milestone
- Java Spring Boot integration — not in this milestone
- `.env` file not yet created locally (copy from `.env.example`)

---

## Handover to Milestone 7

Milestone 7 will cover the face-detection and image-preprocessing pipeline:

- Select a face-detection approach after checking compatibility and licence.
- Detect zero, one or multiple faces.
- Define the one-face-only rule for enrollment/verification images.
- Assess image quality, blur, lighting and face size.
- Align and preprocess a detected face.
- Add automated tests using non-personal test images.

No identity matching should be implemented in Milestone 7; that belongs to Milestone 8.

---

# Python Face Service – Overall milestone breakdown

The Python face service is planned across **four milestones**:

| Milestone | Coverage |
|---|---|
| 6 | Python service foundation, configuration, API structure and safe image upload validation |
| 7 | Face detection, image quality, alignment and preprocessing |
| 8 | Face embeddings, enrollment support and identity matching |
| 9 | Liveness/anti-spoofing evaluation, security, performance and service hardening |

After Milestone 9, Milestone 10 will handle integration between the Python service and Java Spring Boot, including the complete employee enrollment and attendance verification workflow. The exact division of enrollment responsibilities between Java and Python will be defined before implementation.

## Important implementation principles

1. The Java backend remains authoritative for employee identity, authorization, GPS/geofence checks and attendance decisions.
2. Python provides face-processing results; it does not independently mark attendance.
3. Face detection is not face recognition. Face matching is not liveness detection.
4. Do not claim reliable anti-spoofing unless the chosen model and tests support that claim.
5. Treat face images and embeddings as sensitive biometric data. Define consent, access controls, encryption, retention and deletion before real employee enrollment.
6. Do not connect Python directly to Neon in this milestone.
7. Do not assume Render can run the selected model within its memory or CPU limits. Benchmark locally and assess deployment resources later.
8. Keep every milestone independently testable and document the exact files changed.
