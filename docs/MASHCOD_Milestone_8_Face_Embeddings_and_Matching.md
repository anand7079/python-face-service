# MASHCOD Face Attendance — Milestone 8 Implementation Plan

**Milestone:** 8 — Face Embeddings, Enrollment Support, and One-to-One Identity Matching  
**Project folder (renamed):** `D:\workstation\python-face-service`  
**Prerequisites:** Milestones 6 and 7 completed and verified.

## 1. Objective

Milestone 7 detects a face, checks image quality, and produces a crop/aligned face image. Milestone 8 converts that processed face into a numerical face embedding, supports employee enrollment-template creation, and compares a new sample with an enrolled template.

The Python service performs face-model inference and comparison only. Java Spring Boot remains the system of record for employees, authentication, enrollment authorization, biometric-template persistence, GPS/geofence checks, attendance rules, and attendance records.

## 2. Scope

### Included
- Select a face-embedding model and verify its code/weights licence.
- Verify compatibility with the local Python and Windows environment.
- Generate embeddings from Milestone 7's accepted face output.
- Validate vector dimensions, numeric values, normalization and model version.
- Return an enrollment embedding to the trusted Java backend.
- Implement one-to-one verification against a supplied enrolled template.
- Return similarity, threshold and match decision.
- Add tests, evaluation notes and a Java integration contract.

### Excluded
- Liveness/anti-spoofing (Milestone 9).
- Persistent employee or biometric database in Python.
- Login/JWT authorization, GPS, attendance marking or employee management.
- React UI, one-to-many identity search or final production deployment.

## 3. Architecture

```text
React capture (later)
       |
       v
Java Spring Boot
  - authenticates user and identifies employee
  - authorizes enrollment/verification
  - retrieves stored template
  - calls Python service
       |
       v
Python FastAPI
  - validates image / uses Milestone 7 pipeline
  - generates embedding
  - compares compatible embeddings
  - returns score and model metadata
       |
       v
Java Spring Boot
  - securely stores approved template
  - applies business rules and GPS/geofence checks
  - decides whether attendance can be recorded
```

A face match alone must never mark attendance. Python must not become the source of truth for employee identity or attendance.

## 4. Model selection and compatibility gate

Do not assume a model, embedding dimension, input size or threshold. Evaluate candidates (for example, a reputable ArcFace-based implementation or another suitable face-embedding model) against:

| Area | Required check |
|---|---|
| Runtime compatibility | Supported Python version and deep-learning runtime |
| Windows | Installs and runs locally |
| CPU | CPU inference works; GPU is optional |
| Dependencies | Compatible NumPy, OpenCV and inference-runtime versions |
| Input | Exact image size, colour order and pixel normalization |
| Output | Embedding dimension and normalization behaviour |
| Licence | Both code and pretrained weights allow intended commercial use |
| Provenance | Trusted source, model version and checksum/source recorded |
| Performance | Model load time, inference time and memory use |
| Quality | Genuine/impostor comparison evaluation |

The existing FastAPI/OpenCV skeleton was verified with Python 3.14.7. That does not guarantee the selected face-model runtime supports Python 3.14. Try the current `.venv` first. If the chosen stack does not support it, install a supported Python version side-by-side (for example, 3.11 or 3.12 if required), recreate the virtual environment with that interpreter, and retain Python 3.14. Do not force incompatible packages together.

Create `docs/model-selection.md` recording model/library, weight version, official source, code and weights licences, tested Python/runtime versions, input contract, embedding dimension, normalization, CPU performance, memory use, limitations and selection rationale. Do not obtain weights from unofficial sources.

## 5. Proposed project structure

Extend the existing project; do not recreate it. Adjust names to match the actual Milestone 6–7 files and avoid duplicate implementations.

