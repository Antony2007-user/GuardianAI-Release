
"""
GuardianAI - Neural AI API Routes.

Provides selective asset indexing and
neural image similarity search.
"""

import logging
import time

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Query
)

from .ai_indexer import (
    index_asset,
    generate_neural_embedding,
    ensure_ai_execution_enabled
)

from .ai_database import (
    get_ai_database_statistics,
    get_unindexed_assets
)

from .vector_search import (
    search_similar_embeddings
)


router = APIRouter(

    prefix="/api/ai",

    tags=["Artificial Intelligence"]

)

logger = logging.getLogger(__name__)

MAX_FILE_SIZE = 15 * 1024 * 1024


# =========================================
# GET UNINDEXED ASSETS
# =========================================

@router.get("/unindexed")
def unindexed_assets():

    assets = get_unindexed_assets()

    return {

        "status": "success",

        "total_unindexed":
            len(assets),

        "assets": [

            {

                "asset_id":
                    asset["id"],

                "original_filename":
                    asset["original_filename"],

                "registered_at":
                    asset["created_at"]

            }

            for asset in assets

        ]

    }


# =========================================
# INDEX A SELECTED ASSET
# =========================================

@router.post("/index/{asset_id}")
def create_asset_index(
    asset_id: int,
    force: bool = False
):

    try:

        ensure_ai_execution_enabled()

        start = time.perf_counter()

        result = index_asset(
            asset_id,
            force=force
        )

        elapsed = time.perf_counter() - start

        return {

            **result,

            "processing_time_seconds":
                round(elapsed, 3)

        }

    except LookupError as error:

        raise HTTPException(

            status_code=404,

            detail=str(error)

        ) from error

    except FileNotFoundError as error:

        raise HTTPException(

            status_code=404,

            detail="Stored asset unavailable."

        ) from error

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)

        ) from error

    except Exception as error:

        logger.exception(
            "AI asset indexing failed."
        )

        raise HTTPException(

            status_code=503,

            detail=(
                "AI indexing unavailable. "
                "Check AI configuration and server logs."
            )

        ) from error


# =========================================
# NEURAL SIMILARITY SEARCH
# =========================================

@router.post("/search")
def neural_image_search(

    file: UploadFile = File(...),

    top_k: int = Query(
        default=10,
        ge=1,
        le=100
    )

):

    try:

        image_bytes = file.file.read(
            MAX_FILE_SIZE + 1
        )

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

        statistics = get_ai_database_statistics()

        if statistics["indexed_assets"] == 0:

            return {

                "status": "success",

                "candidate_filename":
                    file.filename,

                "indexed_assets": 0,

                "total_results": 0,

                "best_match": None,

                "results": [],

                "message": (
                    "No neural fingerprints available. "
                    "Index a registered asset first."
                )

            }

        start = time.perf_counter()

        response = generate_neural_embedding(
            image_bytes
        )

        results = search_similar_embeddings(

            response["embedding"],

            top_k=top_k

        )

        elapsed = time.perf_counter() - start

        return {

            **results,

            "candidate_filename":
                file.filename,

            "device":
                response["model_info"]["device"],

            "processing_time_seconds":
                round(elapsed, 3)

        }

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(

            status_code=400,

            detail=str(error)

        ) from error

    except Exception as error:

        logger.exception(
            "Neural image search failed."
        )

        raise HTTPException(

            status_code=503,

            detail=(
                "Neural search unavailable. "
                "Check AI configuration and server logs."
            )

        ) from error

    finally:

        file.file.close()
