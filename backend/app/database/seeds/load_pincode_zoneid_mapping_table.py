

import pandas as pd
from pathlib import Path

from app.database import SessionLocal
from app.models.pincode_reference_data import (
    MasterZoneTable,
    PincodeZoneidMappingTable,
)

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE_PATH = BASE_DIR / "data" / "pincode_zoneid_mapping_table.csv"


def load_pincode_zoneid_mapping_table():

    session = SessionLocal()

    try:

        dataframe = pd.read_csv(
            CSV_FILE_PATH,
            dtype={"pincode": str},
        )

        dataframe.columns = (
            dataframe.columns
            .str.strip()
            .str.lower()
        )

        dataframe = dataframe.rename(
            columns={
                "pincode": "pincode",
                "latitude": "latitude",
                "longitude": "longitude",
                "zone_id": "zone_id",
            },
        )

        dataframe = dataframe[[
            "pincode",
            "latitude",
            "longitude",
            "zone_id",
        ]]

        session.query(
            PincodeZoneidMappingTable,
        ).delete()

        session.commit()

        records = []

        for _, row in dataframe.iterrows():

            records.append(
                PincodeZoneidMappingTable(
                    pincode=str(row["pincode"]),
                    latitude=float(row["latitude"]),
                    longitude=float(row["longitude"]),
                    zone_id=str(row["zone_id"]),
                )
            )

        session.bulk_save_objects(records)

        session.commit()

        print(
            f"Successfully loaded {len(records)} pincode mappings"
        )

    except Exception as error:

        session.rollback()

        print(
            "FAILED TO LOAD PINCODE ZONEID MAPPING TABLE",
            str(error),
        )

    finally:

        session.close()


if __name__ == "__main__":

    load_pincode_zoneid_mapping_table()