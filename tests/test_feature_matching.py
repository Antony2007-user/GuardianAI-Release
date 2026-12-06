
from pathlib import Path
from backend.app.feature_matching import (
    compare_image_features
)


BASE_DIR = Path(__file__).resolve().parents[1]

TEST_DIR = BASE_DIR / "tests" / "test_images"

original_path = next(
    TEST_DIR.glob("01_exact_copy.*")
)

original_bytes = original_path.read_bytes()


print("=" * 65)
print("GUARDIANAI - ADVANCED FEATURE MATCHING")
print("=" * 65)


for candidate_path in sorted(TEST_DIR.iterdir()):

    if candidate_path.suffix.lower() not in {
        ".jpg", ".jpeg", ".png",
        ".bmp", ".webp", ".tiff"
    }:
        continue

    candidate_bytes = candidate_path.read_bytes()

    result = compare_image_features(
        original_bytes,
        candidate_bytes
    )

    print(f"\nImage: {candidate_path.name}")
    print(f"Good matches: {result['good_matches']}")
    print(f"Verified matches: {result['verified_matches']}")
    print(f"Inlier ratio: {result['inlier_ratio']}%")
    print(f"Orientation: {result['orientation']}")
    print(f"Feature match: {result['feature_match']}")
    print("-" * 65)
