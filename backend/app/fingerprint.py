
import hashlib
import io
import imagehash

from PIL import Image, ImageOps


# Generate exact file fingerprint
def generate_sha256(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


# Generate perceptual image fingerprints
def generate_image_hashes(file_bytes: bytes) -> dict:

    with Image.open(io.BytesIO(file_bytes)) as image:

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        phash = str(imagehash.phash(image))
        dhash = str(imagehash.dhash(image))

        return {
            "phash": phash,
            "dhash": dhash,
            "width": image.width,
            "height": image.height
        }


# Generate complete Digital DNA
def generate_digital_dna(file_bytes: bytes) -> dict:

    sha256 = generate_sha256(file_bytes)

    image_hashes = generate_image_hashes(file_bytes)

    return {
        "sha256": sha256,
        "phash": image_hashes["phash"],
        "dhash": image_hashes["dhash"],
        "width": image_hashes["width"],
        "height": image_hashes["height"],
        "file_size": len(file_bytes)
    }
