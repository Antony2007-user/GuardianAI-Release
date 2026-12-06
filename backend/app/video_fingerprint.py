
"""
GuardianAI - Video Fingerprinting Engine.

Uses SHA-256, perceptual hashing, difference hashing
and temporal frame sampling for video comparison.
"""

import hashlib
import math

from pathlib import Path

import cv2
import numpy as np
import imagehash

from PIL import Image


MAX_VIDEO_SIZE = 50 * 1024 * 1024

MAX_DURATION = 300

MAX_SAMPLE_FRAMES = 16

MAX_FRAME_PIXELS = 8_500_000

FRAME_MATCH_THRESHOLD = 85.0

ALGORITHM_VERSION = "1.0.0"

ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".webm"
}


# =========================================
# CRYPTOGRAPHIC FINGERPRINT
# =========================================

def generate_video_sha256(video_path):

    digest = hashlib.sha256()

    with open(video_path, "rb") as stream:

        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b""
        ):

            digest.update(chunk)

    return digest.hexdigest()


# =========================================
# FRAME FINGERPRINT
# =========================================

def generate_frame_fingerprint(frame):

    if frame is None or frame.size == 0:

        raise ValueError("Invalid video frame.")

    height, width = frame.shape[:2]

    if width * height > MAX_FRAME_PIXELS:

        raise ValueError(
            "Video frame exceeds resolution limit."
        )

    scale = min(
        1.0,
        640 / max(width, height)
    )

    if scale < 1:

        frame = cv2.resize(
            frame,
            (
                max(1, int(width * scale)),
                max(1, int(height * scale))
            ),
            interpolation=cv2.INTER_AREA
        )

    rgb = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    image = Image.fromarray(rgb)

    phash = imagehash.phash(
        image,
        hash_size=8
    )

    dhash = imagehash.dhash(
        image,
        hash_size=8
    )

    return {
        "phash": str(phash),
        "dhash": str(dhash)
    }


# =========================================
# VIDEO DIGITAL DNA
# =========================================

def generate_video_fingerprint(video_path):

    video_path = Path(video_path)

    if not video_path.is_file():

        raise ValueError(
            "Video file does not exist."
        )

    file_size = video_path.stat().st_size

    if file_size <= 0:

        raise ValueError("Empty video file.")

    if file_size > MAX_VIDEO_SIZE:

        raise ValueError(
            "Video exceeds 50 MiB."
        )

    if (
        video_path.suffix.lower()
        not in ALLOWED_VIDEO_EXTENSIONS
    ):

        raise ValueError(
            "Unsupported video format."
        )

    capture = cv2.VideoCapture(
        str(video_path)
    )

    try:

        if not capture.isOpened():

            raise ValueError(
                "Unable to decode video."
            )

        fps = float(
            capture.get(cv2.CAP_PROP_FPS)
        )

        frame_count_value = float(
            capture.get(cv2.CAP_PROP_FRAME_COUNT)
        )

        width_value = float(
            capture.get(cv2.CAP_PROP_FRAME_WIDTH)
        )

        height_value = float(
            capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        )

        values = [
            fps,
            frame_count_value,
            width_value,
            height_value
        ]

        if any(
            not math.isfinite(v) or v <= 0
            for v in values
        ):

            raise ValueError(
                "Invalid or unavailable video metadata."
            )

        if fps > 240:

            raise ValueError(
                "Unsupported video frame rate."
            )

        frame_count = int(frame_count_value)

        width = int(width_value)

        height = int(height_value)

        if min(frame_count, width, height) < 1:

            raise ValueError(
                "Invalid video dimensions."
            )

        if width * height > MAX_FRAME_PIXELS:

            raise ValueError(
                "Video resolution exceeds safety limit."
            )

        duration = frame_count / fps

        if duration > MAX_DURATION:

            raise ValueError(
                "Video duration exceeds five minutes."
            )

        sample_count = min(
            MAX_SAMPLE_FRAMES,
            frame_count
        )

        sample_positions = np.unique(
            np.linspace(
                0,
                frame_count - 1,
                sample_count,
                dtype=int
            )
        )

        sampled_frames = []

        for position in sample_positions:

            capture.set(
                cv2.CAP_PROP_POS_FRAMES,
                int(position)
            )

            success, frame = capture.read()

            if not success:

                continue

            fingerprint = generate_frame_fingerprint(
                frame
            )

            fingerprint["frame_number"] = int(
                position
            )

            fingerprint["timestamp_seconds"] = round(
                int(position) / fps,
                3
            )

            sampled_frames.append(
                fingerprint
            )

        required_frames = max(
            1,
            math.ceil(len(sample_positions) * 0.75)
        )

        if len(sampled_frames) < required_frames:

            raise ValueError(
                "Insufficient decodable video frames."
            )

    finally:

        capture.release()

    return {

        "algorithm_version": ALGORITHM_VERSION,

        "sha256": generate_video_sha256(
            video_path
        ),

        "filename": video_path.name,

        "file_size": file_size,

        "width": width,

        "height": height,

        "fps": round(fps, 3),

        "duration_seconds": round(
            duration,
            3
        ),

        "frame_count": frame_count,

        "sampled_frame_count": len(
            sampled_frames
        ),

        "frames": sampled_frames

    }


