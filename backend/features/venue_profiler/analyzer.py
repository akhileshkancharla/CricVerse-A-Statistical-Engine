"""Venue aggregates from canonical match facts; never invent unavailable bowling-style data."""
from collections import defaultdict

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import Delivery, Innings, Match, Team, VenueProfile
from backend.features.prm_engine.rules import ALGORITHM_VERSION


async def recompute_venue_profiles(db: AsyncSession) -> dict[str, int | str]:
    rows = (await db.execute(select(Match, Innings, Delivery).join(Innings, Innings.match_id == Match.id).join(Delivery, Delivery.innings_id == Innings.id).where(Match.venue_id.is_not(None)).order_by(Match.id, Innings.number, Delivery.sequence))).all()
    team_names = {team.id: team.name for team in (await db.execute(select(Team))).scalars().all()}
    scores: dict = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
    matches: dict = defaultdict(set)
    for match, innings, delivery in rows:
        scores[match.venue_id][match.id][innings.number] += delivery.total_runs
        matches[match.venue_id].add(match.id)
    await db.execute(delete(VenueProfile).where(VenueProfile.algorithm_version == ALGORITHM_VERSION))
    for venue_id, venue_matches in matches.items():
        first = [scores[venue_id][match_id][1] for match_id in venue_matches if 1 in scores[venue_id][match_id]]
        second = [scores[venue_id][match_id][2] for match_id in venue_matches if 2 in scores[venue_id][match_id]]
        venue_rows = [(match, innings, delivery) for match, innings, delivery in rows if match.venue_id == venue_id]
        venue_match_rows = [match for match, _, _ in venue_rows]
        unique_match_context = {match.id: match.outcome for match in venue_match_rows}
        toss_decided = [context for context in unique_match_context.values() if context.get("toss", {}).get("winner") and context.get("result", {}).get("winner")]
        toss_winner_wins = sum(context["toss"]["winner"] == context["result"]["winner"] for context in toss_decided)
        score_bands = {"under_140": [0, 0], "140_159": [0, 0], "160_179": [0, 0], "180_199": [0, 0], "200_plus": [0, 0]}
        for index, values in enumerate((first, second)):
            for value in values:
                band = "under_140" if value < 140 else "140_159" if value < 160 else "160_179" if value < 180 else "180_199" if value < 200 else "200_plus"
                score_bands[band][index] += 1
        season_scores: dict[str, list[int]] = defaultdict(list)
        chase_results = []
        for match_id, outcome in unique_match_context.items():
            match = next(item for item in venue_match_rows if item.id == match_id)
            if 1 in scores[venue_id][match_id]:
                season_scores[match.season or "Unknown"].append(scores[venue_id][match_id][1])
            winner = outcome.get("result", {}).get("winner")
            second_team = next((inning.batting_team_id for item, inning, _ in venue_rows if item.id == match_id and inning.number == 2), None)
            if winner and second_team:
                chase_results.append(winner == team_names.get(second_team))
        metrics = {
            "average_first_innings_runs": round(sum(first) / len(first), 2) if first else None,
            "average_second_innings_runs": round(sum(second) / len(second), 2) if second else None,
            "highest_innings_runs": max(first + second) if first or second else None,
            "toss_winner_win_rate": round(toss_winner_wins / len(toss_decided), 4) if toss_decided else None,
            "toss_sample_matches": len(toss_decided),
            "classification": "high_scoring" if first and sum(first) / len(first) >= 175 else "balanced",
            "score_bands": {band: {"first_innings": values[0], "second_innings": values[1]} for band, values in score_bands.items()},
            "season_first_innings_average": [{"season": season, "average": round(sum(values) / len(values), 2), "matches": len(values)} for season, values in sorted(season_scores.items())],
            "chase_win_rate": round(sum(chase_results) / len(chase_results), 4) if chase_results else None,
            "chase_sample_matches": len(chase_results),
        }
        db.add(VenueProfile(venue_id=venue_id, algorithm_version=ALGORITHM_VERSION, match_count=len(venue_matches), metrics=metrics))
    await db.commit()
    return {"venues": len(matches), "algorithm_version": ALGORITHM_VERSION}
