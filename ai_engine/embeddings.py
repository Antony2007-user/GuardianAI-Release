
"""
GuardianAI - Neural Embedding Utilities.

Provides cosine similarity and compact
binary embedding storage.
"""

import numpy as np


EMBEDDING_DIMENSIONS = 512

EMBEDDING_DTYPE = np.dtype("<f4")

EMBEDDING_BYTES = (
    EMBEDDING_DIMENSIONS
    * EMBEDDING_DTYPE.itemsize
)


# =========================================
# VALIDATE EMBEDDING
# =========================================

def validate_embedding(embedding):

    vector = np.asarray(
        embedding,
        dtype=EMBEDDING_DTYPE
    )

    if vector.shape != (
        EMBEDDING_DIMENSIONS,
    ):

        raise ValueError(
            "Invalid embedding dimensions."
        )

    if not np.all(np.isfinite(vector)):

        raise ValueError(
            "Embedding contains invalid values."
        )

    norm = float(
        np.linalg.norm(
            vector.astype(np.float64)
        )
    )

    if norm <= 1e-12:

        raise ValueError(
            "Embedding has zero length."
        )

    return vector


# =========================================
# NORMALIZE EMBEDDING
# =========================================

def normalize_embedding(embedding):

    vector = validate_embedding(embedding)

    norm = np.linalg.norm(
        vector.astype(np.float64)
    )

    return (
        vector / norm
    ).astype(EMBEDDING_DTYPE)


# =========================================
# COSINE SIMILARITY
# =========================================

def calculate_similarity(
    original_embedding,
    candidate_embedding
):

    original = normalize_embedding(
        original_embedding
    )

    candidate = normalize_embedding(
        candidate_embedding
    )

    score = float(
        np.dot(original, candidate)
    )

    score = float(
        np.clip(score, -1.0, 1.0)
    )

    return {
        "cosine_similarity": round(score, 6),
        "similarity_score":
            round(max(0.0, score) * 100, 2),
        "embedding_dimensions":
            EMBEDDING_DIMENSIONS
    }


# =========================================
# CONVERT EMBEDDING TO BYTES
# =========================================

def embedding_to_bytes(embedding):

    vector = normalize_embedding(
        embedding
    )

    return vector.tobytes()


# =========================================
# CONVERT BYTES TO EMBEDDING
# =========================================

def bytes_to_embedding(binary_data):

    if len(binary_data) != EMBEDDING_BYTES:

        raise ValueError(
            "Invalid binary embedding length."
        )

    vector = np.frombuffer(
        binary_data,
        dtype=EMBEDDING_DTYPE
    ).copy()

    return validate_embedding(vector)
