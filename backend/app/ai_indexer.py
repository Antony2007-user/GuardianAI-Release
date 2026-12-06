
"""
GuardianAI - Neural Asset Indexer.

Generates and stores neural fingerprints
for explicitly selected registered assets.
"""

import hashlib
import os

from pathlib import Path
from contextlib import closing

from .database import (
    get_database_connection,
    ORIGINALS_DIR
)

from .ai_client import ai_client

from .ai_database import (
    get_embedding,
    save_embedding,
    MODEL_NAME,
    MODEL_SHA256
)


MAX_FILE_SIZE = 15 * 1024 * 1024


# =========================================
# MODEL EXECUTION SAFETY
# =========================================

def ensure_ai_execution_enabled():

    if os.environ.get(
        "GUARDIANAI_ENABLE_AI",
        "0"
    ) != "1":

        raise RuntimeError(
            "Neural model execution is disabled "
            "pending model trust verification."
        )


# =========================================
# VERIFY MODEL RESPONSE
# =========================================

def verify_model_response(response):

    info = response.get(
        "model_info",
        {}
    )

    if info.get("model_name") != MODEL_NAME:

        raise RuntimeError(
            "Unexpected neural model."
        )

    if info.get("model_sha256") != MODEL_SHA256:

        raise RuntimeError(
            "Model fingerprint mismatch."
        )

    if info.get("embedding_dimensions") != 512:

        raise RuntimeError(
            "Unexpected embedding dimensions."
        )

    if info.get("image_size") != 320:

        raise RuntimeError(
            "Unexpected preprocessing size."
        )

    if not info.get("model_loaded"):

        raise RuntimeError(
            "Neural model is not loaded."
        )


# =========================================
# GENERATE CANDIDATE EMBEDDING
# =========================================

def generate_neural_embedding(image_bytes):

    ensure_ai_execution_enabled()

    response = ai_client.generate_embedding(
        image_bytes
    )

    verify_model_response(
        response
    )

    return response


# =========================================
# RETRIEVE REGISTERED ASSET
# =========================================

def get_registered_asset(asset_id):

    with closing(
        get_database_connection()
    ) as connection:

        row = connection.execute("""

            SELECT *
            FROM assets
            WHERE id = ?

        """, (asset_id,)).fetchone()

        if row is None:

            raise LookupError(
                "Registered asset not found."
            )

        return dict(row)


# =========================================
# READ AND VERIFY STORED IMAGE
# =========================================

def read_verified_asset(asset):

    storage_root = Path(
        ORIGINALS_DIR
    ).resolve()

    stored_filename = asset[
        "stored_filename"
    ]

    original_path = (
        storage_root / stored_filename
    )

    if (
        original_path.parent != storage_root
        or original_path.is_symlink()
        or original_path.resolve().parent
            != storage_root
    ):

        raise ValueError(
            "Invalid stored asset path."
        )

    if not original_path.is_file():

        raise FileNotFoundError(
            "Stored image not found."
        )

    with original_path.open("rb") as file:

        image_bytes = file.read(
            MAX_FILE_SIZE + 1
        )

    if not image_bytes:

        raise ValueError(
            "Stored image is empty."
        )

    if len(image_bytes) > MAX_FILE_SIZE:

        raise ValueError(
            "Stored image exceeds 15 MiB."
        )

    calculated_sha256 = hashlib.sha256(
        image_bytes
    ).hexdigest()

    if calculated_sha256 != asset["sha256"]:

        raise ValueError(
            "Stored image integrity check failed."
        )

    return image_bytes


# =========================================
# INDEX A SELECTED ASSET
# =========================================

def index_asset(asset_id, force=False):

    asset = get_registered_asset(
        asset_id
    )

    image_bytes = read_verified_asset(
        asset
    )

    existing = get_embedding(
        asset_id
    )

    if existing is not None and not force:

        return {

            "status": "already_indexed",

            "asset_id": asset_id,

            "original_filename":
                asset["original_filename"],

            "model_name": MODEL_NAME,

            "message": (
                "Neural fingerprint already exists."
            )

        }

    response = generate_neural_embedding(
        image_bytes
    )

    result = save_embedding(

        asset_id=asset_id,

        asset_sha256=asset["sha256"],

        binary_embedding=response["embedding"]

    )

    return {

        **result,

        "original_filename":
            asset["original_filename"],

        "device":
            response["model_info"]["device"],

        "message": (
            "Neural fingerprint stored successfully."
        )

    }
