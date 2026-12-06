
"""
GuardianAI - Comprehensive Image Test Dataset Generator.

Generates transformed copies from a selected registered
asset without modifying the stored original.
"""

import argparse
import hashlib
import io
import sys

from pathlib import Path

from PIL import (
    Image,
    ImageOps,
    ImageEnhance,
    ImageFilter,
    ImageDraw
)


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from backend.app.database import (
    get_database_connection,
    ORIGINALS_DIR
)


OUTPUT_DIR = ROOT / "tests" / "test_images"


def get_original(asset_id):

    connection = get_database_connection()

    try:

        asset = connection.execute(
            """
            SELECT *
            FROM assets
            WHERE id = ?
            """,
            (asset_id,)
        ).fetchone()

    finally:

        connection.close()

    if asset is None:

        raise RuntimeError(
            f"Asset {asset_id} does not exist."
        )

    root = ORIGINALS_DIR.resolve()

    path = root / asset["stored_filename"]

    if (
        path.is_symlink()
        or path.resolve().parent != root
        or not path.is_file()
    ):

        raise RuntimeError(
            "Invalid original image path."
        )

    original_bytes = path.read_bytes()

    digest = hashlib.sha256(
        original_bytes
    ).hexdigest()

    if digest != asset["sha256"]:

        raise RuntimeError(
            "Original image integrity verification failed."
        )

    return original_bytes, asset


def save_image(image, filename, quality=95):

    path = OUTPUT_DIR / filename

    image.convert("RGB").save(
        path,
        format="JPEG",
        quality=quality
    )

    print(
        f"Created: {filename} "
        f"({path.stat().st_size:,} bytes)"
    )


def generate_dataset(asset_id):

    original_bytes, asset = get_original(
        asset_id
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with Image.open(
        io.BytesIO(original_bytes)
    ) as source:

        original_format = source.format

        image = ImageOps.exif_transpose(
            source
        ).convert("RGB")

    width, height = image.size

    print("=" * 60)
    print("GUARDIANAI - TEST DATASET GENERATION")
    print("=" * 60)

    print("Asset ID:", asset_id)

    print(
        "Original:",
        asset["original_filename"]
    )

    print("Resolution:", width, "x", height)

    print("Original integrity: VERIFIED")

    # 1. Exact byte-for-byte copy

    extensions = {
        "JPEG": ".jpg",
        "PNG": ".png",
        "WEBP": ".webp",
        "BMP": ".bmp",
        "TIFF": ".tiff"
    }

    extension = extensions.get(
        original_format
    )

    if extension is None:

        raise RuntimeError(
            "Unsupported original image format."
        )

    exact_path = OUTPUT_DIR / (
        "01_exact_copy" + extension
    )

    exact_path.write_bytes(original_bytes)

    print("Created:", exact_path.name)

    # 2. Resized image

    resized = image.resize(
        (
            max(1, width // 2),
            max(1, height // 2)
        ),
        Image.Resampling.LANCZOS
    )

    save_image(
        resized,
        "02_resized.jpg"
    )

    # 3. Heavy JPEG compression

    save_image(
        image,
        "03_compressed.jpg",
        quality=25
    )

    # 4. Brightness modification

    bright = ImageEnhance.Brightness(
        image
    ).enhance(1.4)

    save_image(
        bright,
        "04_brightness.jpg"
    )

    # 5. Grayscale conversion

    grayscale = ImageOps.grayscale(
        image
    )

    save_image(
        grayscale,
        "05_grayscale.jpg"
    )

    # 6. Text watermark

    watermarked = image.copy()

    draw = ImageDraw.Draw(
        watermarked
    )

    draw.rectangle(
        (
            int(width * 0.55),
            int(height * 0.85),
            width - 1,
            height - 1
        ),
        fill="black"
    )

    draw.text(
        (
            int(width * 0.58),
            int(height * 0.90)
        ),
        "GUARDIANAI TEST",
        fill="white"
    )

    save_image(
        watermarked,
        "06_watermarked.jpg"
    )

    # 7. Crop 15% from each edge

    cropped = image.crop(
        (
            int(width * 0.15),
            int(height * 0.15),
            int(width * 0.85),
            int(height * 0.85)
        )
    )

    save_image(
        cropped,
        "07_cropped.jpg"
    )

    # 8. Rotate 25 degrees

    rotated = image.rotate(
        25,
        resample=Image.Resampling.BICUBIC,
        expand=True,
        fillcolor="black"
    )

    save_image(
        rotated,
        "08_rotated.jpg"
    )

    # 9. Horizontal mirror

    mirrored = ImageOps.mirror(
        image
    )

    save_image(
        mirrored,
        "09_mirrored.jpg"
    )

    # 10. Gaussian blur

    blurred = image.filter(
        ImageFilter.GaussianBlur(
            radius=4
        )
    )

    save_image(
        blurred,
        "10_blurred.jpg"
    )

    # 11. Contrast modification

    contrast = ImageEnhance.Contrast(
        image
    ).enhance(1.6)

    save_image(
        contrast,
        "11_contrast.jpg"
    )

    # 12. Combined modifications

    combined = cropped.resize(
        (640, 360),
        Image.Resampling.LANCZOS
    )

    combined = ImageEnhance.Brightness(
        combined
    ).enhance(0.8)

    combined = ImageOps.mirror(
        combined
    )

    save_image(
        combined,
        "12_combined.jpg",
        quality=35
    )

    print("=" * 60)

    print("Generated test cases: 12")

    print("Original image modified: NO")

    print("Dataset directory:", OUTPUT_DIR)

    print("=" * 60)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="GuardianAI Test Dataset Generator"
    )

    parser.add_argument(
        "--asset-id",
        type=int,
        required=True
    )

    arguments = parser.parse_args()

    generate_dataset(
        arguments.asset_id
    )
