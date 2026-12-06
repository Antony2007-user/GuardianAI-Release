
"""
GuardianAI - Video Registration and Detection API.
Stores video fingerprints without retaining original videos.
"""

import json
import logging
import sqlite3
import tempfile

from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException
)

from .database import ORIGINALS_DIR

from .video_fingerprint import (
    MAX_VIDEO_SIZE,
    ALLOWED_VIDEO_EXTENSIONS,
    generate_video_fingerprint,
    compare_video_fingerprints
)


router = APIRouter(
    prefix="/api/video",
    tags=["Video Protection"]
)

logger = logging.getLogger(__name__)

VIDEO_DATABASE = (
    ORIGINALS_DIR.parent / "video_fingerprints.db"
)

MAX_REGISTERED_VIDEOS = 100

DISCLAIMER = (
    "Experimental video comparison. Similarity "
    "does not prove copying, ownership or misuse. "
    "Visual detection thresholds are not validated."
)


# =========================================
# VIDEO DATABASE
# =========================================

def get_video_connection():

    VIDEO_DATABASE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        VIDEO_DATABASE,
        timeout=15
    )

    connection.row_factory = sqlite3.Row

    connection.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_filename TEXT NOT NULL,
            sha256 TEXT NOT NULL UNIQUE,
            fingerprint TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    connection.commit()

    return connection


# =========================================
# TEMPORARY VIDEO PROCESSING
# =========================================

def process_video_upload(file):

    try:

        filename = Path(
            file.filename or "video"
        ).name

        extension = Path(
            filename
        ).suffix.lower()

        if extension not in ALLOWED_VIDEO_EXTENSIONS:

            raise HTTPException(
                400,
                "Unsupported video format."
            )

        with tempfile.TemporaryDirectory() as directory:

            temporary_path = (
                Path(directory) / f"upload{extension}"
            )

            total_size = 0

            with temporary_path.open("wb") as output:

                while True:

                    chunk = file.file.read(
                        1024 * 1024
                    )

                    if not chunk:
                        break

                    total_size += len(chunk)

                    if total_size > MAX_VIDEO_SIZE:

                        raise HTTPException(
                            413,
                            "Video exceeds 50 MiB."
                        )

                    output.write(chunk)

            if total_size == 0:

                raise HTTPException(
                    400,
                    "Empty video."
                )

            fingerprint = generate_video_fingerprint(
                temporary_path
            )

            fingerprint["filename"] = filename

            return fingerprint

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            400,
            str(error)
        ) from error

    except Exception as error:

        logger.exception(
            "Video processing failed."
        )

        raise HTTPException(
            500,
            "Unable to process video."
        ) from error

    finally:

        file.file.close()


# =========================================
# VIDEO REGISTRATION
# =========================================

@router.post("/register")
def register_video(
    file: UploadFile = File(...),
    consent: bool = Form(False)
):

    if not consent:

        file.file.close()

        raise HTTPException(
            400,
            "Video registration requires consent."
        )

    dna = process_video_upload(file)

    with closing(get_video_connection()) as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            existing = connection.execute(
                """
                SELECT id, original_filename
                FROM videos
                WHERE sha256 = ?
                """,
                (dna["sha256"],)
            ).fetchone()

            if existing:

                return {
                    "status": "duplicate",
                    "message": "Video already registered.",
                    "video_id": existing["id"],
                    "original_filename":
                        existing["original_filename"]
                }

            count = connection.execute(
                "SELECT COUNT(*) FROM videos"
            ).fetchone()[0]

            if count >= MAX_REGISTERED_VIDEOS:

                raise HTTPException(
                    409,
                    "Video fingerprint storage limit reached."
                )

            cursor = connection.execute(
                """
                INSERT INTO videos (
                    original_filename,
                    sha256,
                    fingerprint,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    dna["filename"],
                    dna["sha256"],
                    json.dumps(
                        dna,
                        allow_nan=False
                    ),
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                )
            )

            video_id = cursor.lastrowid

    return {

        "status": "success",

        "message": (
            "Video fingerprint registered successfully."
        ),

        "video_id": video_id,

        "digital_dna": dna,

        "original_video_retained": False

    }


# =========================================
# REGISTERED VIDEO LIST
# =========================================

@router.get("/")
def list_videos():

    with closing(get_video_connection()) as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM videos
            ORDER BY id DESC
            """
        ).fetchall()

    videos = []

    for row in rows:

        dna = json.loads(
            row["fingerprint"]
        )

        videos.append({

            "id": row["id"],

            "original_filename":
                row["original_filename"],

            "sha256": row["sha256"],

            "created_at": row["created_at"],

            "width": dna["width"],

            "height": dna["height"],

            "duration_seconds":
                dna["duration_seconds"],

            "sampled_frame_count":
                dna["sampled_frame_count"]

        })

    return {

        "status": "success",

        "total_videos": len(videos),

        "videos": videos

    }


# =========================================
# VIDEO COMPARISON
# =========================================

@router.post("/compare")
def compare_video(
    file: UploadFile = File(...)
):

    candidate = process_video_upload(file)

    with closing(get_video_connection()) as connection:

        rows = connection.execute(
            "SELECT * FROM videos"
        ).fetchall()

    results = []

    skipped = 0

    for row in rows:

        try:

            original = json.loads(
                row["fingerprint"]
            )

            comparison = compare_video_fingerprints(
                original,
                candidate
            )

            comparison["video_id"] = row["id"]

            comparison["original_filename"] = (
                row["original_filename"]
            )

            results.append(comparison)

        except Exception:

            skipped += 1

            logger.exception(
                "Video comparison failed."
            )

    results.sort(

        key=lambda item: (

            item["exact_match"],

            item["detected"],

            item["similarity_score"]

        ),

        reverse=True

    )

    return {

        "status": "success",

        "candidate_filename":
            candidate["filename"],

        "candidate_dna": candidate,

        "total_registered_videos":
            len(rows),

        "total_compared":
            len(results),

        "skipped_videos":
            skipped,

        "potential_matches": sum(

            item["detected"]

            for item in results

        ),

        "best_match":

            results[0] if results else None,

        "results": results,

        "disclaimer": DISCLAIMER

    }


# =========================================
# VIDEO ENGINE INFORMATION
# =========================================

@router.get("/info")
def video_info():

    return {

        "status": "success",

        "version": "1.0.0",

        "algorithms": [

            "SHA256",

            "pHash",

            "dHash",

            "Temporal Frame Sampling"

        ],

        "maximum_upload_mib": 50,

        "maximum_duration_seconds": 300,

        "maximum_sampled_frames": 16,

        "maximum_registered_videos":
            MAX_REGISTERED_VIDEOS,

        "original_video_retained": False,

        "thresholds_validated": False,

        "disclaimer": DISCLAIMER

    }
