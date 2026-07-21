from backend.features.prm_engine.rules import batting_prs, bowling_prs, classify_pressure


def test_chase_pressure_classification_is_reproducible():
    high = classify_pressure(innings_number=2, total_balls=120, legal_ball_number=100, current_score=120, target_runs=161, wickets_in_hand=3)
    low = classify_pressure(innings_number=2, total_balls=120, legal_ball_number=10, current_score=15, target_runs=161, wickets_in_hand=10)
    assert high.zone == "high"
    assert low.zone == "low"


def test_prs_requires_minimum_sample_and_is_bounded():
    assert batting_prs({"low": {"balls": 10, "runs": 15}}) is None
    splits = {"low": {"balls": 20, "runs": 20, "wickets": 0}, "high": {"balls": 20, "runs": 40, "wickets": 2}}
    assert 0 <= batting_prs(splits) <= 100
    assert 0 <= bowling_prs(splits) <= 100
