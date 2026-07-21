"""remove obsolete staging storage

Revision ID: 0005_remove_legacy_records
Revises: 0004_analytics_splits
"""
from alembic import op

revision = "0005_remove_legacy_records"
down_revision = "0004_analytics_splits"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("DROP TABLE IF EXISTS raw_staging.legacy_records")


def downgrade():
    # Obsolete storage is intentionally not recreated.
    pass
