
import csv
import time
import httpx

from pathlib import Path


# Project directory
BASE_DIR = Path(__file__).resolve().parents[1]

# Define folder paths
NEGATIVE_DIR = BASE_DIR / "tests" / "negative_images"
REPORT_DIR = BASE_DIR / "tests" / "reports"

# Automatically create required folders
NEGATIVE_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Report location
REPORT_PATH = REPORT_DIR / "negative_test_results.csv"

# GuardianAI detection API
API_URL = (
    "http://127.0.0.1:8000"
    "/api/detection/compare"
)

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png",
    ".webp", ".bmp", ".tiff"
}

results = []

# Retrieve unrelated test images
image_files = sorted(
    file for file in NEGATIVE_DIR.iterdir()
    if file.is_file()
    and file.suffix.lower() in ALLOWED_EXTENSIONS
)

if not image_files:
    print("No negative test images found.")
    print(f"Add unrelated images to: {NEGATIVE_DIR}")
    raise SystemExit(0)


print("=" * 70)
print("GUARDIANAI - FALSE POSITIVE TESTING")
print("=" * 70)


with httpx.Client(timeout=60.0) as client:

    # Check server availability
    try:
        health = client.get(
            "http://127.0.0.1:8000/health"
        )
        health.raise_for_status()

    except httpx.HTTPError:
        raise SystemExit(
            "GuardianAI server is not running."
        )

    # Test each unrelated image
    for image_path in image_files:

        print(f"\nTesting: {image_path.name}")

        try:
            start = time.perf_counter()

            with image_path.open("rb") as image_file:

                response = client.post(
                    API_URL,
                    files={
                        "file": (
                            image_path.name,
                            image_file,
                            "application/octet-stream"
                        )
                    }
                )

            response.raise_for_status()

            data = response.json()

            elapsed = round(
                time.perf_counter() - start,
                3
            )

            if (
                data["total_registered_assets"] == 0
                or data["skipped_assets"] > 0
            ):
                raise ValueError(
                    "Registered assets missing or skipped."
                )

            best_match = data["best_match"] or {}

            false_positive = (
                data["potential_matches"] > 0
            )

            feature = (
                best_match.get("feature_analysis")
                or {}
            )

            result = {
                "image": image_path.name,
                "similarity": best_match.get(
                    "combined_similarity", 0
                ),
                "classification": best_match.get(
                    "classification", "NO_MATCH"
                ),
                "verified_features": feature.get(
                    "verified_matches", 0
                ),
                "inlier_ratio": feature.get(
                    "inlier_ratio", 0
                ),
                "false_positive": false_positive,
                "processing_time_seconds": elapsed,
                "error": ""
            }

            results.append(result)

            print(
                f"Similarity: {result['similarity']}%"
            )

            print(
                f"Classification: "
                f"{result['classification']}"
            )

            print(
                f"Verified features: "
                f"{result['verified_features']}"
            )

            print(
                f"False positive: {false_positive}"
            )

        except Exception as error:

            results.append({
                "image": image_path.name,
                "false_positive": "",
                "error": str(error)
            })

            print(f"Test error: {error}")


# CSV report columns
fieldnames = [
    "image",
    "similarity",
    "classification",
    "verified_features",
    "inlier_ratio",
    "false_positive",
    "processing_time_seconds",
    "error"
]

# Generate CSV report
with REPORT_PATH.open(
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)


# Calculate performance metrics
completed = [
    result for result in results
    if not result["error"]
]

false_positives = sum(
    result["false_positive"] is True
    for result in completed
)

true_negatives = len(completed) - false_positives

errors = len(results) - len(completed)


# Display final summary
print("\n" + "=" * 70)
print("GUARDIANAI - NEGATIVE TEST SUMMARY")
print("=" * 70)

print(f"Total tests       : {len(results)}")
print(f"Completed tests   : {len(completed)}")
print(f"Execution errors  : {errors}")
print(f"True negatives    : {true_negatives}")
print(f"False positives   : {false_positives}")

if completed:

    false_positive_rate = (
        false_positives / len(completed) * 100
    )

    specificity = (
        true_negatives / len(completed) * 100
    )

    print(
        f"False positive rate: "
        f"{false_positive_rate:.2f}%"
    )

    print(
        f"Specificity        : "
        f"{specificity:.2f}%"
    )

else:
    print("No valid tests completed.")

print(f"Report saved to    : {REPORT_PATH}")

print("=" * 70)
