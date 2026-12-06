
"""
GuardianAI - Comprehensive Hybrid Detection Benchmark.

Evaluates positive and negative images through the
running GuardianAI detection API.
"""

import argparse
import csv
import json
import mimetypes
import statistics
import time

from datetime import datetime, timezone
from pathlib import Path

import httpx


ROOT = Path(__file__).resolve().parents[1]

POSITIVE_DIR = ROOT / "tests" / "test_images"

NEGATIVE_DIR = ROOT / "tests" / "negative_images"

REPORT_DIR = ROOT / "tests" / "reports"

API = "http://127.0.0.1:8000"

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".tiff",
    ".tif"
}


def get_images(directory):

    if not directory.is_dir():

        raise RuntimeError(
            f"Dataset directory missing: {directory}"
        )

    return sorted(

        path for path in directory.iterdir()

        if path.is_file()

        and path.suffix.lower()
        in ALLOWED_EXTENSIONS

    )


def safe_percentage(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator / denominator * 100,
        2
    )


def benchmark_image(
    client,
    path,
    expected,
    asset_id
):

    start = time.perf_counter()

    with path.open("rb") as stream:

        response = client.post(

            f"{API}/api/detection/compare",

            files={

                "file": (

                    path.name,

                    stream,

                    mimetypes.guess_type(
                        path.name
                    )[0] or "application/octet-stream"

                )

            }

        )

    elapsed = round(
        time.perf_counter() - start,
        4
    )

    response.raise_for_status()

    data = response.json()

    if data.get("status") != "success":

        raise RuntimeError(
            "Detection API did not return success."
        )

    results = data.get("results", [])

    match = next(

        (
            item for item in results

            if item.get("asset_id") == asset_id
        ),

        None

    )

    if match is None:

        raise RuntimeError(
            f"Asset {asset_id} was not compared."
        )

    detected = match.get("detected")

    if not isinstance(detected, bool):

        raise RuntimeError(
            "Invalid detection result."
        )

    if expected and detected:
        outcome = "TP"

    elif not expected and not detected:
        outcome = "TN"

    elif not expected and detected:
        outcome = "FP"

    else:
        outcome = "FN"

    features = match.get(
        "feature_analysis"
    ) or {}

    neural = match.get(
        "neural_analysis"
    ) or {}

    risk = match.get(
        "risk_assessment"
    ) or {}

    return {

        "filename": path.name,

        "asset_id": asset_id,

        "expected_match": expected,

        "detected": detected,

        "outcome": outcome,

        "classification":
            match.get("classification"),

        "detection_method":
            match.get("detection_method"),

        "exact_match":
            match.get("exact_match"),

        "phash_similarity":
            match.get("phash_similarity"),

        "dhash_similarity":
            match.get("dhash_similarity"),

        "combined_similarity":
            match.get("combined_similarity"),

        "verified_features":
            features.get("verified_matches"),

        "inlier_ratio":
            features.get("inlier_ratio"),

        "orientation":
            features.get("orientation"),

        "neural_status":
            neural.get("status"),

        "neural_similarity":
            neural.get("similarity_score"),

        "cosine_similarity":
            neural.get("cosine_similarity"),

        "risk_strength":
            risk.get("match_strength"),

        "processing_time_seconds":
            elapsed,

        "error": ""

    }


def print_result(result):

    print("-" * 70)

    print("File:", result["filename"])

    print(
        "Expected:",
        "MATCH" if result["expected_match"]
        else "NO MATCH"
    )

    print(
        "Classification:",
        result["classification"]
    )

    print(
        "pHash:",
        result["phash_similarity"]
    )

    print(
        "dHash:",
        result["dhash_similarity"]
    )

    print(
        "Combined:",
        result["combined_similarity"]
    )

    print(
        "Verified features:",
        result["verified_features"]
    )

    print(
        "SSCD:",
        result["neural_similarity"]
    )

    print(
        "Neural status:",
        result["neural_status"]
    )

    print(
        "Detection method:",
        result["detection_method"]
    )

    print(
        "Outcome:",
        result["outcome"]
    )

    print(
        "Time:",
        result["processing_time_seconds"],
        "seconds"
    )


