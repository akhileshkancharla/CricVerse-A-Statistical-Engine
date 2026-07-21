"""Import a checked-in player-metadata snapshot without guessing identity."""
from datetime import datetime, timezone
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import IdentityCandidate, IdentityReviewTask, ImportRun, Player, PlayerAlias, SourceIdentity
from backend.features.identity_resolution.service import ALGORITHM_VERSION, normalize_name
from backend.platform.errors import ValidationError


def _records_from_file(path: Path) -> list[dict]:
    if not path.is_file():
        raise ValidationError(f"Player metadata file was not found: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"Player metadata file is not valid JSON: {exc.msg}") from exc
    records = payload.get("data") if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValidationError("Player metadata file must contain a top-level data list")
    return [record for record in records if isinstance(record, dict)]


async def import_player_metadata_file(db: AsyncSession, path: Path) -> dict[str, int]:
    """Load a saved provider response with full provenance and no name merge.

    This deliberately registers provider identities only. Candidate generation and every
    resolution remain separate, reviewable operations after Cricsheet players exist.
    """
    records = _records_from_file(path)
    run = ImportRun(kind="player_metadata_file", status="running", input_version=f"metadata-file:{path.name}")
    db.add(run)
    await db.flush()
    external_ids = [str(record["id"]) for record in records if record.get("id") is not None]
    known = set((await db.execute(select(SourceIdentity.external_id).where(SourceIdentity.source_system == "sportsmonk_snapshot", SourceIdentity.external_id.in_(external_ids)))).scalars())
    registered = skipped = invalid = 0
    for record in records:
        external_id = record.get("id")
        name = record.get("fullname") or record.get("name")
        if external_id is None or not isinstance(name, str) or not name.strip():
            invalid += 1
            continue
        external_id = str(external_id)
        if external_id in known:
            skipped += 1
            continue
        db.add(SourceIdentity(source_system="sportsmonk_snapshot", external_id=external_id, source_name=name.strip(), normalized_name=" ".join(name.lower().split()), payload=record))
        known.add(external_id)
        registered += 1
        if registered % 500 == 0:
            await db.flush()
    summary = {"received": len(records), "registered": registered, "skipped": skipped, "invalid": invalid, "candidate_matches": 0}
    run.status, run.summary, run.finished_at = "completed", summary, datetime.now(timezone.utc)
    await db.commit()
    return summary


async def propose_metadata_candidates(db: AsyncSession) -> dict[str, int]:
    """Create only exact, review-required player-metadata candidates in bulk.

    This avoids the historical O(players × provider-records) waterfall. A collision
    stays a multi-candidate task; no result is applied to a canonical player here.
    """
    players = (await db.execute(select(Player))).scalars().all()
    aliases = (await db.execute(select(PlayerAlias))).scalars().all()
    names: dict[str, set] = {}
    for player in players:
        names.setdefault(normalize_name(player.display_name), set()).add(player.id)
    for alias in aliases:
        names.setdefault(normalize_name(alias.alias), set()).add(alias.player_id)
    identities = (await db.execute(select(SourceIdentity).where(SourceIdentity.source_system == "sportsmonk_snapshot"))).scalars().all()
    existing = set((await db.execute(select(IdentityCandidate.source_identity_id).where(IdentityCandidate.algorithm_version == ALGORITHM_VERSION))).scalars())
    task_ids = set((await db.execute(select(IdentityReviewTask.source_identity_id))).scalars())
    candidates = tasks = ambiguous = 0
    for identity in identities:
        if identity.id in existing:
            continue
        matches = names.get(identity.normalized_name, set())
        if not matches:
            continue
        if len(matches) > 1:
            ambiguous += 1
        for player_id in matches:
            db.add(IdentityCandidate(source_identity_id=identity.id, player_id=player_id, score=1.0, rule="normalized_exact", algorithm_version=ALGORITHM_VERSION, evidence={"source_name": identity.source_name, "canonical_name_match": True}))
            candidates += 1
        if identity.id not in task_ids:
            db.add(IdentityReviewTask(source_identity_id=identity.id))
            tasks += 1
    await db.commit()
    return {"source_identities": len(identities), "candidates": candidates, "review_tasks": tasks, "ambiguous_identities": ambiguous}
