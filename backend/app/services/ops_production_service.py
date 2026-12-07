from uuid import UUID
from datetime import datetime
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.ops_config import OPS_STAGES
from app.models.ops.production import (
    OpsMasterStage,
    OpsWorkOrder,
    OpsWorkOrderItem,
    OpsStageTraceLog
)
from app.models.order import Order, OrderItem


def ensure_master_stages_seeded(db: Session):
    """Ensure master stages 1 to 9 exist and stay up to date in PostgreSQL."""
    for code, info in OPS_STAGES.items():
        existing = db.query(OpsMasterStage).filter(OpsMasterStage.stage_code == code).first()
        if not existing:
            stage = OpsMasterStage(
                stage_code=code,
                stage_name=info["stage_name"],
                action_button_label=info["action_button_label"],
                description=info["description"]
            )
            db.add(stage)
        else:
            existing.stage_name = info["stage_name"]
            existing.action_button_label = info["action_button_label"]
            existing.description = info["description"]
    db.flush()



def generate_next_work_order_number(db: Session) -> str:
    """Generate sequential human-readable work order number (e.g. WO-1001, WO-1002)."""
    count = db.query(OpsWorkOrder).count()
    return f"WO-{1001 + count}"


def validate_step_1_oid_print(db: Session, target_unit: OpsWorkOrderItem) -> dict:
    """
    Evaluates dynamic queue sizes, liquid line isolation lock, post-processing completion gate,
    and customer order placement timestamp FIFO ordering for Step 1 initiation per Crafe Ops Spec.
    Rule:
    - If a previous order is in Freezing (Step 6) and STILL maturing (< 60s), and NO order is in
      or ready for post-processing, worker IS allowed to proceed with a fresh pending order.
    - If a previous order has matured or is in post-processing (Steps 7, 8), worker MUST first
      complete that previous order before moving to a new order.
    """
    # 1. Real-time Dynamic Queue Size Calculations (Step 2: Ethanol, Step 3: Accords)
    ethanol_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 2).count()
    accord_q  = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 3).count()
    sealing_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 4).count()
    mixing_q  = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 5).count()
    packing_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 7).count()
    labeling_q= db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 8).count()

    queues = {
        "ethanol_queue": ethanol_q,
        "accord_queue": accord_q,
        "sealing_queue": sealing_q,
        "mixing_queue": mixing_q,
        "packing_queue": packing_q,
        "labeling_queue": labeling_q
    }

    # 2. Check post-freezing active queue emptiness rule (Packing & Labeling must be 0)
    if packing_q > 0 or labeling_q > 0:
        return {
            "can_initiate": False,
            "disabled_reason": f"Post-freezing line busy: Complete Packing ({packing_q}) and Labeling ({labeling_q}) before starting a fresh order.",
            "queues": queues
        }

    # 3. Check liquid queue emptiness rule (Ethanol, Accords, Sealing, Mixing must be 0)
    if ethanol_q > 0 or accord_q > 0 or mixing_q > 0 or sealing_q > 0:
        return {
            "can_initiate": False,
            "disabled_reason": f"Liquid line busy: Ethanol ({ethanol_q}), Accords ({accord_q}), Sealing ({sealing_q}), Mixing ({mixing_q}) queues must be 0.",
            "queues": queues
        }

    # 4. Check if any bottle is currently active in Liquid Processing (Steps 2 to 5)
    active_liquid = db.query(OpsWorkOrderItem).filter(
        OpsWorkOrderItem.current_stage_code >= 2,
        OpsWorkOrderItem.current_stage_code < 6,
        OpsWorkOrderItem.id != target_unit.id
    ).first()

    if active_liquid:
        return {
            "can_initiate": False,
            "disabled_reason": f"Liquid Line Locked: Bottle [{active_liquid.oid}] is currently active in Step {active_liquid.current_stage_code}.",
            "queues": queues
        }

    # 5. Check if any earlier order has bottles ready for or undergoing post-processing
    target_wo = db.query(OpsWorkOrder).filter(OpsWorkOrder.id == target_unit.work_order_id).first()
    other_active_wos = db.query(OpsWorkOrder).filter(
        OpsWorkOrder.id != target_unit.work_order_id,
        OpsWorkOrder.status != "completed"
    ).all()

    for other_wo in other_active_wos:
        # Check if other work order has bottles at Packing (7) or Labeling (8)
        post_items = db.query(OpsWorkOrderItem).filter(
            OpsWorkOrderItem.work_order_id == other_wo.id,
            OpsWorkOrderItem.current_stage_code.in_([7, 8])
        ).all()
        if post_items:
            return {
                "can_initiate": False,
                "disabled_reason": f"Previous order [{other_wo.work_order_number}] is in Post-Processing (Step {post_items[0].current_stage_code}). Complete it before starting a fresh order.",
                "queues": queues
            }

        # Check if other work order has bottles at Step 6 that have finished maturation
        freezer_items = db.query(OpsWorkOrderItem).filter(
            OpsWorkOrderItem.work_order_id == other_wo.id,
            OpsWorkOrderItem.current_stage_code == 6
        ).all()
        for f_item in freezer_items:
            maturation = validate_step_7_packing_maturation_time(db, target_unit=f_item)
            if maturation["can_pack"]:
                return {
                    "can_initiate": False,
                    "disabled_reason": f"Previous order [{other_wo.work_order_number}] finished freezing and is ready for packing. Complete it before starting a fresh order.",
                    "queues": queues
                }

    # 6. Customer Order Placement Timestamp FIFO check
    target_order = db.query(Order).filter(Order.id == target_wo.source_order_id).first() if target_wo else None
    target_order_time = target_order.created_at if (target_order and target_order.created_at) else (target_wo.created_at if target_wo else None)

    if target_order_time:
        other_step1_items = db.query(OpsWorkOrderItem).filter(
            OpsWorkOrderItem.current_stage_code == 1,
            OpsWorkOrderItem.work_order_id != target_unit.work_order_id
        ).all()

        for item in other_step1_items:
            item_wo = db.query(OpsWorkOrder).filter(OpsWorkOrder.id == item.work_order_id).first()
            if not item_wo or item_wo.status == "completed":
                continue
            item_order = db.query(Order).filter(Order.id == item_wo.source_order_id).first()
            item_order_time = item_order.created_at if (item_order and item_order.created_at) else item_wo.created_at
            if item_order_time and item_order_time < target_order_time:
                return {
                    "can_initiate": False,
                    "disabled_reason": f"FIFO Customer Order Gate: Order [{item_wo.work_order_number}] was placed earlier ({item_order_time.strftime('%d %b %H:%M')}) and must be processed first.",
                    "queues": queues
                }

    # 7. Within same work order, preserve unit_index sequence (Unit 1 before Unit 2)
    earlier_same_order = db.query(OpsWorkOrderItem).filter(
        OpsWorkOrderItem.work_order_id == target_unit.work_order_id,
        OpsWorkOrderItem.current_stage_code == 1,
        OpsWorkOrderItem.unit_index < target_unit.unit_index
    ).first()

    if earlier_same_order:
        return {
            "can_initiate": False,
            "disabled_reason": f"FIFO Unit Queue: Bottle [{earlier_same_order.oid}] (Unit {earlier_same_order.unit_index}) must be initiated first.",
            "queues": queues
        }

    return {
        "can_initiate": True,
        "disabled_reason": "",
        "queues": queues
    }


