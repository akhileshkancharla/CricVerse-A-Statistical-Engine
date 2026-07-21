from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import IdentityResolution, Player, PlayerAlias, PlayerPrs, SourceIdentity, Team, Venue
from backend.features.prm_engine.rules import ALGORITHM_VERSION
from backend.db_handler.session import get_db
from backend.features.claim_tester.service import ClaimRequest, evaluate_claim
from backend.features.fantasy_assist.service import get_fantasy_suggestions
from backend.features.player_hub.service import get_player_insights
from backend.features.prm_engine.service import get_player_prs
from backend.features.tactical_xi.service import generate_tactical_xi
from backend.features.venue_profiler.service import get_venue_profile
from backend.gateway.schemas.contracts import FixtureRequest

router = APIRouter(tags=["public analytics"])


def public_player(player: Player, provider_payload: dict | None = None) -> dict:
    """Present canonical statistics with only human-approved provider metadata."""
    metadata = provider_payload or {}
    position = metadata.get("position") if isinstance(metadata.get("position"), dict) else {}
    display_name = metadata.get("fullname") or metadata.get("name") or player.display_name
    return {
        "id": player.id,
        "name": display_name,
        "canonical_name": player.display_name,
        "metadata": {
            "image_url": metadata.get("image_path"),
            "role": position.get("name"),
            "batting_style": metadata.get("battingstyle"),
            "bowling_style": metadata.get("bowlingstyle"),
            "date_of_birth": metadata.get("dateofbirth"),
            "verified": bool(provider_payload),
        },
    }


def player_with_approved_metadata_statement():
    return (
        select(Player, SourceIdentity.payload)
        .outerjoin(IdentityResolution, IdentityResolution.player_id == Player.id)
        .outerjoin(SourceIdentity, SourceIdentity.id == IdentityResolution.source_identity_id)
    )

@router.get("/search")
async def search(q: str = Query(min_length=2, max_length=100), limit: int = Query(default=10, ge=1, le=25), db: AsyncSession = Depends(get_db)):
    term = f"%{q.strip()}%"
    alias_match = select(PlayerAlias.id).where(PlayerAlias.player_id == Player.id, PlayerAlias.alias.ilike(term)).exists()
    players = (await db.execute(player_with_approved_metadata_statement().where(or_(Player.display_name.ilike(term), alias_match)).order_by(Player.display_name).limit(limit))).all()
    venues = (await db.execute(select(Venue).where(or_(Venue.name.ilike(term), Venue.city.ilike(term))).order_by(Venue.name).limit(limit))).scalars().all()
    return {"players": [public_player(player, payload) for player, payload in players], "venues": [{"id": v.id, "name": v.name} for v in venues], "fixtures": []}

@router.get("/players")
async def list_players(q: str | None = Query(default=None, min_length=2, max_length=100), limit: int = Query(default=50, ge=1, le=100), db: AsyncSession = Depends(get_db)):
    statement = player_with_approved_metadata_statement().order_by(Player.display_name).limit(limit)
    if q:
        term = f"%{q.strip()}%"
        alias_match = select(PlayerAlias.id).where(PlayerAlias.player_id == Player.id, PlayerAlias.alias.ilike(term)).exists()
        statement = statement.where(or_(Player.display_name.ilike(term), alias_match))
    items = (await db.execute(statement)).all()
    return {"items": [public_player(player, payload) for player, payload in items]}

@router.get("/venues")
async def list_venues(limit: int = Query(default=100, ge=1, le=100), db: AsyncSession = Depends(get_db)):
    items = (await db.execute(select(Venue).order_by(Venue.name).limit(limit))).scalars().all()
    return {"items": [{"id": item.id, "name": item.name, "city": item.city} for item in items]}

@router.get("/teams")
async def list_teams(limit: int = Query(default=100, ge=1, le=100), db: AsyncSession = Depends(get_db)):
    items = (await db.execute(select(Team).order_by(Team.name).limit(limit))).scalars().all()
    return {"items": [{"id": item.id, "name": item.name} for item in items]}

@router.get("/players/{player_id}")
async def player(player_id: UUID, db: AsyncSession = Depends(get_db)):
    return await get_player_insights(player_id, db)

@router.get("/players/{player_id}/prs")
async def prs(player_id: UUID, db: AsyncSession = Depends(get_db)):
    item = await get_player_prs(player_id, db)
    return {"player_id": item.player_id, "algorithm_version": item.algorithm_version, "batting_prs": item.batting_prs, "bowling_prs": item.bowling_prs, "sample_balls": item.sample_balls}


@router.get("/prs")
async def prs_explorer(q: str | None = Query(default=None, min_length=2, max_length=100), limit: int = Query(default=100, ge=1, le=250), db: AsyncSession = Depends(get_db)):
    statement = (
        select(Player, PlayerPrs, SourceIdentity.payload)
        .join(PlayerPrs, PlayerPrs.player_id == Player.id)
        .outerjoin(IdentityResolution, IdentityResolution.player_id == Player.id)
        .outerjoin(SourceIdentity, SourceIdentity.id == IdentityResolution.source_identity_id)
        .where(PlayerPrs.algorithm_version == ALGORITHM_VERSION)
        .order_by(PlayerPrs.batting_prs.desc().nullslast(), Player.display_name)
        .limit(limit)
    )
    if q:
        statement = statement.where(Player.display_name.ilike(f"%{q.strip()}%"))
    rows = (await db.execute(statement)).all()
    def player_item(player: Player, score: PlayerPrs, provider_payload: dict | None) -> dict:
        presentation = public_player(player, provider_payload)
        return {
            "player_id": presentation["id"],
            "name": presentation["name"],
            "canonical_name": presentation["canonical_name"],
            "batting_prs": score.batting_prs,
            "bowling_prs": score.bowling_prs,
            "sample_balls": score.sample_balls,
            "metadata": presentation["metadata"],
        }
    return {"algorithm_version": ALGORITHM_VERSION, "items": [player_item(player, score, payload) for player, score, payload in rows]}

@router.get("/venues/{venue_id}")
async def venue(venue_id: UUID, db: AsyncSession = Depends(get_db)):
    item = await get_venue_profile(venue_id, db)
    return {"venue_id": item.venue_id, "algorithm_version": item.algorithm_version, "match_count": item.match_count, "metrics": item.metrics}

@router.post("/tactical-xi/recommendations")
async def tactical(request: FixtureRequest, db: AsyncSession = Depends(get_db)):
    return await generate_tactical_xi(request.team_id, request.opposition_id, request.venue_id, request.eligible_player_ids, db, request.opposition_player_ids)

@router.post("/fantasy/recommendations")
async def fantasy(request: FixtureRequest, db: AsyncSession = Depends(get_db)):
    return await get_fantasy_suggestions(request.team_id, request.opposition_id, request.venue_id, request.eligible_player_ids, db)

@router.post("/claims/evaluate")
async def claim(request: ClaimRequest, db: AsyncSession = Depends(get_db)):
    return await evaluate_claim(request, db)
