"""add code-owned identity resolution tables

Revision ID: 0002_identity_resolution
Revises: 0001_initial_schema
"""
from alembic import op
from backend.db_handler.models import IdentityCandidate, IdentityResolution, IdentityReviewTask, SourceIdentity

revision = "0002_identity_resolution"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    for table in (SourceIdentity.__table__, IdentityCandidate.__table__, IdentityResolution.__table__, IdentityReviewTask.__table__):
        table.create(bind, checkfirst=True)


def downgrade():
    bind = op.get_bind()
    for table in (IdentityReviewTask.__table__, IdentityResolution.__table__, IdentityCandidate.__table__, SourceIdentity.__table__):
        table.drop(bind, checkfirst=True)
