
"""
GuardianAI - Persistent Local AI Worker.

Receives JSON requests through standard input
and returns JSON responses through standard output.
"""

import base64
import json
import sys
import traceback

from contextlib import redirect_stdout

from .sscd_model import SSCDModel
from .embeddings import embedding_to_bytes


MAX_FILE_SIZE = 15 * 1024 * 1024

MAX_ENCODED_SIZE = (
    (MAX_FILE_SIZE + 2) // 3
) * 4

ENGINE = None


# =========================================
# MODEL INITIALIZATION
# =========================================

def get_engine():

    global ENGINE

    if ENGINE is None:

        ENGINE = SSCDModel()

    return ENGINE


# =========================================
# REQUEST PROCESSING
# =========================================

def process_request(request):

    action = request.get("action")

    if action == "health":

        engine = get_engine()

        return {
            "status": "success",
            "service": "GuardianAI AI Worker",
            "model_info": engine.get_model_info()
        }

    if action == "load_model":

        engine = get_engine()

        engine.load_model()

        return {
            "status": "success",
            "message": "SSCD model loaded.",
            "model_info": engine.get_model_info()
        }

    if action == "generate_embedding":

        encoded_image = request.get("image")

        if not isinstance(encoded_image, str):

            raise ValueError(
                "Image data must be Base64 text."
            )

        if len(encoded_image) > MAX_ENCODED_SIZE:

            raise ValueError(
                "Image exceeds maximum file size."
            )

        image_bytes = base64.b64decode(
            encoded_image,
            validate=True
        )

        if not image_bytes:

            raise ValueError(
                "Image data is empty."
            )

        if len(image_bytes) > MAX_FILE_SIZE:

            raise ValueError(
                "Image exceeds 15 MiB."
            )

        engine = get_engine()

        embedding = engine.generate_embedding(
            image_bytes
        )

        binary_embedding = embedding_to_bytes(
            embedding
        )

        encoded_embedding = base64.b64encode(
            binary_embedding
        ).decode("ascii")

        return {
            "status": "success",
            "embedding": encoded_embedding,
            "embedding_dimensions": 512,
            "embedding_bytes": len(binary_embedding),
            "model_info": engine.get_model_info()
        }

    if action == "shutdown":

        return {
            "status": "success",
            "message": "AI worker shutting down."
        }

    raise ValueError(
        "Unsupported AI worker action."
    )


# =========================================
# WORKER LOOP
# =========================================

def main():

    protocol_output = sys.stdout

    for line in sys.stdin:

        request_id = None
        should_stop = False

        try:

            request = json.loads(line)

            if not isinstance(request, dict):

                raise ValueError(
                    "Invalid request structure."
                )

            request_id = request.get("request_id")

            with redirect_stdout(sys.stderr):

                response = process_request(
                    request
                )

            should_stop = (
                request.get("action") == "shutdown"
            )

        except Exception:

            traceback.print_exc(
                file=sys.stderr
            )

            response = {
                "status": "error",
                "message": "AI request failed."
            }

        response["request_id"] = request_id

        protocol_output.write(
            json.dumps(
                response,
                allow_nan=False
            ) + "\n"
        )

        protocol_output.flush()

        if should_stop:
            break


if __name__ == "__main__":

    main()
