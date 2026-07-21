import secrets
from uuid import UUID
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.db_handler.models import JobRun
from backend.db_handler.session import get_db
from backend.gateway.schemas.contracts import JobRequest
from backend.platform.config import get_settings
from backend.platform.jobs import submit_job
from backend.db_handler.models import IdentityReviewTask, SourceIdentity
from backend.features.identity_resolution.service import resolve_identity
from backend.gateway.schemas.contracts import IdentityResolutionRequest

router = APIRouter(prefix="/admin", tags=["operator jobs"])

def require_operator(authorization: str | None = Header(default=None)):
    expected = f"Bearer {get_settings().operator_token}"
    if not authorization or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Operator token required")

@router.post("/jobs", dependencies=[Depends(require_operator)], status_code=202)
async def create_job(request: JobRequest, db: AsyncSession = Depends(get_db)):
    job = await submit_job(db, request.job_type, request.payload)
    return {"id": job.id, "status": job.status, "job_type": job.job_type}

@router.get("/jobs/{job_id}", dependencies=[Depends(require_operator)])
async def job_status(job_id: UUID, db: AsyncSession = Depends(get_db)):
    job = await db.get(JobRun, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"id": job.id, "status": job.status, "job_type": job.job_type, "error": job.error, "payload": job.payload}

@router.get("/identity-reviews", dependencies=[Depends(require_operator)])
async def identity_reviews(db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(IdentityReviewTask, SourceIdentity).join(SourceIdentity, IdentityReviewTask.source_identity_id == SourceIdentity.id).where(IdentityReviewTask.status == "open").order_by(IdentityReviewTask.created_at))).all()
    return [{"task_id": task.id, "identity_id": identity.id, "source_system": identity.source_system, "external_id": identity.external_id, "source_name": identity.source_name} for task, identity in rows]

@router.post("/identity-reviews/{identity_id}/resolve", dependencies=[Depends(require_operator)])
async def resolve_identity_review(identity_id: UUID, request: IdentityResolutionRequest, db: AsyncSession = Depends(get_db)):
    item = await resolve_identity(db, identity_id, request.player_id, request.reviewer, request.rationale)
    return {"resolution_id": item.id, "identity_id": item.source_identity_id, "player_id": item.player_id, "status": "resolved"}
