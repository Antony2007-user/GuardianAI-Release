
"""
GuardianAI - Digital Watermarking Engine.

Generates visible watermarks and embeds provenance
metadata without modifying the registered original.
"""

import io
import uuid
import hashlib
import logging

from datetime import datetime, timezone


from PIL import (
    Image,
    ImageDraw,
    ImageFont,
    ImageOps,
    PngImagePlugin
)

from fastapi import (
    APIRouter,
    HTTPException
)

from fastapi.responses import StreamingResponse

from .ai_indexer import (
    get_registered_asset,
    read_verified_asset
)


router = APIRouter(
    prefix="/api/watermark",
    tags=["Digital Watermarking"]
)

logger = logging.getLogger(__name__)

MAX_OUTPUT_SIDE = 2400

WATERMARK_VERSION = "1.0.0"


# =========================================
# FONT CONFIGURATION
# =========================================

def get_font(size):

    for font_name in (
        "arial.ttf",
        "DejaVuSans.ttf"
    ):

        try:
            return ImageFont.truetype(
                font_name,
                size
            )

        except OSError:
            continue

    try:
        return ImageFont.load_default(
            size=size
        )

    except TypeError:
        return ImageFont.load_default()


# =========================================
# WATERMARK GENERATION
# =========================================

def generate_watermark(image_bytes, asset_id):

    original_hash = hashlib.sha256(
        image_bytes
    ).hexdigest()

    watermark_id = uuid.uuid4().hex

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    with Image.open(
        io.BytesIO(image_bytes)
    ) as source:

        image = ImageOps.exif_transpose(
            source
        ).convert("RGBA")

    if image.width * image.height > 50_000_000:

        raise ValueError(
            "Image dimensions exceed safety limit."
        )

    image.thumbnail(
        (
            MAX_OUTPUT_SIDE,
            MAX_OUTPUT_SIDE
        ),
        Image.Resampling.LANCZOS
    )

    width, height = image.size

    if min(width, height) < 96:

        raise ValueError(
            "Image is too small for watermarking."
        )

    overlay = Image.new(
        "RGBA",
        image.size,
        (0, 0, 0, 0)
    )

    draw = ImageDraw.Draw(overlay)

    font_size = max(
        10,
        min(42, width // 32)
    )

    title = "GuardianAI"

    subtitle = (
        f"Asset {asset_id} | "
        f"{watermark_id[:12]}"
    )

    padding = max(
        4,
        font_size // 3
    )

    # Fit watermark text inside the image.

    while True:

        title_font = get_font(font_size)

        small_font = get_font(
            max(8, int(font_size * 0.65))
        )

        title_width = draw.textlength(
            title,
            font=title_font
        )

        subtitle_width = draw.textlength(
            subtitle,
            font=small_font
        )

        box_width = int(
            max(title_width, subtitle_width)
        ) + padding * 4

        box_height = (
            font_size
            + max(8, int(font_size * 0.65))
            + padding * 5
        )

        if (
            box_width <= width - padding * 2
            and box_height <= height - padding * 2
        ):
            break

        font_size -= 1

        if font_size < 8:
            raise ValueError(
                "Unable to fit watermark."
            )

    margin = padding

    x = width - box_width - margin

    y = height - box_height - margin

    # Visible semi-transparent watermark.

    draw.rounded_rectangle(
        (
            x,
            y,
            x + box_width,
            y + box_height
        ),
        radius=padding,
        fill=(0, 0, 0, 175)
    )

    draw.text(
        (x + padding * 2, y + padding),
        title,
        font=title_font,
        fill=(255, 255, 255, 235)
    )

    draw.text(
        (
            x + padding * 2,
            y + padding * 3 + font_size
        ),
        subtitle,
        font=small_font,
        fill=(200, 230, 255, 235)
    )

    protected_image = Image.alpha_composite(
        image,
        overlay
    )

    # Embed provenance metadata.
    # Original EXIF location and camera
    # metadata are not intentionally copied.

    protected_image.info.clear()

    metadata = PngImagePlugin.PngInfo()

    metadata.add_text(
        "Software",
        "GuardianAI"
    )

    metadata.add_text(
        "GuardianAI_Version",
        WATERMARK_VERSION
    )

    metadata.add_text(
        "GuardianAI_Asset_ID",
        str(asset_id)
    )

    metadata.add_text(
        "GuardianAI_Watermark_ID",
        watermark_id
    )

    metadata.add_text(
        "GuardianAI_Original_SHA256",
        original_hash
    )

    metadata.add_text(
        "GuardianAI_Created_UTC",
        created_at
    )

    metadata.add_text(
        "GuardianAI_Disclaimer",
        "Provenance metadata is not proof of "
        "ownership and may be removed."
    )

    output = io.BytesIO()

    protected_image.save(
        output,
        format="PNG",
        pnginfo=metadata,
        compress_level=6
    )

    output.seek(0)

    return {
        "image": output,
        "watermark_id": watermark_id,
        "original_sha256": original_hash,
        "width": width,
        "height": height
    }


# =========================================
# DOWNLOAD WATERMARKED ASSET
# =========================================

@router.post("/generate/{asset_id}")
def download_watermark(asset_id: int):

    try:

        asset = get_registered_asset(
            asset_id
        )

        original_bytes = read_verified_asset(
            asset
        )

        result = generate_watermark(
            original_bytes,
            asset_id
        )

    except LookupError as error:

        raise HTTPException(
            status_code=404,
            detail="Registered asset not found."
        ) from error

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception as error:

        logger.exception(
            "Watermark generation failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate protected image."
        ) from error

    filename = (
        f"GuardianAI_{asset_id}_"
        f"{result['watermark_id'][:12]}.png"
    )

    return StreamingResponse(

        result["image"],

        media_type="image/png",

        headers={

            "Content-Disposition":
                f'attachment; filename="{filename}"',

            "Cache-Control":
                "no-store",

            "X-GuardianAI-Watermark-ID":
                result["watermark_id"],

            "X-GuardianAI-Original-SHA256":
                result["original_sha256"]

        }
    )


# =========================================
# WATERMARK CONFIGURATION
# =========================================

@router.get("/info")
def watermark_info():

    return {

        "status": "success",

        "version": WATERMARK_VERSION,

        "visible_watermark": True,

        "embedded_provenance": True,

        "output_format": "PNG",

        "maximum_output_side":
            MAX_OUTPUT_SIDE,

        "original_modified": False,

        "invisible_watermark": False,

        "download_tracking": False,

        "disclaimer": (
            "Watermarks and metadata may be "
            "removed or modified. They do not "
            "prove ownership or identify downloaders."
        )

    }
