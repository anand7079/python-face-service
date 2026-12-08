# MASHCOD Face Attendance — Milestone 10
## Integrate Python Face Verification Service with Java Spring Boot

**Project:** MASHCOD Face Attendance  
**Milestone:** 10 — Python-to-Java Integration and End-to-End Verification  
**Python project folder:** `D:\workstation\python-face-service`  
**Java backend:** Existing MASHCOD Face Attendance Spring Boot project  `D:\workstation\face_attendance_demo`

**Prerequisites:** Milestones 1–5 of the Java/backend sequence and Python service Milestones 6–9 must be implemented, tested and documented before full end-to-end integration.

---

## 1. Objective

Connect the Python FastAPI face-verification service to the Java Spring Boot backend and implement the employee face-enrollment and attendance-verification workflows.

The Java backend remains the application authority and system of record. The Python service performs face-processing operations and returns verification evidence. Java makes the final decision after applying authentication, employee status, enrollment status, office policy and GPS/geofence validation.

This milestone does not move attendance rules or database ownership into Python.

## 2. Scope

### Included
1. Define and verify the internal Java-to-Python service contract.
2. Configure the Python service base URL and service authentication in Java.
3. Implement a typed Java HTTP client for the Python service.
4. Implement employee face-enrollment workflow.
5. Implement face-verification workflow for attendance.
6. Handle Python service errors, timeouts and retryable failures.
7. Persist the minimum required enrollment metadata and verification audit result in the Java database, using the existing Flyway/JPA conventions.
8. Integrate face verification with existing GPS/geofence and attendance policy.
9. Add authorization, validation, logging and automated tests.
10. Verify the complete workflow using Postman before building or changing the UI.

### Excluded unless explicitly approved
- React UI implementation or redesign.
- Payroll, shifts, leave management and advanced reports.
- Multi-tenant SaaS billing.
- Storing raw employee face images or videos indefinitely.
- Making attendance decisions inside Python.
- Treating GPS coordinates alone as proof of physical presence.

## 3. Architecture

```text
React / PWA (later)
       |
       | HTTPS + user JWT
       v
Java Spring Boot Backend
       |
       |-- Authenticate user
       |-- Authorize employee operation
       |-- Load employee and enrollment status
       |-- Validate office/GPS/geofence
       |-- Call Python service securely
       |-- Apply attendance policy
       |-- Persist attendance and audit result
       |
       | HTTPS or protected private service connection
       v
Python FastAPI Face Service
       |
       |-- Validate capture
       |-- Detect face and assess quality
       |-- Generate/compare embedding
       |-- Evaluate liveness
       |-- Return structured verification evidence
       v
Java receives result and makes final decision
       |
       v
PostgreSQL (Java application data)
```

**Ownership rule:** Java owns employee records, enrollment status, office configuration, GPS/geofence policy, attendance records and final attendance decisions. Python owns face-processing execution only.

## 4. Integration contract

Before implementing the Java client, freeze the actual API contract produced by Python Milestones 6–9.

Document and agree on:

- Python internal base URL.
- Service authentication mechanism and header name.
- Endpoint paths and HTTP methods.
- Multipart field names or JSON request schema.
- Accepted image/video formats and maximum payload size.
- Capture protocol and challenge/session requirements, if any.
- Response schema, score meanings and model version.
- Stable reason codes and HTTP status mapping.
- Connect/read timeout requirements.
- Retryable versus non-retryable errors.

Do not guess these values from example responses in milestone documents. Use the actual OpenAPI specification from the running Python service (`/docs` or `/openapi.json`) and the implemented schemas.

## 5. Java configuration

Add environment-driven configuration to the Spring Boot application. Names below are examples; follow the existing configuration conventions.

```yaml
face:
  service:
    base-url: ${FACE_SERVICE_BASE_URL}
    api-key: ${FACE_SERVICE_API_KEY}
    connect-timeout: ${FACE_SERVICE_CONNECT_TIMEOUT:3s}
    read-timeout: ${FACE_SERVICE_READ_TIMEOUT:15s}
```

Requirements:

- Keep secrets outside source control.
- Never place the Python service API key in React/Vite configuration.
- Do not hardcode localhost in production configuration.
- Use a private/internal network or HTTPS for deployed service-to-service traffic.
- Keep local-development and deployment settings separate.
- Fail clearly at startup or mark integration unavailable when required configuration is missing; never silently bypass face verification.

## 6. Java HTTP client

Use the HTTP client approach consistent with the existing Spring Boot version and project conventions. `WebClient` or Spring's supported HTTP interface/`RestClient` may be used where appropriate; do not add multiple clients without a reason.

Create a dedicated adapter/client layer, for example:

```text
face/
├── client/
│   ├── FaceVerificationClient.java
│   ├── FaceServiceProperties.java
│   └── dto/
│       ├── FaceEnrollmentRequest.java
│       ├── FaceEnrollmentResponse.java
│       ├── FaceVerificationRequest.java
│       └── FaceVerificationResponse.java
├── service/
│   ├── EmployeeFaceEnrollmentService.java
│   └── FaceAttendanceVerificationService.java
├── controller/
│   └── FaceEnrollmentController.java
└── exception/
    └── FaceServiceException.java
```

