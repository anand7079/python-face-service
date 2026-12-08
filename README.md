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
│   │       ├── health.py
│   │       └── images.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py              # Environment-based settings
│   │   └── logging.py             # Structured logging
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── common.py              # Request/response schemas
│   ├── services/
│   │   ├── __init__.py
│   │   └── image_validation.py    # Image validation logic
│   └── utils/
│       └── __init__.py
│
├── tests/
│   ├── conftest.py
│   ├── test_health.py
│   └── test_image_validation.py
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

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Liveness/health check |
| GET | `/api/v1/face-service/info` | Service name and API version |
| POST | `/api/v1/face-service/images/validate` | Validate image file format, size and decodability |

## Important Notes

- Do not commit `.env`, `.venv/`, `__pycache__/`, or uploaded images.
- `.env` is generated from `.env.example` locally and is in `.gitignore`.
- The Python service does not connect to Neon PostgreSQL directly in this milestone.
- Face detection, matching, and liveness are handled in later milestones (7-9).