# MASHCOD Face Attendance — Milestone 9
## Liveness / Anti-Spoofing, Security, Performance and Hardening

**Project folder:** `D:\workstation\python-face-service`  
**Service:** Python FastAPI Face Verification Service  
**Sequence:** Milestone 9  
**Prerequisites:** Milestones 6, 7 and 8 must be implemented and tested before this milestone begins.

---

## 1. Objective

Add a liveness / presentation-attack-detection (PAD) capability to the Python face service, then harden the service for controlled integration with the Java Spring Boot backend.

A face identity match alone does not prove that the capture came from a live person. This milestone evaluates whether the submitted capture appears to come from a live subject rather than a printed photograph, an image displayed on another screen, or a replayed recording, to the extent supported by the selected PAD method.

Liveness is probabilistic. No software-only method guarantees detection of every spoof. The implementation must document its tested capabilities and limitations and must never claim perfect anti-spoofing.

## 2. Scope

### Included
1. Evaluate and select a PAD model or SDK.
2. Verify Python, Windows-development and Linux-deployment compatibility.
3. Document the capture protocol required by the selected model.
4. Implement liveness API routes, schemas and service layer.
5. Combine liveness, face quality and identity results into a consistent verification response.
6. Harden uploads, authentication, timeouts, concurrency and error handling.
7. Add privacy-safe operational logging and health/readiness behaviour.
8. Measure cold start, latency, memory and CPU use.
9. Add automated tests and a manual evaluation matrix.
10. Prepare the Python-to-Java integration contract for Milestone 10.

### Excluded
- Java integration and attendance marking (Milestone 10).
- GPS/geofence validation.
- Employee, office or attendance database ownership.
- Payroll, shifts, leave and reporting.
- Any guarantee that spoofing is impossible.
- Persistent raw image/video storage by default.

## 3. Responsibility boundaries

The Java backend remains the system of record and final decision-maker. It is responsible for:
- Authenticating the employee and authorizing the operation.
- Mapping the authenticated user to the employee record.
- Calling the protected Python service.
- Validating GPS/geofence and applying attendance policy.
- Persisting attendance records and audit information.

The Python service provides face-processing evidence only:
- Face detection and image quality (Milestone 7).
- Embedding and identity comparison (Milestone 8).
- Liveness / PAD assessment (this milestone).
- Structured results, scores, reason codes and model metadata.

The Python service must not mark attendance or trust a client-supplied employee ID as proof of identity.

## 4. PAD model selection

Do not select a library only because it is popular or easy to install. Compare candidates against these criteria:

| Area | Evaluation |
|---|---|
| Runtime compatibility | Supported Python versions; Windows development and Linux deployment |
| Hardware | CPU-only operation; do not assume a GPU |
| Dependencies | Installability and compatibility with the project's environment |
| Model provenance | Official source, version, integrity/checksum and maintenance status |
| Licence | Commercial-use and redistribution terms |
| Input protocol | Single image, multiple frames, video or guided actions |
| Attack coverage | Evidence for print, screen replay and other relevant presentation attacks |
| Performance | Model load time, inference latency and memory |
| Evidence | Published evaluation data and known limitations |
| Privacy | Whether inference can run locally without uploading biometric data externally |

Before implementation, create a model-selection record containing:
- Model/SDK name and version.
- Official source and licence conclusion.
- Supported Python versions and operating systems.
- Input type, capture duration and any client-side capture requirements.
- Attack types evaluated and evidence supporting the claims.
- Known limitations and expected failure cases.
- CPU latency and memory measurements on the intended deployment class.

Prefer a maintained, documented model or SDK with clear commercial terms. Do not commit model weights to Git unless the licence explicitly permits it. Provision model files outside the source repository where appropriate.

If no suitable PAD approach is compatible with the runtime and deployment constraints, document that result and evaluate a properly licensed provider. Do not replace a real PAD model with an unvalidated blink or texture heuristic and call it production-grade liveness.

## 5. Capture protocol

The capture protocol must be based on the selected PAD model. Document:

1. Whether the API accepts one image, multiple images or a short video.
2. Required format, resolution and frame-sampling rules.
3. Maximum upload size, frame count and clip duration.
4. Whether frames must belong to one continuous capture session.
5. Whether a challenge/prompt is required.
6. How missing, duplicated, out-of-order or invalid frames are rejected.
7. How the client receives a retryable capture-quality failure.

