
"""
GuardianAI - AI Backend Communication Bridge.

Connects the main backend to the separate
Python AI environment without additional
network services or dependencies.
"""

import atexit
import base64
import json
import queue
import subprocess
import threading
import uuid

from pathlib import Path


# =========================================
# CONFIGURATION
# =========================================

BASE_DIR = Path(__file__).resolve().parents[2]

AI_PYTHON = (
    BASE_DIR
    / ".venv-ai"
    / "Scripts"
    / "python.exe"
)

MAX_FILE_SIZE = 15 * 1024 * 1024

EXPECTED_EMBEDDING_BYTES = 2048

REQUEST_TIMEOUT = 120


# =========================================
# AI CLIENT
# =========================================

class AIClient:

    def __init__(self):

        self.process = None

        self.lock = threading.RLock()

        self.responses = None


    # =====================================
    # READ WORKER RESPONSES
    # =====================================

    @staticmethod
    def _read_responses(stream, responses):

        try:

            for line in stream:

                responses.put(line)

        finally:

            responses.put(None)


    # =====================================
    # START AI WORKER
    # =====================================

    def start(self):

        with self.lock:

            if (
                self.process is not None
                and self.process.poll() is None
            ):

                return

            self.stop()

            if not AI_PYTHON.is_file():

                raise FileNotFoundError(
                    f"AI Python not found: {AI_PYTHON}"
                )

            self.responses = queue.Queue()

            self.process = subprocess.Popen(

                [
                    str(AI_PYTHON),
                    "-u",
                    "-m",
                    "ai_engine.worker"
                ],

                cwd=str(BASE_DIR),

                stdin=subprocess.PIPE,

                stdout=subprocess.PIPE,

                stderr=None,

                text=True,

                encoding="utf-8",

                bufsize=1

            )

            reader = threading.Thread(

                target=self._read_responses,

                args=(
                    self.process.stdout,
                    self.responses
                ),

                daemon=True

            )

            reader.start()


    # =====================================
    # SEND REQUEST
    # =====================================

    def request(self, action, **payload):

        with self.lock:

            self.start()

            request_id = uuid.uuid4().hex

            request_data = {

                "request_id": request_id,

                "action": action,

                **payload

            }

            try:

                message = json.dumps(
                    request_data,
                    allow_nan=False
                )

                self.process.stdin.write(
                    message + "\n"
                )

                self.process.stdin.flush()

                raw_response = self.responses.get(
                    timeout=REQUEST_TIMEOUT
                )

                if raw_response is None:

                    raise RuntimeError(
                        "AI worker stopped unexpectedly."
                    )

                response = json.loads(
                    raw_response
                )

                if response.get(
                    "request_id"
                ) != request_id:

                    raise RuntimeError(
                        "AI response ID mismatch."
                    )

            except queue.Empty as error:

                self.stop()

                raise TimeoutError(
                    "AI worker response timed out."
                ) from error

            except Exception:

                self.stop()

                raise

            if response.get("status") != "success":

                raise RuntimeError(
                    response.get(
                        "message",
                        "AI request failed."
                    )
                )

            return response


    # =====================================
    # HEALTH CHECK
    # =====================================

    def health(self):

        return self.request("health")


    # =====================================
    # LOAD MODEL
    # =====================================

    def load_model(self):

        return self.request("load_model")


    # =====================================
    # GENERATE EMBEDDING
    # =====================================

    def generate_embedding(self, image_bytes):

        if not image_bytes:

            raise ValueError(
                "Image data is empty."
            )

        if len(image_bytes) > MAX_FILE_SIZE:

            raise ValueError(
                "Image exceeds 15 MiB."
            )

        encoded_image = base64.b64encode(
            image_bytes
        ).decode("ascii")

        response = self.request(

            "generate_embedding",

            image=encoded_image

        )

        embedding = base64.b64decode(

            response["embedding"],

            validate=True

        )

        if len(embedding) != EXPECTED_EMBEDDING_BYTES:

            raise RuntimeError(
                "Invalid embedding size."
            )

        return {

            "embedding": embedding,

            "embedding_dimensions": 512,

            "embedding_bytes": len(embedding),

            "model_info": response["model_info"]

        }


    # =====================================
    # STOP AI WORKER
    # =====================================

    def stop(self):

        with self.lock:

            process = self.process

            self.process = None

            self.responses = None

            if process is None:

                return

            try:

                if process.poll() is None:

                    process.stdin.close()

                    try:

                        process.wait(timeout=3)

                    except subprocess.TimeoutExpired:

                        process.terminate()

                        try:

                            process.wait(timeout=3)

                        except subprocess.TimeoutExpired:

                            process.kill()

                            process.wait()

            finally:

                if (
                    process.stdin
                    and not process.stdin.closed
                ):

                    process.stdin.close()

                if process.stdout:

                    process.stdout.close()


# =========================================
# SHARED AI CLIENT
# =========================================

ai_client = AIClient()

atexit.register(ai_client.stop)