```text
D:\workstation\python-face-service
├── .venv\
├── app\
│   ├── api\routes\
│   │   ├── health.py
│   │   ├── image_validation.py
│   │   ├── face_detection.py
│   │   └── face_verification.py
│   ├── core\
│   │   ├── config.py
│   │   ├── errors.py
│   │   └── logging_config.py
│   ├── schemas\
│   │   ├── image.py
│   │   └── face_verification.py
│   ├── services\
│   │   ├── face_detector.py
│   │   ├── image_quality.py
│   │   ├── face_alignment.py
│   │   ├── face_preprocessing.py
│   │   ├── face_embedding.py
│   │   └── face_matching.py
│   └── main.py
├── tests\
│   ├── test_face_embedding.py
│   ├── test_face_matching.py
│   └── test_face_verification_api.py
├── docs\
│   └── model-selection.md
├── .env.example
├── .gitignore
└── requirements.txt
```

## 6. Embedding service

Implement a service that:
1. Loads the model once at startup or via controlled lazy loading; never reloads it for every request.
2. Accepts only the accepted face crop/aligned output from Milestone 7.
3. Applies the model's exact resize, colour conversion and pixel normalization.
4. Runs inference without training or modifying model weights.
5. Converts output to a consistent numeric vector.
6. Rejects empty vectors, unexpected dimensions, NaN and infinity.
7. Applies L2 normalization only if required by the selected model/comparison contract.
8. Returns model name/version and embedding dimension as metadata.

Do not confuse face-detection confidence with identity similarity. Do not round vector values before comparison, log raw vectors, or assume every model uses the same input size/channel order/normalization.

## 7. Embedding template contract

An embedding is sensitive biometric data. Python should return a structured payload to the trusted Java backend; Java owns persistence and access control.

Illustrative representation (vector shortened for readability):

```json
{
  "model": "selected-model-name",
  "modelVersion": "documented-version",
  "embeddingVersion": 1,
  "dimension": 512,
  "normalization": "l2",
  "embedding": [0.0123, -0.0456]
}
```

The real vector must have the exact dimension required by the selected model. Store model and preprocessing version metadata with each template. Never compare templates created by incompatible model versions or preprocessing contracts.

Do not create a biometric database in Python or save uploaded employee images/embeddings to local disk in this milestone. Java should store the approved template securely, with appropriate encryption and access controls. Define consent, purpose, retention, deletion and manual fallback before real employee enrollment.

## 8. Matching strategy

Implement **one-to-one verification** only:

> Does this newly captured face match the enrolled template for the employee already identified by the authenticated Java backend?

Do not implement one-to-many identification/search in this milestone.

For L2-normalized vectors, cosine similarity is a suitable initial metric:

\[
\operatorname{cosine}(a,b)=\frac{a\cdot b}{\|a\|\|b\|}
\]

If both vectors are already L2-normalized, cosine similarity is their dot product. The model and evaluation process determine score interpretation and threshold. There is no universal safe threshold such as 0.5, 0.6 or 0.7.

Return `match`, `similarity`, `threshold`, `model`, `modelVersion` and `embeddingVersion`. Make the threshold configurable, not scattered as a hardcoded constant. Mark any initial demo threshold as provisional until evaluated.

## 9. API design

Use the existing API version prefix, validation conventions and error response format.

### 9.1 Generate an enrollment embedding

```http
POST /api/v1/face-service/embeddings
Content-Type: multipart/form-data
```

Input: `file` image upload.

Processing: apply Milestone 6 upload validation; run Milestone 7 detection/quality checks; require exactly one acceptable face; generate the embedding; return vector and metadata; do not persist the image or embedding in Python.

Illustrative response (vector abbreviated):

```json
{
  "status": "SUCCESS",
  "model": "selected-model-name",
  "modelVersion": "documented-version",
  "embeddingVersion": 1,
  "dimension": 512,
  "normalization": "l2",
  "embedding": [0.0123, -0.0456]
}
```

### 9.2 Verify embeddings

