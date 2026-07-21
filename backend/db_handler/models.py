"""Code-owned database model registry. Import this module before Alembic autogeneration."""
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.db_handler.base import BaseAnalytics, BaseAppState, BaseCore, BaseStaging


def uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, default=uuid.uuid4)


class SourceFile(BaseStaging):
    __tablename__ = "source_files"
    id: Mapped[uuid.UUID] = uuid_pk()
    relative_path: Mapped[str] = mapped_column(String(512), unique=True)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    parser_version: Mapped[str] = mapped_column(String(32))
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    import_run_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("raw_staging.import_runs.id"), index=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ImportRun(BaseStaging):
    __tablename__ = "import_runs"
    id: Mapped[uuid.UUID] = uuid_pk()
    kind: Mapped[str] = mapped_column(String(40), index=True)
    status: Mapped[str] = mapped_column(String(24), index=True)
    input_version: Mapped[str] = mapped_column(String(128))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class ValidationFinding(BaseStaging):
    __tablename__ = "validation_findings"
    id: Mapped[uuid.UUID] = uuid_pk()
    import_run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("raw_staging.import_runs.id"), index=True)
    severity: Mapped[str] = mapped_column(String(16))
    code: Mapped[str] = mapped_column(String(80), index=True)
    source_path: Mapped[str | None] = mapped_column(String(512))
    detail: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Player(BaseCore):
    __tablename__ = "players"
    id: Mapped[uuid.UUID] = uuid_pk()
    display_name: Mapped[str] = mapped_column(String(255), index=True)
    cricsheet_id: Mapped[str | None] = mapped_column(String(64), unique=True, index=True)
    biography: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class PlayerAlias(BaseCore):
    __tablename__ = "player_aliases"
    id: Mapped[uuid.UUID] = uuid_pk()
    player_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.players.id"), index=True)
    alias: Mapped[str] = mapped_column(String(255), index=True)
    source: Mapped[str] = mapped_column(String(64), default="cricsheet")
    confidence: Mapped[str] = mapped_column(String(16), default="verified")
    __table_args__ = (UniqueConstraint("player_id", "alias", "source"),)


class SourceIdentity(BaseCore):
    """An identity supplied by an external system, never a guessed canonical player."""
    __tablename__ = "source_identities"
    id: Mapped[uuid.UUID] = uuid_pk()
    source_system: Mapped[str] = mapped_column(String(64))
    external_id: Mapped[str] = mapped_column(String(255))
    source_name: Mapped[str] = mapped_column(String(255), index=True)
    normalized_name: Mapped[str] = mapped_column(String(255), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    __table_args__ = (UniqueConstraint("source_system", "external_id"),)


class IdentityCandidate(BaseCore):
    __tablename__ = "identity_candidates"
    id: Mapped[uuid.UUID] = uuid_pk()
    source_identity_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.source_identities.id"), index=True)
    player_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.players.id"), index=True)
    score: Mapped[float] = mapped_column(Float)
    rule: Mapped[str] = mapped_column(String(64))
    algorithm_version: Mapped[str] = mapped_column(String(32))
    evidence: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(24), default="proposed")
    __table_args__ = (UniqueConstraint("source_identity_id", "player_id", "algorithm_version"),)


class IdentityResolution(BaseCore):
    __tablename__ = "identity_resolutions"
    id: Mapped[uuid.UUID] = uuid_pk()
    source_identity_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.source_identities.id"), unique=True)
    player_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.players.id"), index=True)
    resolution_type: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[str] = mapped_column(String(24))
    approved_by: Mapped[str] = mapped_column(String(128))
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    rationale: Mapped[str | None] = mapped_column(Text)


class IdentityReviewTask(BaseCore):
    __tablename__ = "identity_review_tasks"
    id: Mapped[uuid.UUID] = uuid_pk()
    source_identity_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.source_identities.id"), unique=True)
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    reviewer: Mapped[str | None] = mapped_column(String(128))
    decision_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Team(BaseCore):
    __tablename__ = "teams"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(255), unique=True)
    franchise_lineage: Mapped[str | None] = mapped_column(String(255))