def validate_step_7_packing_maturation_time(db: Session, target_unit: OpsWorkOrderItem) -> dict:
    """
    Evaluates the Hard System Time Check for Step 7 (Packing):
    Verifies that the bottle has spent a minimum of 1 minute (60 seconds) maturing inside the industrial freezer (Step 6).
    """
    freeze_trace = db.query(OpsStageTraceLog).filter(
        OpsStageTraceLog.work_order_item_id == target_unit.id,
        OpsStageTraceLog.to_stage_code == 6
    ).order_by(OpsStageTraceLog.created_at.desc()).first()

    if not freeze_trace:
        return {"can_pack": True, "hours_spent": 1.0, "seconds_spent": 60.0, "remaining_seconds": 0, "disabled_reason": ""}

    freeze_start = freeze_trace.start_time or freeze_trace.created_at
    now = datetime.now(freeze_start.tzinfo)
    seconds_spent = (now - freeze_start).total_seconds()
    hours_spent = seconds_spent / 3600.0

    if seconds_spent < 60.0:
        remaining_seconds = max(0, int(60.0 - seconds_spent))
        return {
            "can_pack": False,
            "hours_spent": hours_spent,
            "seconds_spent": seconds_spent,
            "remaining_seconds": remaining_seconds,
            "disabled_reason": f"Freezer Maturation Lock: Bottle has spent {int(seconds_spent)}s in freezer. Minimum required is 1 min (Remaining: {remaining_seconds}s)."
        }

    # Check Labeling Queue = 0 rule
    labeling_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 8).count()
    if labeling_q > 0:
        return {
            "can_pack": False,
            "hours_spent": hours_spent,
            "seconds_spent": seconds_spent,
            "remaining_seconds": 0,
            "disabled_reason": f"Labeling station busy: Labeling Queue ({labeling_q}) must be 0 before packing."
        }

    return {"can_pack": True, "hours_spent": hours_spent, "seconds_spent": seconds_spent, "remaining_seconds": 0, "disabled_reason": ""}


