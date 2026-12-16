from logging.config import fileConfig

import alembic
from sqlalchemy import engine_from_config, pool

from app.db_migrations import get_database_url, get_target_metadata

# Obtém o proxy de contexto sem disparar falsos-positivos de análise estática no PyCharm
alembic_ctx = getattr(alembic, "context")

config = alembic_ctx.config
database_url = get_database_url()
config.set_main_option("sqlalchemy.url", database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = get_target_metadata()


def run_migrations_offline() -> None:
    alembic_ctx.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=database_url.startswith("sqlite"),
    )

    with alembic_ctx.begin_transaction():
        alembic_ctx.run_migrations()


def run_migrations_online() -> None:
    section = config.get_section(config.config_ini_section) or {}
    connectable = engine_from_config(
        section,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        is_sqlite = connection.dialect.name == "sqlite"
        alembic_ctx.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=is_sqlite,
        )

        with alembic_ctx.begin_transaction():
            alembic_ctx.run_migrations()


if alembic_ctx.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()