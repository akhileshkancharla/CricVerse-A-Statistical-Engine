from backend.features.identity_resolution.service import candidate_score, normalize_name


def test_identity_name_normalization_is_deterministic():
    assert normalize_name("  R. Sharma ") == "r sharma"
    assert candidate_score("Virat Kohli", "virat kohli") == (1.0, "normalized_exact")
    assert candidate_score("V Kohli", "Virat Kohli") == (0.70, "initial_surname")
