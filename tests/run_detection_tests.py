
import csv
import time
import httpx

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]

TEST_DIR = BASE_DIR / "tests" / "test_images"
REPORT_DIR = BASE_DIR / "tests" / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

API_URL = "http://127.0.0.1:8000/api/detection/compare"

REPORT_PATH = REPORT_DIR / "detection_results.csv"

# Currently registered original image
EXPECTED_ASSET_ID = 1

results = []


print("=" * 85)
print("GUARDIANAI - AUTOMATED DETECTION TEST")
print("=" * 85)


image_files = sorted(
    file for file in TEST_DIR.iterdir()
    if file.is_file() and file.suffix.lower() in {
        ".jpg", ".jpeg", ".png",
        ".webp", ".bmp", ".tiff"
    }
)

if not image_files:
    raise SystemExit("No test images found.")


with httpx.Client(timeout=60.0) as client:

    # Check whether GuardianAI is running
    try:
        health = client.get(
            "http://127.0.0.1:8000/health"
        )
        health.raise_for_status()

    except httpx.HTTPError:
        raise SystemExit(
            "GuardianAI server is not running. "
            "Start the server and try again."
        )

    for image_path in image_files:

        print(f"\nTesting: {image_path.name}")

        try:
            start_time = time.perf_counter()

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

            processing_time = round(
                time.perf_counter() - start_time,
                3
            )

            response.raise_for_status()

            data = response.json()

            match = next(
                (
                    item for item in data["results"]
                    if item["asset_id"] == EXPECTED_ASSET_ID
                ),
                None
            )

            if match is None:
                raise ValueError(
                    "Expected registered asset not found."
                )

            score = match["combined_similarity"]

            detected = match["detected"]

            result = {
                "image": image_path.name,
                "asset_id": match["asset_id"],
                "exact_match": match["exact_match"],
                "phash_similarity": match["phash_similarity"],
                "dhash_similarity": match["dhash_similarity"],
                "combined_similarity": score,
                "classification": match["classification"],
                "processing_time_seconds": processing_time,
                "detected": detected,
                "error": ""
            }

            results.append(result)

            print(f"pHash similarity : {match['phash_similarity']}%")
            print(f"dHash similarity : {match['dhash_similarity']}%")
            print(f"Combined score   : {score}%")
            print(f"Classification   : {match['classification']}")
            print(f"Processing time  : {processing_time} seconds")
            print(f"Detected         : {detected}")

        except Exception as error:

            results.append({
                "image": image_path.name,
                "detected": False,
                "error": str(error)
            })

            print(f"Test error: {error}")


# Generate CSV report
fieldnames = [
    "image",
    "asset_id",
    "exact_match",
    "phash_similarity",
    "dhash_similarity",
    "combined_similarity",
    "classification",
    "processing_time_seconds",
    "detected",
    "error"
]

with REPORT_PATH.open(
    "w",
    newline="",
    encoding="utf-8"
) as report_file:

    writer = csv.DictWriter(
        report_file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)


# Final performance summary
total_tests = len(results)

failed_tests = sum(
    bool(result["error"])
    for result in results
)

completed_tests = total_tests - failed_tests

detected_tests = sum(
    result["detected"]
    for result in results
)

detection_rate = (
    detected_tests / completed_tests * 100
    if completed_tests else 0
)


print("\n" + "=" * 85)
print("GUARDIANAI - PERFORMANCE SUMMARY")
print("=" * 85)

print(f"Total tests       : {total_tests}")
print(f"Completed tests   : {completed_tests}")
print(f"Execution errors  : {failed_tests}")
print(f"Images detected   : {detected_tests}")
print(f"Detection rate    : {detection_rate:.2f}%")
print(f"Report saved to   : {REPORT_PATH}")

print("=" * 85)