If the selected approach uses a challenge:
- Generate it on a trusted backend/service, not solely in browser JavaScript.
- Bind it to a short-lived request/session identifier.
- Enforce expiry and one-time use.
- Validate that the submitted capture corresponds to the challenge.
- Never log challenge tokens or biometric payloads.

Do not assume a single still image is equivalent to a multi-frame/video liveness check.

## 6. API design

Follow the route and schema conventions already established in Milestones 6–8. Do not create duplicate route structures.

### Proposed endpoint

`POST /api/v1/face-service/liveness/check`

The request format depends on the chosen PAD model: multipart image, multiple frames or bounded video. Validate:
- Actual decoded content, not only the filename or MIME header.
- Content type and file extension.
- Upload size before expensive processing where possible.
- Frame count and clip duration, if applicable.
- Request/session/challenge validity.
- Maximum processing time.

### Illustrative response

```json
{
  "success": true,
  "liveness": {
    "status": "PASS",
    "score": 0.94,
    "method": "selected-pad-model",
    "model_version": "documented-version"
  },
  "face": {
    "detected": true,
    "count": 1,
    "quality_status": "PASS"
  },
  "identity": {
    "status": "MATCH",
    "similarity": 0.82
  },
  "decision": {
    "status": "VERIFICATION_PASSED",
    "reason_codes": []
  },
  "processing": {
    "duration_ms": 420
  }
}
```

All values are illustrative. Never hardcode example scores, thresholds, model names or processing durations. Populate them from actual processing results and configured settings.

### Liveness states

Use distinct machine-readable states:
- `PASS` — evidence meets the configured liveness acceptance policy.
- `FAIL` — evidence indicates a likely presentation attack or fails the configured policy.
- `RETRY` — capture quality or protocol issues make the result inconclusive.
- `UNAVAILABLE` — the PAD model or required dependency is unavailable.

Do not treat `RETRY` or `UNAVAILABLE` as a normal liveness failure. The Java caller must be able to distinguish a rejected capture from a temporary service problem.

### Suggested reason codes

- `LIVENESS_FAILED`
- `LIVENESS_INCONCLUSIVE`
- `PAD_MODEL_UNAVAILABLE`
- `CAPTURE_PROTOCOL_INVALID`
- `CAPTURE_EXPIRED`
- `FRAME_COUNT_INVALID`
- `VIDEO_TOO_LONG`
- `UPLOAD_TOO_LARGE`
- `UNSUPPORTED_MEDIA_TYPE`
- `IMAGE_DECODE_FAILED`
- `FACE_QUALITY_FAILED`
- `FACE_NOT_DETECTED`
- `MULTIPLE_FACES_DETECTED`
- `IDENTITY_NOT_MATCHED`
- `PROCESSING_TIMEOUT`

Keep reason codes stable. Human-readable messages should be separate. Do not return stack traces, internal paths or model internals to clients.

## 7. Combined verification policy

A successful verification should require every mandatory check to pass:

1. Request and capture protocol are valid.
2. The required number of usable faces is detected (normally exactly one for employee capture).
3. Face quality passes.
4. Liveness passes.
5. Identity comparison passes the configured matching policy.

Conceptual flow:

```text
if request_or_capture_invalid:
    return RETRY
if face_quality_failed:
    return RETRY
if liveness == FAIL:
    return VERIFICATION_FAILED
if liveness == UNAVAILABLE:
    return SERVICE_UNAVAILABLE
if identity != MATCH:
    return VERIFICATION_FAILED
return VERIFICATION_PASSED
```

Adapt the exact response mapping to the API contract. Do not confuse:
- Face-detection confidence.
- Face-identity similarity.
- Liveness/PAD score.

These represent different measurements. Thresholds must be configuration-driven and calibrated with representative, consented test data. Do not copy arbitrary thresholds from online examples.

## 8. Security hardening

### Upload protection
- Enforce request and file-size limits at application and hosting/proxy layers where possible.
- Validate decoded content; never trust the filename or client MIME type.
- Reject malformed, unsupported and excessively large inputs.
- Apply processing timeouts and bounded concurrency.
- Avoid writing uploaded images to disk unless required.
- If temporary files are necessary, use a controlled directory and delete them in a `finally` cleanup path.
- Never accept arbitrary filesystem paths from a request.
- Return safe error messages without internal exception details.

