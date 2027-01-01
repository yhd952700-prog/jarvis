# alembic/env.py
# Alembic environment configuration for Jarvis AI OS

import sys
import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import our config manager to get database URL
from src.config_manager import get_config

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    # ``fileConfig`` defaults to ``disable_existing_loggers=True``, which
    # permanently disables every logger that already exists in the process.
    # That is invisible in a one-shot CLI, but when alembic runs *in-process*
    # (tests, or an embedded migration on startup) it silences the whole
    # application from then on -- and ``caplog.at_level()`` cannot re-enable a
    # disabled logger. Keep existing loggers intact.
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Add your model's MetaData object here for 'autogenerate' support
from src.integrations.orm_models import Base
target_metadata = Base.metadata

# Runtime tables/indexes owned by raw-SQL stores are registered in
# db_only_tables (single authority); exclude exactly those from
# autogenerate so it never proposes dropping them
# (database-a3d848e81f62). Unregistered drift still surfaces.
from src.integrations.db_only_tables import autogenerate_include_object

# Get database URL from config manager
#: 默认库名（改名后）。老版本默认库 ``liuhao_ai_os.db`` 只作回退：
#: 新库文件不存在、旧库文件存在时用旧库（不丢数据），见下。
_DEFAULT_DB_URL = 'sqlite:///./jarvis_ai_os.db'
_LEGACY_DB_URL = 'sqlite:///./liuhao_ai_os.db'


def get_database_url():
    """Get database URL from config manager with environment variable override.

    Judgement delegates to migration_value: a shadow-blank or
    malformed DATABASE_URL was returned raw and alembic would
    migrate a different database than the one named, or crash
    obscurely (alembic-check). Refused values fail loudly here
    and are never echoed.
    """
    from src.common.migration_value import database_url_or_none

    config_manager = get_config()
    # Priority: env var > config file > default
    db_url = os.environ.get('DATABASE_URL')
    if db_url:
        judged = database_url_or_none(db_url)
        if judged is None:
            raise RuntimeError(
                'DATABASE_URL is not a judgeable database URL; '
                'refusing to migrate an unnamed database')
        return judged
    url = database_url_or_none(
        config_manager.get('database_url', _DEFAULT_DB_URL))
    if url is None:
        raise RuntimeError(
            'configured database_url is not a judgeable database '
            'URL; refusing to migrate an unnamed database')
    if (
        url == _DEFAULT_DB_URL
        and not os.path.exists('./jarvis_ai_os.db')
        and os.path.isfile('./liuhao_ai_os.db')
    ):
        return _LEGACY_DB_URL
    return url

# Set the database URL in alembic config
config.set_main_option('sqlalchemy.url', get_database_url())

def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        include_object=autogenerate_include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    # Choose-one (H database-81273415): migrations are SQLAlchemy's
    # job, connections still open through the single discipline entry.
    from src.common.sqlite_connection import sqlalchemy_sqlite_engine_kwargs
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        **sqlalchemy_sqlite_engine_kwargs(get_database_url()),
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            compare_server_default=True,
            include_object=autogenerate_include_object,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
