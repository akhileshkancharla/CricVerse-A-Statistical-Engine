"""Run one queued job. Schedule this process separately from the API server."""
import asyncio
from pathlib import Path

from backend.db_handler.session import SessionFactory
from backend.features.pipeline.ingest import ingest_directory
from backend.features.prm_engine.calculator import recompute_prs
from backend.features.venue_profiler.analyzer import recompute_venue_profiles
from backend.features.player_metadata.service import import_player_metadata_file, propose_metadata_candidates
from backend.features.pipeline.reference_data import normalize_reference_data
from backend.platform.config import get_settings
from backend.platform.jobs import claim_next_job, finish_job


async def main() -> None:
    async with SessionFactory() as session:
        job = await claim_next_job(session)
        if not job:
            return
        try:
            if job.job_type == "ingest":
                summary = await ingest_directory(session, Path(job.payload.get("directory", get_settings().data_dir)))
                job.payload = {**job.payload, "summary": summary}
                await session.commit()
            elif job.job_type == "recompute_prs":
                job.payload = {**job.payload, "summary": await recompute_prs(session)}
                await session.commit()
            elif job.job_type == "recompute_venues":
                job.payload = {**job.payload, "summary": await recompute_venue_profiles(session)}
                await session.commit()
            elif job.job_type == "normalize_reference_data":
                job.payload = {**job.payload, "summary": await normalize_reference_data(session)}
                await session.commit()
            elif job.job_type == "import_player_metadata_file":
                path = Path(job.payload.get("path", get_settings().player_metadata_file))
                job.payload = {**job.payload, "summary": await import_player_metadata_file(session, path)}
                await session.commit()
            elif job.job_type == "propose_metadata_candidates":
                job.payload = {**job.payload, "summary": await propose_metadata_candidates(session)}
                await session.commit()
            elif job.job_type == "refresh_caches":
                job.payload = {**job.payload, "message": "No-op until a cache or reconciliation policy is configured"}
                await session.commit()
            await finish_job(session, job.id)
        except Exception as exc:
            job_id = job.id
            await session.rollback()
            await finish_job(session, job_id, str(exc))
            raise


if __name__ == "__main__":
    asyncio.run(main())