### Service-to-service security
- Do not expose biometric endpoints as unrestricted public APIs.
- Require service-to-service authentication, such as a rotated secret or stronger supported mechanism.
- Keep secrets in environment/deployment secrets, never source code.
- Use HTTPS across untrusted networks.
- Restrict CORS; CORS is not authentication.
- Ensure Java calls protected Python endpoints; never expose the service secret in React/Vite browser code.
- Define request timeouts and bounded retries in the Java caller.

### Biometric data protection
- Never log raw images, video frames, face crops, embeddings, access tokens or secrets.
- Do not persist raw biometric samples by default.
- If embeddings are retained, define encryption at rest, access controls, retention, deletion and backup handling in the overall system design.
- Restrict enrollment and verification operations.
- Collect only the minimum operational metadata needed for troubleshooting.
- Define user notice, consent, purpose limitation, retention and deletion before real employee biometric enrollment.
- Provide a documented manual attendance fallback for camera, device, network or model failures.

## 9. Performance and resource management

The intended deployment may be CPU-only and resource-constrained. Benchmark the selected PAD model rather than assuming it will fit the hosting plan.

Measure:
- Cold-start/model-load time.
- Warm inference latency (p50 and p95 when enough samples are available).
- Peak memory usage.
- CPU utilization under a small concurrent load.
- Maximum safe concurrent requests.
- Behaviour when the model is unavailable or memory is exhausted.
- Timeout and recovery behaviour.

Implementation requirements:
- Load models once at startup or through a controlled singleton/lifespan mechanism.
- Never reload weights for every request.
- Bound concurrency and avoid unbounded queues.
- Keep health checks lightweight.
- Separate process liveness from model readiness if model initialization takes time.
- Record cold-start impact on the target hosting plan. Do not assume a free/sleeping instance is suitable for real-time attendance.

## 10. Configuration

Use the settings approach already present in the project. Proposed keys (adapt names to existing conventions):

```env
FACE_LIVENESS_ENABLED=true
FACE_LIVENESS_MODEL_PATH=
FACE_LIVENESS_THRESHOLD=
FACE_MAX_UPLOAD_MB=
FACE_MAX_VIDEO_SECONDS=
FACE_MAX_FRAMES=
FACE_PROCESSING_TIMEOUT_SECONDS=
FACE_MAX_CONCURRENT_REQUESTS=
FACE_SERVICE_API_KEY=
```

Validate required configuration at startup. Never commit real secrets or restricted model weights.

If liveness is disabled or unavailable, never silently return `PASS`. Return an explicit unavailable/disabled state so the Java backend can apply the documented policy.

## 11. Suggested project structure

Extend the actual project. Preserve existing modules and naming conventions from Milestones 6–8.

