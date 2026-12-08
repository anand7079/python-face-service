# MASHCOD Face Attendance
# Milestone 7 – Face Detection and Image Preprocessing

**Implementation sequence:** New milestone sequence; Milestones 1–6 precede this document.  
**Component:** Python Face Verification Service  
**Prerequisite:** Milestone 6 – Python Face Verification Service Foundation  
**Local project:** `D:\workstation\python-face-service`  
**IDE:** VS Code  
**Python:** Use the interpreter verified in Milestone 6. Python 3.14.7 worked for the initial FastAPI/OpenCV setup, but compatibility of any new face-model dependency must be checked separately.

---

## 1. Purpose

Add the first computer-vision capability to the Python service: detect faces in an uploaded image, assess whether the image is suitable for downstream processing, and produce a consistently cropped/preprocessed face image.

This milestone answers:
- Is a face detectable?
- Are there zero, exactly one, or multiple faces?
- Is the detected face sufficiently large and clear for the next stage?
- Can the face be safely cropped and, if reliable landmarks are available, aligned?

**Face detection is not identity recognition.** This milestone does not determine who the person is.

## 2. Prerequisites

Verify Milestone 6 before starting:
- FastAPI service runs locally and `/health` works.
- Image upload validation endpoint and size/type checks are implemented.
- Configuration, error handling and logging are in place.
- Automated tests pass.
- `.env`, `.venv`, temporary uploads and personal test images are excluded from Git.

If Milestone 6 is not complete, finish it first. Preserve the existing project and extend it; do not recreate it.

## 3. Scope

### Included
1. Evaluate and select one face-detection library/model.
2. Verify Python, Windows and CPU compatibility.
3. Review code and pretrained-weight licences for commercial use.
4. Implement a face-detection service module.
5. Detect zero, one and multiple faces.
6. Normalize bounding boxes and return detector confidence when available.
7. Enforce a configurable one-face policy for employee capture images.
8. Add image-quality checks for dimensions, face size, blur, brightness and crop bounds.
9. Crop the detected face safely.
10. Align the face if reliable landmarks are available.
11. Produce a documented intermediate preprocessing output.
12. Add API schemas, clear error codes and automated tests.
13. Document model source, version, licence, dependencies and local execution.

### Not included
- Face embeddings or identity matching.
- Biometric template persistence or employee enrollment.
- Liveness/anti-spoofing.
- Java Spring Boot integration.
- GPS or attendance processing.
- React UI or production deployment.

These are later milestones.

## 4. Model/library selection gate

Do not install several frameworks without a reason. Choose one primary detector after checking:

| Criterion | Required evaluation |
|---|---|
| Python support | Officially supported Python versions |
| Windows support | Available wheels and installation steps |
| CPU inference | Must run without an NVIDIA GPU |
| Detection quality | Works for expected employee capture conditions |
| Landmarks | Availability and quality for alignment |
| Runtime | CPU latency and memory usage |
| Model distribution | Trusted download source and reproducible version |
| Licence | Code and model-weight commercial-use terms |
| Maintenance | Documentation, project activity and security |
| Deployment | Feasibility on intended hosting resources |

Potential detector families may be evaluated, but this plan does not mandate a specific package or model. Record the selected package/version, model name/version, download source and licence. A package licence does not necessarily cover its pretrained weights.

### Python compatibility

The initial service has been tested with Python 3.14.7, FastAPI, OpenCV and NumPy. That does **not** establish compatibility for a face-detection framework.

Before installing the selected model:
1. Check its official Python version support.
2. Confirm Windows 64-bit installation support.
3. Check compatibility with the project's NumPy and OpenCV versions.
4. Confirm CPU inference.
5. If required, install a supported Python version side by side (for example, Python 3.12) and create a new project `.venv` with it.
6. Record the chosen runtime and pin tested dependencies.

Do not uninstall Python 3.14.7. Do not change the current environment until the compatibility decision is made.

## 5. Target project structure

Extend the actual Milestone 6 project. Add only modules that are used.