This is a suggested organization. Adapt it to the existing Java package structure.

The client must:
- Add service authentication to every protected request.
- Apply connection and response timeouts.
- Send the exact request format expected by Python.
- Deserialize into typed DTOs.
- Validate required response fields.
- Translate Python/network errors into controlled Java exceptions.
- Avoid logging image bytes, embeddings, API keys or tokens.

## 7. Employee face-enrollment workflow

Enrollment is an authorized employee-management operation, not an unrestricted public endpoint.

### Suggested flow

1. An authorized administrator or approved enrollment process selects the employee.
2. Java authenticates and authorizes the operator.
3. Java verifies that the employee exists and is eligible for enrollment.
4. The capture client obtains the required image/frame/video input and any challenge required by the Python protocol.
5. Java sends the capture to the protected Python enrollment/embedding endpoint.
6. Python validates the capture, detects and preprocesses the face, and generates the enrollment representation according to Milestone 8.
7. Python returns the documented enrollment result/representation or a secure reference, according to the agreed design.
8. Java validates the response and stores the required enrollment metadata using the approved biometric storage design.
9. Java marks the employee's face-enrollment status as active only after successful completion.
10. Java records an audit event without storing raw biometric payloads in logs.

### Enrollment design decisions

Before coding, explicitly decide:
- Whether embeddings are returned to Java for storage or stored behind a separate protected biometric store.
- Encryption at rest and key-management approach.
- Whether one or multiple templates are supported per employee.
- How re-enrollment and replacement work.
- How an employee's enrollment is disabled or deleted.
- Retention and backup deletion requirements.
- Consent and employee notice process.
- Who can enroll, re-enroll, view status and delete enrollment.

Do not store raw face images by default. Do not store embeddings as plain text or expose them through ordinary employee APIs. The chosen storage design must be reviewed for access control, encryption and retention before real biometric data is used.

## 8. Attendance face-verification workflow

### Suggested flow

1. Employee signs in to the React/PWA client using the existing authentication flow.
2. Client requests the attendance verification operation from Java using the employee's JWT.
3. Java derives the employee identity from the authenticated principal. It must not trust a client-supplied employee ID.
4. Java checks employee status and active face-enrollment status.
5. Java validates the submitted office/location context against the configured office and server-side geofence policy.
6. Java validates the capture request and any challenge/session metadata.
7. Java sends the capture to the Python verification endpoint over the protected service connection.
8. Python performs image validation, face detection/quality, liveness and identity comparison according to its API contract.
9. Python returns structured results and reason codes.
10. Java validates the response and applies the attendance policy.
11. If all mandatory checks pass, Java records attendance according to the existing duplicate/attendance rules.
12. Java returns a clear success, retry, rejection or temporary-service-error response to the client.

**Important:** Java must make the final attendance decision. A Python `PASS` response alone must not bypass employee authorization, enrollment status, office policy, GPS/geofence checks or duplicate-attendance rules.

## 9. GPS and geofence integration

Use the existing office configuration and geofence implementation from earlier Java milestones.

Requirements:
- Obtain employee identity from the authenticated session.
- Validate coordinates and accuracy fields for valid ranges.
- Calculate distance on the server using the configured office coordinates and radius.
- Do not trust a distance value calculated by React.
- Apply the configured GPS accuracy policy.
- Return a clear location failure reason.
- Do not treat GPS as tamper-proof; location spoofing and device compromise remain possible.
- Keep a manual fallback process for unsupported devices, camera failures or service outages.

Face verification and geofence validation are independent controls. Both must pass when required by the attendance policy.

## 10. Error handling and retry policy

Map Python and network outcomes to stable Java application errors.

| Condition | Java handling |
|---|---|
| Face match and liveness pass | Continue to remaining attendance policy checks |
| Identity mismatch | Reject verification; do not mark attendance |
| Liveness fail | Reject verification; do not mark attendance |
| Poor capture / inconclusive result | Ask client to capture again |
| No face / multiple faces | Ask client to retry with a valid capture |
| Python service unavailable | Return controlled temporary-service error; do not bypass verification |
| Request timeout | Return retryable service error; avoid duplicate attendance writes |
| Invalid service authentication | Treat as configuration/security failure and alert safely |
| Malformed Python response | Fail closed and record a safe operational error |
| Employee not enrolled | Return enrollment-required response |

Retry only transient failures, with a small bounded retry count and backoff. Do not automatically retry a failed identity or liveness result as though it were a network error.

Ensure the attendance endpoint is idempotent or protected against duplicate submissions. A timeout after Java has persisted attendance must not create a second attendance record when the client retries.

## 11. Database and Flyway considerations

Use the existing Java database and migration conventions. Review current schema before adding tables or columns; do not duplicate existing employee, office or attendance structures.