# =========================================
# HASH SIMILARITY
# =========================================

def calculate_hash_similarity(hash_a, hash_b):

    if len(hash_a) != 16 or len(hash_b) != 16:

        raise ValueError(
            "Expected 64-bit image hashes."
        )

    value_a = int(hash_a, 16)

    value_b = int(hash_b, 16)

    distance = (
        value_a ^ value_b
    ).bit_count()

    similarity = (
        1 - distance / 64
    ) * 100

    return round(
        similarity,
        2
    )


# =========================================
# FRAME COMPARISON
# =========================================

def compare_frames(frame_a, frame_b):

    phash_similarity = calculate_hash_similarity(

        frame_a["phash"],

        frame_b["phash"]

    )

    dhash_similarity = calculate_hash_similarity(

        frame_a["dhash"],

        frame_b["dhash"]

    )

    combined = (

        0.6 * phash_similarity

        + 0.4 * dhash_similarity

    )

    return round(
        combined,
        2
    )


# =========================================
# VIDEO COMPARISON
# =========================================

def compare_video_fingerprints(
    original,
    candidate
):

    original_frames = original["frames"]

    candidate_frames = candidate["frames"]

    if not original_frames or not candidate_frames:

        raise ValueError(
            "Video fingerprints contain no frames."
        )

    if original["sha256"] == candidate["sha256"]:

        return {

            "classification": "EXACT_VIDEO_MATCH",

            "exact_match": True,

            "similarity_score": 100.0,

            "frame_coverage": 100.0,

            "detected": True,

            "detection_method": "SHA256",

            "review_required": True

        }

    scores = []

    sample_count = min(
        len(original_frames),
        len(candidate_frames)
    )

    original_indices = np.linspace(

        0,

        len(original_frames) - 1,

        sample_count,

        dtype=int

    )

    candidate_indices = np.linspace(

        0,

        len(candidate_frames) - 1,

        sample_count,

        dtype=int

    )

    for original_index, candidate_index in zip(

        original_indices,

        candidate_indices

    ):

        score = compare_frames(

            original_frames[int(original_index)],

            candidate_frames[int(candidate_index)]

        )

        scores.append(score)

    average_similarity = round(

        sum(scores) / len(scores),

        2

    )

    matching_frames = sum(

        score >= FRAME_MATCH_THRESHOLD

        for score in scores

    )

    frame_coverage = round(

        matching_frames / len(scores) * 100,

        2

    )

    original_duration = original[
        "duration_seconds"
    ]

    candidate_duration = candidate[
        "duration_seconds"
    ]

    duration_ratio = (

        min(
            original_duration,
            candidate_duration
        )

        / max(
            original_duration,
            candidate_duration
        )

    ) if max(
        original_duration,
        candidate_duration
    ) > 0 else 0

    if (

        sample_count >= 4

        and average_similarity >= 90

        and frame_coverage >= 80

        and duration_ratio >= 0.85

    ):

        classification = (
            "POTENTIAL_VIDEO_COPY"
        )

        detected = True

    elif (

        average_similarity >= 75

        and frame_coverage >= 40

    ):

        classification = (
            "POSSIBLE_VISUAL_SIMILARITY"
        )

        detected = False

    else:

        classification = "NO_VIDEO_MATCH"

        detected = False

    return {

        "classification": classification,

        "exact_match": False,

        "similarity_score": average_similarity,

        "frame_coverage": frame_coverage,

        "compared_frames": sample_count,

        "matching_frames": matching_frames,

        "duration_similarity": round(
            duration_ratio * 100,
            2
        ),

        "frame_scores": scores,

        "detected": detected,

        "detection_method":
            "TEMPORAL_PHASH_DHASH",

        "review_required":
            classification != "NO_VIDEO_MATCH",

        "thresholds_validated": False,

        "disclaimer": (

            "Experimental sampled-frame similarity. "

            "Scores are not probabilities of copying. "

            "Similarity does not establish ownership "

            "or unauthorized use."

        )

    }
