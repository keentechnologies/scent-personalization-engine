from app.database import SessionLocal
from app.constants.quiz_flow.perception import PerceptionKey, PERCEPTION_DISPLAY_NAMES
from app.models.accord_scoring.reference.master_perception_table import MasterPerceptionTable


def load_master_perception_table():
    session = SessionLocal()
    try:
        # Delete existing entries to prevent duplication
        session.query(MasterPerceptionTable).delete()
        session.commit()

        records = []
        for key in PerceptionKey:
            name = PERCEPTION_DISPLAY_NAMES.get(key)
            
            records.append(
                MasterPerceptionTable(
                    key=key.value,
                    name=name,
                    description=f"Perception descriptor for {name}"
                )
            )

        session.bulk_save_objects(records)
        session.commit()
        print(f"Successfully loaded {len(records)} perceptions into master_perception_table")

    except Exception as error:
        session.rollback()
        print("FAILED TO LOAD MASTER PERCEPTION TABLE", str(error))
    finally:
        session.close()

if __name__ == "__main__":
    load_master_perception_table()