```http
POST /api/v1/face-service/verify
Content-Type: application/json
```

Illustrative request:

```json
{
  "model": "selected-model-name",
  "modelVersion": "documented-version",
  "embeddingVersion": 1,
  "enrolledEmbedding": [0.0123, -0.0456],
  "probeEmbedding": [0.0119, -0.0448]
}
```

For the first iteration, the probe vector may come from the embedding endpoint. A later refinement can accept a probe image and run the complete pipeline in one request. Keep the API contract explicit and avoid duplicating processing.

Illustrative response:

```json
{
  "match": true,
  "similarity": 0.83,
  "threshold": 0.75,
  "model": "selected-model-name",
  "modelVersion": "documented-version",
  "embeddingVersion": 1
}
```

All sample values are illustrative. Do not copy the example threshold into production configuration.

### 9.3 Service information

Extend the existing service-info endpoint, if present, with safe metadata: service version, model loaded/not loaded, model identifier/version, embedding dimension and (if appropriate for an internal endpoint) configured threshold. Never expose secrets, filesystem paths, raw vectors or unnecessary internal configuration.

## 10. Validation and errors

Suggested error codes:

| Condition | Error code |
|---|---|
| No acceptable face | `NO_FACE_DETECTED` |
| Multiple faces | `MULTIPLE_FACES_DETECTED` |
| Milestone 7 quality failure | Reuse its existing error code |
| Wrong vector dimension | `EMBEDDING_DIMENSION_MISMATCH` |
| Different model/version | `MODEL_VERSION_MISMATCH` |
| Different embedding contract | `EMBEDDING_VERSION_MISMATCH` |
| Empty/malformed vector | `INVALID_EMBEDDING` |
| NaN/infinite values | `INVALID_EMBEDDING_VALUES` |
| Model unavailable | `FACE_MODEL_UNAVAILABLE` |
| Inference failure | `FACE_EMBEDDING_FAILED` |

Validate both vectors' dimensions, finite numeric values, normalization contract and compatibility. Handle zero vectors safely to avoid division by zero. Preserve Milestone 6 request-size limits. Return safe client errors; keep stack traces in protected logs only.

## 11. Evaluation and threshold calibration

A working comparison is not automatically accurate enough for attendance. Evaluate using lawful, consented and representative test data. Keep development/tuning data separate from final evaluation data.

Measure:
- Genuine comparisons: two samples of the same person.
- Impostor comparisons: samples of different people.
- False Acceptance Rate (FAR).
- False Rejection Rate (FRR).
- ROC and/or TAR at selected FAR levels, where appropriate.
- Performance across lighting, camera quality, pose and capture-time differences.

Do not substitute scraped personal photos or celebrity images for a consented evaluation set. Do not upload employee or personal biometric images to public repositories or unapproved services. Record data source, consent basis, evaluation protocol, threshold rationale and limitations. A small demo set can verify the code path but cannot establish production-grade accuracy.

## 12. Automated tests

Use synthetic vectors for matching unit tests. Use permitted face-image fixtures only for end-to-end model tests.

**Embedding tests**
- Model loads and returns expected vector dimension.
- Output values are finite and normalization follows the contract.
- Invalid/empty input fails safely.
- Model is not reloaded on every request.

**Matching tests**
- Identical vectors produce expected high similarity.
- Controlled different vectors produce lower similarity.
- Match is true at/above configured threshold and false below it.
- Wrong dimensions, incompatible versions, zero vectors and non-finite values are rejected.
- Comparison is symmetric where required by the chosen metric.

**API tests**
- Valid single-face image returns an embedding.
- No-face, multiple-face and quality failures return expected errors.
- Compatible vectors can be verified.
- Malformed payloads are rejected.
- Existing health endpoint remains operational.
- No raw image/vector is written to logs or disk by default.

## 13. Security and privacy

