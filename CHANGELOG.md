
# GuardianAI Changelog

## Unreleased

### In Development

- Neural vector similarity search
- Selective AI asset indexing
- Neural search API
- Hybrid AI detection integration

## v0.2.0

### Added

- Separate Python AI environment
# GuardianAI Changelog

All significant changes to GuardianAI are documented
in this file.

## v0.3.0 - Hackathon MVP

Release date: 2026-12-06

### Added - Neural Artificial Intelligence

- Pretrained SSCD neural model integration.
- Actual neural model loading and inference.
- Normalized 512-dimensional image embeddings.
- CUDA GPU-accelerated neural inference.
- Cosine similarity analysis.
- Neural vector similarity search.
- Selective neural asset indexing.
- Consent-based automatic neural indexing.
- Neural similarity search API.
- Neural indexing statistics and coverage.
- Supplementary neural evidence in image comparisons.
- Neural AI status and GPU monitoring interface.

### Improved - Hybrid Detection

- Integration of traditional and neural matching evidence.
- Matching risk assessment version 2.0.0.
- Explainable matching classifications.
- Conservative hybrid decision policy.
- Human-review recommendations.
- Neural similarity reporting without decision overrides.
- Expanded image transformation test coverage.
- Full hybrid detection benchmark automation.

### Added - Digital Watermarking

- Visible GuardianAI watermark generation.
- Unique watermark identifiers.
- Registered asset identifiers.
- Embedded PNG provenance metadata.
- Downloadable protected images.
- Original image integrity verification.
- Digital watermarking interface.

### Added - Video Protection

- Video fingerprint registration.
- SHA-256 video fingerprinting.
- Sampled-frame perceptual fingerprints.
- Video frame similarity comparison.
- Exact-copy video detection.
- Local video fingerprint database.
- Consent-based video registration.
- Video protection dashboard.

### Added - Evidence Preservation

- Consent-based local evidence preservation.
- Unique evidence identifiers.
- Evidence capture timestamps.
- Candidate file integrity verification.
- Local comparison records.
- Downloadable PDF evidence reports.
- Evidence and reporting dashboard.
- Human-review and investigation recommendations.

### Security Enhancements

- Centralized application security middleware.
- Trusted-host validation.
- Browser-origin validation.
- Cross-site request rejection.
- Null-origin rejection.
- Content Security Policy.
- Clickjacking protection.
- MIME-sniffing protection.
- Referrer policy.
- Browser permissions policy.
- Sensitive-response cache restrictions.
- Cross-Origin-Resource-Policy.
- Request size enforcement.
- API rate limiting.
- Updated audited dependency manifests.
- Source code privacy review.
- Sensitive file exclusions from version control.

### Verified - Image Detection Benchmark

- Total controlled test cases: 19.
- Correct classifications: 19/19.
- True positives: 12.
- True negatives: 7.
- False positives: 0.
- False negatives: 0.
- Processing errors: 0.
- Controlled benchmark accuracy: 100%.
- Precision: 100%.
- Recall: 100%.
- F1 score: 100%.
- Average API processing time: 0.759 seconds.
- Neural comparison availability: 19/19.

The benchmark used one registered original image,
one exact copy, eleven transformed derivatives and
seven unrelated negative images.

These results apply only to the controlled dataset
and do not establish universal detection accuracy.

### Verified - Application Functionality

- Original image registration.
- Neural embedding generation.
- GPU-accelerated SSCD inference.
- Transformed-image detection.
- Mirrored-image geometric verification.
- Digital watermark generation and download.
- Video fingerprint registration.
- Exact-copy video detection.
- Evidence preservation.
- PDF report generation and download.

### Verified - Security Assessment

- 4,493 lines of Python source code scanned.
- Zero high-severity Bandit findings.
- Zero medium-severity Bandit findings.
- Two reviewed low-severity subprocess findings.
- Invalid API input tests: 8/8 passed.
- Security middleware regression tests: 10/10 passed.
- Security-header presence checks: 7/7 passed.
- Isolated request size tests: 5/5 passed.
- Isolated API rate-limit test passed.
- Backend dependency compatibility verified.
- AI dependency compatibility verified.
- No known vulnerabilities reported by the
  executed final dependency audits.

