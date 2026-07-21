"""Player read model assembled from canonical facts plus the PRS service."""
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import Delivery, IdentityResolution, Innings, Match, Player, PlayerPressureSplit, SourceIdentity
from backend.features.prm_engine.rules import ALGORITHM_VERSION
from backend.features.prm_engine.service import get_player_prs
from backend.platform.errors import NotFoundError


async def get_player_insights(player_id, db: AsyncSession) -> dict:
    player_row = (await db.execute(select(Player, SourceIdentity.payload).outerjoin(IdentityResolution, IdentityResolution.player_id == Player.id).outerjoin(SourceIdentity, SourceIdentity.id == IdentityResolution.source_identity_id).where(Player.id == player_id))).one_or_none()
    if not player_row:
        raise NotFoundError("Player not found")
    player, provider_payload = player_row
    metadata = provider_payload or {}
    position = metadata.get("position") if isinstance(metadata.get("position"), dict) else {}
    rows = (await db.execute(select(Match, Innings, Delivery).join(Innings, Innings.match_id == Match.id).join(Delivery, Delivery.innings_id == Innings.id).where((Delivery.batter_id == player_id) | (Delivery.bowler_id == player_id)).order_by(Match.match_date.desc(), Match.id, Delivery.sequence))).all()
    batting, bowling, appearances = defaultdict(int), defaultdict(int), {}
    for match, _, delivery in rows:
        item = appearances.setdefault(str(match.id), {"match_id": match.id, "date": match.match_date, "batting_runs": 0, "batting_balls": 0, "bowling_runs": 0, "bowling_balls": 0, "wickets": 0})
        if delivery.batter_id == player_id and delivery.is_legal:
            batting["runs"] += delivery.batter_runs; batting["balls"] += 1
            item["batting_runs"] += delivery.batter_runs; item["batting_balls"] += 1
        if delivery.bowler_id == player_id and delivery.is_legal:
            bowling["runs"] += delivery.total_runs; bowling["balls"] += 1
            wickets = sum(1 for wicket in delivery.wickets if wicket.get("kind") not in {"run out", "retired hurt", "obstructing the field", "retired out"})
            bowling["wickets"] += wickets; item["bowling_runs"] += delivery.total_runs; item["bowling_balls"] += 1; item["wickets"] += wickets
    splits = (await db.execute(select(PlayerPressureSplit).where(PlayerPressureSplit.player_id == player_id, PlayerPressureSplit.algorithm_version == ALGORITHM_VERSION))).scalars().all()
    try:
        prs = await get_player_prs(player_id, db)
        prs_data = {"batting": prs.batting_prs, "bowling": prs.bowling_prs, "sample_balls": prs.sample_balls, "algorithm_version": prs.algorithm_version}
    except NotFoundError:
        prs_data = None
    return {"id": player.id, "name": metadata.get("fullname") or metadata.get("name") or player.display_name, "canonical_name": player.display_name, "metadata": {"image_url": metadata.get("image_path"), "role": position.get("name"), "batting_style": metadata.get("battingstyle"), "bowling_style": metadata.get("bowlingstyle"), "date_of_birth": metadata.get("dateofbirth"), "verified": bool(provider_payload)}, "biography": player.biography, "career": {"batting_runs": batting["runs"], "batting_balls": batting["balls"], "strike_rate": round(batting["runs"] * 100 / batting["balls"], 2) if batting["balls"] else None, "bowling_wickets": bowling["wickets"], "bowling_economy": round(bowling["runs"] * 6 / bowling["balls"], 2) if bowling["balls"] else None}, "form": list(appearances.values())[:5], "pressure_splits": [{"discipline": split.discipline, "zone": split.zone, "balls": split.balls, "runs": split.runs, "wickets": split.wickets, "dots": split.dots} for split in splits], "prs": prs_data}


async def get_fixture_evidence(player_ids: list, venue_id, opposition_id, db: AsyncSession) -> dict:
    """Shared factual context for Tactical XI and Fantasy; no unsupported match prediction."""
    rows = (await db.execute(
        select(Match, Innings, Delivery)
        .join(Innings, Innings.match_id == Match.id)
        .join(Delivery, Delivery.innings_id == Innings.id)
        .where((Delivery.batter_id.in_(player_ids)) | (Delivery.bowler_id.in_(player_ids)))
    )).all()
    evidence = defaultdict(lambda: {"venue_matches": set(), "venue_runs": 0, "venue_balls": 0, "venue_wickets": 0, "opposition_matches": set(), "opposition_runs": 0, "opposition_balls": 0, "opposition_wickets": 0})
    for match, _, delivery in rows:
        participants = [player_id for player_id in player_ids if player_id in (delivery.batter_id, delivery.bowler_id)]
        for player_id in participants:
            item = evidence[player_id]
            if match.venue_id == venue_id:
                item["venue_matches"].add(match.id)
                if delivery.batter_id == player_id and delivery.is_legal:
                    item["venue_runs"] += delivery.batter_runs; item["venue_balls"] += 1
                if delivery.bowler_id == player_id and delivery.is_legal:
                    item["venue_wickets"] += sum(w.get("kind") not in {"run out", "retired hurt", "retired out", "obstructing the field"} for w in delivery.wickets)
            if opposition_id in (match.team_a_id, match.team_b_id):
                item["opposition_matches"].add(match.id)
                if delivery.batter_id == player_id and delivery.is_legal:
                    item["opposition_runs"] += delivery.batter_runs; item["opposition_balls"] += 1
                if delivery.bowler_id == player_id and delivery.is_legal:
                    item["opposition_wickets"] += sum(w.get("kind") not in {"run out", "retired hurt", "retired out", "obstructing the field"} for w in delivery.wickets)
    return {player_id: {**item, "venue_matches": len(item["venue_matches"]), "opposition_matches": len(item["opposition_matches"])} for player_id, item in evidence.items()}
