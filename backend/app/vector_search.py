
"""
GuardianAI - Neural Vector Similarity Search.

Provides local cosine similarity search using
NumPy and SQLite without external vector databases.
"""

import numpy as np

from .ai_database import (
    get_all_embeddings,
    validate_binary_embedding,
    EMBEDDING_DTYPE,
    EMBEDDING_DIMENSIONS
)


DEFAULT_TOP_K = 10

MAX_TOP_K = 100


# =========================================
# CONVERT BINARY DATA TO VECTOR
# =========================================

def binary_to_vector(binary_embedding):

    validated = validate_binary_embedding(
        binary_embedding
    )

    return np.frombuffer(
        validated,
        dtype=EMBEDDING_DTYPE
    ).copy()


# =========================================
# COMPARE TWO EMBEDDINGS
# =========================================

def compare_embeddings(
    original_embedding,
    candidate_embedding
):

    original = binary_to_vector(
        original_embedding
    )

    candidate = binary_to_vector(
        candidate_embedding
    )

    score = float(
        np.dot(original, candidate)
    )

    score = float(
        np.clip(score, -1.0, 1.0)
    )

    return {

        "cosine_similarity":
            round(score, 6),

        "similarity_score":
            round(max(0.0, score) * 100, 2),

        "embedding_dimensions":
            EMBEDDING_DIMENSIONS

    }


# =========================================
# VECTOR SIMILARITY SEARCH
# =========================================

def search_similar_embeddings(
    candidate_embedding,
    top_k=DEFAULT_TOP_K
):

    if not isinstance(top_k, int):

        raise TypeError(
            "top_k must be an integer."
        )

    if not 1 <= top_k <= MAX_TOP_K:

        raise ValueError(
            "top_k must be between 1 and 100."
        )

    candidate = binary_to_vector(
        candidate_embedding
    )

    registered = get_all_embeddings()

    if not registered:

        return {

            "status": "success",

            "indexed_assets": 0,

            "total_results": 0,

            "best_match": None,

            "results": [],

            "message":
                "No neural fingerprints indexed."

        }

    # Construct a matrix of registered vectors.

    matrix = np.stack([

        binary_to_vector(
            item["embedding"]
        )

        for item in registered

    ])

    # All vectors are normalized, so their
    # dot product gives cosine similarity.

    scores = matrix @ candidate

    scores = np.clip(
        scores,
        -1.0,
        1.0
    )

    ranked_indices = np.argsort(
        -scores,
        kind="stable"
    )[:top_k]

    results = []

    for index in ranked_indices:

        index = int(index)

        asset = registered[index]

        score = float(scores[index])

        results.append({

            "asset_id":
                asset["asset_id"],

            "original_filename":
                asset["original_filename"],

            "registered_at":
                asset["registered_at"],

            "model_name":
                asset["model_name"],

            "cosine_similarity":
                round(score, 6),

            "similarity_score":
                round(
                    max(0.0, score) * 100,
                    2
                ),

            "review_required": True

        })

    return {

        "status": "success",

        "indexed_assets":
            len(registered),

        "total_results":
            len(results),

        "best_match":
            results[0] if results else None,

        "results":
            results,

        "disclaimer": (
            "Neural similarity scores are not "
            "probabilities of copying, ownership "
            "or unauthorized use."
        )

    }