Potential data concepts (adapt to existing schema):

- Employee face-enrollment status.
- Enrollment version or template identifier.
- Enrollment timestamp and status.
- Biometric template storage/reference according to the approved design.
- Verification audit metadata: outcome, reason code, model version and timestamp.
- Correlation/request ID for tracing Java-to-Python calls.

Do not store:
- Raw image/video bytes in ordinary attendance rows.
- API keys or access tokens.
- Face embeddings in plaintext.
- Full Python stack traces in business tables.

Create Flyway migrations for any required schema changes. Keep JPA entities aligned with the actual migration schema. Add indexes and uniqueness constraints based on the real employee/enrollment relationship and existing data model.

## 12. Security and privacy

- Protect enrollment endpoints with role-based authorization.
- Protect attendance endpoints with authenticated employee access.
- Derive employee identity server-side.
- Authenticate Java-to-Python requests independently of user JWT authentication.
- Encrypt biometric templates at rest and protect encryption keys.
- Restrict database access to biometric data.
- Avoid biometric payloads in logs, traces, exception messages and analytics.
- Define consent, notice, purpose, retention, deletion and backup lifecycle.
- Provide a manual attendance alternative for technical failures.
- Do not expose Python's internal API key to the browser.
- Apply request size limits at Java and Python layers.
- Use HTTPS for deployed service-to-service communication.

## 13. Testing strategy

### Java unit tests
- Client adds correct service authentication.
- Client applies timeouts.
- Python pass/fail/retry/unavailable responses map correctly.
- Malformed response fails safely.
- Employee identity is derived from authentication, not request body.
- Unauthorized enrollment is rejected.
- Attendance policy requires all configured checks.
- Duplicate attendance submission is handled safely.

### Integration tests
Use a mocked Python HTTP service for deterministic Java tests:
- Enrollment success.
- Enrollment rejected due to invalid capture.
- Verification success.
- Identity mismatch.
- Liveness failure.
- Python unavailable.
- Timeout.
- Invalid response.
- Duplicate attendance request.

### End-to-end local test
Run PostgreSQL, Java backend and Python FastAPI service locally. Verify:
- Java health and existing APIs still work.
- Python health and required endpoints work.
- Java can authenticate to Python.
- Enrollment can be completed for a test employee.
- A valid test capture produces a verification response.
- A failed verification does not create attendance.
- GPS outside the configured radius does not create attendance.
- A successful request creates exactly one attendance record.
- Sensitive values do not appear in logs.

Use synthetic or explicitly consented test data. Do not commit employee photos, videos or biometric templates to Git.

## 14. Postman collection

Organize requests into folders:

1. Authentication.
2. Employee setup and enrollment.
3. Face enrollment.
4. Face attendance verification.
5. Office/GPS validation.
6. Negative and failure scenarios.

Use environment variables for local Java base URL and test JWT. Never store the Python service secret in a shared or exported collection. If the Python secret is required for direct Python testing, keep it in a local private environment file excluded from source control.

Record expected status codes, response schemas and reason codes.

## 15. Definition of Done

- [ ] Actual Python OpenAPI contract reviewed and documented.
- [ ] Java service URL and secret are externalized.
- [ ] Protected Java-to-Python client implemented with timeouts.
- [ ] Typed request/response DTOs implemented.
- [ ] Enrollment endpoint is authorized and tested.
- [ ] Enrollment storage design is documented and secured.
- [ ] Attendance verification uses authenticated employee identity.
- [ ] Java combines face, liveness, employee, GPS/geofence and attendance policy checks.
- [ ] Python failures never cause silent verification bypass.
- [ ] Duplicate attendance submissions are handled safely.
- [ ] Flyway/JPA changes are tested, if schema changes are required.
- [ ] Unit and integration tests pass.
- [ ] End-to-end local Postman workflow passes.
- [ ] Logs contain no biometric payloads, embeddings or secrets.
- [ ] Manual fallback and known limitations are documented.

## 16. What comes after Milestone 10?

Milestone 10 completes the planned backend integration path. Later work can be planned separately for:
- React/PWA employee and administrator screens.
- Camera capture UX and browser/device compatibility.
- Deployment of Java and Python services.
- Production monitoring, load testing and operational runbooks.
- Security/privacy review and pilot rollout.

These are subsequent product phases, not additional Python face-service core milestones.

---

## Milestone sequence reference

### Python face service
- **6:** Python service foundation and image-upload validation.
- **7:** Face detection, image quality and preprocessing.
- **8:** Face embeddings, enrollment support and identity matching.
- **9:** Liveness / anti-spoofing, security, performance and hardening.

### Integration
- **10:** Java Spring Boot integration and end-to-end attendance verification.

**Python service core ends at Milestone 9.** Milestone 10 consumes the Python service from Java; it is an integration milestone, not another Python face-service core milestone.

**Folder convention:** All Python service commands and paths must use `D:\workstation\python-face-service`. The previous `mashcod-face-service` folder name is obsolete.
