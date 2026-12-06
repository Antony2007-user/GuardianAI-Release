
from .similarity import compare_digital_dna
from .feature_matching import compare_image_features


HASH_THRESHOLD = 85.0


def hybrid_compare(
    original_dna: dict,
    candidate_dna: dict,
    original_bytes: bytes,
    candidate_bytes: bytes
) -> dict:

    # Layer 1 and Layer 2:
    # Cryptographic and perceptual matching
    hash_result = compare_digital_dna(
        original_dna,
        candidate_dna
    )

    exact_match = hash_result["exact_match"]

    hash_match = (
        hash_result["combined_similarity"]
        >= HASH_THRESHOLD
    )

    feature_result = None

    # Exact file identification
    if exact_match:

        detected = True
        detection_method = "SHA256"
        classification = "EXACT_MATCH"

    else:

        # Layer 3:
        # Advanced geometric feature matching
        feature_result = compare_image_features(
            original_bytes,
            candidate_bytes
        )

        feature_match = feature_result["feature_match"]

        detected = hash_match or feature_match

        if hash_match and feature_match:

            detection_method = "HASH_AND_FEATURES"
            classification = "STRONG_VISUAL_MATCH"

        elif feature_match:

            detection_method = "SIFT_RANSAC"
            classification = "GEOMETRIC_MATCH"

        elif hash_match:

            detection_method = "PERCEPTUAL_HASH"
            classification = "POTENTIAL_VISUAL_MATCH"

        else:

            detection_method = "NONE"
            classification = "NO_MATCH"

    return {
        **hash_result,

        "classification": classification,
        "hash_match": hash_match,
        "feature_analysis": feature_result,
        "detected": detected,
        "detection_method": detection_method,

        "review_required": not exact_match
        and detected
    }
