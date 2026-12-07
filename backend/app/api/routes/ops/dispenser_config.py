from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.dependencies import get_db
from app.models.ops.dispenser import OpsDispenserSlot

from app.models.accord_scoring import MasterAccordTable
from app.models.order import OrderItem
from app.models.ops.production import OpsWorkOrderItem

router = APIRouter(prefix="/api/v1/ops/dispenser", tags=["Ops Dispenser Config & Pre-Check"])


# --- Schemas ---
class SlotReconfigureRequest(BaseModel):
    slot_number: int = Field(..., ge=0, le=24, description="Physical carousel slot index (0 to 24)")
    accord_id: Optional[str] = Field(None, description="Master Accord Key/ID from master_accord_table")
    current_volume_ml: float = Field(..., ge=0.0, le=50.0, description="Volume loaded in syringe (0 to 50 ml)")
    override_confirmed: bool = Field(False, description="Must be true to confirm overriding existing configuration")

class PrecheckRequest(BaseModel):
    work_order_item_id: Optional[str] = None
    order_item_id: Optional[str] = None


# --- Helper Functions ---
def ensure_default_slots_exist(db: Session):
    """Ensures all 25 physical slots (0 to 24) exist in ops_dispenser_slots."""
    existing = db.query(OpsDispenserSlot).all()
    existing_map = {s.slot_number: s for s in existing}
    
    added = False
    for slot_num in range(25):
        if slot_num not in existing_map:
            new_slot = OpsDispenserSlot(
                slot_number=slot_num,
                accord_id=None,
                accord_name=None,
                current_volume_ml=50.00,
                max_capacity_ml=50.00,
                is_active=True
            )
            db.add(new_slot)
            added = True
    if added:
        db.commit()


# --- Endpoints ---

@router.get("/slots")
def get_dispenser_slots(db: Session = Depends(get_db)):
    """
    Returns the live status of all 25 physical carousel slots (0-24)
    along with the list of available master accords for UI dropdown selection.
    """
    ensure_default_slots_exist(db)
    
    slots = db.query(OpsDispenserSlot).order_by(OpsDispenserSlot.slot_number.asc()).all()
    master_accords = db.query(MasterAccordTable).order_by(MasterAccordTable.name.asc()).all()
    
    slot_data = []
    for s in slots:
        slot_data.append({
            "slot_number": s.slot_number,
            "accord_id": s.accord_id,
            "accord_name": s.accord_name,
            "current_volume_ml": float(s.current_volume_ml),
            "max_capacity_ml": float(s.max_capacity_ml),
            "is_active": s.is_active,
            "last_refilled_at": s.last_refilled_at.isoformat() if s.last_refilled_at else None
        })
        
    accord_list = []
    for a in master_accords:
        accord_list.append({
            "id": a.id,
            "key": a.key,
            "name": a.name,
            "note_type": a.note_type
        })
        
    return {
        "ok": True,
        "total_slots": len(slot_data),
        "slots": slot_data,
        "available_master_accords": accord_list
    }


@router.post("/slots/reconfigure")
def reconfigure_slot(req: SlotReconfigureRequest, db: Session = Depends(get_db)):
    """
    Configures or refills a physical carousel slot (0-24).
    Enforces strict mapping to master_accord_table and requires explicit override confirmation if resetting.
    """
    ensure_default_slots_exist(db)

    slot = db.query(OpsDispenserSlot).filter(OpsDispenserSlot.slot_number == req.slot_number).first()
    if not slot:
        raise HTTPException(status_code=404, detail=f"Slot number {req.slot_number} not found")

    # 1. Override Warning Check
    is_existing = (slot.accord_id is not None or slot.current_volume_ml > 0)
    if is_existing and not req.override_confirmed:
        current_name = slot.accord_name or slot.accord_id or "Unassigned"
        return {
            "ok": False,
            "warning_required": True,
            "message": f"Slot {req.slot_number} is currently configured for '{current_name}' with {float(slot.current_volume_ml)}ml. Overriding will reset this slot configuration. Do you wish to proceed?",
            "current_config": {
                "slot_number": slot.slot_number,
                "accord_id": slot.accord_id,
                "accord_name": slot.accord_name,
                "current_volume_ml": float(slot.current_volume_ml)
            }
        }

    # 2. Validate Accord ID against master_accord_table
    accord_name = None
    if req.accord_id:
        master_accord = db.query(MasterAccordTable).filter(
            (MasterAccordTable.key == req.accord_id) | (MasterAccordTable.name == req.accord_id)
        ).first()
        if not master_accord:
            raise HTTPException(status_code=400, detail=f"Invalid accord_id '{req.accord_id}'. Accord does not exist in master_accord_table.")
        accord_name = master_accord.name
        req_accord_key = master_accord.key

        # 2.1 Enforce Unique Accord Mapping (No accord can be assigned to multiple slots)
        duplicate_slot = db.query(OpsDispenserSlot).filter(
            OpsDispenserSlot.accord_id == req_accord_key,
            OpsDispenserSlot.slot_number != req.slot_number
        ).first()
        
        if duplicate_slot:
            raise HTTPException(
                status_code=400,
                detail=f"Accord '{accord_name}' ({req_accord_key}) is already assigned to Slot {duplicate_slot.slot_number}. Each accord can only be mapped to a single carousel slot."
            )
    else:
        req_accord_key = None


    # 3. Update Slot Configuration
    slot.accord_id = req_accord_key
    slot.accord_name = accord_name
    slot.current_volume_ml = req.current_volume_ml
    slot.last_refilled_at = datetime.utcnow()
    
    db.commit()
    db.refresh(slot)

    return {
        "ok": True,
        "message": f"Slot {req.slot_number} successfully updated to '{accord_name or 'Unassigned'}' ({req.current_volume_ml}ml)",
        "slot": {
            "slot_number": slot.slot_number,
            "accord_id": slot.accord_id,
            "accord_name": slot.accord_name,
            "current_volume_ml": float(slot.current_volume_ml),
            "last_refilled_at": slot.last_refilled_at.isoformat()
        }
    }


