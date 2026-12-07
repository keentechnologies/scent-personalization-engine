from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.auth.ops_security import get_current_ops_user
from app.core.ops_config import OPS_STAGES
from app.models.ops.user_credentials import OpsUserCredential
from app.models.ops.production import (
    OpsWorkOrder,
    OpsWorkOrderItem,
    OpsStageTraceLog
)
from app.models.order import Order, OrderItem
from app.models.address import Address
from app.services.ops_production_service import (
    ensure_master_stages_seeded,
    create_ops_work_order_for_order,
    validate_step_1_oid_print,
    validate_step_7_packing_maturation_time,
    validate_stage_advancement
)

router = APIRouter(
    prefix="/api/ops/production",
    tags=["ops-production"]
)


@router.post("/convert")
def convert_paid_orders_to_production(
    db: Session = Depends(get_db),
    current_user: OpsUserCredential = Depends(get_current_ops_user)
):
    """Scan for orders in 'payment_completed' state and convert them to Ops Work Orders."""
    ensure_master_stages_seeded(db)

    paid_orders = db.query(Order).filter(
        Order.status == "payment_completed"
    ).order_by(Order.created_at.asc()).all()

    converted_order_ids = []

    for order in paid_orders:
        wo = create_ops_work_order_for_order(db=db, order=order, performed_by_user_id=current_user.id)
        if wo:
            converted_order_ids.append(str(order.id))

    db.commit()

    return {
        "status": "success",
        "converted_orders_count": len(converted_order_ids),
        "converted_order_ids": converted_order_ids
    }


@router.get("/queues")
def get_stage_queues(
    db: Session = Depends(get_db),
    current_user: OpsUserCredential = Depends(get_current_ops_user)
):
    """Dynamic Queue size per stage: COUNT of active items where current_stage_code = X."""
    ensure_master_stages_seeded(db)

    queues = {}
    for code, info in OPS_STAGES.items():
        if code == 9:  # Step 9 is Completed
            continue

        count = db.query(OpsWorkOrderItem).filter(
            OpsWorkOrderItem.current_stage_code == code
        ).count()

        queues[code] = {
            "stage_code": code,
            "stage_name": info["stage_name"],
            "action_button_label": info["action_button_label"],
            "queue_size": count
        }

    return queues


@router.get("/grouped-orders")
def get_grouped_production_orders(
    db: Session = Depends(get_db),
    current_user: OpsUserCredential = Depends(get_current_ops_user)
):
    """Returns active work orders grouped by Order ID with customer order placement timestamp, item units, freezer maturation metadata, and validation lockout status."""
    ensure_master_stages_seeded(db)

    work_orders = db.query(OpsWorkOrder).join(
        Order, OpsWorkOrder.source_order_id == Order.id
    ).order_by(
        Order.created_at.asc()
    ).all()

    result = []

    for wo in work_orders:
        order = db.query(Order).filter(Order.id == wo.source_order_id).first()
        if not order:
            continue

        address = db.query(Address).filter(Address.id == order.address_id).first()

        wo_items = db.query(OpsWorkOrderItem).filter(
            OpsWorkOrderItem.work_order_id == wo.id
        ).order_by(OpsWorkOrderItem.unit_index.asc()).all()

        formatted_items = []
        for item_unit in wo_items:
            order_item = db.query(OrderItem).filter(OrderItem.id == item_unit.source_order_item_id).first()
            if not order_item:
                continue

            stage_info = OPS_STAGES.get(item_unit.current_stage_code, {
                "stage_name": f"Stage {item_unit.current_stage_code}",
                "action_button_label": "Advance"
            })

            # Evaluate Stage-Specific Lockout Checks
            validation_info = {"can_initiate": True, "disabled_reason": ""}
            freeze_remaining_seconds = 0
            is_maturation_complete = False

            if item_unit.current_stage_code == 1:
                validation_info = validate_step_1_oid_print(db, target_unit=item_unit)
            elif item_unit.current_stage_code == 6:
                pack_val = validate_step_7_packing_maturation_time(db, target_unit=item_unit)
                validation_info = {"can_initiate": pack_val["can_pack"], "disabled_reason": pack_val["disabled_reason"]}
                freeze_remaining_seconds = pack_val.get("remaining_seconds", 0)
                is_maturation_complete = pack_val.get("can_pack", False)

            formatted_items.append({
                "work_order_item_id": str(item_unit.id),
                "source_order_item_id": str(order_item.id),
                "oid": item_unit.oid,
                "combo_name": order_item.combo_name,
                "size": order_item.size,
                "unit_index": item_unit.unit_index,
                "total_qty": order_item.qty,
                "price": float(order_item.price),
                "accord_1_id": order_item.accord_1_id,
                "accord_1_volume_ml": float(order_item.accord_1_volume_ml),
                "accord_2_id": order_item.accord_2_id,
                "accord_2_volume_ml": float(order_item.accord_2_volume_ml) if order_item.accord_2_volume_ml else None,
                "accord_3_id": order_item.accord_3_id,
                "accord_3_volume_ml": float(order_item.accord_3_volume_ml) if order_item.accord_3_volume_ml else None,
                "current_stage_code": item_unit.current_stage_code,
                "current_stage_name": stage_info["stage_name"],
                "action_button_label": stage_info["action_button_label"],
                "is_completed": item_unit.current_stage_code >= 9,
                "is_held": item_unit.is_held,
                "hold_reason": item_unit.hold_reason,
                "can_initiate": validation_info["can_initiate"],
                "disabled_reason": validation_info["disabled_reason"],
                "freeze_remaining_seconds": freeze_remaining_seconds,
                "is_maturation_complete": is_maturation_complete
            })

        result.append({
            "work_order_id": str(wo.id),
            "work_order_number": wo.work_order_number,
            "order_id": str(order.id),
            "status": wo.status,
            "priority": wo.priority,
            "total_units_count": wo.total_units_count,
            "completed_units_count": wo.completed_units_count,
            "created_at": wo.created_at.isoformat() if wo.created_at else "",
            "customer_order_created_at": order.created_at.isoformat() if order.created_at else "",
            "items": formatted_items
        })

    return result


