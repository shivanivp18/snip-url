
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.db import Base, DATABASE_URL
import app.models  # Registers all SQLAlchemy models
import os

# Alembic configuration
config = context.config

# Use the same MySQL connection as FastAPI

# Use the development database by default.
migration_url = DATABASE_URL

# Allow an explicit, restricted test database target.
target_db = os.getenv("SNIP_ALEMBIC_DATABASE")

if target_db is not None:
    if target_db != "snip_url_test":
        raise RuntimeError(
            "Only snip_url_test is permitted as an override"
        )

    if DATABASE_URL.database != "snip_url":
        raise RuntimeError(
            "Unexpected source database configuration"
        )

    migration_url = DATABASE_URL.set(
        database="snip_url_test"
    )

config.set_main_option(
    "sqlalchemy.url",
    migration_url.render_as_string(
        hide_password=False
    ).replace("%", "%%"),
)

# Configure logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Metadata for migration autogeneration
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Generate SQL without connecting to MySQL."""
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against the MySQL database."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
