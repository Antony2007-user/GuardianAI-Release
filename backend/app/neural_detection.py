
"""
GuardianAI - Hybrid Neural Detection Integration.

Provides supplementary SSCD neural similarity
evidence for the existing hybrid detection engine.
"""

import logging
import os
import time

from .ai_database import (
    get_all_embeddings,
    MODEL_NAME,
    MODEL_SHA256,
    PREPROCESSING_VERSION
)

from .ai_indexer import generate_neural_embedding

from .vector_search import compare_embeddings


logger = logging.getLogger(__name__)


# =========================================
# DEFAULT NEURAL ANALYSIS RESPONSE
# =========================================

def create_neural_response(status, message):

    return {
        "status": status,
        "message": message,
        "model_name": MODEL_NAME,
        "model_sha256": MODEL_SHA256,
        "preprocessing_version":
            PREPROCESSING_VERSION,
        "indexed_assets": 0,
        "compared_assets": 0,
        "processing_time_seconds": 0.0,
        "device": None,
        "scores": {},
        "decision_override": False
    }


# =========================================
# ANALYZE CANDIDATE IMAGE
# =========================================

def analyze_neural_similarity(candidate_bytes):

    start_time = time.perf_counter()

    # Preserve traditional detection when
    # neural execution is disabled.

    if os.environ.get(
        "GUARDIANAI_ENABLE_AI",
        "0"
    ) != "1":

        return create_neural_response(
            "DISABLED",
            "Neural inference is currently disabled."
        )

    try:

        registered_embeddings = get_all_embeddings()

        if not registered_embeddings:

            return create_neural_response(
                "NO_INDEXED_ASSETS",
                "No neural fingerprints are available."
            )

        # Generate the candidate embedding once.

        candidate = generate_neural_embedding(
            candidate_bytes
        )

        candidate_embedding = candidate["embedding"]

        scores = {}

        # Compare with indexed registered assets.

        for registered in registered_embeddings:

            comparison = compare_embeddings(

                registered["embedding"],

                candidate_embedding

            )

            asset_id = registered["asset_id"]

            scores[asset_id] = {

                "status": "AVAILABLE",

                "asset_id": asset_id,

                "asset_sha256":
                    registered["asset_sha256"],

                "model_name": MODEL_NAME,

                "cosine_similarity":
                    comparison["cosine_similarity"],

                "similarity_score":
                    comparison["similarity_score"],

                "embedding_dimensions": 512,

                "interpretation":
                    "SUPPLEMENTARY_EVIDENCE",

                "decision_override": False

            }

        elapsed = (
            time.perf_counter() - start_time
        )

        return {

            "status": "SUCCESS",

            "message":
                "Neural similarity analysis completed.",

            "model_name": MODEL_NAME,

            "model_sha256": MODEL_SHA256,

            "preprocessing_version":
                PREPROCESSING_VERSION,

            "indexed_assets":
                len(registered_embeddings),

            "compared_assets":
                len(scores),

            "processing_time_seconds":
                round(elapsed, 3),

            "device":
                candidate["model_info"]["device"],

            "scores": scores,

            "decision_override": False

        }

    except Exception:

        logger.exception(
            "Neural similarity analysis failed."
        )

        return create_neural_response(

            "UNAVAILABLE",

            "Neural analysis unavailable. "
            "Traditional detection remains active."

        )


# =========================================
# ATTACH NEURAL EVIDENCE
# =========================================

def attach_neural_evidence(
    comparison,
    asset_id,
    neural_response,
    asset_sha256
):

    result = dict(comparison)

    status = neural_response["status"]

    scores = neural_response.get(
        "scores",
        {}
    )

    neural_match = scores.get(asset_id)

    if status != "SUCCESS":

        result["neural_analysis"] = {

            "status": status,

            "model_name": MODEL_NAME,

            "message":
                neural_response["message"],

            "decision_override": False

        }

        return result

    if (
        neural_match is None
        or neural_match["asset_sha256"]
            != asset_sha256
    ):

        result["neural_analysis"] = {

            "status": "NOT_INDEXED",

            "model_name": MODEL_NAME,

            "message":
                "No current neural fingerprint "
                "exists for this asset.",

            "decision_override": False

        }

        return result

    result["neural_analysis"] = {

        **neural_match,

        "device":
            neural_response["device"]

    }

    # Existing classifications and detection
    # decisions remain unchanged until neural
    # similarity thresholds are validated.

    return result


# =========================================
# PUBLIC NEURAL ANALYSIS SUMMARY
# =========================================

def summarize_neural_analysis(neural_response):

    return {

        "status":
            neural_response["status"],

        "message":
            neural_response["message"],

        "model_name":
            neural_response["model_name"],

        "indexed_assets":
            neural_response["indexed_assets"],

        "compared_assets":
            neural_response["compared_assets"],

        "device":
            neural_response["device"],

        "processing_time_seconds":
            neural_response[
                "processing_time_seconds"
            ],

        "decision_override": False

    }
