"""Canonical reference-name policy used both during ingestion and cleanup jobs."""
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import Innings, Match, Team, Venue, VenueProfile


# These are spelling, punctuation, or renamed-ground aliases—not franchise rewrites.
VENUE_ALIASES = {
    "Arun Jaitley Stadium, Delhi": "Arun Jaitley Stadium",
    "Feroz Shah Kotla": "Arun Jaitley Stadium",
    "Brabourne Stadium, Mumbai": "Brabourne Stadium",
    "Dr DY Patil Sports Academy, Mumbai": "Dr DY Patil Sports Academy",
    "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium, Visakhapatnam": "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium",
    "Eden Gardens, Kolkata": "Eden Gardens",
    "Himachal Pradesh Cricket Association Stadium, Dharamsala": "Himachal Pradesh Cricket Association Stadium",
    "M Chinnaswamy Stadium, Bengaluru": "M Chinnaswamy Stadium",
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium",
    "MA Chidambaram Stadium": "MA Chidambaram Stadium, Chepauk",
    "MA Chidambaram Stadium, Chepauk, Chennai": "MA Chidambaram Stadium, Chepauk",
    "Maharashtra Cricket Association Stadium, Pune": "Maharashtra Cricket Association Stadium",
    "Punjab Cricket Association IS Bindra Stadium Chandigarh": "Punjab Cricket Association IS Bindra Stadium, Mohali",
    "Punjab Cricket Association IS Bindra Stadium, Mohali, Chandigarh": "Punjab Cricket Association IS Bindra Stadium, Mohali",
    "Punjab Cricket Association Stadium, Mohali": "Punjab Cricket Association IS Bindra Stadium, Mohali",
    "Rajiv Gandhi International Stadium": "Rajiv Gandhi International Stadium, Uppal",
    "Rajiv Gandhi International Stadium, Uppal, Hyderabad": "Rajiv Gandhi International Stadium, Uppal",
    "Sawai Mansingh Stadium, Jaipur": "Sawai Mansingh Stadium",
    "Wankhede Stadium, Mumbai": "Wankhede Stadium",
    "Zayed Cricket Stadium, Abu Dhabi": "Sheikh Zayed Stadium",
}

TEAM_ALIASES = {"Rising Pune Supergiants": "Rising Pune Supergiant"}


def canonical_venue_name(name: str) -> str:
    return VENUE_ALIASES.get(name.strip(), name.strip())


def canonical_team_name(name: str) -> str:
    return TEAM_ALIASES.get(name.strip(), name.strip())


async def normalize_reference_data(db: AsyncSession) -> dict[str, int]:
    """Merge known source aliases into canonical records while retaining raw YAML provenance."""
    venues_merged = teams_merged = 0
    for alias, canonical in VENUE_ALIASES.items():
        old = (await db.execute(select(Venue).where(Venue.name == alias))).scalar_one_or_none()
        if not old:
            continue
        current = (await db.execute(select(Venue).where(Venue.name == canonical))).scalar_one_or_none()
        if not current:
            old.name = canonical
            continue
        await db.execute(update(Match).where(Match.venue_id == old.id).values(venue_id=current.id))
        await db.execute(delete(VenueProfile).where(VenueProfile.venue_id == old.id))
        await db.delete(old)
        venues_merged += 1
    for alias, canonical in TEAM_ALIASES.items():
        old = (await db.execute(select(Team).where(Team.name == alias))).scalar_one_or_none()
        if not old:
            continue
        current = (await db.execute(select(Team).where(Team.name == canonical))).scalar_one_or_none()
        if not current:
            old.name = canonical
            continue
        await db.execute(update(Match).where(Match.team_a_id == old.id).values(team_a_id=current.id))
        await db.execute(update(Match).where(Match.team_b_id == old.id).values(team_b_id=current.id))
        await db.execute(update(Innings).where(Innings.batting_team_id == old.id).values(batting_team_id=current.id))
        await db.delete(old)
        teams_merged += 1
    await db.commit()
    return {"venues_merged": venues_merged, "teams_merged": teams_merged}
