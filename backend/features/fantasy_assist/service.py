"""Transparent fantasy decision support; it ranks a supplied squad, never predicts lineups."""
from collections import Counter
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import Player
from backend.features.player_hub.service import get_fixture_evidence, get_player_insights
from backend.features.tactical_xi.service import role_for
from backend.features.venue_profiler.service import get_venue_conditions
from backend.platform.errors import ValidationError


async def get_fantasy_suggestions(team_id, opposition_id, venue_id, eligible_player_ids: list, db: AsyncSession) -> dict:
    if len(set(eligible_player_ids)) < 11:
        raise ValidationError("Select at least 11 unique eligible players")
    conditions, context = await get_venue_conditions(venue_id, db), await get_fixture_evidence(eligible_player_ids, venue_id, opposition_id, db)
    picks, roles = [], Counter()
    for player_id in set(eligible_player_ids):
        player = await db.get(Player, player_id)
        if not player:
            raise ValidationError(f"Unknown eligible player: {player_id}")
        insight, fixture = await get_player_insights(player_id, db), context.get(player_id, {})
        career, prs = insight["career"], insight["prs"] or {}
        role = role_for(insight); roles[role] += 1
        form = min(30, (career["strike_rate"] or 0) / 6)
        prs_score = ((prs.get("batting") or 0) + (prs.get("bowling") or 0)) / 2
        venue_fit = min(22, fixture.get("venue_matches", 0) * 3 + fixture.get("venue_runs", 0) / 40 + fixture.get("venue_wickets", 0) * 2)
        opponent_context = min(14, fixture.get("opposition_matches", 0) * 1.5 + fixture.get("opposition_runs", 0) / 90 + fixture.get("opposition_wickets", 0) * 2)
        score = form + prs_score * .38 + venue_fit + opponent_context
        reasons = [f"PRS contribution {round(prs_score, 1)}", f"{fixture.get('venue_matches', 0)} venue appearance(s)"]
        risks = []
        if fixture.get("venue_matches", 0) < 2: risks.append("venue sample is thin")
        if prs_score == 0: risks.append("pressure score unavailable")
        picks.append({"player_id": player.id, "name": insight["name"], "metadata": insight["metadata"], "role": role, "fantasy_score": round(score, 2), "reasons": reasons, "risks": risks, "evidence": {"form_proxy": round(form, 1), "prs": round(prs_score, 1), "venue_fit": round(venue_fit, 1), "opposition_context": round(opponent_context, 1)}})
    picks.sort(key=lambda item: item["fantasy_score"], reverse=True)
    return {"algorithm_version": "fantasy-v2", "team_id": team_id, "opposition_id": opposition_id, "venue_id": venue_id, "captain_candidates": picks[:2], "core_picks": picks[2:6], "differentials": picks[6:9], "risk_watch": list(reversed(picks[-3:])), "squad_balance": dict(roles), "venue_conditions": conditions, "caveats": ["Scores rank the squad you supplied; they are not projected fantasy points.", "Low-sample venue and opposition context is shown as a risk, not treated as certainty."]}