```text
python-face-service/
│
├── app/
│   ├── main.py
│   ├── api/
│   │   └── routes/
│   │       ├── health.py
│   │       └── images.py
│   ├── core/
│   │   ├── config.py
│   │   └── logging.py
│   ├── schemas/
│   │   ├── common.py
│   │   └── face.py
│   ├── services/
│   │   ├── image_validation.py
│   │   ├── face_detector.py
│   │   ├── image_quality.py
│   │   ├── face_alignment.py
│   │   └── face_preprocessing.py
│   └── utils/
│       └── image_utils.py
│
├── model_files/          # Model files; do not commit by default
├── tests/
│   ├── test_face_detection.py
│   ├── test_image_quality.py
│   └── test_preprocessing.py
├── test_assets/          # Non-personal, permitted test images only
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 6. Detection behaviour

For a single-person employee capture image:

| Detection result | Expected behaviour |
|---|---|
| No face | Reject with `NO_FACE_DETECTED` |
| Exactly one face | Continue to quality checks |
| More than one face | Reject with `MULTIPLE_FACES_DETECTED` |
| Model unavailable | Return a service error, not a no-face result |
| Invalid image | Reuse Milestone 6 validation errors |

Represent a bounding box consistently:
- `x`: left coordinate in pixels
- `y`: top coordinate in pixels
- `width`: box width in pixels
- `height`: box height in pixels

Document that returned coordinates refer to the original uploaded image, even if detection uses a resized working copy.

Return detector confidence only if the selected model provides it. Detection confidence is **not** identity confidence and must not be described as the probability that the person is the employee.

## 7. Image-quality checks

Implement configurable checks with explicit failure reasons. Thresholds are engineering starting points, not universal biometric standards. Calibrate them with representative, consented test data before real use.

Checks:
1. **Image dimensions:** minimum uploaded image width and height.
2. **Face size:** minimum detected face-box width/height.
3. **Blur:** a documented sharpness heuristic, such as variance of the Laplacian.
4. **Brightness:** detect severely underexposed or overexposed face crops.
5. **Crop bounds:** ensure the face crop is within image boundaries and has usable dimensions.
6. **Landmarks:** where supported, check that required landmarks are present and usable.

Possible error codes:
- `IMAGE_TOO_SMALL`
- `FACE_TOO_SMALL`
- `IMAGE_TOO_BLURRY`
- `IMAGE_TOO_DARK`
- `IMAGE_TOO_BRIGHT`
- `FACE_OUT_OF_BOUNDS`
- `LANDMARKS_UNAVAILABLE`

Thresholds must be configurable, documented with units and rationale, and tested at their boundaries. These checks do not prove image authenticity or liveness.

## 8. Crop, alignment and preprocessing

For a face that passes detection and quality checks:

1. Convert the detector bounding box to original-image coordinates.
2. Expand the crop using a configurable margin.
3. Clamp crop coordinates to image boundaries.
4. Align the face only if reliable landmarks are available.
5. Produce a documented intermediate face image.
6. Explicitly document dimensions, channel order, colour space and data type.
7. Ensure deterministic output for the same image and configuration.

Do not invent a final input size or normalization formula for a recognition model that has not yet been selected. Milestone 7 should produce a well-defined intermediate face crop. Milestone 8 will adapt it to the selected embedding model's exact input requirements.

Keep processing in memory where practical. Do not persist original uploads or processed face crops by default.

## 9. API design

Retain the existing health and service-info endpoints.

Add:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/face-service/faces/detect` | Validate an uploaded image, detect faces, assess quality and return structured detection information |

Reuse Milestone 6 upload size/type checks. This endpoint must not accept an employee ID or claim to enroll or verify an employee.

### Illustrative successful response

```json
{
  "status": "SUCCESS",
  "faceCount": 1,
  "face": {
    "boundingBox": {
      "x": 120,
      "y": 70,
      "width": 210,
      "height": 210
    },
    "detectionConfidence": 0.98,
    "quality": {
      "accepted": true,
      "checks": {
        "minimumFaceSize": true,
        "blur": true,
        "brightness": true
      }
    }
  },
  "preprocessing": {
    "completed": true,
    "width": 224,
    "height": 224,
    "format": "RGB"
  }
}
```

This is a proposed response shape, not hardcoded output. Values must come from actual model and processing results. The final intermediate dimensions and colour format must be documented and consistent with implementation.

### Illustrative rejection response

```json
{
  "status": "REJECTED",
  "code": "MULTIPLE_FACES_DETECTED",
  "message": "Please submit an image containing only one face."
}
```

Use documented HTTP status codes. Expected user-correctable image errors should use suitable 4xx responses. Model loading and unexpected processing failures should use 5xx responses; never report a model failure as a no-face result.

## 10. Configuration

Extend the Milestone 6 settings system. These are example setting names; align them with the existing configuration style:

