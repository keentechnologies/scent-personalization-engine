from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.auth.jwt_security import verify_access_token
from app.models.ops.user_credentials import OpsUserCredential
from app.services.dispenser_orchestrator import orchestrator
from app.services.mqtt_service import mqtt_service
from app.models.ops.dispenser_job import OpsDispenserJob

router = APIRouter(prefix="/ops/dispenser", tags=["Ops Dispenser Execution"])
optional_security = HTTPBearer(auto_error=False)

class DispenseExecuteRequest(BaseModel):
    work_order_item_id: str
    device_id: str = "esp32_accord_01"
    operator_user_id: Optional[str] = None
    operator_username: Optional[str] = None
    operator_full_name: Optional[str] = None

class EmergencyStopRequest(BaseModel):
    device_id: str = "esp32_accord_01"

@router.post("/execute")
def execute_dispense(
    req: DispenseExecuteRequest,
    background_tasks: BackgroundTasks,
    auth: Optional[HTTPAuthorizationCredentials] = Depends(optional_security),
    db: Session = Depends(get_db)
):
    """
    Initializes the automated dispense sequence, starts background execution via MQTT,
    and immediately returns job_id (<50ms) so the frontend can poll live progress smoothly.
    Captures operator identity from Authorization token or request body for full audit traceability.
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

        # Clean up any stale/stuck executing jobs so new dispense can always run
        stale_jobs = db.query(OpsDispenserJob).filter(
            OpsDispenserJob.work_order_item_id == req.work_order_item_id,
            OpsDispenserJob.status == "EXECUTING"
        ).all()
        for sj in stale_jobs:
            sj.status = "ABORTED"
            sj.error_message = "Superseded by new dispense request"
        if stale_jobs:
            db.commit()

        # Initialize DB job & steps with dynamic offset calculations and operator attribution
        job = orchestrator.prepare_dispense_job(
            db=db,
            work_order_item_id=req.work_order_item_id,
            device_id=req.device_id,
            operator_user_id=operator_user_id,
            operator_username=operator_username,
            operator_full_name=operator_full_name
        )

        # Dispatch background motor orchestration
        background_tasks.add_task(
            orchestrator.execute_job_steps,
            str(job.id),
            req.device_id
        )

        return {
            "ok": True,
            "job_id": str(job.id),
            "operator": {
                "user_id": operator_user_id,
                "username": operator_username,
                "full_name": operator_full_name
            },
            "message": "Dispense job queued and running in background"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Execution error: {str(e)}")


@router.post("/abort")
def emergency_stop(req: EmergencyStopRequest, db: Session = Depends(get_db)):
    """
    Triggers an immediate Emergency Stop across MQTT to cut stepper motor driver enable pins
    and marks any active executing jobs as ABORTED in the database.
    """
    try:
        # Signal active orchestrator thread to stop immediately
        orchestrator.active_job_id = None

        # Mark all executing jobs as ABORTED
        active_jobs = db.query(OpsDispenserJob).filter(OpsDispenserJob.status == "EXECUTING").all()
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
            "message": "EMERGENCY_STOP command dispatched via MQTT",
            "command": cmd
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Abort error: {str(e)}")

@router.get("/job/{job_id}")
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Returns real-time status and granular audit step logs for a dispense job.
    """
    job = db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail=f"Dispense job '{job_id}' not found")

    return {
        "ok": True,
        "job_id": str(job.id),
        "work_order_item_id": str(job.work_order_item_id),
        "oid": job.oid,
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
                "slot_number": s.slot_number,
                "accord_id": s.accord_id,
                "accord_name": s.accord_name,
                "requested_ml": float(s.requested_ml or 0.0),
                "dispensed_ml": float(s.dispensed_ml) if s.dispensed_ml is not None else None,
                "calculated_offset_mm": float(s.calculated_offset_mm or 0.0),
                "status": s.status,
                "command_id": s.command_id,
                "pre_dispense_volume_ml": float(s.pre_dispense_volume_ml) if s.pre_dispense_volume_ml is not None else None,
                "post_dispense_volume_ml": float(s.post_dispense_volume_ml) if s.post_dispense_volume_ml is not None else None,
                "duration_seconds": float(s.duration_seconds) if s.duration_seconds is not None else None,
                "error_message": s.error_message,
                "started_at": s.started_at,
                "completed_at": s.completed_at
            }
            for s in sorted(job.steps, key=lambda x: x.step_index)
        ]
    }
