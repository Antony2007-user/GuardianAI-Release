
"""
GuardianAI - Neural Embedding Database.

Stores compact neural image fingerprints
inside the existing SQLite database.
"""

import sqlite3
import numpy as np

from contextlib import closing

from .database import get_database_connection


# =========================================
# AI DATABASE CONFIGURATION
# =========================================

MODEL_NAME = "sscd_disc_mixup"

MODEL_SHA256 = (
    "9f26bd4c848cc19b73d2ae92eea6e04886"
    "f61a7b764ceb7a13aeee62e6a6db56"
)

PREPROCESSING_VERSION = "sscd-320-rgb-v1"

EMBEDDING_DIMENSIONS = 512

EMBEDDING_BYTES = 2048

EMBEDDING_DTYPE = np.dtype("<f4")


# =========================================
# DATABASE CONNECTION
# =========================================

def get_ai_database_connection():

    connection = get_database_connection()

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection


# =========================================
# INITIALIZE AI DATABASE
# =========================================

def initialize_ai_database():

    with closing(
        get_ai_database_connection()
    ) as connection:

        with connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS ai_embeddings (

                    id INTEGER PRIMARY KEY AUTOINCREMENT,

                    asset_id INTEGER NOT NULL,

                    asset_sha256 TEXT NOT NULL,

                    model_name TEXT NOT NULL,

                    model_sha256 TEXT NOT NULL,

                    preprocessing_version TEXT NOT NULL,

                    embedding BLOB NOT NULL,

                    dimensions INTEGER NOT NULL,

                    created_at TIMESTAMP
                        DEFAULT CURRENT_TIMESTAMP,

                    updated_at TIMESTAMP
                        DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (asset_id)
                        REFERENCES assets(id)
                        ON DELETE CASCADE,

                    CHECK (dimensions = 512),

                    CHECK (length(embedding) = 2048),

                    UNIQUE (
                        asset_id,
                        model_name,
                        model_sha256,
                        preprocessing_version
                    )

                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                    idx_ai_embeddings_model

                ON ai_embeddings (
                    model_name,
                    model_sha256,
                    preprocessing_version
                )
            """)

    print("GuardianAI AI database initialized.")


# =========================================
# VALIDATE BINARY EMBEDDING
# =========================================

def validate_binary_embedding(binary_data):

    if not isinstance(
        binary_data,
        (bytes, bytearray, memoryview)
    ):

        raise TypeError(
            "Embedding must be binary data."
        )

    if len(binary_data) != EMBEDDING_BYTES:

        raise ValueError(
            "Invalid embedding size."
        )

    vector = np.frombuffer(
        binary_data,
        dtype=EMBEDDING_DTYPE
    ).copy()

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

    normalized = (
        vector / norm
    ).astype(EMBEDDING_DTYPE)

    return normalized.tobytes()


# =========================================
# SAVE NEURAL EMBEDDING
# =========================================

def save_embedding(
    asset_id,
    asset_sha256,
    binary_embedding
):

    binary_embedding = validate_binary_embedding(
        binary_embedding
    )

    with closing(
        get_ai_database_connection()
    ) as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            asset = connection.execute("""
                SELECT id, sha256
                FROM assets
                WHERE id = ?
            """, (asset_id,)).fetchone()

            if asset is None:

                raise ValueError(
                    "Registered asset not found."
                )

            if asset["sha256"] != asset_sha256:

                raise ValueError(
                    "Asset fingerprint mismatch."
                )

            connection.execute("""

                INSERT INTO ai_embeddings (

                    asset_id,

                    asset_sha256,

                    model_name,

                    model_sha256,

                    preprocessing_version,

                    embedding,

                    dimensions

                )

                VALUES (?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT (

                    asset_id,

                    model_name,

                    model_sha256,

                    preprocessing_version

                )

                DO UPDATE SET

                    asset_sha256 =
                        excluded.asset_sha256,

                    embedding =
                        excluded.embedding,

                    dimensions =
                        excluded.dimensions,

                    updated_at =
                        CURRENT_TIMESTAMP

            """, (

                asset_id,

                asset_sha256,

                MODEL_NAME,

                MODEL_SHA256,

                PREPROCESSING_VERSION,

                sqlite3.Binary(binary_embedding),

                EMBEDDING_DIMENSIONS

            ))

    return {

        "status": "success",

        "asset_id": asset_id,

        "model_name": MODEL_NAME,

        "embedding_dimensions":
            EMBEDDING_DIMENSIONS,

        "embedding_bytes":
            EMBEDDING_BYTES

    }


# =========================================
# GET EMBEDDING FOR ONE ASSET
# =========================================

def get_embedding(asset_id):

    with closing(
        get_ai_database_connection()
    ) as connection:

        row = connection.execute("""

            SELECT e.*

            FROM ai_embeddings AS e

            INNER JOIN assets AS a
                ON a.id = e.asset_id
                AND a.sha256 = e.asset_sha256

            WHERE e.asset_id = ?

                AND e.model_name = ?

                AND e.model_sha256 = ?

                AND e.preprocessing_version = ?

        """, (

            asset_id,

            MODEL_NAME,

            MODEL_SHA256,

            PREPROCESSING_VERSION

        )).fetchone()

        if row is None:

            return None

        result = dict(row)

        result["embedding"] = (
            validate_binary_embedding(
                result["embedding"]
            )
        )

        return result


# =========================================
# GET ALL VALID EMBEDDINGS
# =========================================

def get_all_embeddings():

    with closing(
        get_ai_database_connection()
    ) as connection:

        rows = connection.execute("""

            SELECT

                e.asset_id,

                e.asset_sha256,

                e.embedding,

                e.dimensions,

                e.model_name,

                e.model_sha256,

                e.preprocessing_version,

                a.original_filename,

                a.created_at AS registered_at

            FROM ai_embeddings AS e

            INNER JOIN assets AS a
                ON a.id = e.asset_id
                AND a.sha256 = e.asset_sha256

            WHERE e.model_name = ?

                AND e.model_sha256 = ?

                AND e.preprocessing_version = ?

            ORDER BY e.asset_id

        """, (

            MODEL_NAME,

            MODEL_SHA256,

            PREPROCESSING_VERSION

        )).fetchall()

        embeddings = []

        for row in rows:

            result = dict(row)

            result["embedding"] = (
                validate_binary_embedding(
                    result["embedding"]
                )
            )

            embeddings.append(result)

        return embeddings


# =========================================
# ASSETS WITHOUT NEURAL EMBEDDINGS
# =========================================

def get_unindexed_assets():

    with closing(
        get_ai_database_connection()
    ) as connection:

        rows = connection.execute("""

            SELECT a.*

            FROM assets AS a

            WHERE NOT EXISTS (

                SELECT 1

                FROM ai_embeddings AS e

                WHERE e.asset_id = a.id

                    AND e.asset_sha256 = a.sha256

                    AND e.model_name = ?

                    AND e.model_sha256 = ?

                    AND e.preprocessing_version = ?

            )

            ORDER BY a.id

        """, (

            MODEL_NAME,

            MODEL_SHA256,

            PREPROCESSING_VERSION

        )).fetchall()

        return [
            dict(row)
            for row in rows
        ]


# =========================================
# DATABASE STATISTICS
# =========================================

def get_ai_database_statistics():

    with closing(
        get_ai_database_connection()
    ) as connection:

        asset_count = connection.execute("""

            SELECT COUNT(*)
            FROM assets

        """).fetchone()[0]

        indexed = connection.execute("""

            SELECT

                COUNT(*) AS total,

                COALESCE(
                    SUM(length(e.embedding)),
                    0
                ) AS storage_bytes

            FROM ai_embeddings AS e

            INNER JOIN assets AS a
                ON a.id = e.asset_id
                AND a.sha256 = e.asset_sha256

            WHERE e.model_name = ?

                AND e.model_sha256 = ?

                AND e.preprocessing_version = ?

        """, (

            MODEL_NAME,

            MODEL_SHA256,

            PREPROCESSING_VERSION

        )).fetchone()

        indexed_count = indexed["total"]

        storage_bytes = indexed["storage_bytes"]

        coverage = (

            indexed_count / asset_count * 100

            if asset_count > 0

            else 0.0

        )

        return {

            "total_registered_assets":
                asset_count,

            "indexed_assets":
                indexed_count,

            "unindexed_assets":
                asset_count - indexed_count,

            "index_coverage_percent":
                round(coverage, 2),

            "embedding_storage_bytes":
                storage_bytes,

            "embedding_dimensions":
                EMBEDDING_DIMENSIONS,

            "model_name":
                MODEL_NAME,

            "preprocessing_version":
                PREPROCESSING_VERSION

        }