def run_benchmark(asset_id):

    positives = get_images(POSITIVE_DIR)

    negatives = get_images(NEGATIVE_DIR)

    if len(positives) != 12:

        raise RuntimeError(
            f"Expected 12 positive images, found {len(positives)}."
        )

    if not negatives:

        raise RuntimeError(
            "No negative test images found."
        )

    cases = (

        [(path, True) for path in positives]

        +

        [(path, False) for path in negatives]

    )

    print("=" * 70)

    print("GUARDIANAI - FULL HYBRID AI BENCHMARK")

    print("=" * 70)

    print("Target asset:", asset_id)

    print("Positive cases:", len(positives))

    print("Negative cases:", len(negatives))

    print("Total cases:", len(cases))

    print(
        "Started UTC:",
        datetime.now(timezone.utc).isoformat()
    )

    results = []

    with httpx.Client(
        timeout=180.0
    ) as client:

        health = client.get(
            f"{API}/health"
        )

        health.raise_for_status()

        config = client.get(
            f"{API}/api/assets/indexing-status"
        )

        config.raise_for_status()

        if not config.json().get(
            "neural_execution_enabled"
        ):

            raise RuntimeError(
                "Neural execution is disabled."
            )

        for path, expected in cases:

            try:

                result = benchmark_image(

                    client,

                    path,

                    expected,

                    asset_id

                )

                results.append(result)

                print_result(result)

            except Exception as error:

                results.append({

                    "filename": path.name,

                    "asset_id": asset_id,

                    "expected_match": expected,

                    "outcome": "ERROR",

                    "error": str(error)

                })

                print(
                    "ERROR:",
                    path.name,
                    str(error)
                )

    tp = sum(
        r["outcome"] == "TP"
        for r in results
    )

    tn = sum(
        r["outcome"] == "TN"
        for r in results
    )

    fp = sum(
        r["outcome"] == "FP"
        for r in results
    )

    fn = sum(
        r["outcome"] == "FN"
        for r in results
    )

    errors = sum(
        r["outcome"] == "ERROR"
        for r in results
    )

    completed = tp + tn + fp + fn

    neural_available = sum(

        r.get("neural_status") == "AVAILABLE"

        for r in results

    )

    timings = [

        r["processing_time_seconds"]

        for r in results

        if "processing_time_seconds" in r

    ]

    summary = {

        "asset_id": asset_id,

        "positive_cases": len(positives),

        "negative_cases": len(negatives),

        "total_cases": len(cases),

        "completed_cases": completed,

        "errors": errors,

        "true_positives": tp,

        "true_negatives": tn,

        "false_positives": fp,

        "false_negatives": fn,

        "accuracy_percent":
            safe_percentage(tp + tn, completed),

        "precision_percent":
            safe_percentage(tp, tp + fp),

        "recall_percent":
            safe_percentage(tp, tp + fn),

        "specificity_percent":
            safe_percentage(tn, tn + fp),

        "f1_percent":
            safe_percentage(
                2 * tp,
                2 * tp + fp + fn
            ),

        "neural_evidence_available":
            neural_available,

        "average_processing_seconds":

            round(statistics.mean(timings), 4)

            if timings else None,

        "benchmark_complete":
            errors == 0,

        "all_neural_comparisons_available":
            neural_available == len(cases),

        "decision_policy":
            "Traditional hybrid detection; SSCD supplementary",

        "disclaimer":
            "Small controlled dataset; not general detection accuracy.",

        "completed_at_utc":
            datetime.now(timezone.utc).isoformat()

    }

    REPORT_DIR.mkdir(

        parents=True,

        exist_ok=True

    )

    csv_path = (
        REPORT_DIR / "full_hybrid_benchmark.csv"
    )

    json_path = (
        REPORT_DIR / "full_hybrid_summary.json"
    )

    fieldnames = list(

        dict.fromkeys(

            key

            for result in results

            for key in result

        )

    )

    with csv_path.open(

        "w",

        newline="",

        encoding="utf-8"

    ) as stream:

        writer = csv.DictWriter(

            stream,

            fieldnames=fieldnames

        )

        writer.writeheader()

        writer.writerows(results)

    json_path.write_text(

        json.dumps(
            summary,
            indent=4,
            allow_nan=False
        ),

        encoding="utf-8"

    )

    print("=" * 70)

    print("FINAL BENCHMARK RESULTS")

    print("=" * 70)

    print(
        json.dumps(summary, indent=4)
    )

    print("CSV report:", csv_path)

    print("JSON summary:", json_path)

    print("=" * 70)


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--asset-id",

        type=int,

        required=True

    )

    args = parser.parse_args()

    run_benchmark(args.asset_id)
