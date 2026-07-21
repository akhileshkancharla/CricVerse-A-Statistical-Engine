"""Run with CRICVERSE_TEST_DATABASE=1 after `docker compose up -d postgres` and migration."""
import os
import shutil
import uuid
from pathlib import Path

import pytest
from sqlalchemy import text

from backend.db_handler.session import SessionFactory
from backend.features.pipeline.ingest import ingest_directory
from backend.features.prm_engine.calculator import recompute_prs
from backend.features.venue_profiler.analyzer import recompute_venue_profiles
from backend.features.venue_profiler.service import get_venue_profile
from backend.db_handler.models import Venue
from backend.features.player_hub.service import get_player_insights
from backend.features.tactical_xi.service import generate_tactical_xi
from backend.features.fantasy_assist.service import get_fantasy_suggestions
from backend.features.claim_tester.service import ClaimRequest, ClaimStatus, evaluate_claim
from backend.db_handler.models import Player
from sqlalchemy import select


pytestmark = pytest.mark.skipif(os.getenv("CRICVERSE_TEST_DATABASE") != "1", reason="requires disposable PostgreSQL database")


@pytest.mark.asyncio
async def test_postgres_ingestion_is_idempotent(tmp_path):
    source = next(iter(sorted(Path("data").glob("*.yaml"))))
    copied = tmp_path / f"integration-{uuid.uuid4().hex}.yaml"
    shutil.copy(source, copied)
    async with SessionFactory() as session:
        first, second = await ingest_directory(session, tmp_path), await ingest_directory(session, tmp_path)
        assert first["ingested"] == 1
        assert second["skipped"] == 1
        assert (await session.execute(text("SELECT count(*) FROM core.deliveries"))).scalar_one() >= 1
        assert (await recompute_prs(session))["players"] >= 1
        assert (await recompute_venue_profiles(session))["venues"] >= 1
        venue = (await session.execute(select(Venue).limit(1))).scalar_one()
        assert (await get_venue_profile(venue.id, session)).metrics["toss_sample_matches"] >= 0
        player = (await session.execute(select(Player).limit(1))).scalar_one()
        insight = await get_player_insights(player.id, session)
        assert insight["career"]["batting_runs"] >= 0
        players = (await session.execute(select(Player).limit(11))).scalars().all()
        ids = [item.id for item in players]
        tactical = await generate_tactical_xi(uuid.uuid4(), uuid.uuid4(), venue.id, ids, session)
        assert len(tactical["players"]) == 11
        fantasy = await get_fantasy_suggestions(uuid.uuid4(), uuid.uuid4(), venue.id, ids, session)
        assert fantasy["captain_candidates"]
        assert fantasy["core_picks"]
        verdict = await evaluate_claim(ClaimRequest(subject_type="player", subject_id=player.id, metric="batting_prs", comparator="gt", threshold=0), session)
        assert verdict["status"] in {ClaimStatus.PASS, ClaimStatus.REFUTED, ClaimStatus.INCONCLUSIVE}
