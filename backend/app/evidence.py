
"""
GuardianAI - Local Evidence Preservation and PDF Reporting.
"""

import hashlib
import io
import json
import logging
import shutil
import textwrap
import uuid

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException,
)

from fastapi.responses import StreamingResponse

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from .database import ORIGINALS_DIR
from .detection import compare_image, MAX_FILE_SIZE


router = APIRouter(
    prefix="/api/evidence",
    tags=["Evidence and Reports"]
)

logger = logging.getLogger(__name__)

EVIDENCE_DIR = ORIGINALS_DIR.parent / "evidence"

DISCLAIMER = (
    "This report records automated image comparison results. "
    "Similarity does not establish ownership, unauthorized use, "
    "identity, or malicious intent. Neural scores are supplementary "
    "and require validation. Source URLs are supplied by the user "
    "and have not been independently verified."
)


def get_evidence_root():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    return EVIDENCE_DIR.resolve()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def validate_source_url(value):
    value = value.strip()

    if not value:
        return ""

    if len(value) > 2048:
        raise HTTPException(400, "Source URL is too long.")

    try:
        parsed = urlsplit(value)

        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            raise ValueError("Invalid URL")

    except ValueError:
        raise HTTPException(
            400,
            "Enter a valid HTTP or HTTPS source URL."
        )

    return value


def get_record_directory(evidence_id):
    try:
        safe_id = uuid.UUID(evidence_id).hex
    except ValueError:
        raise HTTPException(404, "Evidence not found.")

    root = get_evidence_root()
    folder = root / safe_id

    if (
        folder.is_symlink()
        or folder.resolve().parent != root
        or not folder.is_dir()
    ):
        raise HTTPException(404, "Evidence not found.")

    return folder


