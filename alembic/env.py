import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlmodel import SQLModel

# Make sure app/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config.settings import settings  # noqa: E402

# Import all models so SQLModel metadata is populated before migrations run.
# Each new model file must be imported here for Alembic to detect it.
from app.persistence.models.company import CompanyInventoryModel, CompanyModel  # noqa: F401
from app.persistence.models.company_charge import CompanyChargeModel  # noqa: F401
from app.persistence.models.event import EventModel  # noqa: F401
from app.persistence.models.product import ProductModel  # noqa: F401
from app.persistence.models.product_category import ProductCategoryModel  # noqa: F401
from app.persistence.models.supplier import SupplierModel, SupplierStockModel  # noqa: F401
from app.persistence.models.tick_log import TickLogModel  # noqa: F401
from app.persistence.models.transaction import TransactionModel  # noqa: F401

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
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
    from sqlalchemy import engine_from_config, pool

    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
