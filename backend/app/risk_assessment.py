
"""
GuardianAI - Hybrid AI Risk Assessment Engine.

Evaluates cryptographic, perceptual, geometric
and supplementary neural matching evidence.
"""

import math


ASSESSMENT_VERSION = "2.0.0"


# =========================================
# MATCH CLASSIFICATION CONFIGURATION
# =========================================

CLASSIFICATION_LEVELS = {

    "EXACT_MATCH": {

        "strength": "CONFIRMED_FILE_MATCH",

        "explanation": (
            "The candidate and registered asset "
            "have identical SHA-256 fingerprints."
        ),

        "action": (
            "Verify the source and context "
            "of the matching file."
        )
    },

    "STRONG_VISUAL_MATCH": {

        "strength": "VERY_HIGH",

        "explanation": (
            "Perceptual and geometrically verified "
            "features indicate a potential visual copy."
        ),

        "action": (
            "Review both images and preserve "
            "relevant source information."
        )
    },

    "GEOMETRIC_MATCH": {

        "strength": "HIGH",

        "explanation": (
            "Geometrically consistent local features "
            "indicate a possible transformed copy."
        ),

        "action": (
            "Review the original and candidate "
            "images and verify their source."
        )
    },

    "POTENTIAL_VISUAL_MATCH": {

        "strength": "MODERATE",

        "explanation": (
            "Perceptual fingerprints indicate "
            "visual similarity requiring review."
        ),

        "action": (
            "Manually inspect the images "
            "before reaching a conclusion."
        )
    },

    "NO_MATCH": {

        "strength": "LOW",

        "explanation": (
            "The traditional detection engine "
            "did not identify sufficient "
            "matching evidence."
        ),

        "action": (
            "No immediate complaint is recommended. "
            "Review any supplementary evidence "
            "where appropriate."
        )
    }

}


# =========================================
# SAFE NUMERIC VALIDATION
# =========================================

def valid_number(value):

    if isinstance(value, bool):
        return False

    return (

        isinstance(value, (int, float))

        and math.isfinite(value)

    )


# =========================================
# EXTRACT TRADITIONAL EVIDENCE
# =========================================

def extract_traditional_evidence(comparison):

    evidence = []

    if comparison.get("exact_match"):

        evidence.append(
            "Identical SHA-256 fingerprints."
        )

    if comparison.get("hash_match"):

        score = comparison.get(
            "combined_similarity"
        )

        if valid_number(score):

            evidence.append(
                f"Combined perceptual hash "
                f"similarity: {score:.2f}%."
            )

        phash = comparison.get(
            "phash_similarity"
        )

        dhash = comparison.get(
            "dhash_similarity"
        )

        if valid_number(phash):

            evidence.append(
                f"pHash similarity: {phash:.2f}%."
            )

        if valid_number(dhash):

            evidence.append(
                f"dHash similarity: {dhash:.2f}%."
            )

    features = (

        comparison.get("feature_analysis")

        or {}

    )

    if features.get("feature_match"):

        verified = features.get(
            "verified_matches",
            0
        )

        evidence.append(
            f"{verified} geometrically "
            "verified feature matches."
        )

        ratio = features.get(
            "inlier_ratio"
        )

        if valid_number(ratio):

            evidence.append(
                f"RANSAC inlier ratio: "
                f"{ratio:.2f}%."
            )

        orientation = features.get(
            "orientation"
        )

        if orientation:

            evidence.append(
                f"Image orientation: {orientation}."
            )

    return evidence


# =========================================
# ASSESS NEURAL EVIDENCE
# =========================================

def assess_neural_evidence(comparison):

    neural = (

        comparison.get("neural_analysis")

        or {}

    )

    status = neural.get(
        "status",
        "NOT_AVAILABLE"
    )

    result = {

        "status": status,

        "model_name":
            neural.get("model_name"),

        "cosine_similarity": None,

        "similarity_score": None,

        "embedding_dimensions": None,

        "interpretation":
            "SUPPLEMENTARY_EVIDENCE_ONLY",

        "threshold_validated": False,

        "decision_override": False

    }

    if status != "AVAILABLE":

        result["message"] = neural.get(

            "message",

            "Neural evidence is unavailable."

        )

        return result

    cosine = neural.get(
        "cosine_similarity"
    )

    score = neural.get(
        "similarity_score"
    )

    if (

        not valid_number(cosine)

        or not -1.0 <= cosine <= 1.0

        or not valid_number(score)

        or not 0.0 <= score <= 100.0

    ):

        result["status"] = "INVALID_EVIDENCE"

        result["message"] = (
            "Invalid neural similarity values."
        )

        return result

    result.update({

        "cosine_similarity": cosine,

        "similarity_score": score,

        "embedding_dimensions":
            neural.get("embedding_dimensions"),

        "device":
            neural.get("device"),

        "message": (
            "Neural similarity is available as "
            "supplementary matching evidence. "
            "Decision thresholds are not yet validated."
        )

    })

    return result


# =========================================
# MAIN RISK ASSESSMENT
# =========================================

def assess_risk(comparison):

    classification = comparison.get(
        "classification",
        "NO_MATCH"
    )

    detected = bool(
        comparison.get("detected")
    )

    config = CLASSIFICATION_LEVELS.get(

        classification,

        {

            "strength": "UNKNOWN",

            "explanation": (
                "The detection classification "
                "requires manual review."
            ),

            "action": (
                "Review the detection results."
            )

        }

    )

    evidence = extract_traditional_evidence(
        comparison
    )

    neural_assessment = assess_neural_evidence(
        comparison
    )

    # Add neural evidence without changing
    # the traditional detection decision.

    if neural_assessment["status"] == "AVAILABLE":

        cosine = neural_assessment[
            "cosine_similarity"
        ]

        score = neural_assessment[
            "similarity_score"
        ]

        evidence.append(
            f"SSCD cosine similarity: {cosine:.6f}."
        )

        evidence.append(
            f"SSCD similarity score: {score:.2f}% "
            "(supplementary evidence only)."
        )

    return {

        "assessment_version":
            ASSESSMENT_VERSION,

        "match_strength":
            config["strength"],

        "potential_copy_detected":
            detected,

        "misuse_status":
            "NOT_ESTABLISHED",

        "explanation":
            config["explanation"],

        "evidence":
            evidence,

        "recommended_action":
            config["action"],

        "human_review_required":
            detected or classification not in
            CLASSIFICATION_LEVELS,

        "automatic_complaint_allowed":
            False,

        "neural_assessment":
            neural_assessment,

        "decision_source":
            "TRADITIONAL_HYBRID_ENGINE",

        "neural_decision_override":
            False

    }
