
# GuardianAI

![License](https://img.shields.io/badge/License-MIT-green)
![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.15-blue)
![Status](https://img.shields.io/badge/Status-Functional%20MVP-brightgreen)
![Architecture](https://img.shields.io/badge/Architecture-Local%20First-blueviolet)
![AI](https://img.shields.io/badge/AI-SSCD-purple)
![Security](https://img.shields.io/badge/Security-Tested-blue)

## AI-Powered Digital Identity Protection

GuardianAI is a privacy-first digital media protection
system that combines cryptographic fingerprinting,
computer vision and deep learning to identify potential
copies of registered digital media and preserve
technical matching evidence.

The application operates locally without requiring
paid cloud services or external AI inference APIs.

---

## Problem Statement

Digital photographs and videos can be copied, modified
and redistributed without permission.

Traditional cryptographic hashing cannot reliably
identify visually transformed copies because even
minor changes to a file alter its cryptographic hash.

GuardianAI addresses this limitation by combining
multiple complementary detection techniques with
explainable matching evidence and human oversight.

---

## Features

### Digital Asset Protection

- Original image registration
- SHA-256 cryptographic fingerprinting
- Perceptual hashing (pHash)
- Difference hashing (dHash)
- SQLite asset storage
- Digital asset vault
- Duplicate file identification

### Hybrid Image Detection

- Exact-copy detection
- Perceptual fingerprint comparison
- Hamming distance similarity
- SIFT feature extraction
- RANSAC geometric verification
- Mirrored image detection
- Transformed image detection
- Explainable matching classification

### Neural Artificial Intelligence

- Pretrained SSCD model integration
- 512-dimensional neural embeddings
- Cosine similarity analysis
- Neural vector similarity search
- Consent-based automatic neural indexing
- Persistent AI inference worker
- CUDA GPU acceleration
- AI health and statistics endpoints
- Independent AI execution environment

### Digital Watermarking

- Visible GuardianAI watermark
- Unique watermark identifiers
- Registered asset identifiers
- Embedded PNG provenance metadata
- Downloadable protected images
- Preservation of original registered images

### Video Protection

- Video fingerprint registration
- SHA-256 video fingerprinting
- Sampled-frame perceptual fingerprints
- Frame similarity comparison
- Validated exact-copy video detection
- Local video fingerprint database

### Evidence Preservation

- Consent-based evidence preservation
- Unique evidence identifiers
- Evidence capture timestamps
- SHA-256 integrity verification
- Technical comparison records
- Downloadable PDF reports
- Evidence and reporting dashboard

### Risk Assessment

- Matching strength assessment
- Supporting technical evidence
- Human-review recommendations
- Conservative detection decisions
- No automatic determination of malicious intent

### Application Security

- Trusted-host validation
- Browser-origin validation
- Cross-site request rejection
- Content Security Policy
- Security response headers
- Upload size restrictions
- Image pixel restrictions
- API rate limiting
- Cryptographic integrity verification
- Private data exclusions from version control

---

## System Architecture

```mermaid
flowchart TD
    A[Web Dashboard] --> B[Security Middleware]
    B --> C[FastAPI Backend]

    C --> D[Asset Registration]
    C --> E[Hybrid Image Detection]
    C --> F[Digital Watermarking]
    C --> G[Video Protection]
    C --> H[Evidence Preservation]

    D --> I[Local Storage and SQLite]

    E --> J[Traditional Detection Engine]
    E --> K[Separate Neural AI Worker]

    J --> L[SHA-256]
    J --> M[pHash and dHash]
    J --> N[SIFT and RANSAC]

    K --> O[Pretrained SSCD Model]
    O --> P[512-Dimensional Embeddings]
    P --> Q[Cosine Similarity]

    L --> R[Matching Evidence]
    M --> R
    N --> R
    Q --> R

    R --> S[Risk Assessment]
    S --> T[Human Review]

    H --> U[PDF Evidence Report]
    H --> I
    G --> I
```

GuardianAI separates the application backend from
the neural inference environment to improve
dependency compatibility.

The two environments communicate through a
persistent local Python worker.

---

## Detection Methodology

### 1. Cryptographic Fingerprinting

SHA-256 generates a 256-bit cryptographic fingerprint
from file contents.

It is used for exact-copy detection and stored-file
integrity verification.

### 2. Perceptual Fingerprinting

pHash and dHash represent visual characteristics
using compact binary fingerprints.

Hamming distance measures the number of differing
bits between fingerprints.

The combined similarity score is calculated as:

Combined Similarity =
(0.60 x pHash Similarity) +
(0.40 x dHash Similarity)

### 3. Geometric Feature Verification

SIFT extracts distinctive local image features.

RANSAC verifies whether matched features are
geometrically consistent and rejects inconsistent
correspondences.

This supports detection of certain cropped, rotated,
resized and mirrored image copies.

### 4. Neural Similarity Analysis

GuardianAI integrates Meta's pretrained
Self-Supervised Copy Detection (SSCD) model.

The model generates normalized 512-dimensional
image embeddings.

Cosine similarity measures correspondence between
the neural embeddings of registered and candidate
images.

### 5. Hybrid Decision Policy

The traditional hybrid detection engine determines
the final detection classification.

Neural similarity provides supplementary evidence
and does not independently override the traditional
classification.

Similarity scores are not calibrated probabilities
of copying, ownership or unauthorized use.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Backend | FastAPI |
| Application server | Uvicorn |
| Database | SQLite |
| Computer vision | OpenCV |
| Image processing | Pillow |
| Perceptual hashing | ImageHash |
| Numerical computation | NumPy |
| Deep learning | PyTorch |
| AI image processing | Torchvision |
| Neural model | Meta SSCD |
| GPU acceleration | NVIDIA CUDA |
| PDF reporting | ReportLab |
| Frontend | HTML, CSS, JavaScript |
| API testing | HTTPX |
| Static security analysis | Bandit |
| Dependency auditing | pip-audit, OSV |
| Version control | Git and GitHub |

---

## Repository Structure

```text
GuardianAI/
|
+-- ai_engine/
|   +-- embeddings.py
|   +-- sscd_model.py
|   +-- worker.py
|
+-- backend/
|   +-- app/
|       +-- main.py
|       +-- assets.py
|       +-- database.py
|       +-- fingerprint.py
|       +-- similarity.py
|       +-- detection.py
|       +-- feature_matching.py
|       +-- hybrid_detection.py
|       +-- neural_detection.py
|       +-- ai_client.py
|       +-- ai_database.py
|       +-- ai_indexer.py
|       +-- ai_routes.py
|       +-- auto_indexing.py
|       +-- vector_search.py
|       +-- risk_assessment.py
|       +-- evidence.py
|       +-- watermark.py
|       +-- video_fingerprint.py
|       +-- video_routes.py
|       +-- security.py
|
+-- frontend/
|   +-- index.html
|   +-- style.css
|   +-- app.js
|   +-- evidence.js
|   +-- watermark.js
|   +-- video.js
|
+-- tests/
|   +-- generate_test_images.py
|   +-- run_full_benchmark.py
|   +-- Additional test scripts
|
+-- docs/
+-- requirements-baseline.txt
+-- requirements-ai-baseline.txt
+-- requirements-ai.txt
+-- requirements-ai-audit.txt
+-- README.md
+-- CHANGELOG.md
+-- LICENSE
+-- .gitignore
```

Runtime storage, private media, databases,
virtual environments and downloaded model weights
are intentionally excluded from version control.

---

## Installation and Setup

### Tested Environment

- Windows 11
- Backend Python: 3.15.2
- AI Python: 3.12.10
- AMD Ryzen 7 processor
- 16 GB RAM
- NVIDIA GeForce RTX 3050 Laptop GPU
- 4 GB GPU memory

The following instructions target the tested
Windows configuration.

A compatible NVIDIA GPU is required for the tested
CUDA configuration, but the traditional detection
engine can run without neural inference.

### Step 1: Clone the Repository

Clone the public release repository using its
GitHub repository URL.

Open a PowerShell terminal in the repository root.

### Step 2: Create the Backend Environment

```powershell
py -3.15 -m venv .venv

.\.venv\Scripts\python.exe -m pip install --upgrade pip

.\.venv\Scripts\python.exe -m pip install -r requirements-baseline.txt
```

Verify dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip check
```

### Step 3: Create the AI Environment

This step is optional when running the traditional
detection engine without neural inference.

```powershell
py -3.12 -m venv .venv-ai

.\.venv-ai\Scripts\python.exe -m pip install --upgrade pip
```

Install the tested CUDA-enabled PyTorch packages:

```powershell
.\.venv-ai\Scripts\python.exe -m pip install torch==2.14.1+cu130 torchvision==0.29.1+cu130 --index-url https://download.pytorch.org/whl/cu130
```

Install the remaining AI dependencies:

```powershell
Get-Content requirements-ai-baseline.txt |
    Where-Object { $_ -notmatch '^(torch|torchvision)==' } |
    Set-Content -Encoding utf8 requirements-ai-local.txt

.\.venv-ai\Scripts\python.exe -m pip install -r requirements-ai-local.txt

Remove-Item requirements-ai-local.txt
```

Verify dependency compatibility:

```powershell
.\.venv-ai\Scripts\python.exe -m pip check
```

Verify CUDA availability:

```powershell
.\.venv-ai\Scripts\python.exe -c "import torch; print(torch.__version__); print('CUDA available:', torch.cuda.is_available())"
```

The CUDA-enabled dependency configuration depends
on compatible hardware, drivers and wheel availability.

### Step 4: Acquire the SSCD Model

GuardianAI uses pretrained third-party model weights.

Upstream project:

https://github.com/facebookresearch/sscd-copy-detection

The checkpoint is intentionally not included
in this repository.

Review the upstream licensing terms and model
execution risks before downloading or enabling it.

```powershell
New-Item -ItemType Directory -Force models

Invoke-WebRequest -Uri "https://dl.fbaipublicfiles.com/sscd-copy-detection/sscd_disc_mixup.torchscript.pt" -OutFile "models/sscd_disc_mixup.torchscript.pt"
```

Verify the downloaded checkpoint:

```powershell
Get-FileHash models/sscd_disc_mixup.torchscript.pt -Algorithm SHA256
```

SHA-256 recorded for the checkpoint used during
GuardianAI development and testing:

```text
9f26bd4c848cc19b73d2ae92eea6e04886f61a7b764ceb7a13aeee62e6a6db56
```

This locally recorded hash supports integrity
comparison against the tested checkpoint.

It is not an independently authenticated
publisher-provided checksum.

TorchScript models can contain executable logic.
Only load checkpoints from trusted sources.

---

## Running GuardianAI

### Traditional Detection Mode

To run without the neural inference engine:

```powershell
$env:GUARDIANAI_ENABLE_AI = "0"
$env:GUARDIANAI_AUTO_INDEX = "0"

.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Neural AI Mode

After completing AI environment and model setup:

```powershell
$env:GUARDIANAI_ENABLE_AI = "1"
$env:GUARDIANAI_AUTO_INDEX = "1"

.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### Access the Application

Dashboard:

http://127.0.0.1:8000/

API documentation:

http://127.0.0.1:8000/docs

Health endpoint:

http://127.0.0.1:8000/health

Neural indexing remains subject to user consent.

Keep the application restricted to localhost.

---

## Application Workflow

### Register an Original Image

1. Open Register Asset.
2. Select an authorized original image.
3. Enable neural indexing consent if desired.
4. Register the asset.
5. Review the generated digital fingerprints.

### Detect a Potential Image Copy

1. Open Detect Image.
2. Select an authorized candidate image.
3. Analyze the image.
4. Review perceptual and geometric evidence.
5. Review supplementary neural similarity.
6. Review the matching risk assessment.

### Preserve Evidence

1. Complete a candidate image comparison.
2. Provide evidence preservation consent.
3. Preserve the comparison evidence.
4. Download the generated PDF report.

### Generate a Watermarked Image

1. Open Asset Vault.
2. Select a registered image.
3. Confirm permission.
4. Download the protected image.

### Compare Videos

1. Open Video Protection.
2. Register an authorized original video.
3. Submit an authorized candidate video.
4. Review the comparison results.

---

## Experimental Evaluation

### Final Controlled Image Benchmark

| Metric | Observed Result |
|---|---:|
| Total test cases | 19 |
| Completed test cases | 19 |
| True positives | 12 |
| True negatives | 7 |
| False positives | 0 |
| False negatives | 0 |
| Processing errors | 0 |
| Controlled accuracy | 100% |
| Precision | 100% |
| Recall | 100% |
| Specificity | 100% |
| F1 score | 100% |
| Average API processing time | 0.759 seconds |
| Neural comparison availability | 19/19 |

### Dataset Composition

The evaluation included:

- One exact copy of a registered original image.
- Eleven transformed derivatives of the same image.
- Seven unrelated negative images.

### Tested Image Transformations

- Resizing
- Compression
- Brightness adjustment
- Grayscale conversion
- Watermarking
- Cropping
- Rotation
- Horizontal mirroring
- Blurring
- Contrast adjustment
- Combined transformations

### Detection Method Distribution

| Detection Method | Positive Cases |
|---|---:|
| SHA-256 exact matching | 1 |
| Perceptual hashes and feature verification | 7 |
| SIFT and RANSAC geometric verification | 4 |
| Total | 12 |

### Confusion Matrix

| Actual / Predicted | Match | No Match |
|---|---:|---:|
| Match | 12 | 0 |
| No Match | 0 | 7 |

### Evaluation Limitations

The reported accuracy applies exclusively to a
small controlled benchmark using one original image.

These results do not establish universal detection
accuracy, general-world reliability or resistance
to adversarial manipulation.

The neural model provides supplementary evidence.
Its independent classification accuracy has not
been established through this benchmark.

The reported processing time depends on the
tested hardware and application configuration.

---

## Benchmark Reproduction

Register an authorized original test image.

Obtain its asset ID from the application.

Generate transformed test cases:

```powershell
.\.venv\Scripts\python.exe tests/generate_test_images.py --asset-id 1
```

Replace 1 with the actual registered asset ID.

Place authorized unrelated images inside:

```text
tests/negative_images/
```

With GuardianAI running, execute:

```powershell
.\.venv\Scripts\python.exe tests/run_full_benchmark.py --asset-id 1
```

The original private evaluation images are not
distributed with the repository.

A new authorized dataset is required to repeat
the evaluation workflow.

Results will vary with the selected dataset,
hardware and software configuration.

---

## Security Assessment

GuardianAI implements centralized security
middleware and application-level validation.

### Security Mechanisms

- Localhost-only server configuration
- Trusted-host validation
- Browser-origin validation
- Cross-site API request rejection
- Content Security Policy
- Clickjacking protection
- MIME-sniffing protection
- Browser permission restrictions
- Sensitive response cache restrictions
- Request size validation
- API rate limiting
- SHA-256 integrity verification

### Security Evaluation Results

| Assessment | Observed Result |
|---|---|
| Python source lines scanned | 4,493 |
| High-severity Bandit findings | 0 |
| Medium-severity Bandit findings | 0 |
| Low-severity Bandit findings | 2 |
| Invalid API input tests | 8/8 passed |
| Security middleware regression | 10/10 passed |
| Security header presence checks | 7/7 passed |
| Isolated request size tests | 5/5 passed |
| Isolated rate limit verification | Passed |
| Backend dependency compatibility | Passed |
| AI dependency compatibility | Passed |
| Known vulnerabilities reported by executed dependency audits | 0 |

The two low-severity Bandit findings relate to
subprocess execution for the separate AI worker.

The reviewed subprocess uses a predefined Python
executable, fixed arguments and disabled shell
execution by default.

These findings remain documented rather than
suppressed.

The request-size and rate-limit tests do not
establish comprehensive denial-of-service
resistance.

Targeted security tests and dependency audits
do not guarantee that the application is
completely vulnerability-free.

### Repeat Dependency Audits

```powershell
.\.venv\Scripts\python.exe -m pip_audit --vulnerability-service osv

.\.venv-ai\Scripts\python.exe -m pip_audit --vulnerability-service osv
```

### Repeat Static Analysis

```powershell
.\.venv\Scripts\python.exe -m pip install bandit

.\.venv\Scripts\python.exe -m bandit -r backend ai_engine -f screen
```

---

## Privacy and Responsible AI

GuardianAI is designed around local processing
and responsible human oversight.

Personal photographs, videos, evidence records,
databases, neural embeddings, credentials and
downloaded model weights are excluded from the
public source repository.

The current application does not require external
cloud inference for media comparison.

A detected match does not independently establish:

- Media ownership
- Copyright infringement
- Unauthorized use
- Malicious intent
- Personal identity

Human review remains necessary.

The generated evidence reports are technical
supporting documents, not digitally signed
or legally certified forensic certificates.

---

## Engineering Contributions

GuardianAI's principal engineering contribution
is the integration of established cryptographic,
computer vision and neural techniques into a
unified digital media protection workflow.

The project demonstrates:

- Complementary detection algorithms.
- Explainable hybrid matching decisions.
- Local GPU-accelerated inference.
- Independent backend and AI environments.
- Consent-based neural indexing.
- Visible watermarking and provenance metadata.
- Evidence preservation and reporting.
- Centralized security controls.
- Operation without paid cloud inference services.

GuardianAI does not claim original authorship
of the underlying third-party algorithms
or pretrained neural model.

---

## Current Limitations

GuardianAI is a functional local-first
minimum viable product.

Current limitations include:

- Manual submission of candidate media.
- Limited benchmark dataset diversity.
- Uncalibrated neural similarity scores.
- No automated internet-wide monitoring.
- No downloader or sharer identification.
- No dedicated deepfake detection model.
- No invisible forensic watermarking.
- Limited large-scale database scalability.
- Unvalidated transformed-video reliability.
- No production-grade authentication.
- No application-level storage encryption.
- No digitally signed evidence records.
- No comprehensive penetration testing.

Visible watermarks and provenance metadata
can be removed or modified.

Do not expose the current application directly
to the public internet.

---

## Future Development

- Authorized platform monitoring integrations
- Larger independent benchmark datasets
- Neural similarity calibration
- Dedicated deepfake detection
- Robust invisible watermarking
- Improved transformed-video detection
- Partial-video matching
- Scalable vector indexing
- Production authentication and authorization
- Encrypted media storage
- Media decoder isolation
- Tamper-evident evidence preservation
- Digitally signed evidence reports
- Human-approved notification workflows

---

## AI-Assisted Development Disclosure

ChatGPT was used as an AI-assisted development
tool for:

- Architectural planning
- Code generation
- Implementation guidance
- Debugging
- Security review
- Testing guidance
- Technical documentation

The development team configured and operated the
local development environment, integrated the
components, executed application workflows and
performed benchmark and security verification.

The reported experimental results originate from
actual application executions.

Meta's SSCD model is pretrained third-party
technology and was not trained from scratch
for GuardianAI.

---

## Third-Party Attribution

GuardianAI uses established third-party technologies,
including FastAPI, OpenCV, Pillow, ImageHash, NumPy,
PyTorch, Torchvision, ReportLab and SSCD.

SSCD upstream repository:

https://github.com/facebookresearch/sscd-copy-detection

All third-party libraries, algorithms and pretrained
model weights remain subject to their respective
licensing and distribution terms.

The GuardianAI MIT License does not replace
or extend the licensing terms of these dependencies.

---

## License

GuardianAI's original source code is distributed
under the MIT License.

See the LICENSE file for details.

---

## Project Philosophy

GuardianAI aims to empower individuals with
meaningful technical evidence of potential
digital media copying while maintaining
privacy, transparency and human oversight.

Local-first processing. Explainable detection.
Responsible artificial intelligence.