```env
FACE_DETECTOR_PROVIDER=<selected-provider>
FACE_MODEL_NAME=<selected-model>
FACE_MODEL_PATH=model_files
FACE_MIN_IMAGE_WIDTH=<documented-value>
FACE_MIN_IMAGE_HEIGHT=<documented-value>
FACE_MIN_FACE_SIZE=<documented-value>
FACE_BLUR_THRESHOLD=<calibrated-value>
FACE_BRIGHTNESS_MIN=<calibrated-value>
FACE_BRIGHTNESS_MAX=<calibrated-value>
FACE_CROP_MARGIN=<documented-value>
```

Validate settings at startup. Fail clearly if a required model is missing or incompatible. Do not commit model files or secrets.

## 11. Automated testing

Use pytest and permitted non-personal test images. Synthetic images can cover negative cases. Do not commit employee photographs or real biometric samples.

### Detection tests
- No-face image returns `NO_FACE_DETECTED`.
- One-face image returns one detection.
- Multiple-face image is rejected by the single-face policy.
- Bounding boxes remain within original image dimensions.
- Detector confidence, if provided, is within its documented range.
- Model load failure produces a service error.

### Quality tests
- Image below minimum dimensions is rejected.
- Face below minimum size is rejected.
- Blurry image is rejected according to the configured heuristic.
- Too-dark and too-bright images are rejected.
- A valid fixture passes configured checks.
- Threshold boundary behaviour is tested.

### Crop and preprocessing tests
- Crop remains within image boundaries.
- Crop margin is applied consistently.
- Alignment is deterministic for fixed inputs/model version.
- Output dimensions, channel order and data type match documentation.
- Missing or invalid landmarks are handled safely.
- Uploads/crops are not unintentionally persisted.

### API tests
- Valid one-face request.
- No-face request.
- Multiple-face request.
- Invalid, unsupported and oversized uploads.
- Model unavailable.
- Unexpected errors do not expose stack traces or filesystem paths.

Use pinned model versions and stable fixtures. Where inference differs slightly across hardware, use reasonable tolerances rather than brittle exact floating-point comparisons.

## 12. Security, privacy and operational requirements

- Process images in memory where practical.
- Clean up temporary files in `finally` blocks if temporary storage is necessary.
- Never log raw images, image bytes, biometric embeddings or secrets.
- Do not put image content in exception messages.
- Limit upload size, processing time and concurrent work.
- Verify model file source and provenance.
- Document model and weight licences.
- Use consented, purpose-limited test images.
- Define consent, access control, encryption, retention and deletion before real employee enrollment.
- Do not describe quality checks as liveness or anti-spoofing.

## 13. Implementation sequence

Work one step at a time. Verify each step before proceeding.

### Step 1 – Review Milestone 6
- Inspect actual source files and `requirements.txt`.
- Run existing tests.
- Confirm active interpreter and Python version.
- Preserve health endpoint and upload-validation contracts.

### Step 2 – Select the detector
- Compare candidate detectors.
- Verify Python/Windows/CPU compatibility.
- Review code and model-weight licences.
- Test installation and basic local inference.
- Record provider, model, version and source.

Do not implement the rest of the pipeline against an unselected model.

### Step 3 – Install and load the model
- Add only required, pinned dependencies.
- Isolate model loading behind a service module.
- Load the model once at application startup or through a controlled lazy-loading strategy.
- Fail clearly if the model cannot load.
- Do not reload the model for every request.

### Step 4 – Implement detection
- Convert validated upload bytes to an image array.
- Run face detection.
- Normalize output to the application's bounding-box schema.
- Implement zero/one/multiple-face outcomes.

### Step 5 – Implement image-quality checks
- Add configurable checks and failure codes.
- Document heuristic thresholds and rationale.
- Add unit tests, including threshold boundaries.

### Step 6 – Implement crop and preprocessing
- Crop with a configurable margin.
- Align only when reliable landmarks are available.
- Produce a documented intermediate face image.
- Keep image data in memory and release resources.

### Step 7 – Add API endpoint
- Register the detection route.
- Add request/response schemas.
- Apply upload limits and consistent error handling.
- Never return raw image data.

### Step 8 – Add tests and Postman verification
- Add unit, service and API tests.
- Test success and rejection scenarios.
- Verify response contracts and status codes in Postman.
- Confirm `/health` still works.

### Step 9 – Document and hand over
- Update `requirements.txt` with tested versions.
- Update README with model installation and run commands.
- Record model provenance and licence.
- Record local CPU runtime and memory observations.
- Confirm all tests pass before Milestone 8.

