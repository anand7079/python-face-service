# MASHCOD Face Verification Service
## Local Setup and Run Guide (Windows)

This guide documents how to set up the initial MASHCOD Python Face Verification Service on a new Windows device and run it up to the working FastAPI health endpoint.

At this stage, this is only the **FastAPI service skeleton**. Face detection, face embeddings, face matching, liveness checks, and integration with the Java Spring Boot backend have not been implemented yet.

---

## 1. Prerequisites

Install the following:

1. **Python 3.14.7** (the version used for the current setup)
   - Download: https://www.python.org/downloads/
   - During installation, enable the option to add Python to PATH if offered.
2. **Visual Studio Code**
   - Download: https://code.visualstudio.com/
3. **VS Code extensions**
   - Python (Microsoft)
   - Pylance (Microsoft)
   - Python Debugger (Microsoft)
   - Ruff (optional, for linting and formatting)
4. **Git** (recommended for source control)
   - Download: https://git-scm.com/downloads
5. **Postman** (optional at this stage; useful for testing APIs)
   - Download: https://www.postman.com/downloads/

> Python 3.14.7 worked for the initial packages and health endpoint in the development environment. The face-recognition model and its dependencies will be selected later, and may require a different Python version. If so, install that version side by side; do not uninstall Python 3.14.7.

## 2. Verify Python and pip

Open **Command Prompt** or PowerShell and run:

```cmd
python --version
pip --version
```

The current development setup reported:

```text
Python 3.14.7
pip 26.2.1
```

If Windows cannot find `python` or `pip`, check the Python installation and PATH configuration. You can also try the Windows Python launcher:

```cmd
py -0p
py -3.14 --version
```

## 3. Create the project folder

Choose a workspace location. The current project uses:

```text
D:\workstation\mashcod-face-service
```

For a new device, create the folder at the location you prefer. Example:

```cmd
D:
mkdir workstation
cd workstation
mkdir mashcod-face-service
cd mashcod-face-service
```

If the folder already exists, simply navigate into it:

```cmd
D:
cd \workstation\mashcod-face-service
```

## 4. Create and activate a virtual environment

From the project root folder, run:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

After activation, the command prompt should begin with `(.venv)`, for example:

```text
(.venv) D:\workstation\mashcod-face-service>
```

The virtual environment keeps this project's Python packages separate from other Python projects.

Upgrade pip inside the virtual environment:

```cmd
python -m pip install --upgrade pip
```

## 5. Install the Python dependencies

With `(.venv)` active, run:

```cmd
pip install fastapi "uvicorn[standard]" pydantic python-multipart
pip install opencv-python numpy
pip install pytest httpx python-dotenv
```

These packages are used for:

| Package | Purpose |
|---|---|
| `fastapi` | Build the REST API |
| `uvicorn[standard]` | Run the FastAPI application locally |
| `pydantic` | Validate request and response data |
| `python-multipart` | Support file/image upload endpoints later |
| `opencv-python` | Image processing |
| `numpy` | Numerical and image-array operations |
| `pytest` | Automated tests |
| `httpx` | HTTP client and FastAPI test support |
| `python-dotenv` | Load environment variables from a `.env` file |

## 6. Create the project structure

Create this structure in the project root:

```text
mashcod-face-service/
│
├── .venv/
├── app/
│   ├── __init__.py
│   └── main.py
│
└── requirements.txt
```

You can create the initial folders and files from Command Prompt:

```cmd
mkdir app
type nul > app\__init__.py
```

Open the project in VS Code:

```cmd
code .
```

Here, `code` launches Visual Studio Code and `.` means the current directory. If the command is not recognized, open VS Code manually and use **File → Open Folder**, then select the project folder.

## 7. Configure the VS Code Python interpreter

In VS Code:

1. Press `Ctrl + Shift + P`.
2. Search for **Python: Select Interpreter**.
3. Select the interpreter from this project's virtual environment.

The interpreter path should be:

```text
D:\workstation\mashcod-face-service\.venv\Scripts\python.exe
```

If it is not listed, choose **Enter interpreter path** and browse to that file.

When using a new VS Code terminal, confirm that the terminal is using the project's `.venv`. If it is not active, activate it manually:

