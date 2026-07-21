"""link source files to ingestion runs

Revision ID: 0003_ingestion_audit
Revises: 0002_identity_resolution
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_ingestion_audit"
down_revision = "0002_identity_resolution"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("source_files", schema="raw_staging")}
    if "import_run_id" not in columns:
        op.add_column("source_files", sa.Column("import_run_id", sa.Uuid(), nullable=True), schema="raw_staging")
        op.create_foreign_key("fk_source_files_import_run", "source_files", "import_runs", ["import_run_id"], ["id"], source_schema="raw_staging", referent_schema="raw_staging")
        op.create_index("ix_raw_staging_source_files_import_run_id", "source_files", ["import_run_id"], schema="raw_staging")


def downgrade():
    op.drop_index("ix_raw_staging_source_files_import_run_id", table_name="source_files", schema="raw_staging")
    op.drop_constraint("fk_source_files_import_run", "source_files", schema="raw_staging", type_="foreignkey")
    op.drop_column("source_files", "import_run_id", schema="raw_staging")