def load_record(evidence_id):
    folder = get_record_directory(evidence_id)
    metadata_path = folder / "record.json"

    if metadata_path.is_symlink():
        raise HTTPException(404, "Evidence not found.")

    try:
        return json.loads(
            metadata_path.read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        raise HTTPException(
            404,
            "Evidence record is unavailable."
        )


@router.post("/preserve")
def preserve_evidence(
    file: UploadFile = File(...),
    consent: bool = Form(False),
    source_url: str = Form("")
):

    try:
        if not consent:
            raise HTTPException(
                400,
                "Evidence preservation requires explicit consent."
            )

        source_url = validate_source_url(source_url)

        filename = Path(
            file.filename or "candidate"
        ).name

        candidate_bytes = file.file.read(
            MAX_FILE_SIZE + 1
        )

        if not candidate_bytes:
            raise HTTPException(400, "Empty image.")

        if len(candidate_bytes) > MAX_FILE_SIZE:
            raise HTTPException(413, "Image exceeds 15 MiB.")

        # Rewind and perform the server-side comparison.
        # No client-supplied similarity scores are trusted.

        file.file.seek(0)

        comparison = compare_image(file)

    finally:
        file.file.close()

    if comparison.get("total_compared", 0) == 0:
        raise HTTPException(
            400,
            "No registered assets were successfully compared."
        )

    candidate_hash = sha256_bytes(candidate_bytes)

    if (
        comparison.get("candidate_dna", {}).get("sha256")
        != candidate_hash
    ):
        raise HTTPException(
            500,
            "Candidate integrity verification failed."
        )

    evidence_id = uuid.uuid4().hex

    record = {
        "evidence_version": "1.0.0",
        "evidence_id": evidence_id,
        "captured_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "candidate_filename": filename,
        "candidate_sha256": candidate_hash,
        "candidate_size_bytes": len(candidate_bytes),
        "source_url": source_url,
        "source_verified": False,
        "preservation_consent": True,
        "comparison": comparison,
        "disclaimer": DISCLAIMER
    }

    root = get_evidence_root()
    temporary = root / f".tmp-{evidence_id}"
    destination = root / evidence_id

    try:
        temporary.mkdir(exist_ok=False)

        (temporary / "candidate.bin").write_bytes(
            candidate_bytes
        )

        (temporary / "record.json").write_text(
            json.dumps(
                record,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        temporary.rename(destination)

    except Exception as error:
        shutil.rmtree(
            temporary,
            ignore_errors=True
        )

        logger.exception("Evidence preservation failed.")

        raise HTTPException(
            500,
            "Unable to preserve evidence."
        ) from error

    return {
        "status": "success",
        "message": "Evidence preserved locally.",
        "evidence_id": evidence_id,
        "candidate_sha256": candidate_hash,
        "captured_at_utc": record["captured_at_utc"],
        "potential_matches": comparison.get(
            "potential_matches", 0
        ),
        "report_url": (
            f"/api/evidence/{evidence_id}/report"
        )
    }


@router.get("/")
def list_evidence():

    records = []

    for folder in get_evidence_root().iterdir():

        if not folder.is_dir() or folder.is_symlink():
            continue

        try:
            if uuid.UUID(folder.name).hex != folder.name:
                continue

            record = load_record(folder.name)
            comparison = record.get("comparison", {})

            records.append({
                "evidence_id": folder.name,
                "candidate_filename": record.get(
                    "candidate_filename"
                ),
                "candidate_sha256": record.get(
                    "candidate_sha256"
                ),
                "captured_at_utc": record.get(
                    "captured_at_utc"
                ),
                "source_url": record.get("source_url"),
                "potential_matches": comparison.get(
                    "potential_matches", 0
                ),
                "report_url": (
                    f"/api/evidence/{folder.name}/report"
                )
            })

        except (ValueError, HTTPException):
            continue

    records.sort(
        key=lambda item: item.get("captured_at_utc") or "",
        reverse=True
    )

    return {
        "status": "success",
        "total_records": len(records),
        "records": records
    }


@router.get("/{evidence_id}")
def get_evidence(evidence_id: str):
    return load_record(evidence_id)


def verify_candidate_integrity(folder, record):

    candidate = folder / "candidate.bin"

    if candidate.is_symlink() or not candidate.is_file():
        return False

    digest = hashlib.sha256()

    with candidate.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):
            digest.update(chunk)

    return digest.hexdigest() == record.get(
        "candidate_sha256"
    )


def create_pdf_report(record, integrity_verified):

    buffer = io.BytesIO()

    pdf = canvas.Canvas(
        buffer,
        pagesize=A4
    )

    width, height = A4
    margin = 45
    y = height - 55

    pdf.setTitle("GuardianAI Evidence Report")
    pdf.setAuthor("GuardianAI Local Protection System")

    def footer():
        pdf.setFont("Helvetica", 9)
        pdf.setFillColorRGB(0.35, 0.35, 0.35)

        pdf.drawString(
            margin,
            30,
            "GuardianAI | Automated comparison evidence"
        )

        pdf.drawRightString(
            width - margin,
            30,
            f"Page {pdf.getPageNumber()}"
        )

    def write(text, bold=False, size=10):

        nonlocal y

        # Standard PDF fonts have limited Unicode support.
        # Replace unsupported characters safely.

        text = str(text).encode(
            "cp1252",
            errors="replace"
        ).decode("cp1252")

        lines = textwrap.wrap(
            text,
            width=86 if size <= 10 else 65,
            break_long_words=True,
            break_on_hyphens=False
        ) or [""]

        for line in lines:

            if y < 65:
                footer()
                pdf.showPage()
                y = height - 55

            pdf.setFont(
                "Helvetica-Bold" if bold else "Helvetica",
                size
            )

            pdf.setFillColorRGB(0.12, 0.17, 0.23)

            pdf.drawString(margin, y, line)

            y -= size + 5

    def heading(text):
        nonlocal y
        y -= 12
        write(text, bold=True, size=13)
        y -= 4

    comparison = record.get("comparison", {})

    write(
        "GUARDIANAI",
        bold=True,
        size=22
    )

    write(
        "Digital Image Evidence Report",
        bold=True,
        size=15
    )

    heading("1. Evidence Identification")

    write(f"Evidence ID: {record['evidence_id']}")
    write(f"Captured UTC: {record['captured_at_utc']}")
    write(f"Candidate: {record['candidate_filename']}")
    write(f"SHA-256: {record['candidate_sha256']}")
    write(f"File size: {record['candidate_size_bytes']} bytes")

    write(
        "Stored candidate integrity: "
        + ("Verified" if integrity_verified else "FAILED")
    )

    write(
        "User-reported source: "
        + (record.get("source_url") or "Not provided")
    )

    write("Source independently verified: No")

    heading("2. Comparison Summary")

    write(
        f"Registered assets: "
        f"{comparison.get('total_registered_assets', 0)}"
    )

    write(
        f"Compared assets: "
        f"{comparison.get('total_compared', 0)}"
    )

    write(
        f"Skipped assets: "
        f"{comparison.get('skipped_assets', 0)}"
    )

    write(
        f"Potential matches: "
        f"{comparison.get('potential_matches', 0)}"
    )

    neural_summary = comparison.get(
        "neural_summary", {}
    )

    write(
        f"Neural status: "
        f"{neural_summary.get('status', 'Unavailable')}"
    )

    heading("3. Individual Comparison Results")

    for result in comparison.get("results", []):

        heading(
            f"Asset #{result.get('asset_id')} - "
            f"{result.get('original_filename', '')}"
        )

        write(
            f"Classification: "
            f"{result.get('classification')}"
        )

        write(
            f"Detection method: "
            f"{result.get('detection_method')}"
        )

        write(
            f"Exact SHA-256 match: "
            f"{result.get('exact_match')}"
        )

        write(
            f"pHash similarity: "
            f"{result.get('phash_similarity')}%"
        )

        write(
            f"dHash similarity: "
            f"{result.get('dhash_similarity')}%"
        )

        write(
            f"Combined similarity: "
            f"{result.get('combined_similarity')}%"
        )

        features = result.get("feature_analysis") or {}

        write(
            f"Verified geometric matches: "
            f"{features.get('verified_matches', 'Unavailable')}"
        )

        neural = result.get("neural_analysis") or {}

        write(
            f"Neural evidence status: "
            f"{neural.get('status', 'Unavailable')}"
        )

        if neural.get("status") == "AVAILABLE":
            write(
                f"SSCD cosine similarity: "
                f"{neural.get('cosine_similarity')}"
            )

            write(
                f"SSCD similarity score: "
                f"{neural.get('similarity_score')}% "
                "(uncalibrated supplementary evidence)"
            )

        risk = result.get("risk_assessment") or {}

        write(
            f"Match strength: "
            f"{risk.get('match_strength')}"
        )

        write(
            f"Misuse status: "
            f"{risk.get('misuse_status', 'NOT_ESTABLISHED')}"
        )

        for item in risk.get("evidence", []):
            write(f"- {item}")

        write(
            f"Recommended action: "
            f"{risk.get('recommended_action', 'Manual review')}"
        )

    heading("4. Limitations and Disclaimer")

    write(DISCLAIMER)
    write("Automatic complaint submission: Disabled.")
    write(
        "This is a local application-generated report, "
        "not a digitally signed forensic certificate."
    )

    footer()
    pdf.save()
    buffer.seek(0)

    return buffer


@router.get("/{evidence_id}/report")
def download_report(evidence_id: str):

    folder = get_record_directory(evidence_id)
    record = load_record(evidence_id)

    try:
        integrity = verify_candidate_integrity(
            folder, record
        )

        buffer = create_pdf_report(
            record, integrity
        )

    except Exception as error:
        logger.exception("PDF report generation failed.")

        raise HTTPException(
            500,
            "Unable to generate evidence report."
        ) from error

    safe_id = uuid.UUID(evidence_id).hex

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="GuardianAI_{safe_id}.pdf"'
            ),
            "Cache-Control": "no-store"
        }
    )