```cmd
.venv\Scripts\activate
```

## 8. Add the FastAPI application

Create `app/main.py` with this content:

```python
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
```

This creates one endpoint:

- `GET /health` — confirms that the service is running.

## 9. Save the dependency list

From the project root, with `.venv` active, run:

```cmd
pip freeze > requirements.txt
```

This records the installed package versions so the environment can be recreated on another device.

**Important:** Keep the generated `requirements.txt` in source control. Do not copy the `.venv` folder to another computer; recreate it using the instructions in this guide.

On a new device, after creating and activating `.venv`, you can install the recorded dependencies with:

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If the project has a committed `requirements.txt`, use it as the dependency source of truth rather than running the individual install commands again.

## 10. Run the application

Make sure the terminal is in the project root and `.venv` is active:

```cmd
uvicorn app.main:app --reload --port 8000
```

Expected output includes a message similar to:

```text
Uvicorn running on http://127.0.0.1:8000
```

Keep this terminal open while using the service. To stop the server, press `Ctrl + C`.

## 11. Verify the service

Open these addresses in a browser:

| Purpose | URL |
|---|---|
| Health endpoint | http://127.0.0.1:8000/health |
| Interactive API documentation | http://127.0.0.1:8000/docs |
| OpenAPI schema | http://127.0.0.1:8000/openapi.json |

The health endpoint should return:

```json
{
  "status": "UP",
  "service": "mashcod-face-verification"
}
```

The `/docs` page should show the FastAPI Swagger UI with the `GET /health` endpoint.

---

## 12. Quick setup commands for a new device

After installing Python and VS Code, the following is the condensed setup. Run each command from Command Prompt:

```cmd
mkdir D:\workstation\mashcod-face-service
cd /d D:\workstation\mashcod-face-service

python -m venv .venv
.venv\Scripts\activate

python -m pip install --upgrade pip

pip install fastapi "uvicorn[standard]" pydantic python-multipart
pip install opencv-python numpy
pip install pytest httpx python-dotenv

mkdir app
type nul > app\__init__.py
code .
```

Then add the `app/main.py` code from Section 8, save dependencies, and start the server:

```cmd
pip freeze > requirements.txt
uvicorn app.main:app --reload --port 8000
```

If you have already received the project source and its `requirements.txt`, install from that file instead:

```cmd
pip install -r requirements.txt
```

Do not overwrite an existing project's `requirements.txt` with `pip freeze` unless you intentionally want to update its dependency lock list.

## 13. Troubleshooting

### `python` is not recognized

- Confirm Python is installed.
- Reopen Command Prompt after installation.
- Try `py -3.14 --version`.
- Check the Windows PATH configuration.

### `code` is not recognized

Open VS Code manually, then select **File → Open Folder** and choose the project directory. The `code` command can also be enabled through VS Code's command-line/PATH installation options.

### `No module named fastapi`

The virtual environment may not be active, or the packages may have been installed into a different Python interpreter.

Run:

```cmd
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

In VS Code, also verify that the selected interpreter is `.venv\Scripts\python.exe`.

### Port 8000 is already in use

Run the service on another port:

```cmd
uvicorn app.main:app --reload --port 8001
```

Then use `http://127.0.0.1:8001/health`.

---

## 14. Current implementation status

Completed:

- Python environment created.
- Virtual environment created and activated.
- FastAPI, Uvicorn, Pydantic, multipart, OpenCV, NumPy and supporting packages installed.
- `requirements.txt` generated.
- FastAPI application created.
- Local Uvicorn server started.
- Health endpoint verified successfully.

Verified response:

```json
{
  "status": "UP",
  "service": "mashcod-face-verification"
}
```

Not implemented yet:

- Face detection.
- Face alignment and preprocessing pipeline.
- Face embedding generation.
- Face matching/verification.
- Liveness or anti-spoofing.
- Secure communication with the Java Spring Boot backend.
- Biometric enrollment, storage, retention and deletion workflows.
- Production deployment.

**This guide gets a new Windows device to the same working FastAPI health-check stage.** The next implementation work is to select a face model after checking its Python-version compatibility, dependencies, licence and runtime requirements.
