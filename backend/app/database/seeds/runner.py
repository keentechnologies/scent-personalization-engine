import sys
import logging

from app.database.seeds.load_master_accord_table import load_master_accord_table
from app.database.seeds.load_master_climate_table import load_master_climate_table
from app.database.seeds.load_master_gender_table import load_master_gender_table
from app.database.seeds.load_master_perception_table import load_master_perception_table
from app.database.seeds.load_master_personality_table import load_master_personality_table
from app.database.seeds.load_master_sensitivity_table import load_master_sensitivity_table
from app.database.seeds.load_master_zone_table import load_master_zone_table

from app.database.seeds.load_master_climate_accord_mapping import load_master_climate_accord_mapping
from app.database.seeds.load_master_perception_accord_mapping import load_master_perception_accord_mapping
from app.database.seeds.load_master_personality_accord_mapping import load_master_personality_accord_mapping
from app.database.seeds.load_master_sensitivity_accord_mapping import load_master_sensitivity_accord_mapping
from app.database.seeds.load_master_zone_climate_table import load_master_zone_climate_table
from app.database.seeds.load_pincode_city_state_mapping_table import load_pincode_city_state_mapping_table
from app.database.seeds.load_pincode_zoneid_mapping_table import load_pincode_zoneid_mapping_table

logger = logging.getLogger("app.database.seeds")


def run_all(exit_on_finish=False):
    logger.info("=" * 60)
    logger.info("STARTING DATABASE SEEDING PROCESS")
    logger.info("=" * 60)

    seeders = [
        # Independent Master Tables
        ("Master Accord Table", load_master_accord_table),
        ("Master Climate Table", load_master_climate_table),
        ("Master Gender Table", load_master_gender_table),
        ("Master Perception Table", load_master_perception_table),
        ("Master Personality Table", load_master_personality_table),
        ("Master Sensitivity Table", load_master_sensitivity_table),
        ("Master Zone Table", load_master_zone_table),

        # Dependent Mapping Tables / Specialized Tables
        ("Master Climate Accord Mapping", load_master_climate_accord_mapping),
        ("Master Perception Accord Mapping", load_master_perception_accord_mapping),
        ("Master Personality Accord Mapping", load_master_personality_accord_mapping),
        ("Master Sensitivity Accord Mapping", load_master_sensitivity_accord_mapping),
        ("Master Zone Climate Table", load_master_zone_climate_table),
        ("Pincode City State Mapping Table", load_pincode_city_state_mapping_table),
        ("Pincode ZoneID Mapping Table", load_pincode_zoneid_mapping_table),
    ]

    success_count = 0
    failed_seeders = []

    for name, func in seeders:
        logger.info("Running seeder: %s...", name)
        try:
            func()
            logger.info("[SUCCESS] Finished seeder: %s", name)
            success_count += 1
        except Exception as e:
            logger.error("[FAILED] Error running %s: %s", name, e)
            failed_seeders.append((name, e))

    logger.info("=" * 60)
    logger.info("SEEDING SUMMARY: %d/%d successful", success_count, len(seeders))
    logger.info("=" * 60)

    if failed_seeders:
        for name, err in failed_seeders:
            logger.error("  - Failed: %s: %s", name, err)
        if exit_on_finish:
            sys.exit(1)
        else:
            raise RuntimeError(f"Database seeding failed for: {[n for n, _ in failed_seeders]}")
    else:
        logger.info("All master data seeded successfully!")
        if exit_on_finish:
            sys.exit(0)


if __name__ == "__main__":
    run_all(exit_on_finish=True)
