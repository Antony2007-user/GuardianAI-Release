
import imagehash


# Calculate distance between two image hashes
def calculate_hamming_distance(
    hash1: str,
    hash2: str
) -> int:

    first_hash = imagehash.hex_to_hash(hash1)
    second_hash = imagehash.hex_to_hash(hash2)

    return int(first_hash - second_hash)


# Convert distance into similarity percentage
def calculate_similarity(
    hash1: str,
    hash2: str
) -> float:

    distance = calculate_hamming_distance(
        hash1,
        hash2
    )

    total_bits = len(hash1) * 4

    similarity = (
        1 - distance / total_bits
    ) * 100

    return round(similarity, 2)


# Compare two complete Digital DNA records
def compare_digital_dna(
    original: dict,
    candidate: dict
) -> dict:

    # Exact file comparison
    exact_match = (
        original["sha256"] ==
        candidate["sha256"]
    )

    # Visual fingerprint comparisons
    phash_similarity = calculate_similarity(
        original["phash"],
        candidate["phash"]
    )

    dhash_similarity = calculate_similarity(
        original["dhash"],
        candidate["dhash"]
    )

    # Weighted similarity score
    combined_similarity = round(
        (phash_similarity * 0.6) +
        (dhash_similarity * 0.4),
        2
    )

    # Match classification
    if exact_match:
        classification = "EXACT_MATCH"

    elif combined_similarity >= 95:
        classification = "VERY_HIGH_SIMILARITY"

    elif combined_similarity >= 85:
        classification = "HIGH_SIMILARITY"

    elif combined_similarity >= 70:
        classification = "MODERATE_SIMILARITY"

    else:
        classification = "LOW_SIMILARITY"

    return {
        "exact_match": exact_match,
        "phash_similarity": phash_similarity,
        "dhash_similarity": dhash_similarity,
        "combined_similarity": combined_similarity,
        "classification": classification
    }
