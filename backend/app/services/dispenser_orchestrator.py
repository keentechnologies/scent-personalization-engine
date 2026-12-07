import json
import logging
import time
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.ops.dispenser import OpsDispenserSlot
from app.models.ops.dispenser_job import OpsDispenserJob, OpsDispenserJobStep
from app.models.ops.production import OpsWorkOrderItem
from app.models.order import OrderItem
from app.services.mqtt_service import mqtt_service
from app.services.dispenser_kinematics import kinematics
from app.services.ops_production_service import validate_stage_advancement

import sys

logger = logging.getLogger("dispenser_orchestrator")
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

class DispenserOrchestrator:
    def __init__(self):
        self.active_job_id: Optional[str] = None

    def prepare_dispense_job(
        self,
        db: Session,
        work_order_item_id: str,
        device_id: str = "esp32_accord_01",
        operator_user_id: Optional[str] = None,
        operator_username: Optional[str] = None,
        operator_full_name: Optional[str] = None
    ) -> OpsDispenserJob:
        """
        Validates work order item, resolves accords, calculates dynamic offsets,
        and initializes job and step records in the database with operator attribution.
        """
        # 1. Resolve WorkOrderItem & OrderItem
        wo_item = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.id == work_order_item_id).first()
        if not wo_item:
            raise ValueError(f"OpsWorkOrderItem '{work_order_item_id}' not found")

        order_item = db.query(OrderItem).filter(OrderItem.id == wo_item.source_order_item_id).first()
        if not order_item:
            raise ValueError(f"OrderItem not found for work order item '{work_order_item_id}'")

        # 2. Extract formula accords
        required_accords = []
        if order_item.accord_1_id and float(order_item.accord_1_volume_ml or 0) > 0:
            required_accords.append({
                "accord_id": str(order_item.accord_1_id),
                "required_ml": float(order_item.accord_1_volume_ml)
            })
        if order_item.accord_2_id and float(order_item.accord_2_volume_ml or 0) > 0:
            required_accords.append({
                "accord_id": str(order_item.accord_2_id),
                "required_ml": float(order_item.accord_2_volume_ml)
            })
        if order_item.accord_3_id and float(order_item.accord_3_volume_ml or 0) > 0:
            required_accords.append({
                "accord_id": str(order_item.accord_3_id),
                "required_ml": float(order_item.accord_3_volume_ml)
            })

        if not required_accords:
            raise ValueError("No valid accords found in formula for dispensing")

        # 3. Pre-check Volume Guard & Slot Resolution
        all_slots = db.query(OpsDispenserSlot).filter(OpsDispenserSlot.accord_id.isnot(None)).all()
        slot_map = {s.accord_id: s for s in all_slots}

        job_steps_plan = []
        total_ml = 0.0

        for req in required_accords:
            acc_id = req["accord_id"]
            req_ml = req["required_ml"]
            total_ml += req_ml

            slot = slot_map.get(acc_id)
            if not slot:
                raise ValueError(f"Accord '{acc_id}' is not assigned to any physical carousel slot")
            if float(slot.current_volume_ml) < req_ml:
                raise ValueError(f"Insufficient volume for '{slot.accord_name}' in Slot {slot.slot_number}. Available: {slot.current_volume_ml}ml, Required: {req_ml}ml")

            # Calculate Dynamic Plunger Offset Height
            dyn_offset = kinematics.calculate_dynamic_offset(
                current_volume_ml=float(slot.current_volume_ml),
                max_capacity_ml=float(slot.max_capacity_ml),
                base_offset_mm=float(slot.base_offset_mm) if hasattr(slot, 'base_offset_mm') else 7.00,
                mm_per_ml=float(slot.mm_per_ml) if hasattr(slot, 'mm_per_ml') else 3.60
            )

            job_steps_plan.append({
                "slot_number": slot.slot_number,
                "accord_id": acc_id,
                "accord_name": slot.accord_name,
                "requested_ml": req_ml,
                "calculated_offset_mm": dyn_offset
            })

        # 4. Create Header Job Log in DB
        job = OpsDispenserJob(
            work_order_item_id=wo_item.id,
            oid=wo_item.oid or "OID-UNKNOWN",
            device_id=device_id,
            status="EXECUTING",
            total_dispense_ml=total_ml,
            started_at=now_utc(),
            operator_user_id=operator_user_id,
            operator_username=operator_username,
            operator_full_name=operator_full_name
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        # 5. Create Step Records in DB
        # Step 0: HOME_ALL
        step0 = OpsDispenserJobStep(
            job_id=job.id,
            step_index=0,
            action_type="HOME_ALL",
            status="PENDING",
            started_at=now_utc()
        )
        db.add(step0)

        # Dispense Steps
        for idx, plan in enumerate(job_steps_plan, start=1):
            step = OpsDispenserJobStep(
                job_id=job.id,
                step_index=idx,
                action_type="DISPENSE_SINGLE_SLOT",
                slot_number=plan["slot_number"],
                accord_id=plan["accord_id"],
                accord_name=plan["accord_name"],
                requested_ml=plan["requested_ml"],
                calculated_offset_mm=plan["calculated_offset_mm"],
                status="PENDING"
            )
            db.add(step)

        # Final Re-Homing Verification Step
        step_final = OpsDispenserJobStep(
            job_id=job.id,
            step_index=len(job_steps_plan) + 1,
            action_type="HOME_ALL",
            status="PENDING"
        )
        db.add(step_final)

        db.commit()
        db.refresh(job)
        return job

    def execute_job_steps(
        self,
        job_id: str,
        device_id: str = "esp32_accord_01",
        timeout_per_step_sec: int = 300
    ) -> Dict[str, Any]:
        """
        Executes job steps sequentially in the background via MQTT.
        Runs with generous 300s timeout so long physical motor moves are never killed prematurely.
        """
        self.active_job_id = job_id
        db = SessionLocal()
        try:
            job = db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
            if not job:
                logger.error(f"Job {job_id} not found for execution")
                return {"ok": False, "message": "Job not found"}

            wo_item = db.query(OpsWorkOrderItem).filter(OpsWorkOrderItem.id == job.work_order_item_id).first()
            step_records = sorted(job.steps, key=lambda s: s.step_index)
            step0 = step_records[0]

            # Step 0: HOME_ALL
            logger.info(f"======= STEP 0: HOME_ALL on {device_id} =======")
            step0.status = "SENT"
            step0.started_at = now_utc()
            db.commit()

            cmd0 = mqtt_service.send_test_command(
                device_id=device_id,
                action="HOME_ALL",
                params={}
            )
            step0.command_id = cmd0["command_id"]
            db.commit()
            logger.info(f"  Published HOME_ALL command: {cmd0['command_id']}")

            ack_success = self._wait_for_step_ack(cmd0["command_id"], timeout_per_step_sec, job_id=job_id)
            if not ack_success:
                db.refresh(job)
                if job.status == "ABORTED":
                    logger.info(f"Job {job_id} was aborted by operator during HOME_ALL.")
                    return {"ok": False, "message": "Job aborted by operator", "job_id": str(job.id)}
                step0.status = "FAILED"
                step0.error_message = "Homing timeout or error response"
                step0.completed_at = now_utc()
                step0.duration_seconds = calc_duration(step0.started_at, step0.completed_at)
                job.status = "FAILED"
                job.error_message = "Machine homing failed"
                db.commit()
                logger.error("======= HOME_ALL FAILED =======")
                return {"ok": False, "message": "Machine homing failed", "job_id": str(job.id)}

            step0.status = "SUCCESS"
            step0.completed_at = now_utc()
            step0.duration_seconds = calc_duration(step0.started_at, step0.completed_at)
            db.commit()
            logger.info(f"======= HOME_ALL SUCCESS ({step0.duration_seconds}s) =======")

            # Execute Dispense Steps
            for step_rec in [s for s in step_records[1:] if s.action_type == "DISPENSE_SINGLE_SLOT"]:
                # Check for abort before starting step
                db.refresh(job)
                if job.status == "ABORTED" or self.active_job_id != job_id:
                    logger.info(f"Job {job_id} was aborted before Step {step_rec.step_index}.")
                    return {"ok": False, "message": "Job aborted by operator", "job_id": str(job.id)}

                logger.info(f"======= STEP {step_rec.step_index}: DISPENSE_SINGLE_SLOT (Slot {step_rec.slot_number}, {step_rec.accord_name}, {step_rec.requested_ml}ml, Offset {step_rec.calculated_offset_mm}mm) =======")
                step_rec.status = "SENT"
                step_rec.started_at = now_utc()

                # Audit: capture pre-dispense inventory volume
                slot_db = db.query(OpsDispenserSlot).filter(OpsDispenserSlot.slot_number == step_rec.slot_number).first()
                if slot_db:
                    step_rec.pre_dispense_volume_ml = float(slot_db.current_volume_ml)

                cmd = mqtt_service.send_test_command(
                    device_id=device_id,
                    action="DISPENSE_SINGLE_SLOT",
                    params={
                        "slot": step_rec.slot_number,
                        "dispense_ml": float(step_rec.requested_ml),
                        "offset_mm": float(step_rec.calculated_offset_mm)
                    }
                )
                step_rec.command_id = cmd["command_id"]
                db.commit()
                logger.info(f"  Published DISPENSE command: {cmd['command_id']}")

                step_ack_success = self._wait_for_step_ack(cmd["command_id"], timeout_per_step_sec, job_id=job_id)
                if not step_ack_success:
                    db.refresh(job)
                    if job.status == "ABORTED":
                        logger.info(f"Job {job_id} was aborted by operator during Step {step_rec.step_index}.")
                        return {"ok": False, "message": "Job aborted by operator", "job_id": str(job.id)}
                    step_rec.status = "FAILED"
                    step_rec.error_message = f"Dispense failed for slot {step_rec.slot_number}"
                    step_rec.completed_at = now_utc()
                    step_rec.duration_seconds = calc_duration(step_rec.started_at, step_rec.completed_at)
                    job.status = "FAILED"
                    job.error_message = f"Failed at Slot {step_rec.slot_number}"
                    db.commit()
                    logger.error(f"======= STEP {step_rec.step_index} FAILED =======")
                    return {"ok": False, "message": f"Dispense failed at Slot {step_rec.slot_number}", "job_id": str(job.id)}

                # SUCCESS! Update Step Audit & Deduct Inventory Volume in DB
                step_rec.status = "SUCCESS"
                step_rec.completed_at = now_utc()
                step_rec.duration_seconds = calc_duration(step_rec.started_at, step_rec.completed_at)
                step_rec.dispensed_ml = float(step_rec.requested_ml)

                if slot_db:
                    new_vol = max(0.0, float(slot_db.current_volume_ml) - float(step_rec.requested_ml))
                    slot_db.current_volume_ml = new_vol
                    slot_db.last_refilled_at = now_utc()
                    if job.operator_user_id:
                        slot_db.updated_by_user_id = job.operator_user_id
                    step_rec.post_dispense_volume_ml = new_vol

                db.commit()
                logger.info(f"======= STEP {step_rec.step_index} SUCCESS (Deducted {step_rec.dispensed_ml}ml | Remaining: {step_rec.post_dispense_volume_ml}ml | Duration: {step_rec.duration_seconds}s) =======")

            # Final Step: Physical Re-Homing Verification to Slot 0 Magnet via Hall Sensor
            logger.info("======= FINAL STEP: Seeking Physical Magnet (HOME_ALL) to Re-Zero Carousel =======")
            final_step_rec = next((s for s in step_records if s.step_index == len(step_records) - 1 and s.action_type == "HOME_ALL"), None)
            if final_step_rec:
                final_step_rec.status = "SENT"
                final_step_rec.started_at = now_utc()
                db.commit()

            cmd_final = mqtt_service.send_test_command(
                device_id=device_id,
                action="HOME_ALL",
                params={}
            )
            if final_step_rec:
                final_step_rec.command_id = cmd_final["command_id"]
                db.commit()

            self._wait_for_step_ack(cmd_final["command_id"], timeout_sec=120, job_id=job_id)

            if final_step_rec:
                final_step_rec.status = "SUCCESS"
                final_step_rec.completed_at = now_utc()
                final_step_rec.duration_seconds = calc_duration(final_step_rec.started_at, final_step_rec.completed_at)
                db.commit()
            logger.info("======= FINAL HOMING TO MAGNET COMPLETE =======")


            # Complete Job & Advance Production Stage (Step 3 -> Step 4)
            job.status = "COMPLETED"
            job.completed_at = now_utc()
            db.commit()

            if wo_item:
                try:
                    validate_stage_advancement(db=db, item=wo_item, performed_by_user_id=job.operator_user_id)
                except Exception as e:
                    logger.warning(f"Stage advancement error: {e}")

            logger.info(f"======= JOB {job_id} FULLY COMPLETED (Operator: {job.operator_username or 'System'}) =======")
            return {
                "ok": True,
                "message": "All accords dispensed successfully!",
                "job_id": str(job.id),
                "total_dispensed_ml": float(job.total_dispense_ml),
                "operator": {
                    "user_id": str(job.operator_user_id) if job.operator_user_id else None,
                    "username": job.operator_username,
                    "full_name": job.operator_full_name
                }
            }

        except Exception as e:
            logger.error(f"Orchestration error in background: {e}", exc_info=True)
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

    def run_dispense_job(
        self,
        db: Session,
        work_order_item_id: str,
        device_id: str = "esp32_accord_01",
        timeout_per_step_sec: int = 300
    ) -> Dict[str, Any]:
        """Synchronous wrapper for test execution."""
        job = self.prepare_dispense_job(db=db, work_order_item_id=work_order_item_id, device_id=device_id)
        return self.execute_job_steps(job_id=str(job.id), device_id=device_id, timeout_per_step_sec=timeout_per_step_sec)


    def _wait_for_step_ack(self, command_id: str, timeout_sec: int, job_id: Optional[str] = None) -> bool:
        """Polls in-memory MQTT tracker for SUCCESS or ERROR status with abort awareness."""
        logger.info(f"  ⏳ Waiting for ACK on command {command_id} (timeout={timeout_sec}s)...")
        start = time.time()
        last_status = None
        last_db_check = time.time()
        while time.time() - start < timeout_sec:
            # Immediate abort / cancellation check
            if job_id:
                if self.active_job_id != job_id:
                    logger.warning(f"  🛑 Job {job_id} cancelled or superseded.")
                    return False
                if time.time() - last_db_check > 1.0:
                    last_db_check = time.time()
                    chk_db = SessionLocal()
                    try:
                        j = chk_db.query(OpsDispenserJob).filter(OpsDispenserJob.id == job_id).first()
                        if j and j.status == "ABORTED":
                            logger.warning(f"  🛑 Job {job_id} was marked ABORTED in database. Halting wait.")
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
                            step_db = status_db.query(OpsDispenserJobStep).filter(OpsDispenserJobStep.command_id == command_id).first()
                            if step_db and step_db.status != "SUCCESS":
                                step_db.status = status
                                status_db.commit()
                        finally:
                            status_db.close()
                if status == "SUCCESS":
                    logger.info(f"  ✅ ACK SUCCESS for {command_id} after {time.time() - start:.1f}s")
                    return True
                elif status == "ERROR" or status == "FAILED":
                    logger.warning(f"  ❌ ACK {status} for {command_id}: {cmd.get('message', '')}")
                    return False
            time.sleep(0.5)
        elapsed = time.time() - start
        logger.error(f"  ⏰ ACK TIMEOUT for {command_id} after {elapsed:.1f}s! Last status={last_status}")
        logger.error(f"     MQTT connected={mqtt_service.connected}, tracker keys={list(mqtt_service.command_tracker.keys())[-5:]}")
        return False

orchestrator = DispenserOrchestrator()