class Venue(BaseCore):
    __tablename__ = "venues"
    id: Mapped[uuid.UUID] = uuid_pk()
    name: Mapped[str] = mapped_column(String(255), unique=True)
    city: Mapped[str | None] = mapped_column(String(255))


class Match(BaseCore):
    __tablename__ = "matches"
    id: Mapped[uuid.UUID] = uuid_pk()
    source_match_id: Mapped[str] = mapped_column(String(80), unique=True)
    source_file_id: Mapped[uuid.UUID] = mapped_column(Uuid, unique=True)
    match_date: Mapped[date | None] = mapped_column(Date)
    season: Mapped[str | None] = mapped_column(String(32), index=True)
    venue_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.venues.id"), index=True)
    team_a_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.teams.id"))
    team_b_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.teams.id"))
    outcome: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Innings(BaseCore):
    __tablename__ = "innings"
    id: Mapped[uuid.UUID] = uuid_pk()
    match_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.matches.id"), index=True)
    number: Mapped[int] = mapped_column(Integer)
    batting_team_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.teams.id"))
    target_runs: Mapped[int | None] = mapped_column(Integer)
    target_balls: Mapped[int | None] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint("match_id", "number"),)


class Delivery(BaseCore):
    __tablename__ = "deliveries"
    id: Mapped[uuid.UUID] = uuid_pk()
    innings_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("core.innings.id"), index=True)
    sequence: Mapped[int] = mapped_column(Integer)
    over_number: Mapped[int] = mapped_column(Integer)
    ball_label: Mapped[str] = mapped_column(String(16))
    legal_ball_number: Mapped[int] = mapped_column(Integer)
    batter_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.players.id"), index=True)
    bowler_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.players.id"), index=True)
    non_striker_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("core.players.id"))
    batter_runs: Mapped[int] = mapped_column(Integer, default=0)
    total_runs: Mapped[int] = mapped_column(Integer, default=0)
    extras: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    wickets: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    is_legal: Mapped[bool] = mapped_column(Boolean)
    __table_args__ = (UniqueConstraint("innings_id", "sequence"), Index("ix_delivery_match_context", "innings_id", "over_number", "legal_ball_number"))


class PlayerPrs(BaseAnalytics):
    __tablename__ = "player_prs_scores"
    id: Mapped[uuid.UUID] = uuid_pk()
    player_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    algorithm_version: Mapped[str] = mapped_column(String(32), index=True)
    sample_balls: Mapped[int] = mapped_column(Integer)
    batting_prs: Mapped[float | None] = mapped_column(Float)
    bowling_prs: Mapped[float | None] = mapped_column(Float)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("player_id", "algorithm_version"),)


class PlayerPressureSplit(BaseAnalytics):
    __tablename__ = "player_pressure_splits"
    id: Mapped[uuid.UUID] = uuid_pk()
    player_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    algorithm_version: Mapped[str] = mapped_column(String(32), index=True)
    discipline: Mapped[str] = mapped_column(String(16))
    zone: Mapped[str] = mapped_column(String(16))
    balls: Mapped[int] = mapped_column(Integer, default=0)
    runs: Mapped[int] = mapped_column(Integer, default=0)
    wickets: Mapped[int] = mapped_column(Integer, default=0)
    dots: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (UniqueConstraint("player_id", "algorithm_version", "discipline", "zone"),)


class VenueProfile(BaseAnalytics):
    __tablename__ = "venue_profiles"
    id: Mapped[uuid.UUID] = uuid_pk()
    venue_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    algorithm_version: Mapped[str] = mapped_column(String(32))
    match_count: Mapped[int] = mapped_column(Integer)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint("venue_id", "algorithm_version"),)


class JobRun(BaseAppState):
    __tablename__ = "job_runs"
    id: Mapped[uuid.UUID] = uuid_pk()
    job_type: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(24), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    attempt: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
