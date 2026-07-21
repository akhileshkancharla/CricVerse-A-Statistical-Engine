"""Published PRS v1 rules. Change thresholds only by releasing a new algorithm version."""
from dataclasses import dataclass

ALGORITHM_VERSION = "prs-v1"
MINIMUM_SAMPLE_BALLS = 30
ZONE_WEIGHTS = {"low": 0.5, "medium": 1.0, "high": 2.0}


@dataclass(frozen=True)
class PressureContext:
    zone: str
    required_run_rate: float | None
    balls_left: int
    wickets_in_hand: int


def classify_pressure(*, innings_number: int, total_balls: int, legal_ball_number: int, current_score: int, target_runs: int | None, wickets_in_hand: int) -> PressureContext:
    balls_left = max(0, total_balls - legal_ball_number + 1)
    if innings_number == 1:
        zone = "high" if legal_ball_number > total_balls * 0.8 and wickets_in_hand <= 4 else "medium" if legal_ball_number > total_balls * 0.3 else "low"
        return PressureContext(zone, None, balls_left, wickets_in_hand)
    required = max(0, (target_runs or 0) - current_score) * 6 / balls_left if balls_left else None
    zone = "high" if (required or 0) > 10.5 and balls_left <= 24 and wickets_in_hand <= 4 else "medium" if (required or 0) >= 8 else "low"
    return PressureContext(zone, required, balls_left, wickets_in_hand)


def batting_prs(splits: dict[str, dict[str, int]]) -> float | None:
    balls = sum(item["balls"] for item in splits.values())
    if balls < MINIMUM_SAMPLE_BALLS:
        return None
    weighted_runs = sum(item["runs"] * ZONE_WEIGHTS[zone] for zone, item in splits.items())
    weighted_balls = sum(item["balls"] * ZONE_WEIGHTS[zone] for zone, item in splits.items())
    return round(max(0, min(100, 50 + ((weighted_runs / max(1, weighted_balls)) - 1.0) * 45)), 2)


def bowling_prs(splits: dict[str, dict[str, int]]) -> float | None:
    balls = sum(item["balls"] for item in splits.values())
    if balls < MINIMUM_SAMPLE_BALLS:
        return None
    weighted_runs = sum(item["runs"] * ZONE_WEIGHTS[zone] for zone, item in splits.items())
    weighted_balls = sum(item["balls"] * ZONE_WEIGHTS[zone] for zone, item in splits.items())
    weighted_wickets = sum(item["wickets"] * ZONE_WEIGHTS[zone] for zone, item in splits.items())
    economy = weighted_runs * 6 / max(1, weighted_balls)
    return round(max(0, min(100, 50 + (8.0 - economy) * 6 + weighted_wickets * 4)), 2)
