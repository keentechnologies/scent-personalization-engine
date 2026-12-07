import logging
import sys
import time
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.core.config import settings
from app.database.connection import engine, SessionLocal

# Import models to check seeding status
from app.models.accord_scoring.reference.master_accord_table import MasterAccordTable
from app.models.accord_scoring.reference.master_climate_table import MasterClimateTable
from app.models.accord_scoring.reference.master_gender_table import MasterGenderTable
from app.models.accord_scoring.reference.master_perception_table import MasterPerceptionTable
from app.models.accord_scoring.reference.master_personality_table import MasterPersonalityTable
from app.models.accord_scoring.reference.master_sensitivity_table import MasterSensitivityTable
from app.models.pincode_reference_data import MasterZoneTable

logger = logging.getLogger("app.database.bootstrap")

# Project directories via pathlib
BACKEND_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"
ALEMBIC_DIR = BACKEND_DIR / "alembic"


def wait_for_db(max_retries: int = 10, delay_seconds: int = 2):
    """Wait for the database connection to be ready before proceeding."""
    logger.info("Connecting to the database...")

    for attempt in range(1, max_retries + 1):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
                logger.info("Database connection established successfully.")
                return True
        except Exception as e:
            logger.warning("Database connection attempt %d/%d failed: %s", attempt, max_retries, e)
            if attempt < max_retries:
                time.sleep(delay_seconds)
            else:
                logger.error("Could not connect to the database after %d attempts. Exiting.", max_retries)
                raise e


def run_migrations():
    """Programmatically run Alembic migrations up to head."""
    logger.info("Running database migrations...")

    if not ALEMBIC_INI.exists():
        logger.error("alembic.ini not found at %s", ALEMBIC_INI)
        raise FileNotFoundError(f"alembic.ini not found at {ALEMBIC_INI}")

    alembic_cfg = Config(str(ALEMBIC_INI))
    alembic_cfg.set_main_option("script_location", str(ALEMBIC_DIR))

    try:
        command.upgrade(alembic_cfg, "head")
        logger.info("Database migrations applied successfully.")
    except Exception as e:
        logger.error("Error applying database migrations: %s", e)
        raise e


def check_and_seed_db():
    """Check if the database needs seeding, and seed it if any master table is empty."""
    logger.info("Checking database seeding status...")

    master_tables = [
        MasterAccordTable,
        MasterClimateTable,
        MasterGenderTable,
        MasterPerceptionTable,
        MasterPersonalityTable,
        MasterSensitivityTable,
        MasterZoneTable,
    ]

    needs_seeding = False
    try:
        with SessionLocal() as session:
            for table in master_tables:
                row = session.query(table).first()
                if row is None:
                    logger.info("Table '%s' is empty. Master seeding is required.", table.__tablename__)
                    needs_seeding = True
                    break
    except Exception as e:
        logger.warning("Error checking table contents (%s). Triggering seeder safeguard.", e)
        needs_seeding = True

    if needs_seeding:
        logger.info("Seeding database master tables...")
        from app.database.seeds import run_all

        try:
            run_all(exit_on_finish=False)
            logger.info("Database seeded successfully.")
        except Exception as e:
            logger.error("Error during database seeding: %s", e)
            raise e
    else:
        logger.info("Database is already fully seeded. Skipping seeding.")


def bootstrap_database():
    """Run full initialization sequence on startup: wait for DB, run migrations, and seed if needed."""
    wait_for_db()

    if settings.AUTO_MIGRATE:
        run_migrations()
    else:
        logger.info("AUTO_MIGRATE is disabled. Skipping startup migrations.")

    if settings.AUTO_SEED:
        check_and_seed_db()
    else:
        logger.info("AUTO_SEED is disabled. Skipping startup seeding.")
