import json
import logging
import os
import time
import uuid
from typing import Dict, Any, Optional
import paho.mqtt.client as mqtt

import sys

logger = logging.getLogger("mqtt_service")
logger.setLevel(logging.INFO)
if not logger.handlers:
    sh = logging.StreamHandler(sys.stdout)
    sh.setLevel(logging.INFO)
    sh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    logger.addHandler(sh)
    logger.propagate = False

# MQTT Broker Configuration (Defaults to free public cloud broker for easy remote testing)
MQTT_ENABLED = os.getenv("MQTT_ENABLED", "true").strip().lower() in ("true", "1", "yes")
MQTT_HOST = os.getenv("MQTT_HOST", "broker.hivemq.com")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

MQTT_KEEPALIVE = 60

class MQTTService:
    def __init__(self):
        self.enabled = MQTT_ENABLED
        self.client = mqtt.Client(client_id=f"fastapi_backend_{uuid.uuid4().hex[:8]}")
        self.connected = False
        
        # In-memory status tracking for devices and commands (In production, backed by Postgres/Redis)
        self.devices_status: Dict[str, Dict[str, Any]] = {}
        self.command_tracker: Dict[str, Dict[str, Any]] = {}

        # Set callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def start(self):
        """Starts the MQTT loop in background thread."""
        if not self.enabled:
            logger.info("MQTT is disabled (MQTT_ENABLED=false); skipping broker connection.")
            return
        try:
            logger.info(f"Connecting to MQTT Broker at {MQTT_HOST}:{MQTT_PORT}...")
            self.client.connect_async(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
            self.client.loop_start()
        except Exception as e:
            logger.error(f"Failed to initiate MQTT connection: {e}")

    def stop(self):
        """Stops the MQTT client loop gracefully."""
        if not self.enabled:
            return
        self.client.loop_stop()
        self.client.disconnect()
        logger.info("MQTT Client disconnected.")

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.connected = True
            logger.info(f"Successfully connected to MQTT Broker ({MQTT_HOST}:{MQTT_PORT})")
            
            # Subscribe to all device incoming channels
            client.subscribe("devices/+/ack", qos=1)
            client.subscribe("devices/+/telemetry", qos=1)
            client.subscribe("devices/+/lwt", qos=1)
            logger.info("Subscribed to MQTT topics: devices/+/ack, devices/+/telemetry, devices/+/lwt")
        else:
            logger.error(f"MQTT Connection failed with code {rc}")

    def _on_disconnect(self, client, userdata, rc):
        self.connected = False
        logger.warning(f"Disconnected from MQTT Broker (rc={rc})")

    def _on_message(self, client, userdata, msg):
        try:
            if not msg.payload:
                return
            topic = msg.topic
            payload = json.loads(msg.payload.decode("utf-8"))
            topic_parts = topic.split("/")
            
            if len(topic_parts) >= 3:
                device_id = topic_parts[1]
                channel = topic_parts[2]

                if channel == "ack":
                    self._handle_ack(device_id, payload)
                elif channel == "telemetry":
                    self._handle_telemetry(device_id, payload)
                elif channel == "lwt":
                    self._handle_lwt(device_id, payload)
        except Exception as e:
            logger.error(f"Error parsing MQTT message from {msg.topic}: {e}")

    def _handle_ack(self, device_id: str, payload: dict):
        command_id = payload.get("command_id")
        status = payload.get("status")
        timestamp = payload.get("timestamp", time.time())
        message = payload.get("message", "")

        logger.info(f"Received ACK from {device_id}: Cmd={command_id}, Status={status}")

        if command_id:
            if command_id not in self.command_tracker:
                self.command_tracker[command_id] = {
                    "command_id": command_id,
                    "device_id": device_id,
                    "status": status,
                    "created_at": timestamp,
                    "last_update": timestamp,
                    "message": message,
                    "history": []
                }
            else:
                self.command_tracker[command_id]["status"] = status
                self.command_tracker[command_id]["last_update"] = timestamp
                self.command_tracker[command_id]["message"] = message

            if "history" not in self.command_tracker[command_id]:
                self.command_tracker[command_id]["history"] = []
            self.command_tracker[command_id]["history"].append({
                "status": status,
                "timestamp": timestamp,
                "message": message
            })


    def _handle_telemetry(self, device_id: str, payload: dict):
        self.devices_status[device_id] = {
            "online": True,
            "last_ping": time.time(),
            "telemetry": payload
        }

    def _handle_lwt(self, device_id: str, payload: dict):
        logger.warning(f"LWT Received: Device {device_id} is OFFLINE")
        self.devices_status[device_id] = {
            "online": False,
            "last_ping": time.time(),
            "telemetry": payload
        }

    def send_test_command(self, device_id: str, action: str = "TEST_TRIGGER", params: Optional[dict] = None) -> dict:
        """Publishes a reliable test command to the specified ESP32 device using QoS 1."""
        command_id = f"cmd_{uuid.uuid4().hex[:12]}"
        now = time.time()
        
        payload = {
            "command_id": command_id,
            "device_id": device_id,
            "action": action,
            "params": params or {"duration_ms": 1000},
            "timestamp": now
        }

        # Save to command tracker
        self.command_tracker[command_id] = {
            "command_id": command_id,
            "device_id": device_id,
            "action": action,
            "status": "QUEUED",
            "created_at": now,
            "last_update": now,
            "message": "Command queued and published to MQTT broker",
            "history": [{"status": "QUEUED", "timestamp": now, "message": "Published to broker"}]
        }

        topic = f"devices/{device_id}/command"
        
        # Publish with QoS 1 (At least once delivery guarantee)
        info = self.client.publish(topic, json.dumps(payload), qos=1)
        info.wait_for_publish(timeout=3.0)

        logger.info(f"Published command {command_id} to {topic}")
        return self.command_tracker[command_id]

    def get_device_status(self, device_id: str) -> dict:
        status = self.devices_status.get(device_id, {
            "online": False,
            "last_ping": None,
            "telemetry": {}
        })
        # Check timeout (if ping is older than 15 seconds, mark offline)
        if status.get("last_ping") and (time.time() - status["last_ping"] > 15):
            status["online"] = False
        return status

    def get_command_status(self, command_id: str) -> Optional[dict]:
        return self.command_tracker.get(command_id)


# Global singleton instance for FastAPI app
mqtt_service = MQTTService()
