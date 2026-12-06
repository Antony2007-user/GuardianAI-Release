
"""
GuardianAI - SSCD Neural Image Detection Engine.

Generates neural image embeddings using a locally
stored pretrained SSCD TorchScript model.
"""

import hashlib
import io
import warnings

from pathlib import Path

import torch
import torch.nn.functional as F

from PIL import Image, ImageOps
from torchvision import transforms


# =========================================
# MODEL CONFIGURATION
# =========================================

BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    BASE_DIR
    / "models"
    / "sscd_disc_mixup.torchscript.pt"
)

MODEL_NAME = "sscd_disc_mixup"

MODEL_SHA256 = (
    "9f26bd4c848cc19b73d2ae92eea6e04886"
    "f61a7b764ceb7a13aeee62e6a6db56"
)

EMBEDDING_DIMENSIONS = 512

IMAGE_SIZE = 320

MAX_FILE_SIZE = 15 * 1024 * 1024

MAX_IMAGE_PIXELS = 50_000_000

ALLOWED_FORMATS = {
    "JPEG",
    "PNG",
    "WEBP",
    "BMP",
    "TIFF"
}


# =========================================
# SSCD MODEL ENGINE
# =========================================

class SSCDModel:

    def __init__(self, device=None):

        if device is None:

            self.device = torch.device(
                "cuda"
                if torch.cuda.is_available()
                else "cpu"
            )

        else:

            self.device = torch.device(device)

        self.model = None

        self.transform = transforms.Compose([

            transforms.Resize(
                (IMAGE_SIZE, IMAGE_SIZE),
                antialias=True
            ),

            transforms.ToTensor(),

            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )

        ])


    # =====================================
    # MODEL INTEGRITY CHECK
    # =====================================

    def verify_model(self):

        if not MODEL_PATH.is_file():

            raise FileNotFoundError(
                f"SSCD model not found: {MODEL_PATH}"
            )

        sha256 = hashlib.sha256()

        with MODEL_PATH.open("rb") as model_file:

            for chunk in iter(
                lambda: model_file.read(1024 * 1024),
                b""
            ):

                sha256.update(chunk)

        actual_hash = sha256.hexdigest()

        if actual_hash.lower() != MODEL_SHA256.lower():

            raise RuntimeError(
                "SSCD model integrity check failed."
            )

        return actual_hash


    # =====================================
    # LOAD MODEL
    # =====================================

    def load_model(self):

        if self.model is not None:
            return

        self.verify_model()

        model = torch.jit.load(
            str(MODEL_PATH),
            map_location=self.device
        )

        model.eval()

        self.model = model


    # =====================================
    # PREPROCESS IMAGE
    # =====================================

    def preprocess_image(self, image_bytes):

        if not image_bytes:

            raise ValueError(
                "Image data is empty."
            )

        if len(image_bytes) > MAX_FILE_SIZE:

            raise ValueError(
                "Image exceeds 15 MiB."
            )

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            with Image.open(
                io.BytesIO(image_bytes)
            ) as image:

                if image.format not in ALLOWED_FORMATS:

                    raise ValueError(
                        "Unsupported image format."
                    )

                if (
                    image.width * image.height
                    > MAX_IMAGE_PIXELS
                ):

                    raise ValueError(
                        "Image resolution exceeds limit."
                    )

                image = ImageOps.exif_transpose(
                    image
                ).convert("RGB")

                tensor = self.transform(image)

        return tensor.unsqueeze(0).to(self.device)


    # =====================================
    # GENERATE NEURAL EMBEDDING
    # =====================================

    def generate_embedding(self, image_bytes):

        if self.model is None:
            self.load_model()

        image_tensor = self.preprocess_image(
            image_bytes
        )

        with torch.inference_mode():

            embedding = self.model(image_tensor)

            embedding = embedding.reshape(1, -1)

            if (
                embedding.shape[1]
                != EMBEDDING_DIMENSIONS
            ):

                raise RuntimeError(
                    "Unexpected embedding dimensions."
                )

            if not torch.isfinite(embedding).all():

                raise RuntimeError(
                    "Invalid embedding values."
                )

            if torch.linalg.vector_norm(
                embedding
            ).item() <= 1e-12:

                raise RuntimeError(
                    "Zero-length embedding."
                )

            embedding = F.normalize(
                embedding,
                p=2,
                dim=1
            )

        return (
            embedding
            .squeeze(0)
            .cpu()
            .numpy()
        )


    # =====================================
    # MODEL INFORMATION
    # =====================================

    def get_model_info(self):

        return {
            "model_name": MODEL_NAME,
            "model_loaded": self.model is not None,
            "device": str(self.device),
            "embedding_dimensions":
                EMBEDDING_DIMENSIONS,
            "image_size": IMAGE_SIZE,
            "cuda_available":
                torch.cuda.is_available(),
            "model_sha256": MODEL_SHA256
        }
