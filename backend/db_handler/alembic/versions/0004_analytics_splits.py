"""persist player pressure-zone splits

Revision ID: 0004_analytics_splits
Revises: 0003_ingestion_audit
"""
from alembic import op
from backend.db_handler.models import PlayerPressureSplit

revision = "0004_analytics_splits"
down_revision = "0003_ingestion_audit"
branch_labels = None
depends_on = None


def upgrade():
    PlayerPressureSplit.__table__.create(op.get_bind(), checkfirst=True)
    op.create_foreign_key("fk_pressure_split_player", "player_pressure_splits", "players", ["player_id"], ["id"], source_schema="analytics_core", referent_schema="core")


def downgrade():
    PlayerPressureSplit.__table__.drop(op.get_bind(), checkfirst=True)