## 14. Definition of done

Milestone 7 is complete when:

- [x] Milestone 6 tests still pass.
- [x] One detector is selected and compatibility/licence are reviewed.
- [x] Model loads once and fails clearly if unavailable.
- [x] Zero, one and multiple faces are handled correctly.
- [x] Single-face policy is enforced.
- [x] Bounding boxes are normalized and valid.
- [x] Configurable image-quality checks are implemented and tested.
- [x] Face crop and intermediate preprocessing are deterministic and documented.
- [x] Raw images and face crops are not unintentionally retained.
- [x] Errors are consistent and do not leak internal details.
- [x] Automated tests pass (39 tests, 0 failures).
- [x] Postman verification is documented.
- [x] Dependency versions, model version, source and licence are recorded.
- [x] Existing `/health` endpoint remains operational.

---

## Implementation Summary

### Detector selected
- **Provider:** OpenCV Haar cascade (`opencv_haar`)
- **Model:** `haarcascade_frontalface_default.xml` (Stump-based 24x24 discrete Adaboost frontal face detector, created by Rainer Lienhart)
- **Source:** https://github.com/opencv/opencv/tree/master/data/haarcascades
- **Licence:** Intel License Agreement (Open Source Computer Vision Library) — BSD-compatible, permits commercial use
- **Package:** `opencv-contrib-python-headless==5.1.0.95` (provides `cv2.CascadeClassifier`)
- **Python:** 3.14.7, Windows 64-bit, CPU inference

### Endpoints added

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/v1/face-service/faces/detect` | Validate image, detect faces, assess quality, return structured detection info |

### Detection behaviour

| Result | Behaviour | Error code |
|--------|-----------|------------|
| No face | Reject | `NO_FACE_DETECTED` |
| Exactly one face | Continue to quality checks | — |
| Multiple faces | Reject (one-face policy) | `MULTIPLE_FACES_DETECTED` |
| Model unavailable | Service error (5xx) | `MODEL_LOAD_FAILED` / `MODEL_NOT_LOADED` |

### Image-quality checks

- Minimum image dimensions (configurable, default: 200x200)
- Minimum face size (configurable, default: 80x80)
- Blur detection via Laplacian variance (configurable, default: 100.0)
- Brightness range check (configurable, default: 30-220)
- Crop bounds validation

### Crop and preprocessing

- Configurable margin expansion (default: 0.3)
- Clamped to image boundaries
- Output: BGR uint8, documented dimensions, channel order, colour space
- Deterministic output for same input and configuration

### Test results
- 39 tests pass (29 pre-existing Milestone 6 + 10 new Milestone 7)
- 0 failures, 0 errors

## 15. Handover to Milestone 8

Milestone 8 covers face embeddings and identity matching:

- Select a recognition/embedding model and verify its licence/runtime compatibility.
- Generate an embedding from the preprocessed face.
- Define embedding representation and model-version metadata.
- Support enrollment through a service interface.
- Compare a probe embedding with an enrolled template.
- Evaluate similarity metrics and thresholds using a representative validation dataset.
- Return a verification result and calibrated score.
- Test same-person and different-person comparisons.

Do not hardcode a threshold based on a single sample or model example. Threshold calibration and false-accept/false-reject evaluation are required before operational use.

---

## Python face-service milestone breakdown

| Milestone | Scope |
|---|---|
| 6 | Service foundation, configuration, APIs and safe image upload validation |
| 7 | Face detection, image quality, crop, alignment and preprocessing |
| 8 | Face embeddings, enrollment support and identity matching |
| 9 | Liveness/anti-spoofing evaluation, security, performance and hardening |

After Milestone 9, Milestone 10 covers Java Spring Boot integration and the complete employee enrollment and attendance verification workflow.

## Architecture principles

1. Java Spring Boot remains authoritative for employee records, user authentication, office configuration, GPS/geofence validation and attendance decisions.
2. Python returns face-processing results; it does not independently mark attendance.
3. Face detection is not face recognition; face recognition is not liveness detection.
4. Detection confidence is not identity confidence.
5. Image-quality checks do not prove that an image is live or genuine.
6. Biometric data requires consent, access control, encryption, retention and deletion safeguards.
7. Do not connect this service directly to Neon in this milestone.
8. Do not assume the selected model will fit Render's memory/CPU limits. Benchmark and assess deployment separately.