def validate_stage_advancement(db: Session, target_unit: OpsWorkOrderItem, target_stage_code: int) -> dict:
    """
    Evaluates unit and queue validations for stage advancement per Crafe Ops Spec.
    Stages:
    1: OID Label
    2: Ethanol Filling
    3: Accord Filling
    4: Sealing
    5: Stirring / Mixing
    6: Freezing
    7: Packing
    8: Labeling
    9: Shipping (Completed)
    """
    if target_stage_code == 2:  # Advancing 1 -> 2 (Ethanol Filling)
        acc_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 3).count()
        seal_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 4).count()
        mix_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 5).count()
        if acc_q > 0 or seal_q > 0 or mix_q > 0:
            return {"allowed": False, "reason": f"Liquid line busy: Accords ({acc_q}), Sealing ({seal_q}), Mixing ({mix_q}) queues must be 0."}

    elif target_stage_code == 3:  # Advancing 2 -> 3 (Accord Filling)
        seal_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 4).count()
        mix_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 5).count()
        if seal_q > 0 or mix_q > 0:
            return {"allowed": False, "reason": f"Liquid line busy: Sealing ({seal_q}), Mixing ({mix_q}) queues must be 0."}

    elif target_stage_code == 4:  # Advancing 3 -> 4 (Sealing)
        mix_q = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.current_stage_code == 5).count()
        if mix_q > 0:
            return {"allowed": False, "reason": f"Liquid line busy: Mixing Queue ({mix_q}) must be 0."}

    elif target_stage_code == 7:  # Advancing 6 -> 7 (Packing)
        time_val = validate_step_7_packing_maturation_time(db, target_unit)
        if not time_val["can_pack"]:
            return {"allowed": False, "reason": time_val["disabled_reason"]}

    return {"allowed": True, "reason": ""}



def create_ops_work_order_for_order(db: Session, order: Order, performed_by_user_id: UUID = None) -> OpsWorkOrder | None:
    """Automatically converts a paid customer order into an Ops Work Order and assigns unique OIDs matching its work_order_number."""
    ensure_master_stages_seeded(db)

    # Check if work order already exists for this order
    existing_wo = db.query(OpsWorkOrder).filter(
        OpsWorkOrder.source_order_id == order.id
    ).first()

    if existing_wo:
        return existing_wo

    order_items = db.query(OrderItem).filter(
        OrderItem.order_id == order.id
    ).all()

    if not order_items:
        return None

    # Calculate total units count across items
    total_units = sum(item.qty for item in order_items)
    wo_number = generate_next_work_order_number(db)

    work_order = OpsWorkOrder(
        work_order_number=wo_number,
        source_order_id=order.id,
        status="in_production",
        priority=100,
        total_units_count=total_units,
        completed_units_count=0
    )
    db.add(work_order)
    db.flush()

    unit_counter = 1
    # Create work order items with unique OID matching its parent work_order_number (e.g. OID-WO1002-U1)
    for item_idx, item in enumerate(order_items, start=1):
        for qty_idx in range(1, item.qty + 1):
            clean_wo_num = wo_number.replace("-", "")
            unit_oid = f"OID-{clean_wo_num}-U{unit_counter}"
            unit_counter += 1

            wo_item = OpsWorkOrderItem(
                work_order_id=work_order.id,
                source_order_item_id=item.id,
                oid=unit_oid,
                unit_index=qty_idx,
                current_stage_code=1  # Starts at Step 1: OID Label
            )
            db.add(wo_item)
            db.flush()

            # Log initial stage trace with start_time
            trace = OpsStageTraceLog(
                work_order_item_id=wo_item.id,
                oid=unit_oid,
                from_stage_code=0,
                to_stage_code=1,
                stage_status="IN_PROGRESS",
                unit_validation_passed=True,
                queue_validation_passed=True,
                start_time=func.now(),
                performed_by_user_id=performed_by_user_id
            )
            db.add(trace)

    # Update source order status to in_production
    order.status = "in_production"
    return work_order
