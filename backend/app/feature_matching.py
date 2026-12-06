
import cv2
import numpy as np
import io

from PIL import Image, ImageOps


MAX_IMAGE_SIDE = 1600
MAX_FEATURES = 2000


# Prepare an image for feature detection
def prepare_image(file_bytes: bytes):

    with Image.open(io.BytesIO(file_bytes)) as image:

        if image.width * image.height > 50_000_000:
            raise ValueError("Image dimensions too large")

        image = ImageOps.exif_transpose(image)
        image = image.convert("L")

        image.thumbnail((
            MAX_IMAGE_SIDE,
            MAX_IMAGE_SIDE
        ))

        return np.array(image)


# Compare local image features
def match_features(original, candidate):

    sift = cv2.SIFT_create(
        nfeatures=MAX_FEATURES
    )

    kp1, des1 = sift.detectAndCompute(
        original, None
    )

    kp2, des2 = sift.detectAndCompute(
        candidate, None
    )

    result = {
        "original_keypoints": len(kp1),
        "candidate_keypoints": len(kp2),
        "good_matches": 0,
        "verified_matches": 0,
        "inlier_ratio": 0.0,
        "feature_match": False
    }

    if des1 is None or des2 is None:
        return result

    if len(des1) < 2 or len(des2) < 2:
        return result

    matcher = cv2.BFMatcher(cv2.NORM_L2)

    matches = matcher.knnMatch(
        des1, des2, k=2
    )

    good_matches = []

    for pair in matches:

        if len(pair) != 2:
            continue

        m, n = pair

        if m.distance < 0.75 * n.distance:
            good_matches.append(m)

    result["good_matches"] = len(good_matches)

    if len(good_matches) < 10:
        return result

    source_points = np.float32([
        kp1[m.queryIdx].pt
        for m in good_matches
    ]).reshape(-1, 1, 2)

    target_points = np.float32([
        kp2[m.trainIdx].pt
        for m in good_matches
    ]).reshape(-1, 1, 2)

    # Geometric verification
    try:
        matrix, mask = cv2.findHomography(
            source_points,
            target_points,
            cv2.RANSAC,
            5.0
        )
    except cv2.error:
        return result

    if matrix is None or mask is None:
        return result

    if not np.isfinite(matrix).all():
        return result

    verified_matches = int(mask.sum())

    inlier_ratio = (
        verified_matches / len(good_matches)
    )

    result["verified_matches"] = verified_matches

    result["inlier_ratio"] = round(
        inlier_ratio * 100, 2
    )

    result["feature_match"] = (
        verified_matches >= 15
        and inlier_ratio >= 0.50
    )

    return result


# Compare normal and mirrored images
def compare_image_features(
    original_bytes: bytes,
    candidate_bytes: bytes
):

    original = prepare_image(original_bytes)

    candidate = prepare_image(candidate_bytes)

    normal_result = match_features(
        original,
        candidate
    )

    normal_result["orientation"] = "NORMAL"

    mirrored_result = match_features(
        original,
        cv2.flip(candidate, 1)
    )

    mirrored_result["orientation"] = "MIRRORED"

    best_result = max(
        [normal_result, mirrored_result],
        key=lambda result: (
            result["feature_match"],
            result["verified_matches"],
            result["inlier_ratio"]
        )
    )

    return best_result