@router.post("/items/{item_id}/advance")
def advance_item_stage(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: OpsUserCredential = Depends(get_current_ops_user)
):
    """Advances an item unit to the next stage code (X -> X + 1) with validation gates and start_time/end_time trace logging."""
    wo_item = db.query(OpsWorkOrderItem).filter(
        OpsWorkOrderItem.id == item_id
    ).first()

    if not wo_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Work order item unit not found"
        )

    if wo_item.is_held:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Item [{wo_item.oid}] is currently HELD: {wo_item.hold_reason}. A supervisor must release the hold."
        )

    old_stage = wo_item.current_stage_code

    if old_stage >= 9:
        return {
            "status": "already_completed",
            "message": "This item has already completed all production stages.",
            "current_stage_code": 9
        }

    new_stage = old_stage + 1

    # Evaluate Stage Validation Gate for standard Maker profile
    if current_user.role_code == "OPS_MAKER":
        if old_stage == 1:
            val_result = validate_step_1_oid_print(db, target_unit=wo_item)
            if not val_result["can_initiate"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=val_result["disabled_reason"]
                )
        else:
            val_result = validate_stage_advancement(db, target_unit=wo_item, target_stage_code=new_stage)
            if not val_result["allowed"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=val_result["reason"]
                )

    wo_item.current_stage_code = new_stage

    # 1. Update previous active stage trace log setting end_time = NOW()
    prev_trace = db.query(OpsStageTraceLog).filter(
        OpsStageTraceLog.work_order_item_id == wo_item.id,
        OpsStageTraceLog.to_stage_code == old_stage,
        OpsStageTraceLog.end_time.is_(None)
    ).order_by(OpsStageTraceLog.created_at.desc()).first()

    if prev_trace:
        prev_trace.end_time = func.now()
        prev_trace.stage_status = "COMPLETED"

    # 2. Insert new stage trace log with start_time = NOW()
    trace = OpsStageTraceLog(
        work_order_item_id=wo_item.id,
        oid=wo_item.oid,
        from_stage_code=old_stage,
        to_stage_code=new_stage,
        stage_status="IN_PROGRESS" if new_stage < 9 else "COMPLETED",
        unit_validation_passed=True,
        queue_validation_passed=True,
        start_time=func.now(),
        end_time=func.now() if new_stage == 9 else None,
        performed_by_user_id=current_user.id
    )
    db.add(trace)

    # Check work order overall progress
    wo = db.query(OpsWorkOrder).filter(OpsWorkOrder.id == wo_item.work_order_id).first()

    if new_stage == 9:
        if wo:
            wo.completed_units_count += 1
            if wo.completed_units_count >= wo.total_units_count:
                wo.status = "completed"
                # Update source order status
                order = db.query(Order).filter(Order.id == wo.source_order_id).first()
                if order:
                    order.status = "completed"

    db.commit()
    db.refresh(wo_item)

    next_info = OPS_STAGES.get(new_stage, {
        "stage_name": "Completed",
        "action_button_label": "Done"
    })

    return {
        "status": "success",
        "work_order_item_id": str(wo_item.id),
        "oid": wo_item.oid,
        "previous_stage_code": old_stage,
        "current_stage_code": new_stage,
        "current_stage_name": next_info["stage_name"],
        "action_button_label": next_info["action_button_label"]
    }
