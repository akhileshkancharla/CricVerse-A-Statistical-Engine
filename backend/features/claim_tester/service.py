from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.player_hub.service import get_player_insights
from backend.features.venue_profiler.service import get_venue_profile
from backend.platform.errors import ValidationError


class ClaimStatus(StrEnum):
    PASS = "pass"
    REFUTED = "refuted"
    INCONCLUSIVE = "inconclusive"


class ClaimRequest(BaseModel):
    subject_type: str = Field(pattern="^(player|venue)$")
    subject_id: UUID
    metric: str
    comparator: str = Field(pattern="^(lt|lte|gt|gte)$")
    threshold: float


async def evaluate_claim(claim: ClaimRequest, db: AsyncSession) -> dict:
    if claim.subject_type == "player":
        insight = await get_player_insights(claim.subject_id, db)
        supported = {"batting_strike_rate": insight["career"]["strike_rate"], "bowling_economy": insight["career"]["bowling_economy"], "batting_prs": (insight["prs"] or {}).get("batting"), "bowling_prs": (insight["prs"] or {}).get("bowling")}
        sample = (insight["prs"] or {}).get("sample_balls", 0)
        subject = insight["name"]
    else:
        profile = await get_venue_profile(claim.subject_id, db)
        supported, sample, subject = profile.metrics, profile.match_count, str(profile.venue_id)
    if claim.metric not in supported:
        raise ValidationError(f"Unsupported metric for {claim.subject_type}: {claim.metric}")
    observed = supported[claim.metric]
    if observed is None or sample < 30:
        return {"status": ClaimStatus.INCONCLUSIVE, "summary": "Insufficient evidence for a reliable verdict.", "evidence": [{"metric": claim.metric, "observed": observed, "threshold": claim.threshold, "sample_size": sample, "subject": subject}]}
    passed = {"lt": observed < claim.threshold, "lte": observed <= claim.threshold, "gt": observed > claim.threshold, "gte": observed >= claim.threshold}[claim.comparator]
    return {"status": ClaimStatus.PASS if passed else ClaimStatus.REFUTED, "summary": f"{subject}: {claim.metric} is {observed} across {sample} observations.", "evidence": [{"metric": claim.metric, "observed": observed, "threshold": claim.threshold, "sample_size": sample, "subject": subject}]}
