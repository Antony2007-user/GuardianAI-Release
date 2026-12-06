
"""
GuardianAI - Asset Registration API.

Registers original photographs, generates traditional
digital fingerprints, and optionally creates neural
fingerprints for newly registered assets.
"""

import io
import uuid
import logging
import warnings

from pathlib import Path

from PIL import Image

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from .database import (
    get_database_connection,
    ORIGINALS_DIR
)

from .fingerprint import generate_digital_dna

from .auto_indexing import (
    auto_index_asset,
    create_indexing_response,
    get_auto_indexing_status
)


# =========================================
# CONFIGURATION
# =========================================

router = APIRouter(
    prefix="/api/assets",
    tags=["Asset Registration"]
)

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 15 * 1024 * 1024

MAX_PIXELS = 50_000_000

ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
    "BMP": ".bmp",
    "TIFF": ".tiff"
}


# =========================================
# REGISTER NEW ASSET
# =========================================

@router.post("/register")
def register_asset(
    file: UploadFile = File(...),
    neural_consent: bool = Form(False)
):

    original_filename = Path(
        file.filename or "image"
    ).name

    # Read uploaded image.

    try:

        file_bytes = file.file.read(
            MAX_FILE_SIZE + 1
        )

    finally:

        file.file.close()

    if not file_bytes:

        raise HTTPException(
            status_code=400,
            detail="Empty file"
        )

    if len(file_bytes) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 15 MiB"
        )

    # Validate image and generate Digital DNA.

    try:

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(
                io.BytesIO(file_bytes)
            ) as image:

                image_format = image.format

                if image_format not in ALLOWED_FORMATS:

                    raise ValueError(
                        "Unsupported image format"
                    )

                if image.width * image.height > MAX_PIXELS:

                    raise ValueError(
                        "Image dimensions too large"
                    )

                image.verify()

            dna = generate_digital_dna(file_bytes)

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image"
        ) from error

    # Begin traditional registration.

    connection = get_database_connection()

    file_path = None

    try:

        connection.execute("BEGIN IMMEDIATE")

        # Check for exact duplicates.

        existing = connection.execute(
            "SELECT * FROM assets WHERE sha256 = ?",
            (dna["sha256"],)
        ).fetchone()

        if existing:

            connection.rollback()

            return {

                "status": "duplicate",

                "message":
                    "Image already registered",

                "asset":
                    dict(existing),

                "neural_indexing": create_indexing_response(

                    existing["id"],

                    "SKIPPED_DUPLICATE",

                    "Existing assets are not "
                    "automatically re-indexed."

                )

            }

        # Generate safe storage filename.

        extension = ALLOWED_FORMATS[image_format]

        stored_filename = (
            f"{uuid.uuid4().hex}{extension}"
        )

        file_path = (
            ORIGINALS_DIR / stored_filename
        )

        # Store original photograph.

        file_path.write_bytes(file_bytes)

        # Register traditional fingerprints.

        cursor = connection.execute("""
            INSERT INTO assets (
                original_filename,
                stored_filename,
                sha256,
                phash,
                dhash,
                width,
                height,
                file_size
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            original_filename,

            stored_filename,

            dna["sha256"],

            dna["phash"],

            dna["dhash"],

            dna["width"],

            dna["height"],

            dna["file_size"]

        ))

        asset_id = cursor.lastrowid

        connection.commit()

    except Exception as error:

        connection.rollback()

        if file_path is not None:

            try:

                file_path.unlink(missing_ok=True)

            except OSError:

                logger.exception(
                    "Unable to clean up failed asset file."
                )

        logger.exception(
            "Asset registration failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Asset registration failed"
        ) from error

    finally:

        connection.close()

    # =====================================
    # OPTIONAL NEURAL INDEXING
    # =====================================
    #
    # Traditional registration is already
    # committed before AI indexing begins.
    #
    # AI failure must never undo registration.
    # =====================================

    try:

        neural_result = auto_index_asset(

            asset_id=asset_id,

            consent=neural_consent

        )

    except Exception:

        logger.exception(
            "Neural indexing integration failed "
            "for asset ID %s.",
            asset_id
        )

        neural_result = create_indexing_response(

            asset_id,

            "INDEXING_FAILED",

            "Asset registration remains successful. "
            "Neural indexing can be retried later."

        )

    # Return complete registration result.

    return {

        "status": "success",

        "message":
            "Image registered successfully",

        "asset_id":
            asset_id,

        "original_filename":
            original_filename,

        "digital_dna":
            dna,

        "neural_consent":
            neural_consent,

        "neural_indexing":
            neural_result

    }


# =========================================
# LIST REGISTERED ASSETS
# =========================================

@router.get("/")
def list_assets():

    connection = get_database_connection()

    try:

        assets = connection.execute("""
            SELECT *
            FROM assets
            ORDER BY id DESC
        """).fetchall()

        return {

            "total_assets":
                len(assets),

            "assets": [
                dict(asset)
                for asset in assets
            ]

        }

    finally:

        connection.close()


# =========================================
# NEURAL INDEXING CONFIGURATION
# =========================================

@router.get("/indexing-status")
def indexing_status():

    return {

        "status": "success",

        **get_auto_indexing_status()

    }