Before enrolling real employees:
- Obtain informed consent and explain purpose and retention.
- Provide a practical non-biometric/manual attendance fallback.
- Restrict enrollment/verification to authorized Java backend workflows.
- Keep Python private or add service-to-service authentication before deployment.
- Encrypt templates at rest and protect transport with HTTPS/TLS.
- Restrict template retrieval/export.
- Never expose vectors in application logs, analytics, URLs or frontend responses.
- Define retention and deletion, including employee exit and applicable consent withdrawal.
- Use trusted, licence-compatible model weights and dependencies.
- Add request limits, rate limits and safe errors before public exposure.

This milestone is for controlled implementation/testing, not a declaration of legal or production readiness.

## 14. Local workflow

Use the **renamed folder** in all commands and future implementation instructions:

```cmd
cd /d D:\workstation\python-face-service
.venv\Scripts\activate
code .
```

PowerShell equivalent:

```powershell
cd D:\workstation\python-face-service
.\.venv\Scripts\Activate.ps1
```

Before coding:
1. Confirm Milestones 6 and 7 files/tests are present.
2. Run existing tests and verify `/health`.
3. Record Python and installed package versions.
4. Select/document the model before adding dependencies.
5. Install dependencies only inside this project's virtual environment.
6. Update `requirements.txt` after successful installation.
7. Implement embedding service, matching service, schemas, routes and tests incrementally.
8. Run unit/API tests and verify through Postman.
9. Keep biometric test data out of Git and remove temporary data after testing.

If PowerShell blocks activation, use Command Prompt activation or appropriate local execution-policy guidance; do not indiscriminately disable system security settings.

## 15. Postman checklist

1. `GET /health` still returns the healthy response.
2. Service-info reports model state/version.
3. A valid single-face image returns an embedding of the expected dimension.
4. No-face and multiple-face images return clear errors.
5. Comparing a compatible vector with itself produces high similarity and a match.
6. A controlled different-person test returns a non-match according to the evaluated threshold.
7. Wrong dimensions and model-version mismatches are rejected.
8. The response contains no employee identity or attendance decision.
9. Python does not persist uploaded images or templates by default.

Use only test images you have permission to process.

## 16. Definition of Done

- [ ] Model and weights selected; source and licences documented.
- [ ] Python/runtime compatibility verified.
- [ ] Model loads once and generates embeddings from Milestone 7 output.
- [ ] Dimension, normalization and embedding version are explicit.
- [ ] Enrollment embedding endpoint works.
- [ ] One-to-one verification endpoint works.
- [ ] Similarity and threshold logic are configurable and tested.
- [ ] Evaluation is documented; demo threshold is labelled provisional.
- [ ] Invalid vectors, version mismatches and model failures are handled.
- [ ] Unit and API tests pass.
- [ ] Existing health, validation and detection endpoints still work.
- [ ] No biometric image/vector is persisted or logged by Python by default.
- [ ] Java integration contract is documented.
- [ ] Project path is `D:\workstation\python-face-service`.

## 17. Handover to Milestone 9

Milestone 9 covers liveness/presentation-attack evaluation (printed photos, screen replay and related risks), model/library compatibility, secure service configuration and authentication, request limits, CPU/memory/performance profiling, deployment readiness, monitoring and privacy safeguards.

Java Spring Boot integration and the complete employee enrollment/attendance workflow remain Milestone 10.

## 18. Overall sequence

| Milestone | Focus |
|---|---|
| 6 | Python FastAPI foundation, configuration and safe image upload validation |
| 7 | Face detection, image quality, crop, alignment and preprocessing |
| 8 | Face embeddings, enrollment support and one-to-one identity matching |
| 9 | Liveness/anti-spoofing evaluation, security and hardening |
| 10 | Java Spring Boot integration and end-to-end enrollment/attendance workflow |

**Sequence rule:** Complete and verify each milestone before starting the next. The separate milestone implementation documents are authoritative; ignore conflicting milestone numbering in the original complete project reference.