These assessments do not establish complete
application security or comprehensive resistance
to malicious attacks.

### Dependency Updates

- PyTorch: 2.14.1+cu130.
- Torchvision: 0.29.1+cu130.
- AI environment Filelock: 4.3.3.
- Refreshed backend dependency manifest.
- Refreshed neural AI dependency manifests.

### Documentation

- Updated project README.
- Updated system architecture.
- Windows installation instructions.
- Separate backend and AI environment setup.
- SSCD model acquisition instructions.
- Model integrity verification guidance.
- Benchmark methodology and reproduction workflow.
- Security assessment results.
- AI-assisted development disclosure.
- Third-party technology attribution.
- Documented engineering limitations.

### Known Limitations

- Limited controlled benchmark dataset.
- Uncalibrated neural similarity scores.
- Manual submission of candidate media.
- Transformed-video detection requires validation.
- Visible watermarks are not tamper-proof.
- No automated internet-wide monitoring.
- No downloader or sharer identification.
- No dedicated deepfake detection model.
- No invisible forensic watermarking.
- Production authentication remains pending.
- Application-level storage encryption remains pending.
- Media decoder sandboxing remains pending.
- Evidence reports are not digitally signed.
- Comprehensive penetration testing remains pending.
- Independent model authenticity verification
  remains outstanding.
- Fresh installation from the release snapshot
  requires verification.

---

## v0.2.0

### Added

- Separate Python AI environment.
- CUDA GPU acceleration support.
- SSCD model infrastructure.
- Neural embedding utilities.
- Persistent AI worker.
- Backend-to-AI communication bridge.
- SQLite neural embedding storage.
- AI health endpoint.
- AI statistics endpoint.

### Verified

- GPU computation.
- Python module imports.
- Dependency compatibility.
- AI worker communication.
- SQLite AI database initialization.
- FastAPI AI health endpoint.
- FastAPI AI statistics endpoint.

### Pending at This Release

- Actual SSCD model inference.
- Independent model authenticity verification.
- Neural detection benchmarking.

Neural inference and controlled benchmarking
were subsequently implemented and verified
in v0.3.0.

---

## v0.1.0

### Added

- FastAPI backend.
- SQLite database.
- Digital asset registration.
- SHA-256 fingerprinting.
- Perceptual hashing.
- Difference hashing.
- SIFT and RANSAC detection.
- Hybrid image detection.
- Risk assessment.
- Frontend dashboard.
- Asset vault.
- Image registration interface.
- Image detection interface.

---

## Future Development

- Authorized platform monitoring integrations.
- Larger independent image and video benchmarks.
- Neural similarity calibration.
- Deepfake and synthetic media analysis.
- Robust invisible watermarking.
- Transformed and partial-video detection.
- Scalable neural vector indexing.
- Production authentication and authorization.
- Encrypted media storage.
- Media processing isolation.
- Tamper-evident evidence preservation.
- Digitally signed evidence reports.

---

## Project Status

GuardianAI is a functional local-first MVP.

The application combines cryptographic fingerprinting,
computer vision and supplementary neural similarity
to support digital media identification and evidence
preservation.

A detected match does not independently establish
ownership, unauthorized use or malicious intent.

Local-first processing. Explainable detection.
Responsible artificial intelligence.

- CUDA GPU acceleration support
- SSCD model infrastructure
- Neural embedding utilities
- Persistent AI worker
- Backend-to-AI communication bridge
- SQLite neural embedding storage
- AI health endpoint
- AI statistics endpoint

### Verified

- GPU computation
- Python module imports
- Dependency compatibility
- AI worker communication
- SQLite AI database initialization
- FastAPI AI health endpoint
- FastAPI AI statistics endpoint

### Pending

- Actual SSCD model inference
- Model trust verification
- Neural detection benchmarking

## v0.1.0

### Added

- FastAPI backend
- SQLite database
- Digital asset registration
- SHA-256 fingerprinting
- Perceptual hashing
- Difference hashing
- SIFT and RANSAC detection
- Hybrid image detection
- Risk assessment
- Frontend dashboard
- Asset vault
- Image registration interface
- Image detection interface
