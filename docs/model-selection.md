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
| Matching threshold | 0.363 (provisional) |
| Embedding version | 1 |
| Model version | 2021dec |

## 2. Why SFace

- Bundled with `opencv-contrib-python-headless` 5.1.0 — no separate deep-learning runtime (onnxruntime, TensorFlow, PyTorch) required.
- Runs on CPU via OpenCV DNN; no GPU dependency.
- Lightweight 128-dimensional embedding suitable for CPU-only attendance service.
- Model weights are part of the OpenCV contrib package (OpenCV licence).
- Already verified in this environment: same-face similarity ≈1.0, different-face ≈0.31 with threshold 0.363.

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

- Configured via `MATCHING_THRESHOLD` (default 0.363).
- Provisional — derived from SFace documentation and basic same/different-face smoke testing.
- Must be re-evaluated with consented, representative data before production enrollment.

## 8. Licence and provenance

- Model weights: distributed as part of OpenCV contrib (OpenCV licence).
- Code: OpenCV (BSD-style / Apache 2.0 depending on module).
- No weights obtained from unofficial sources.

## 9. Limitations

- Cosine similarity threshold 0.363 is provisional.
- One-to-one verification only; no one-to-many search in Milestone 8.
- No liveness/anti-spoofing (Milestone 9).
- Python does not persist embeddings; Java owns template storage.
