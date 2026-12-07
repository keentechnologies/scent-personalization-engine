from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context
from app.core.config import settings


from app.models.user import Role, User, UserRoleMapping
from app.models.quiz import (
    ClimateScoreTable,
    GenderScoreTable,
    GenderScoreTableHistory,
    OccasionTable,
    OccasionTableHistory,
    PerceptionScoreTable,
    PerceptionScoreTableHistory,
    PersonalityScoreTable,
    PersonalityScoreTableHistory,
    SensitivityFilter,
    SensitivityFilterHistory,
)
from app.models.session import UserSession
from app.models.pincode_reference_data import (
    MasterZoneClimateTable,
    MasterZoneTable,
    PincodeCityStateMappingTable,
    PincodeZoneidMappingTable,
)
from app.models.accord_scoring.reference.master_accord_table import MasterAccordTable
from app.models.accord_scoring.reference.master_personality_accord_mapping import MasterPersonalityAccordMapping
from app.models.accord_scoring.reference.master_personality_table import MasterPersonalityTable
from app.models.accord_scoring.reference.master_gender_table import MasterGenderTable
from app.models.accord_scoring.reference.master_perception_table import MasterPerceptionTable
from app.models.accord_scoring.reference.master_perception_accord_mapping import MasterPerceptionAccordMapping
from app.models.accord_scoring.reference.master_sensitivity_table import MasterSensitivityTable
from app.models.accord_scoring.reference.master_sensitivity_accord_mapping import MasterSensitivityAccordMapping
from app.models.accord_scoring.reference.master_climate_table import MasterClimateTable
from app.models.accord_scoring.reference.master_climate_accord_mapping import MasterClimateAccordMapping
from app.models.accord_scoring.user_accord_score_table import UserAccordScoreTable
from app.models.recommendation import FinalUserRecommendation
from app.models.cart import CartActivityTrace, CartItem, PreCartItem
from app.models.pricing import PriceConfig
from app.models.address import Address, UserAddress
from app.models.order import Order, OrderItem
from app.models.discounts import Coupon, CouponRedemption
from app.models.ops.user_credentials import OpsUserCredential







# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL
)

# Interpret the config file for Python logging.
# Keep existing loggers (FastAPI, Uvicorn, bootstrap) active!
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
# target_metadata = None
from app.models.base import Base
target_metadata = Base.metadata
# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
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
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
