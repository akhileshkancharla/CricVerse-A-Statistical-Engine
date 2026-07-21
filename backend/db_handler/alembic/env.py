from alembic import context
from sqlalchemy import engine_from_config, pool

from backend.db_handler.base import ALL_METADATA
import backend.db_handler.models  # noqa: F401
from backend.platform.config import get_settings

config = context.config
target_metadata = ALL_METADATA


def sync_database_url() -> str:
    return get_settings().migration_url.replace("postgresql+asyncpg://", "postgresql+psycopg://")


def include_name(name, type_, parent_names):
    if type_ == "schema":
        return name in {"raw_staging", "core", "analytics_core", "app_state"}
    return True


def run_migrations_offline():
    context.configure(
        url=sync_database_url(),
        target_metadata=target_metadata,
        include_schemas=True,
        include_name=include_name,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    configuration = config.get_section(config.config_ini_section) or {}
    configuration["sqlalchemy.url"] = sync_database_url()
    connectable = engine_from_config(configuration, prefix="sqlalchemy.", poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, include_schemas=True, include_name=include_name)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
