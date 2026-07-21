from uuid import UUID
from pydantic import BaseModel, Field


class FixtureRequest(BaseModel):
    team_id: UUID
    opposition_id: UUID
    venue_id: UUID
    eligible_player_ids: list[UUID] = Field(min_length=11, max_length=30)
    opposition_player_ids: list[UUID] = Field(default_factory=list, max_length=30)


class JobRequest(BaseModel):
    job_type: str = Field(pattern="^(ingest|recompute_prs|recompute_venues|normalize_reference_data|refresh_caches|import_player_metadata_file|propose_metadata_candidates)$")
    payload: dict = Field(default_factory=dict)


class IdentityResolutionRequest(BaseModel):
    player_id: UUID
    reviewer: str = Field(min_length=2, max_length=128)
    rationale: str = Field(min_length=5, max_length=1000)


class ErrorResponse(BaseModel):
    code: str
    message: str
    trace_id: str
