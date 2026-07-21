"""Deterministic PRS aggregation executed only by a background worker."""
from collections import defaultdict

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import Delivery, Innings, PlayerPressureSplit, PlayerPrs
from backend.features.prm_engine.rules import ALGORITHM_VERSION, batting_prs, bowling_prs, classify_pressure


def _blank():
    return {"balls": 0, "runs": 0, "wickets": 0, "dots": 0}


def _bowler_wickets(wickets: list[dict]) -> int:
    non_bowler = {"run out", "retired hurt", "obstructing the field", "retired out"}
    return sum(1 for wicket in wickets if wicket.get("kind") not in non_bowler)


async def recompute_prs(db: AsyncSession) -> dict[str, int]:
    rows = (await db.execute(select(Delivery, Innings).join(Innings, Delivery.innings_id == Innings.id).order_by(Delivery.innings_id, Delivery.sequence))).all()
    splits: dict[tuple, dict] = defaultdict(_blank)
    state: dict = defaultdict(lambda: {"score": 0, "wickets": 0})
    for delivery, innings in rows:
        innings_state = state[innings.id]
        context = classify_pressure(innings_number=innings.number, total_balls=innings.target_balls or 120, legal_ball_number=delivery.legal_ball_number, current_score=innings_state["score"], target_runs=innings.target_runs, wickets_in_hand=10 - innings_state["wickets"])
        zone = context.zone
        if delivery.is_legal:
            bat = splits[(delivery.batter_id, "batting", zone)]
            bat["balls"], bat["runs"] = bat["balls"] + 1, bat["runs"] + delivery.batter_runs
            bat["dots"] += int(delivery.batter_runs == 0)
            bowl = splits[(delivery.bowler_id, "bowling", zone)]
            bowl["balls"], bowl["runs"] = bowl["balls"] + 1, bowl["runs"] + delivery.total_runs
            bowl["dots"] += int(delivery.total_runs == 0)
            bowl["wickets"] += _bowler_wickets(delivery.wickets)
        innings_state["score"] += delivery.total_runs
        innings_state["wickets"] += len(delivery.wickets)
    await db.execute(delete(PlayerPressureSplit).where(PlayerPressureSplit.algorithm_version == ALGORITHM_VERSION))
    await db.execute(delete(PlayerPrs).where(PlayerPrs.algorithm_version == ALGORITHM_VERSION))
    by_player: dict = defaultdict(lambda: {"batting": {}, "bowling": {}})
    for (player_id, discipline, zone), values in splits.items():
        db.add(PlayerPressureSplit(player_id=player_id, algorithm_version=ALGORITHM_VERSION, discipline=discipline, zone=zone, **values))
        by_player[player_id][discipline][zone] = values
    for player_id, disciplines in by_player.items():
        bat, bowl = disciplines["batting"], disciplines["bowling"]
        db.add(PlayerPrs(player_id=player_id, algorithm_version=ALGORITHM_VERSION, sample_balls=sum(x["balls"] for x in bat.values()) + sum(x["balls"] for x in bowl.values()), batting_prs=batting_prs(bat), bowling_prs=bowling_prs(bowl)))
    await db.commit()
    return {"players": len(by_player), "deliveries": len(rows), "algorithm_version": ALGORITHM_VERSION}