@router.post("/precheck")
def precheck_order_item_accords(req: PrecheckRequest, db: Session = Depends(get_db)):
    """
    Validates whether the 3 required accords for a formula are mapped in the carousel slots
    and have sufficient volume (ml) before allowing the dispense process to start.
    Returns direct refill redirect recommendations if any volume is insufficient.
    """
    ensure_default_slots_exist(db)

    # Resolve OrderItem
    order_item = None
    if req.work_order_item_id:
        wo_item = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.id == req.work_order_item_id).first()
        if wo_item:
            order_item = db.query(OrderItem).filter(OrderItem.id == wo_item.source_order_item_id).first()
    elif req.order_item_id:
        order_item = db.query(OrderItem).filter(OrderItem.id == req.order_item_id).first()

    if not order_item:
        raise HTTPException(status_code=404, detail="OrderItem not found for the given work_order_item_id or order_item_id")

    # Extract the 3 accords from OrderItem
    required_accords = []
    if order_item.accord_1_id and float(order_item.accord_1_volume_ml or 0) > 0:
        required_accords.append({
            "index": 1,
            "accord_id": str(order_item.accord_1_id),
            "required_ml": float(order_item.accord_1_volume_ml)
        })
    if order_item.accord_2_id and float(order_item.accord_2_volume_ml or 0) > 0:
        required_accords.append({
            "index": 2,
            "accord_id": str(order_item.accord_2_id),
            "required_ml": float(order_item.accord_2_volume_ml)
        })
    if order_item.accord_3_id and float(order_item.accord_3_volume_ml or 0) > 0:
        required_accords.append({
            "index": 3,
            "accord_id": str(order_item.accord_3_id),
            "required_ml": float(order_item.accord_3_volume_ml)
        })

    all_slots = db.query(OpsDispenserSlot).filter(OpsDispenserSlot.accord_id.isnot(None)).all()
    slot_map = {s.accord_id: s for s in all_slots}

    ready = True
    details = []
    low_or_missing = []

    for req_acc in required_accords:
        acc_id = req_acc["accord_id"]
        req_ml = req_acc["required_ml"]
        
        # Look up mapped slot
        mapped_slot = slot_map.get(acc_id)
        
        if not mapped_slot:
            ready = False
            acc_info = {
                "accord_id": acc_id,
                "required_ml": req_ml,
                "available_ml": 0.0,
                "slot_number": None,
                "status": "UNMAPPED_SLOT",
                "message": f"Accord '{acc_id}' is not assigned to any carousel slot.",
                "redirect_url": "/ops/dispenser-config"
            }
            details.append(acc_info)
            low_or_missing.append(acc_info)
        elif float(mapped_slot.current_volume_ml) < req_ml:
            ready = False
            acc_info = {
                "accord_id": acc_id,
                "accord_name": mapped_slot.accord_name,
                "required_ml": req_ml,
                "available_ml": float(mapped_slot.current_volume_ml),
                "slot_number": mapped_slot.slot_number,
                "status": "INSUFFICIENT_VOLUME",
                "message": f"Slot {mapped_slot.slot_number} ({mapped_slot.accord_name}) has {float(mapped_slot.current_volume_ml)}ml, but formula requires {req_ml}ml.",
                "redirect_url": f"/ops/dispenser-config?slot={mapped_slot.slot_number}"
            }
            details.append(acc_info)
            low_or_missing.append(acc_info)
        else:
            details.append({
                "accord_id": acc_id,
                "accord_name": mapped_slot.accord_name,
                "required_ml": req_ml,
                "available_ml": float(mapped_slot.current_volume_ml),
                "slot_number": mapped_slot.slot_number,
                "status": "READY"
            })

    return {
        "ok": True,
        "ready_to_dispense": ready,
        "message": "All 3 accords verified and ready for dispensing." if ready else "Cannot dispense: Some accords are missing or have insufficient volume.",
        "accords_summary": details,
        "low_or_missing_accords": low_or_missing
    }
