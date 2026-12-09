# Face Embedding Model Selection — SFace

**Project:** MASHCOD Face Attendance — Python Face Verification Service  
**Milestone:** 8 — Face Embeddings and One-to-One Matching  
**Selected model:** SFace (OpenCV FaceRecognizerSF)  
**Weight file:** `model_files/face_recognition_sface_2021dec.onnx`

## 1. Selection summary

| Attribute | Decision |
|-----------|----------|
| Model | SFace (OpenCV `cv2.FaceRecognizerSF`) |
| Weight file | `face_recognition_sface_2021dec.onnx` |
| Runtime | OpenCV contrib (`opencv-contrib-python-headless`) |
| Inference | CPU via OpenCV DNN module |
| Embedding dimension | 128 (`float32`) |
| Normalization | L2 |
| Input size | 112x112 BGR uint8 |
| Metric | Cosine similarity |
| Matching threshold | 0.5 (temporary demo cutoff; not calibrated) |
| Embedding version | 1 |
| Model version | 2021dec |

## 2. Why SFace

- Bundled with `opencv-contrib-python-headless` 5.1.0 — no separate deep-learning runtime (onnxruntime, TensorFlow, PyTorch) required.
- Runs on CPU via OpenCV DNN; no GPU dependency.
- Lightweight 128-dimensional embedding suitable for CPU-only attendance service.
- Model weights are part of the OpenCV contrib package (OpenCV licence).
- Observed in this demo: a same-person capture scored 0.7399; a different-person capture scored 0.4224 and passed the former 0.363 cutoff. The 0.5 cutoff is provisional, not validated.

## 3. Candidates evaluated

| Candidate | Decision | Reason |
|-----------|----------|--------|
| OpenCV SFace (`cv2.FaceRecognizerSF`) | Selected | Already available via opencv-contrib; verified working; no extra runtime. |
| onnxruntime + custom ONNX model | Not selected | Adds a separate inference runtime; requires managing model file and input/output contracts manually. |
| face_recognition (dlib-based) | Not selected | Heavier dependency chain; dlib is difficult to build on Windows. |
| DeepFace / InsightFace | Not selected | Heavyweight frameworks; model download from unofficial sources; larger runtime footprint. |

## 4. Compatibility verification

- Python: 3.14.7
- opencv-contrib-python-headless: 5.1.0
- Platform: Windows 11 (win32)
- Inference: CPU (OpenCV DNN backend)
- `cv2.FaceRecognizerSF_create` available: verified
- `recognizer.feature(input)` returns 128-dim float32 vector: verified

## 5. Input contract

- Accepts a face crop (BGR uint8 numpy array) from Milestone 7 preprocessing.
- Resized internally to 112x112 using `cv2.INTER_AREA`.
- Colour order: BGR (OpenCV native).
- No additional pixel normalization required by SFace.

## 6. Output contract

- 128-element float32 vector.
- L2-normalized by this service before return.
- Embedding version: 1.
- Model version: 2021dec.

## 7. Matching threshold

- Configured via `MATCHING_THRESHOLD` (temporary demo default 0.5).
- Temporary cutoff chosen to reject the observed different-person score of 0.4224 while keeping the observed same-person score of 0.7399. This is not a calibrated decision threshold.
- Must be re-evaluated with consented, representative data before production enrollment.

## 8. Licence and provenance

- Model weights: distributed as part of OpenCV contrib (OpenCV licence).
- Code: OpenCV (BSD-style / Apache 2.0 depending on module).
- No weights obtained from unofficial sources.

## 9. Limitations

- Cosine similarity threshold 0.5 is a temporary demo value and must be evaluated with a representative, consented set of same-person and different-person captures.
- One-to-one verification only; no one-to-many search in Milestone 8.
- No liveness/anti-spoofing (Milestone 9).
- Python does not persist embeddings; Java owns template storage.

## 10. Presentation Attack Detection (PAD) — Milestone 9

**Selected PAD approach:** Demo texture-based PAD (`DemoTexturePAD`)  
**Status:** Provisional/demo only — NOT production-grade  
**Method:** Laplacian variance + local texture contrast heuristic  
**Input:** Single BGR image (same face crop from Milestone 7)  
**Output:** Liveness state PASS/FAIL/RETRY/UNAVAILABLE + score in [0, 1]  
**Threshold:** Configurable via `LIVENESS_THRESHOLD` (temporary demo default 0.0; the unvalidated heuristic is diagnostic only; review a real PAD approach such as blink/action detection later)

### Why a demo PAD

No production-grade PAD model/SDK was evaluated that met all constraints:
- CPU-only operation
- Python 3.14.7 compatibility on Windows
- Installable via pip without heavy deep-learning runtimes
- Clear commercial-use licence

OpenCV contrib does not bundle a production PAD model. The `DemoTexturePAD` implementation uses image texture statistics (Laplacian variance, local patch standard deviation) as crude spoof indicators. Printed photos and screen replays may differ in high-frequency texture from live skin, but this is unreliable.

### Limitations of demo PAD

- Cannot reliably detect printed photos, screen replays, or video replay attacks
- Score is a heuristic, not a calibrated probability
- Threshold 0.0 makes the unvalidated heuristic diagnostic only for now; evaluate a real PAD approach such as blink/action detection later with consented test data
- Must be replaced with a validated PAD model before any real enrollment

### Recommended production PAD

Before production deployment, evaluate and integrate one of:
- A dedicated anti-spoofing SDK with commercial licence (e.g., from a reputable PAD vendor)
- An OpenCV DNN-based PAD model with published evaluation data
- A multi-frame/video-based PAD approach with challenge-response

The `LivenessDetector` class in `app/services/liveness_detector.py` is designed as a pluggable interface — swap `DemoTexturePAD` for a production implementation without changing the API.
