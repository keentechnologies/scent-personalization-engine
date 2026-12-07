# Pincode to Zone Mapping (Offline ETL Tool)

This directory contains offline data-processing tools used to map Indian postal codes (pincodes) to climate and delivery zones (`zone_id`).

---

## 📌 Purpose & Context

Your fragrance engine personalizes perfume recommendations based on local climate (temperature and humidity). To determine a user's climate from their 6-digit postal code:
1. Pincodes are clustered into geographic **zones** (`Z1`, `Z2`, etc.).
2. Each zone has a monthly climate profile (e.g. *Hot & Humid*, *Cold & Dry*).

This folder contains the **offline preprocessing script** that calculated the mathematical distances (Haversine formula) between pincode coordinates and zone hubs to assign each pincode to the closest zone.

---

## 📁 Files in this Folder

| File | Purpose |
| :--- | :--- |
| `pincode_zoneid_mapping.py` | Python script that reads raw pincode data, computes Haversine geographic distance to zone coordinates, and assigns each pincode a `zone_id`. |
| `pincode_master_raw.csv` | Raw dataset of Indian postal codes with latitude and longitude coordinates (~500 KB). |
| `pincode_master_enriched.csv` | The generated output dataset containing pincodes mapped with their assigned `zone_id` (~600 KB). |

---

## ⚙️ When is this Used?

* **In Production / Runtime**: **Never.** The backend does not run or read this folder during normal operation or Docker deployment.
* **During Database Seeding**: **Never.** The final output of this script was already placed into `app/database/seeds/data/pincode_zoneid_mapping_table.csv`, which is what the database seeder reads.
* **Offline Maintenance**: Only run this script if you ever need to:
  * Add a new batch of new pincodes.
  * Re-zone or update warehouse geographic coordinates.

---

## 🚀 How to Run (Offline Only)

From the `backend/` directory:
```bash
python scripts/pincode_to_zone_mapping/pincode_zoneid_mapping.py
```
After running, if you want the new mappings available to fresh database instances, copy the output CSV over to:
```bash
cp scripts/pincode_to_zone_mapping/pincode_master_enriched.csv app/database/seeds/data/pincode_zoneid_mapping_table.csv
```
