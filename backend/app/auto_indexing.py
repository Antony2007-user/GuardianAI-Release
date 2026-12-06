
"""
GuardianAI - Automatic Neural Indexing.

Provides optional neural fingerprint generation
for newly registered digital assets.
"""

import logging
import os
import time

from .ai_indexer import index_asset

from .ai_database import (
    MODEL_NAME,
    EMBEDDING_DIMENSIONS,
    EMBEDDING_BYTES
)


logger = logging.getLogger(__name__)


# =========================================
# CONFIGURATION CHECKS
# =========================================

def is_neural_execution_enabled():

    return os.environ.get(
        "GUARDIANAI_ENABLE_AI",
        "0"
    ) == "1"


def is_auto_indexing_enabled():

    return os.environ.get(
        "GUARDIANAI_AUTO_INDEX",
        "0"
    ) == "1"


# =========================================
# STANDARD INDEXING RESPONSE
# =========================================

def create_indexing_response(
    asset_id,
    status,
    message
):

    return {

        "status": status,

        "asset_id": asset_id,

        "model_name": MODEL_NAME,

        "message": message,

        "indexed": False,

        "embedding_dimensions":
            EMBEDDING_DIMENSIONS,

        "embedding_storage_bytes": 0,

        "processing_time_seconds": 0.0

    }


# =========================================
# AUTOMATIC ASSET INDEXING
# =========================================

def auto_index_asset(
    asset_id,
    consent=False
):

    if not consent:

        return create_indexing_response(

            asset_id,

            "NOT_REQUESTED",

            "Neural indexing was not requested."

        )

    if not is_neural_execution_enabled():

        return create_indexing_response(

            asset_id,

            "AI_DISABLED",

            "Neural model execution is disabled."

        )

    if not is_auto_indexing_enabled():

        return create_indexing_response(

            asset_id,

            "AUTO_INDEX_DISABLED",

            "Automatic neural indexing is disabled."

        )

    start_time = time.perf_counter()

    try:

        result = index_asset(
            asset_id,
            force=False
        )

        elapsed = (
            time.perf_counter() - start_time
        )

        status = result.get("status")

        if status == "already_indexed":

            return {

                **create_indexing_response(

                    asset_id,

                    "ALREADY_INDEXED",

                    "Neural fingerprint already exists."

                ),

                "indexed": True,

                "embedding_storage_bytes":
                    EMBEDDING_BYTES,

                "processing_time_seconds":
                    round(elapsed, 3)

            }

        if status != "success":

            raise RuntimeError(
                "Unexpected neural indexing result."
            )

        return {

            "status": "INDEXED",

            "asset_id": asset_id,

            "model_name": MODEL_NAME,

            "message": (
                "Neural fingerprint generated "
                "and stored successfully."
            ),

            "indexed": True,

            "embedding_dimensions":
                EMBEDDING_DIMENSIONS,

            "embedding_storage_bytes":
                EMBEDDING_BYTES,

            "device": result.get("device"),

            "processing_time_seconds":
                round(elapsed, 3)

        }

    except Exception:

        logger.exception(

            "Automatic neural indexing failed "
            "for asset ID %s.",

            asset_id

        )

        elapsed = (
            time.perf_counter() - start_time
        )

        return {

            **create_indexing_response(

                asset_id,

                "INDEXING_FAILED",

                "Asset registration remains valid. "
                "Neural indexing can be retried later."

            ),

            "processing_time_seconds":
                round(elapsed, 3)

        }


# =========================================
# INDEXING CONFIGURATION STATUS
# =========================================

def get_auto_indexing_status():

    return {

        "model_name": MODEL_NAME,

        "neural_execution_enabled":
            is_neural_execution_enabled(),

        "auto_indexing_enabled":
            is_auto_indexing_enabled(),

        "consent_required": True,

        "existing_assets_processed_automatically":
            False,

        "embedding_dimensions":
            EMBEDDING_DIMENSIONS,

        "embedding_storage_bytes":
            EMBEDDING_BYTES

    }
