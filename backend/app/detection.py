
"""
GuardianAI - Hybrid Image Detection API.

Combines cryptographic fingerprints,
perceptual hashing, geometric verification
and supplementary neural similarity evidence.
"""

import io
import logging
import time
import warnings

from pathlib import Path
from contextlib import closing

from PIL import Image, UnidentifiedImageError

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException
)

from .database import (
    get_database_connection,
    ORIGINALS_DIR
)

from .fingerprint import generate_digital_dna

from .hybrid_detection import hybrid_compare

from .risk_assessment import assess_risk

from .neural_detection import (
    analyze_neural_similarity,
    attach_neural_evidence,
    summarize_neural_analysis
)


# =========================================
# CONFIGURATION
# =========================================

router = APIRouter(
    prefix="/api/detection",
    tags=["Image Detection"]
)

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 15 * 1024 * 1024

MAX_PIXELS = 50_000_000

ALLOWED_FORMATS = {
    "JPEG",
    "PNG",
    "WEBP",
    "BMP",
    "TIFF"
}


# =========================================
# VALIDATE CANDIDATE IMAGE
# =========================================

def validate_image(image_bytes):

    if not image_bytes:

        raise HTTPException(
            status_code=400,
            detail="Image is empty."
        )

    if len(image_bytes) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Image exceeds 15 MiB."
        )

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(
                io.BytesIO(image_bytes)
            ) as image:

                if image.format not in ALLOWED_FORMATS:

                    raise HTTPException(
                        status_code=400,
                        detail="Unsupported image format."
                    )

                if image.width * image.height > MAX_PIXELS:

                    raise HTTPException(
                        status_code=400,
                        detail="Image resolution exceeds limit."
                    )

                image.verify()

    except HTTPException:

        raise

    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        ValueError
    ) as error:

        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image."
        ) from error


# =========================================
# RETRIEVE REGISTERED ASSETS
# =========================================

def get_registered_assets():

    with closing(
        get_database_connection()
    ) as connection:

        rows = connection.execute("""
            SELECT *
            FROM assets
            ORDER BY id
        """).fetchall()

        return [
            dict(row)
            for row in rows
        ]


# =========================================
# READ STORED ORIGINAL
# =========================================

def read_original_image(asset):

    storage_root = Path(
        ORIGINALS_DIR
    ).resolve()

    original_path = (
        storage_root
        / asset["stored_filename"]
    )

    if (
        original_path.parent != storage_root
        or original_path.is_symlink()
        or original_path.resolve().parent
            != storage_root
    ):

        raise ValueError(
            "Invalid asset storage path."
        )

    if not original_path.is_file():

        raise FileNotFoundError(
            "Stored original unavailable."
        )

    with original_path.open("rb") as file:

        original_bytes = file.read(
            MAX_FILE_SIZE + 1
        )

    validate_image(original_bytes)

    return original_bytes


# =========================================
# DETECTION RESULT RANKING
# =========================================

def get_result_rank(result):

    features = (
        result.get("feature_analysis")
        or {}
    )

    return (

        bool(result.get("exact_match")),

        bool(result.get("detected")),

        bool(features.get("feature_match")),

        float(
            result.get("combined_similarity")
            or 0
        )

    )


# =========================================
# COMPARE CANDIDATE IMAGE
# =========================================

@router.post("/compare")
def compare_image(
    file: UploadFile = File(...)
):

    start_time = time.perf_counter()

    try:

        # Read and validate candidate.

        candidate_bytes = file.file.read(
            MAX_FILE_SIZE + 1
        )

        validate_image(candidate_bytes)

        candidate_dna = generate_digital_dna(
            candidate_bytes
        )

        registered_assets = (
            get_registered_assets()
        )

        # Generate neural evidence once.
        # Existing originals are not automatically indexed.

        neural_response = analyze_neural_similarity(
            candidate_bytes
        )

        results = []

        skipped_assets = 0

        # Compare against registered assets.

        for asset in registered_assets:

            try:

                if not all([
                    asset.get("sha256"),
                    asset.get("phash"),
                    asset.get("dhash")
                ]):

                    raise ValueError(
                        "Asset fingerprints are missing."
                    )

                original_bytes = read_original_image(
                    asset
                )

                # Verify original file integrity.

                import hashlib

                actual_sha256 = hashlib.sha256(
                    original_bytes
                ).hexdigest()

                if actual_sha256 != asset["sha256"]:

                    raise ValueError(
                        "Stored original integrity mismatch."
                    )

                original_dna = {

                    "sha256": asset["sha256"],

                    "phash": asset["phash"],

                    "dhash": asset["dhash"],

                    "width": asset.get("width"),

                    "height": asset.get("height"),

                    "file_size": asset.get("file_size")

                }

                # Traditional detection.

                comparison = hybrid_compare(

                    original_dna,

                    candidate_dna,

                    original_bytes,

                    candidate_bytes

                )

                # Supplementary neural evidence.

                comparison = attach_neural_evidence(

                    comparison=comparison,

                    asset_id=asset["id"],

                    neural_response=neural_response,

                    asset_sha256=asset["sha256"]

                )

                # Existing risk assessment.

                comparison["risk_assessment"] = (
                    assess_risk(comparison)
                )

                results.append({

                    "asset_id":
                        asset["id"],

                    "original_filename":
                        asset["original_filename"],

                    "registered_at":
                        asset["created_at"],

                    **comparison

                })

            except Exception:

                skipped_assets += 1

                logger.exception(
                    "Unable to compare asset ID %s.",
                    asset["id"]
                )

        # Rank existing detection decisions first.

        results.sort(
            key=get_result_rank,
            reverse=True
        )

        potential_matches = sum(

            bool(result.get("detected"))

            for result in results

        )

        elapsed = (
            time.perf_counter() - start_time
        )

        return {

            "status": "success",

            "candidate_filename":
                file.filename,

            "candidate_dna":
                candidate_dna,

            "total_registered_assets":
                len(registered_assets),

            "total_compared":
                len(results),

            "skipped_assets":
                skipped_assets,

            "potential_matches":
                potential_matches,

            "best_match":
                results[0] if results else None,

            "results":
                results,

            "neural_summary":
                summarize_neural_analysis(
                    neural_response
                ),

            "processing_time_seconds":
                round(elapsed, 3),

            "disclaimer": (

                "Cryptographic, perceptual, geometric "

                "and neural similarity are matching "

                "indicators, not proof of ownership "

                "or unauthorized use."

            )

        }

    except HTTPException:

        raise

    except Exception as error:

        logger.exception(
            "Hybrid detection request failed."
        )

        raise HTTPException(

            status_code=500,

            detail="Unable to complete image detection."

        ) from error

    finally:

        file.file.close()
