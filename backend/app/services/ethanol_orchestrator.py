import json
import logging
import time
import sys
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.database import SessionLocal
from app.models.ops.dispenser_job import OpsDispenserJob, OpsDispenserJobStep
from app.models.ops.production import OpsWorkOrderItem, OpsStageTraceLog
from app.models.order import OrderItem
from app.services.mqtt_service import mqtt_service

logger = logging.getLogger("ethanol_orchestrator")
logger.setLevel(logging.INFO)
if not logger.handlers:
    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(logging.INFO)
    sh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(sh)
    logger.propagate = False

def now_utc() -> datetime:
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)

def calc_duration(start: Optional[datetime], end: Optional[datetime]) -> float:
    """Safely calculate duration in seconds handling timezone-aware and naive datetimes."""
    if not start or not end:
        return 0.0
    if start.tzinfo is None and end.tzinfo is not None:
        start = start.replace(tzinfo=timezone.utc)
    elif start.tzinfo is not None and end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)
    return round(max(0.0, (end - start).total_seconds()), 2)

class EthanolOrchestrator:
    def __init__(self):
        self.active_job_id: Optional[str] = None

    def prepare_ethanol_job(
        self,
        db: Session,
        work_order_item_id: str,
        dispense_ml: Optional[float] = 30.0,
        device_id: str = "esp32_ethanol_01",
        operator_user_id: Optional[str] = None,
        operator_username: Optional[str] = None,
        operator_full_name: Optional[str] = None,
        test_mode: bool = False
    ) -> OpsDispenserJob:
        """
        Validates work order item, calculates or defaults ethanol volume (30ml constant for testing),
        and records job and step logs in PostgreSQL.
        """
        wo_item = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.id == work_order_item_id).first()
        if not wo_item:
            raise ValueError(f"OpsWorkOrderItem '{work_order_item_id}' not found")

        # In non-test mode, verify item is at Step 3 (Ethanol Filling)
        if not test_mode and wo_item.current_stage_code != 3:
            # If in stage 1 or 2 and test_mode is False, give informative error
            raise ValueError(
                f"Item [{wo_item.oid}] is currently at Stage {wo_item.current_stage_code}. "
                f"Ethanol dispensing is for Stage 3. Enable test_mode or use Test Bypass to skip."
            )

        # Volume Calculation:
        # Currently constant 30.0 ml as requested.
        # Prepared for later intelligence: if backend provides specific calculation based on bottle size.
        target_ml = float(dispense_ml if dispense_ml and dispense_ml > 0 else 30.0)

        # Try to inspect order_item bottle size for intelligence fallback
        order_item = db.query(OrderItem).filter(OrderItem.id == wo_item.source_order_item_id).first()
        if order_item:
            logger.info(f"OrderItem for {wo_item.oid}: size={order_item.size}, combo={order_item.combo_name}")

        # Clean up any stale executing jobs for this item
        stale_jobs = db.query(OpsDispenserJob).filter(
            OpsDispenserJob.work_order_item_id == wo_item.id,
            OpsDispenserJob.device_id == device_id,
            OpsDispenserJob.status == "EXECUTING"
        ).all()
        for sj in stale_jobs:
            sj.status = "ABORTED"
            sj.error_message = "Superseded by new dispense request"
        if stale_jobs:
            db.commit()

        # 1. Create Header Job in DB
        job = OpsDispenserJob(
            work_order_item_id=wo_item.id,
            oid=wo_item.oid or "OID-UNKNOWN",
            device_id=device_id,
            status="EXECUTING",
            total_dispense_ml=target_ml,
            started_at=now_utc(),
            operator_user_id=operator_user_id,
            operator_username=operator_username,
            operator_full_name=operator_full_name
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        # 2. Create Step Record (Step 1: DISPENSE_ETHANOL)
        step = OpsDispenserJobStep(
            job_id=job.id,
            step_index=1,
            action_type="DISPENSE_ETHANOL",
            slot_number=None,
            accord_id=None,
            accord_name="Ethanol (Denatured 99.9%)",
            requested_ml=target_ml,
            status="PENDING",
            started_at=now_utc()
        )
        db.add(step)
        db.commit()
        db.refresh(job)

        logger.info(f"Prepared Ethanol Job {job.id} for [{job.oid}]: {target_ml}ml on {device_id}")
        return job

    def execute_job_steps(
        self,
        job_id: str,
        device_id: str = "esp32_ethanol_01",
        timeout_sec: int = 120
    ) -> Dict[str, Any]:
        """
        Executes ethanol dispense via MQTT.
        Publishes DISPENSE_ETHANOL command to devices/esp32_ethanol_01/command and awaits ACK.
        """
        self.active_job_id = job_id
        db = SessionLocal()
        try:
            job = db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
            if not job:
                logger.error(f"Ethanol job {job_id} not found for execution")
                return {"ok": False, "message": "Job not found"}

            wo_item = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.id == job.work_order_item_id).first()
            step_record = next((s for s in job.steps if s.action_type == "DISPENSE_ETHANOL"), None)
            if not step_record:
                logger.error(f"Step record missing for job {job_id}")
                return {"ok": False, "message": "Step record missing"}

            target_ml = float(step_record.requested_ml or 30.0)

            logger.info(f"======= ETHANOL DISPENSE START: {target_ml}ml on {device_id} =======")
            step_record.status = "SENT"
            step_record.started_at = now_utc()
            db.commit()

            # Publish MQTT Command to Ethanol ESP32
            cmd = mqtt_service.send_test_command(
                device_id=device_id,
                action="DISPENSE_ETHANOL",
                params={
                    "dispense_ml": target_ml
                }
            )
            step_record.command_id = cmd["command_id"]
            db.commit()
            logger.info(f"  Published DISPENSE_ETHANOL command: {cmd['command_id']}")

            # Wait for physical ACK (ACKNOWLEDGED -> EXECUTING -> SUCCESS / ERROR)
            ack_success = self._wait_for_step_ack(cmd["command_id"], timeout_sec=timeout_sec, job_id=job_id)

            if not ack_success:
                db.refresh(job)
                if job.status == "ABORTED":
                    logger.info(f"Ethanol Job {job_id} was aborted by operator.")
                    return {"ok": False, "message": "Job aborted by operator", "job_id": str(job.id)}
                step_record.status = "FAILED"
                step_record.error_message = "Ethanol dispense timeout or hardware error"
                step_record.completed_at = now_utc()
                step_record.duration_seconds = calc_duration(step_record.started_at, step_record.completed_at)
                job.status = "FAILED"
                job.error_message = "Ethanol dispense failed"
                db.commit()
                logger.error(f"======= ETHANOL DISPENSE FAILED: Job {job_id} =======")
                return {"ok": False, "message": "Ethanol dispense failed", "job_id": str(job.id)}

            # SUCCESS!
            step_record.status = "SUCCESS"
            step_record.dispensed_ml = target_ml
            step_record.completed_at = now_utc()
            step_record.duration_seconds = calc_duration(step_record.started_at, step_record.completed_at)

            job.status = "COMPLETED"
            job.completed_at = now_utc()
            db.commit()

            logger.info(f"======= ETHANOL DISPENSE SUCCESS ({step_record.duration_seconds}s) =======")

            # Auto-advance production stage: Stage 2 (Ethanol Filling) -> Stage 3 (Accord Filling)
            if wo_item:
                try:
                    self._advance_to_stage_3(db, wo_item, operator_user_id=job.operator_user_id)
                except Exception as ex:
                    logger.warning(f"Could not auto-advance to Stage 3: {ex}")

            return {
                "ok": True,
                "message": f"Successfully dispensed {target_ml}ml ethanol!",
                "job_id": str(job.id),
                "dispensed_ml": target_ml,
                "duration_seconds": step_record.duration_seconds,
                "operator": {
                    "user_id": str(job.operator_user_id) if job.operator_user_id else None,
                    "username": job.operator_username,
                    "full_name": job.operator_full_name
                }
            }

        except Exception as e:
            logger.error(f"Ethanol orchestration error: {e}", exc_info=True)
            try:
                job = db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
                if job and job.status != "ABORTED":
                    job.status = "FAILED"
                    job.error_message = str(e)
                    db.commit()
            except Exception:
                pass
            return {"ok": False, "message": f"Orchestration error: {str(e)}", "job_id": job_id}
        finally:
            if self.active_job_id == job_id:
                self.active_job_id = None
            db.close()

    def _advance_to_stage_3(self, db: Session, item: OpsWorkOrderItem, operator_user_id: Optional[Any] = None):
        """Advances work order item unit from Stage 2 to Stage 3 (Accord Filling) with trace logging."""
        old_stage = item.current_stage_code
        new_stage = 3

        item.current_stage_code = new_stage

        # Close previous trace
        prev_trace = db.query(OpsStageTraceLog).filter(
            OpsStageTraceLog.work_order_item_id == item.id,
            OpsStageTraceLog.to_stage_code == old_stage,
            OpsStageTraceLog.end_time.is_(None)
        ).order_by(OpsStageTraceLog.created_at.desc()).first()

        if prev_trace:
            prev_trace.end_time = func.now()
            prev_trace.stage_status = "COMPLETED"

        # Start stage 3 trace
        new_trace = OpsStageTraceLog(
            work_order_item_id=item.id,
            oid=item.oid,
            from_stage_code=old_stage,
            to_stage_code=new_stage,
            stage_status="IN_PROGRESS",
            unit_validation_passed=True,
            queue_validation_passed=True,
            start_time=func.now(),
            performed_by_user_id=operator_user_id
        )
        db.add(new_trace)
        db.commit()
        logger.info(f"Advanced [{item.oid}] from Stage {old_stage} to Stage {new_stage} (Accord Filling)")

    def _wait_for_step_ack(self, command_id: str, timeout_sec: int, job_id: Optional[str] = None) -> bool:
        """Polls in-memory MQTT tracker for SUCCESS or ERROR status with abort awareness."""
        logger.info(f"  ⏳ Waiting for ACK on Ethanol command {command_id} (timeout={timeout_sec}s)...")
        start = time.time()
        last_status = None
        last_db_check = time.time()

        while time.time() - start < timeout_sec:
            if job_id:
                if self.active_job_id != job_id:
                    logger.warning(f"  🛑 Ethanol Job {job_id} cancelled or superseded.")
                    return False
                if time.time() - last_db_check > 1.0:
                    last_db_check = time.time()
                    chk_db = SessionLocal()
                    try:
                        j = chk_db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
                        if j and j.status == "ABORTED":
                            logger.warning(f"  🛑 Ethanol Job {job_id} was marked ABORTED in DB.")
                            return False
                    finally:
                        chk_db.close()

            cmd = mqtt_service.get_command_status(command_id)
            if cmd:
                status = cmd.get("status")
                if status != last_status:
                    elapsed = time.time() - start
                    logger.info(f"  📡 ACK Update for {command_id}: status={status} (elapsed={elapsed:.1f}s)")
                    last_status = status
                    if job_id and status in ("EXECUTING", "ACKNOWLEDGED"):
                        status_db = SessionLocal()
                        try:
                            step_db = status_db.query(OpsDispenserJobStep).filter(
                                OpsDispenserJobStep.command_id == command_id
                            ).first()
                            if step_db and step_db.status != "SUCCESS":
                                step_db.status = status
                                status_db.commit()
                        finally:
                            status_db.close()

                if status == "SUCCESS":
                    logger.info(f"  ✅ ACK SUCCESS for {command_id} after {time.time() - start:.1f}s")
                    return True
                elif status in ("ERROR", "FAILED"):
                    logger.warning(f"  ❌ ACK {status} for {command_id}: {cmd.get('message', '')}")
                    return False

            time.sleep(0.5)

        elapsed = time.time() - start
        logger.error(f"  ⏰ ACK TIMEOUT for Ethanol command {command_id} after {elapsed:.1f}s! Last status={last_status}")
        return False

ethanol_orchestrator = EthanolOrchestrator()
