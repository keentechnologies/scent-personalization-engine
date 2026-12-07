from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, Dict, Any
from app.services.mqtt_service import mqtt_service

router = APIRouter(prefix="/api/v1/dispenser", tags=["ESP32 Dispenser Test"])

class TestTriggerRequest(BaseModel):
    device_id: str = "esp32_test_01"
    action: str = "TEST_TRIGGER"
    duration_ms: Optional[int] = 1000

@router.post("/test-trigger")
async def trigger_test_command(req: TestTriggerRequest):
    """
    Triggers a reliable test command (3-way handshake) to a remote ESP32 device.
    Publishes to MQTT with QoS 1.
    """
    try:
        cmd_result = mqtt_service.send_test_command(
            device_id=req.device_id,
            action=req.action,
            params={"duration_ms": req.duration_ms}
        )
        return {
            "ok": True,
            "message": "Command successfully queued and sent to MQTT Broker",
            "command": cmd_result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to publish command: {str(e)}")

@router.get("/status/{device_id}")
async def get_device_status(device_id: str):
    """
    Returns the real-time online/offline status and telemetry ping of the specified ESP32 device.
    """
    status = mqtt_service.get_device_status(device_id)
    return {
        "ok": True,
        "device_id": device_id,
        "status": status
    }

@router.get("/command/{command_id}")
async def get_command_status(command_id: str):
    """
    Tracks the full 3-way handshake status lifecycle of a specific command.
    """
    cmd = mqtt_service.get_command_status(command_id)
    if not cmd:
        raise HTTPException(status_code=404, detail="Command ID not found")
    return {
        "ok": True,
        "command": cmd
    }

@router.get("/health")
async def get_mqtt_health():
    """
    Checks if the FastAPI backend is connected to the MQTT Broker.
    """
    return {
        "ok": True,
        "mqtt_connected": mqtt_service.connected,
        "broker_host": mqtt_service.MQTT_HOST if hasattr(mqtt_service, 'MQTT_HOST') else "mosquitto"
    }
