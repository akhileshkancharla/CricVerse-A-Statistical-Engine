"""create CricVerse owned schemas and tables

Revision ID: 0001_initial_schema
"""
from alembic import op
from sqlalchemy import text

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    for schema in ("raw_staging", "core", "analytics_core", "app_state"):
        op.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
    # Keep this historical migration explicit: later models must not be created here.
    from backend.db_handler.models import (
        Delivery, ImportRun, Innings, JobRun, Match, Player,
        PlayerAlias, PlayerPrs, SourceFile, Team, ValidationFinding, Venue,
        VenueProfile,
    )
    for table in (ImportRun, SourceFile, ValidationFinding, Player,
                  PlayerAlias, Team, Venue, Match, Innings, Delivery, PlayerPrs,
                  VenueProfile, JobRun):
        table.__table__.create(op.get_bind(), checkfirst=True)
    op.create_foreign_key("fk_matches_source_file", "matches", "source_files", ["source_file_id"], ["id"], source_schema="core", referent_schema="raw_staging")
    op.create_foreign_key("fk_prs_player", "player_prs_scores", "players", ["player_id"], ["id"], source_schema="analytics_core", referent_schema="core")
    op.create_foreign_key("fk_venue_profile_venue", "venue_profiles", "venues", ["venue_id"], ["id"], source_schema="analytics_core", referent_schema="core")


def downgrade():
    for schema in ("app_state", "analytics_core", "core", "raw_staging"):
        op.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
