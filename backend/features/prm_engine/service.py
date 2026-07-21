from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import PlayerPrs
from backend.platform.errors import NotFoundError
from backend.features.prm_engine.rules import ALGORITHM_VERSION


async def get_player_prs(player_id, db: AsyncSession) -> PlayerPrs:
    score = (await db.execute(select(PlayerPrs).where(PlayerPrs.player_id == player_id, PlayerPrs.algorithm_version == ALGORITHM_VERSION))).scalar_one_or_none()
    if not score:
        raise NotFoundError("PRS is not available for this player")
    return score
