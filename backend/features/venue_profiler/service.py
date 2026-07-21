from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db_handler.models import VenueProfile
from backend.platform.errors import NotFoundError
from backend.features.prm_engine.rules import ALGORITHM_VERSION

async def get_venue_profile(venue_id, db: AsyncSession) -> VenueProfile:
    profile = (await db.execute(select(VenueProfile).where(VenueProfile.venue_id == venue_id, VenueProfile.algorithm_version == ALGORITHM_VERSION))).scalar_one_or_none()
    if not profile:
        raise NotFoundError("Venue profile is not available")
    return profile

async def get_venue_conditions(venue_id, db: AsyncSession) -> dict:
    return (await get_venue_profile(venue_id, db)).metrics
