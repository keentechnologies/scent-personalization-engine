from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.core.dependencies import get_db
from app.core.auth.jwt_security import verify_access_token
from app.models.ops.user_credentials import OpsUserCredential
from app.models.ops.dispenser_job import OpsDispenserJob
from app.models.ops.production import OpsWorkOrderItem, OpsStageTraceLog
from app.services.ethanol_orchestrator import ethanol_orchestrator
from app.services.mqtt_service import mqtt_service

router = APIRouter(prefix="/ops/ethanol", tags=["Ops Ethanol Dispenser Execution"])
optional_security = HTTPBearer(auto_error=False)

class EthanolExecuteRequest(BaseModel):
    work_order_item_id: str
    dispense_ml: Optional[float] = 30.0
    device_id: str = "esp32_ethanol_01"
    operator_user_id: Optional[str] = None
    operator_username: Optional[str] = None
    operator_full_name: Optional[str] = None
    test_mode: bool = False

class EthanolAbortRequest(BaseModel):
    device_id: str = "esp32_ethanol_01"

@router.post("/execute")
def execute_ethanol_dispense(
    req: EthanolExecuteRequest,
    background_tasks: BackgroundTasks,
    auth: Optional[HTTPAuthorizationCredentials] = Depends(optional_security),
    db: Session = Depends(get_db)
):
    """
    Initializes the automated ethanol dispense sequence (fixed 30ml test default or dynamic ml),
    starts background execution via MQTT to esp32_ethanol_01,
    and immediately returns job_id (<50ms) for real-time frontend polling.
    """
    try:
        # Determine operator identity from auth token or request
        operator_user_id = req.operator_user_id
        operator_username = req.operator_username
        operator_full_name = req.operator_full_name

        if auth and auth.credentials:
            payload = verify_access_token(auth.credentials)
            if payload and payload.get("sub"):
                user_id = payload.get("sub")
                user = db.query(OpsUserCredential).filter(OpsUserCredential.id == user_id).first()
                if user:
                    operator_user_id = str(user.id)
                    operator_username = user.username
                    operator_full_name = user.full_name

        # Initialize DB job & steps
        job = ethanol_orchestrator.prepare_ethanol_job(
            db=db,
            work_order_item_id=req.work_order_item_id,
            dispense_ml=req.dispense_ml,
            device_id=req.device_id,
            operator_user_id=operator_user_id,
            operator_username=operator_username,
            operator_full_name=operator_full_name,
            test_mode=req.test_mode
        )

        # Dispatch background execution
        background_tasks.add_task(
            ethanol_orchestrator.execute_job_steps,
            str(job.id),
            req.device_id
        )

        return {
            "ok": True,
            "job_id": str(job.id),
            "target_ml": float(job.total_dispense_ml),
            "operator": {
                "user_id": operator_user_id,
                "username": operator_username,
                "full_name": operator_full_name
            },
            "message": "Ethanol dispense job queued and running in background"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Execution error: {str(e)}")

@router.post("/abort")
def emergency_stop_ethanol(req: EthanolAbortRequest, db: Session = Depends(get_db)):
    """
    Triggers an immediate Emergency Stop to cut the ethanol pump MOSFET pin
    and marks executing ethanol jobs as ABORTED in the database.
    """
    try:
        ethanol_orchestrator.active_job_id = None

        active_jobs = db.query(OpsDispenserJob).filter(
            OpsDispenserJob.device_id == req.device_id,
            OpsDispenserJob.status == "EXECUTING"
        ).all()
        for aj in active_jobs:
            aj.status = "ABORTED"
            aj.error_message = "Emergency stop triggered by operator"
        if active_jobs:
            db.commit()

        cmd = mqtt_service.send_test_command(
            device_id=req.device_id,
            action="EMERGENCY_STOP",
            params={}
        )
        return {
            "ok": True,
            "message": "EMERGENCY_STOP dispatched to ethanol dispenser via MQTT",
            "command": cmd
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Abort error: {str(e)}")

@router.get("/job/{job_id}")
def get_ethanol_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Returns real-time status and step logs for an ethanol dispense job.
    """
    job = db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Ethanol job '{job_id}' not found")

    return {
        "ok": True,
        "job_id": str(job.id),
        "work_order_item_id": str(job.work_order_item_id),
        "oid": job.oid,
        "device_id": job.device_id,
        "status": job.status,
        "total_dispense_ml": float(job.total_dispense_ml or 0.0),
        "error_message": job.error_message,
        "started_at": job.started_at,
        "completed_at": job.completed_at,
        "operator": {
            "user_id": str(job.operator_user_id) if job.operator_user_id else None,
            "username": job.operator_username,
            "full_name": job.operator_full_name
        },
        "steps": [
            {
                "step_index": s.step_index,
                "action_type": s.action_type,
                "accord_name": s.accord_name,
                "requested_ml": float(s.requested_ml or 0.0),
                "dispensed_ml": float(s.dispensed_ml) if s.dispensed_ml is not None else None,
                "status": s.status,
                "command_id": s.command_id,
                "duration_seconds": float(s.duration_seconds) if s.duration_seconds is not None else None,
                "error_message": s.error_message,
                "started_at": s.started_at,
                "completed_at": s.completed_at
            }
            for s in sorted(job.steps, key=lambda x: x.step_index)
        ]
    }

@router.post("/test-bypass/{item_id}")
def test_bypass_to_ethanol(
    item_id: str,
    auth: Optional[HTTPAuthorizationCredentials] = Depends(optional_security),
    db: Session = Depends(get_db)
):
    """
    TESTING DUMMY BYPASS:
    Bypasses earlier sequential steps (Step 1 OID & Step 2 Accord filling) and jumps
    the work order item directly to Step 3 (Ethanol Filling) for bench testing.
    Can be easily toggled or removed in production.
    """
    wo_item = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.id == item_id).first()
    if not wo_item:
        raise HTTPException(status_code=404, detail="Work order item unit not found")

    old_stage = wo_item.current_stage_code
    target_stage = 2

    # Close previous active stage trace
    prev_trace = db.query(OpsStageTraceLog).filter(
        OpsStageTraceLog.work_order_item_id == wo_item.id,
        OpsStageTraceLog.to_stage_code == old_stage,
        OpsStageTraceLog.end_time.is_(None)
    ).order_by(OpsStageTraceLog.created_at.desc()).first()

    if prev_trace:
        prev_trace.end_time = func.now()
        prev_trace.stage_status = "COMPLETED"

    # Set to Stage 2
    wo_item.current_stage_code = target_stage

    # Start new Stage 2 trace
    trace = OpsStageTraceLog(
        work_order_item_id=wo_item.id,
        oid=wo_item.oid,
        from_stage_code=old_stage,
        to_stage_code=target_stage,
        stage_status="IN_PROGRESS",
        unit_validation_passed=True,
        queue_validation_passed=True,
        start_time=func.now(),
        notes="[TEST BYPASS] Fast-forwarded directly to Step 2 for Ethanol Dispenser Bench Testing"
    )
    db.add(trace)
    db.commit()
    db.refresh(wo_item)

    return {
        "ok": True,
        "status": "success",
        "work_order_item_id": str(wo_item.id),
        "oid": wo_item.oid,
        "previous_stage_code": old_stage,
        "current_stage_code": target_stage,
        "current_stage_name": "Ethanol Filling (Step 2)",
        "message": f"Item [{wo_item.oid}] successfully jumped to Step 2 for Ethanol Testing"
    }

@router.get("/device-status")
def get_ethanol_device_telemetry():
    """
    Returns live connection and telemetry details for esp32_ethanol_01 from the MQTT service.
    """
    dev_status = mqtt_service.devices_status.get("esp32_ethanol_01", {
        "status": "UNKNOWN",
        "online": False,
        "message": "No telemetry received yet from esp32_ethanol_01"
    })
    return {
        "ok": True,
        "device_id": "esp32_ethanol_01",
        "telemetry": dev_status,
        "mqtt_broker_connected": mqtt_service.connected
    }
