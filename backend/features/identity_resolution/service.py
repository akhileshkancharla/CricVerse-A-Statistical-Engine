from datetime import datetime, timezone
import re
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import IdentityCandidate, IdentityResolution, IdentityReviewTask, Player, PlayerAlias, SourceIdentity
from backend.platform.errors import NotFoundError, ValidationError

ALGORITHM_VERSION = "identity-v1"


def normalize_name(name: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", name.lower()).split())


def candidate_score(source_name: str, player_name: str) -> tuple[float, str]:
    source, player = normalize_name(source_name), normalize_name(player_name)
    if source == player:
        return 1.0, "normalized_exact"
    if source.split() and player.split() and source.split()[-1] == player.split()[-1] and source[0] == player[0]:
        return 0.70, "initial_surname"
    return 0.0, "none"


async def register_source_identity(db: AsyncSession, source_system: str, external_id: str, source_name: str, payload: dict | None = None) -> SourceIdentity:
    existing = (await db.execute(select(SourceIdentity).where(SourceIdentity.source_system == source_system, SourceIdentity.external_id == external_id))).scalar_one_or_none()
    if existing:
        return existing
    identity = SourceIdentity(source_system=source_system, external_id=external_id, source_name=source_name, normalized_name=normalize_name(source_name), payload=payload or {})
    db.add(identity)
    await db.flush()
    return identity


async def propose_candidates(db: AsyncSession, identity_id: UUID) -> list[IdentityCandidate]:
    identity = await db.get(SourceIdentity, identity_id)
    if not identity:
        raise NotFoundError("Source identity not found")
    players = (await db.execute(select(Player))).scalars().all()
    candidates = []
    for player in players:
        score, rule = candidate_score(identity.source_name, player.display_name)
        if score == 0:
            continue
        candidate = (await db.execute(select(IdentityCandidate).where(IdentityCandidate.source_identity_id == identity.id, IdentityCandidate.player_id == player.id, IdentityCandidate.algorithm_version == ALGORITHM_VERSION))).scalar_one_or_none()
        if not candidate:
            candidate = IdentityCandidate(source_identity_id=identity.id, player_id=player.id, score=score, rule=rule, algorithm_version=ALGORITHM_VERSION, evidence={"source_name": identity.source_name, "canonical_name": player.display_name})
            db.add(candidate)
        candidates.append(candidate)
    existing_task = (await db.execute(select(IdentityReviewTask).where(IdentityReviewTask.source_identity_id == identity.id))).scalar_one_or_none()
    if not existing_task:
        db.add(IdentityReviewTask(source_identity_id=identity.id))
    await db.flush()
    return candidates


async def resolve_identity(db: AsyncSession, identity_id: UUID, player_id: UUID, reviewer: str, rationale: str) -> IdentityResolution:
    identity, player = await db.get(SourceIdentity, identity_id), await db.get(Player, player_id)
    if not identity or not player:
        raise NotFoundError("Identity or player not found")
    if (await db.execute(select(IdentityResolution).where(IdentityResolution.source_identity_id == identity_id))).scalar_one_or_none():
        raise ValidationError("Identity already has an immutable approved resolution")
    resolution = IdentityResolution(source_identity_id=identity_id, player_id=player_id, resolution_type="reviewed", confidence="human_approved", approved_by=reviewer, rationale=rationale)
    db.add(resolution)
    db.add(PlayerAlias(player_id=player_id, alias=identity.source_name, source=identity.source_system, confidence="reviewed"))
    task = (await db.execute(select(IdentityReviewTask).where(IdentityReviewTask.source_identity_id == identity_id))).scalar_one_or_none()
    if task:
        task.status, task.reviewer, task.decision_reason, task.resolved_at = "resolved", reviewer, rationale, datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(resolution)
    return resolution
