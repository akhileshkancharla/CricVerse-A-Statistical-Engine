"""Evidence-led XI selection from the user-selected eligible squad."""
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import Delivery, Player
from backend.features.player_hub.service import get_fixture_evidence, get_player_insights
from backend.features.venue_profiler.service import get_venue_conditions
from backend.platform.errors import ValidationError


def role_for(insight: dict) -> str:
    metadata_role = (insight.get("metadata") or {}).get("role")
    if metadata_role:
        return str(metadata_role).lower().replace(" ", "_")
    career = insight["career"]
    return "all_rounder" if career["batting_balls"] >= 30 and career["bowling_wickets"] >= 3 else "bowler" if career["bowling_wickets"] >= 3 else "batter"


async def direct_matchups(own_ids: list, opposition_ids: list, db: AsyncSession) -> dict:
    """Only direct batter–bowler encounters among user-supplied squads."""
    if not opposition_ids:
        return {}
    rows = (await db.execute(select(Delivery).where(
        ((Delivery.batter_id.in_(own_ids)) & (Delivery.bowler_id.in_(opposition_ids))) |
        ((Delivery.batter_id.in_(opposition_ids)) & (Delivery.bowler_id.in_(own_ids)))
    ))).scalars().all()
    output = defaultdict(lambda: {"faced_balls": 0, "faced_runs": 0, "dismissals": 0, "bowled_balls": 0, "conceded_runs": 0, "wickets": 0})
    for delivery in rows:
        if not delivery.is_legal:
            continue
        if delivery.batter_id in own_ids and delivery.bowler_id in opposition_ids:
            item = output[delivery.batter_id]; item["faced_balls"] += 1; item["faced_runs"] += delivery.batter_runs
            item["dismissals"] += sum(w.get("kind") not in {"run out", "retired hurt", "retired out", "obstructing the field"} for w in delivery.wickets)
        if delivery.bowler_id in own_ids and delivery.batter_id in opposition_ids:
            item = output[delivery.bowler_id]; item["bowled_balls"] += 1; item["conceded_runs"] += delivery.total_runs
            item["wickets"] += sum(w.get("kind") not in {"run out", "retired hurt", "retired out", "obstructing the field"} for w in delivery.wickets)
    return {player_id: {**item, "batting_strike_rate": round(item["faced_runs"] * 100 / item["faced_balls"], 1) if item["faced_balls"] else None, "bowling_economy": round(item["conceded_runs"] * 6 / item["bowled_balls"], 2) if item["bowled_balls"] else None} for player_id, item in output.items()}


async def generate_tactical_xi(team_id, opposition_id, venue_id, eligible_player_ids: list, db: AsyncSession, opposition_player_ids: list | None = None) -> dict:
    if len(set(eligible_player_ids)) != len(eligible_player_ids):
        raise ValidationError("Eligible player IDs must be unique")
    if len(eligible_player_ids) < 11:
        raise ValidationError("At least 11 eligible players are required")
    opposition_player_ids = opposition_player_ids or []
    if set(eligible_player_ids) & set(opposition_player_ids):
        raise ValidationError("A player cannot appear in both supplied squads")
    conditions = await get_venue_conditions(venue_id, db)
    context = await get_fixture_evidence(eligible_player_ids, venue_id, opposition_id, db)
    matchups = await direct_matchups(eligible_player_ids, opposition_player_ids, db)
    candidates, composition = [], defaultdict(int)
    for player_id in eligible_player_ids:
        player = await db.get(Player, player_id)
        if not player:
            raise ValidationError(f"Unknown eligible player: {player_id}")
        insight, fixture = await get_player_insights(player_id, db), context.get(player_id, {})
        career, prs = insight["career"], insight["prs"] or {}
        batting, bowling = prs.get("batting") or 0, prs.get("bowling") or 0
        venue_score = min(14, fixture.get("venue_matches", 0) * 2 + fixture.get("venue_runs", 0) / 45 + fixture.get("venue_wickets", 0) * 1.5)
        opponent_score = min(10, fixture.get("opposition_matches", 0) * 1.25 + fixture.get("opposition_runs", 0) / 80 + fixture.get("opposition_wickets", 0) * 1.5)
        matchup = matchups.get(player_id, {})
        matchup_score = min(10, (matchup.get("faced_runs", 0) / max(1, matchup.get("faced_balls", 0))) * 2 + matchup.get("wickets", 0) * 2 - matchup.get("dismissals", 0) * 1.5)
        score = batting * .42 + bowling * .30 + min(12, (career["strike_rate"] or 0) / 16) + venue_score + opponent_score + matchup_score
        role = role_for(insight); composition[role] += 1
        reasons = []
        if fixture.get("venue_matches", 0): reasons.append(f"{fixture['venue_matches']} observed appearance(s) at this venue")
        if fixture.get("opposition_matches", 0): reasons.append(f"{fixture['opposition_matches']} historical fixture(s) involving the selected opposition")
        if batting or bowling: reasons.append("versioned pressure score contributes to the ranking")
        if matchup.get("faced_balls", 0) or matchup.get("bowled_balls", 0): reasons.append(f"{matchup.get('faced_balls', 0) + matchup.get('bowled_balls', 0)} direct ball(s) against the supplied opposition squad")
        risks = []
        if fixture.get("venue_matches", 0) < 2: risks.append("limited venue sample")
        if fixture.get("opposition_matches", 0) < 2: risks.append("limited opposition-context sample")
        if opposition_player_ids and matchup.get("faced_balls", 0) + matchup.get("bowled_balls", 0) < 6: risks.append("limited direct matchup sample")
        candidates.append({"player_id": player.id, "name": insight["name"], "metadata": insight["metadata"], "role": role, "selection_score": round(score, 2), "selection_reasons": reasons or ["career and pressure record only"], "risks": risks, "evidence": {"batting_prs": batting, "bowling_prs": bowling, "career_strike_rate": career["strike_rate"], "venue": {key: fixture.get(key, 0) for key in ("venue_matches", "venue_runs", "venue_balls", "venue_wickets")}, "opposition_context": {key: fixture.get(key, 0) for key in ("opposition_matches", "opposition_runs", "opposition_balls", "opposition_wickets")}, "direct_matchup": matchup}})
    candidates.sort(key=lambda item: item["selection_score"], reverse=True)
    selected = candidates[:11]
    return {"team_id": team_id, "opposition_id": opposition_id, "venue_id": venue_id, "algorithm_version": "tactical-v3", "players": selected, "omitted_players": candidates[11:], "squad_composition": dict(composition), "venue_conditions": conditions, "opposition_squad_supplied": len(opposition_player_ids), "caveats": ["This ranks only the supplied eligible squad; it is not a probability of winning.", "Direct matchup evidence is shown only for the optional opposition players you selected.", "Opposition-context evidence means historical fixtures involving that team; player team membership is not inferred from event data."]}