```text
python-face-service/
├── app/
│   ├── api/
│   │   └── routes/
│   │       ├── health.py
│   │       ├── face_info.py
│   │       ├── image_validation.py
│   │       ├── face_detection.py
│   │       ├── face_embedding.py
│   │       └── liveness.py
│   ├── core/
│   │   ├── config.py
│   │   ├── errors.py
│   │   ├── logging.py
│   │   └── security.py
│   ├── schemas/
│   │   ├── liveness.py
│   │   └── verification.py
│   ├── services/
│   │   ├── face_detector.py
│   │   ├── face_preprocessing.py
│   │   ├── face_embedding.py
│   │   ├── face_matcher.py
│   │   ├── liveness_detector.py
│   │   └── verification_service.py
│   └── main.py
├── tests/
│   ├── test_liveness_api.py
│   ├── test_liveness_service.py
│   ├── test_verification_service.py
│   └── test_security.py
├── models/                 # keep out of Git unless licence permits
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The tree is a target illustration, not an instruction to recreate files that already exist.

## 12. Testing plan

### Automated tests

Cover:
- Valid capture request.
- Missing/malformed upload.
- Unsupported media type.
- Upload above configured limit.
- Invalid frame count or clip duration, if applicable.
- Invalid/expired challenge, if applicable.
- PAD model returns pass, fail and inconclusive.
- PAD model unavailable.
- Processing timeout.
- Liveness pass combined with identity match.
- Liveness fail despite identity match.
- Identity mismatch despite liveness pass.
- Face-quality failure, no face and multiple faces.
- Missing/invalid service authentication.
- Logs contain no biometric payloads or secrets.

Mock model inference for deterministic unit tests. Keep a separate controlled integration test for the real PAD model.

### Manual evaluation matrix

Use only consented test subjects and controlled test data.

| Scenario | Expected handling |
|---|---|
| Genuine live capture | Pass only if PAD and all other required checks pass |
| Printed face photo | Detect/reject if supported by the selected model |
| Face photo on another screen | Detect/reject if supported |
| Replayed video | Detect/reject if supported by the selected method |
| Poor lighting or blur | Retry/quality failure, not an automatic liveness pass |
| No face or multiple faces | Reject or request a new capture |
| Camera permission denied | Capture failure and manual fallback |
| PAD model unavailable | Explicit unavailable response; never pass by default |
| Slow inference/timeout | Bounded timeout and controlled error |
| Repeated request | Enforce challenge expiry/one-time use where implemented |

Record actual results and limitations. Do not claim attack detection without supporting evaluation evidence.

## 13. Postman verification

Create or update a Postman collection/folder containing:
1. Existing health endpoint.
2. Existing service-info endpoint.
3. Existing image-validation endpoint.
4. Existing face-detection endpoint.
5. Existing embedding/matching endpoints from Milestone 8.
6. Liveness check endpoint.
7. Missing/invalid service authentication.
8. Invalid or oversized capture.
9. Model-unavailable/timeout behaviour where test configuration permits.

Use the exact multipart field names and input protocol selected for the PAD model. Do not assume the endpoint accepts one `file` field if the model requires multiple frames or video.

Verify HTTP status, response schema, reason codes and absence of sensitive data.

## 14. Documentation and local commands

Update `README.md` with:
- Supported Python version.
- Windows virtual-environment activation.
- Dependency installation.
- Model provisioning and licence note.
- Required environment variables.
- Local run command.
- Health/readiness endpoint details.
- Liveness request protocol.
- Statuses and reason codes.
- CPU, memory, cold-start and latency measurements.
- Known limitations and manual fallback.
- Deployment notes.

Use the renamed folder in all Windows instructions:

```powershell
cd D:\workstation\python-face-service
.\.venv\Scripts\Activate.ps1
```

Run the existing FastAPI entry point, for example:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Use this exact module path only if it matches the project's actual structure.

## 15. Definition of Done

- [ ] PAD approach selected with source, version and licence documented.
- [ ] Python and deployment compatibility verified.
- [ ] Capture protocol documented and enforced.
- [ ] Liveness endpoint and schemas implemented.
- [ ] Pass, fail, retry/inconclusive and unavailable states are distinct.
- [ ] Combined verification does not confuse liveness, identity and detection scores.
- [ ] Upload, authentication, timeout and concurrency controls implemented.
- [ ] Biometric payloads and secrets excluded from logs.
- [ ] Models load in a controlled way, not once per request.
- [ ] Automated tests pass.
- [ ] Manual evaluation and limitations documented.
- [ ] CPU, memory, cold-start and latency measurements recorded.
- [ ] Milestones 6–8 APIs continue to work.
- [ ] README and Postman collection updated.
- [ ] Java integration contract ready for Milestone 10.

## 16. Handover to Milestone 10

Milestone 10 integrates the Python service with the Java Spring Boot backend. Provide:
- Internal service base URL and authentication method.
- Endpoint paths and HTTP methods.
- Request format and capture protocol.
- Maximum payload and timeout expectations.
- Response schema and stable reason codes.
- Meaning of each liveness and identity status.
- Retryable versus terminal errors.
- Model name/version and threshold configuration.
- Performance expectations and known limitations.
- Manual fallback behaviour.

Java remains responsible for authorization, employee mapping, GPS/geofence checks, attendance policy and persistence. Python supplies verification evidence only.

---

## Milestone sequence

- **6:** Python service foundation and image-upload validation.
- **7:** Face detection, image quality and preprocessing.
- **8:** Face embeddings, enrollment support and identity matching.
- **9:** Liveness / anti-spoofing, security, performance and hardening.
- **10:** Java Spring Boot integration and end-to-end attendance verification.

**Folder-name convention:** Use `D:\workstation\python-face-service` in all future commands and implementation instructions. The previous `mashcod-face-service` folder name is obsolete.
