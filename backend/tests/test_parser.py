from backend.features.pipeline.parser import iter_deliveries


def test_historical_deliveries_preserve_illegal_ball_order():
    match = {"info": {}, "innings": [{"1st innings": {"team": "A", "deliveries": [{"0.1": {"batsman": "One", "bowler": "Bowler", "non_striker": "Two", "runs": {"batsman": 0, "total": 0}}}, {"0.2": {"batsman": "One", "bowler": "Bowler", "non_striker": "Two", "extras": {"wides": 1}, "runs": {"batsman": 0, "total": 1}}}, {"0.3": {"batsman": "One", "bowler": "Bowler", "non_striker": "Two", "runs": {"batsman": 4, "total": 4}}}]}}]}
    _, _, deliveries = next(iter_deliveries(match))
    assert [delivery.legal_ball_number for delivery in deliveries] == [1, 1, 2]
    assert deliveries[1].is_legal is False
    assert deliveries[2].batter_runs == 4
