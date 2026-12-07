from app.database import SessionLocal
from app.constants.quiz_flow.sensitivities import SensitivityKey, SENSITIVITY_DISPLAY_NAMES
from app.models.accord_scoring.reference.master_sensitivity_table import MasterSensitivityTable


def load_master_sensitivity_table():
    session = SessionLocal()
    try:
        # Delete existing entries to prevent duplication
        session.query(MasterSensitivityTable).delete()
        session.commit()

        records = []
        for key in SensitivityKey:
            name = SENSITIVITY_DISPLAY_NAMES.get(key)
            
            records.append(
                MasterSensitivityTable(
                    key=key.value,
                    name=name,
                    description=f"Master sensitivity issue for {name}"
                )
            )

        session.bulk_save_objects(records)
        session.commit()
        print(f"Successfully loaded {len(records)} sensitivities into master_sensitivity_table")

    except Exception as error:
        session.rollback()
        print("FAILED TO LOAD MASTER SENSITIVITY TABLE", str(error))
    finally:
        session.close()

if __name__ == "__main__":
    load_master_sensitivity_table()
