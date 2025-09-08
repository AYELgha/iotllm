#!/usr/bin/env python3
"""
IoT Device Manager for Smart Farm
Manages device registration, status monitoring, and commands
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import paho.mqtt.client as mqtt
import argparse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeviceManager:
    def __init__(self, mqtt_host: str = "localhost", mqtt_port: int = 1883):
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.client = None
        self.is_running = False
        
        # Device registry
        self.devices: Dict[str, Dict[str, Any]] = {}
        self.device_last_seen: Dict[str, datetime] = {}
        
        # Command handlers
        self.command_handlers = {
            "irrigation": self.handle_irrigation_command,
            "ventilation": self.handle_ventilation_command,
            "lighting": self.handle_lighting_command,
            "fertilizer": self.handle_fertilizer_command
        }

    async def connect_mqtt(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id="device_manager")
            self.client.on_connect = self._on_connect
            self.client.on_message = self._on_message
            self.client.on_disconnect = self._on_disconnect
            
            logger.info(f"Connecting to MQTT broker at {self.mqtt_host}:{self.mqtt_port}")
            self.client.connect(self.mqtt_host, self.mqtt_port, 60)
            self.client.loop_start()
            
            # Wait for connection
            for _ in range(50):
                if self.client.is_connected():
                    return True
                await asyncio.sleep(0.1)
            
            logger.error("Failed to connect to MQTT broker")
            return False
            
        except Exception as e:
            logger.error(f"MQTT connection error: {e}")
            return False

    def _on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback"""
        if rc == 0:
            logger.info("Connected to MQTT broker successfully")
            
            # Subscribe to device status and command topics
            client.subscribe("farm/+/devices/+/status")
            client.subscribe("farm/+/commands/+")
            client.subscribe("farm/+/sensors/+/data")
            
            logger.info("Subscribed to device and command topics")
        else:
            logger.error(f"Failed to connect to MQTT broker. Return code: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        if rc != 0:
            logger.warning("Unexpected MQTT disconnection")

    def _on_message(self, client, userdata, msg):
        """MQTT message callback"""
        try:
            topic = msg.topic
            payload = json.loads(msg.payload.decode('utf-8'))
            
            logger.debug(f"Received message on {topic}: {payload}")
            
            # Route message based on topic
            asyncio.create_task(self._handle_mqtt_message(topic, payload))
            
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    async def _handle_mqtt_message(self, topic: str, payload: Dict[str, Any]):
        """Handle incoming MQTT messages"""
        try:
            topic_parts = topic.split('/')
            
            if len(topic_parts) >= 4 and topic_parts[0] == "farm":
                zone_id = topic_parts[1]
                message_type = topic_parts[2]
                
                if message_type == "devices" and len(topic_parts) >= 5:
                    device_id = topic_parts[3]
                    if topic_parts[4] == "status":
                        await self._handle_device_status(zone_id, device_id, payload)
                
                elif message_type == "commands" and len(topic_parts) >= 4:
                    command_type = topic_parts[3]
                    await self._handle_command(zone_id, command_type, payload)
                
                elif message_type == "sensors" and len(topic_parts) >= 5:
                    sensor_type = topic_parts[3]
                    if topic_parts[4] == "data":
                        await self._handle_sensor_data(zone_id, sensor_type, payload)
                        
        except Exception as e:
            logger.error(f"Error handling MQTT message for topic {topic}: {e}")

    async def _handle_device_status(self, zone_id: str, device_id: str, payload: Dict[str, Any]):
        """Handle device status updates"""
        try:
            device_key = f"{zone_id}:{device_id}"
            
            # Update device registry
            if device_key not in self.devices:
                self.devices[device_key] = {
                    "zone_id": zone_id,
                    "device_id": device_id,
                    "device_type": "unknown",
                    "first_seen": datetime.utcnow(),
                    "status_history": []
                }
            
            device = self.devices[device_key]
            device.update({
                "online": payload.get("online", True),
                "battery_level": payload.get("battery_level"),
                "signal_strength": payload.get("signal_strength"),
                "firmware_version": payload.get("firmware_version"),
                "last_update": datetime.utcnow()
            })
            
            # Update last seen timestamp
            self.device_last_seen[device_key] = datetime.utcnow()
            
            # Store status history (keep last 10 entries)
            device["status_history"].append({
                "timestamp": datetime.utcnow().isoformat(),
                "battery_level": payload.get("battery_level"),
                "signal_strength": payload.get("signal_strength"),
                "online": payload.get("online", True)
            })
            
            if len(device["status_history"]) > 10:
                device["status_history"] = device["status_history"][-10:]
            
            logger.debug(f"Updated device status: {device_id} in {zone_id}")
            
            # Check for low battery or poor signal
            await self._check_device_health(device_key, device)
            
        except Exception as e:
            logger.error(f"Error handling device status: {e}")

    async def _handle_sensor_data(self, zone_id: str, sensor_type: str, payload: Dict[str, Any]):
        """Handle sensor data for device tracking"""
        try:
            device_id = payload.get("device_id")
            if device_id:
                device_key = f"{zone_id}:{device_id}"
                self.device_last_seen[device_key] = datetime.utcnow()
                
                # Update device type if not set
                if device_key in self.devices:
                    if self.devices[device_key]["device_type"] == "unknown":
                        self.devices[device_key]["device_type"] = "sensor"
                        
        except Exception as e:
            logger.error(f"Error handling sensor data: {e}")

    async def _handle_command(self, zone_id: str, command_type: str, payload: Dict[str, Any]):
        """Handle commands sent to devices"""
        try:
            logger.info(f"Processing command: {command_type} for zone {zone_id}")
            
            if command_type in self.command_handlers:
                await self.command_handlers[command_type](zone_id, payload)
            else:
                logger.warning(f"Unknown command type: {command_type}")
                
        except Exception as e:
            logger.error(f"Error handling command: {e}")

    async def handle_irrigation_command(self, zone_id: str, payload: Dict[str, Any]):
        """Handle irrigation commands"""
        try:
            duration = payload.get("duration_minutes", 10)
            water_amount = payload.get("water_amount_liters")
            
            logger.info(f"Starting irrigation in {zone_id} for {duration} minutes")
            
            # Simulate irrigation process
            status_topic = f"farm/{zone_id}/devices/irrigation_system/status"
            
            # Send start status
            start_status = {
                "device_id": "irrigation_system",
                "status": "irrigating",
                "duration_minutes": duration,
                "started_at": datetime.utcnow().isoformat()
            }
            
            if water_amount:
                start_status["water_amount_liters"] = water_amount
            
            self.client.publish(status_topic, json.dumps(start_status))
            
            # Simulate irrigation duration
            await asyncio.sleep(min(duration * 6, 60))  # Scale down for simulation (max 1 minute)
            
            # Send completion status
            end_status = {
                "device_id": "irrigation_system",
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat(),
                "actual_duration_minutes": duration
            }
            
            self.client.publish(status_topic, json.dumps(end_status))
            logger.info(f"Irrigation completed in {zone_id}")
            
        except Exception as e:
            logger.error(f"Error handling irrigation command: {e}")

    async def handle_ventilation_command(self, zone_id: str, payload: Dict[str, Any]):
        """Handle ventilation commands"""
        try:
            action = payload.get("action", "auto")  # auto, on, off
            fan_speed = payload.get("fan_speed", 50)  # percentage
            
            logger.info(f"Setting ventilation in {zone_id}: {action}, speed: {fan_speed}%")
            
            status_topic = f"farm/{zone_id}/devices/ventilation_system/status"
            status = {
                "device_id": "ventilation_system",
                "status": action,
                "fan_speed": fan_speed,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            self.client.publish(status_topic, json.dumps(status))
            
        except Exception as e:
            logger.error(f"Error handling ventilation command: {e}")

    async def handle_lighting_command(self, zone_id: str, payload: Dict[str, Any]):
        """Handle lighting commands"""
        try:
            action = payload.get("action", "auto")  # auto, on, off
            brightness = payload.get("brightness", 100)  # percentage
            duration_hours = payload.get("duration_hours")
            
            logger.info(f"Setting lighting in {zone_id}: {action}, brightness: {brightness}%")
            
            status_topic = f"farm/{zone_id}/devices/lighting_system/status"
            status = {
                "device_id": "lighting_system",
                "status": action,
                "brightness": brightness,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            if duration_hours:
                status["duration_hours"] = duration_hours
            
            self.client.publish(status_topic, json.dumps(status))
            
        except Exception as e:
            logger.error(f"Error handling lighting command: {e}")

    async def handle_fertilizer_command(self, zone_id: str, payload: Dict[str, Any]):
        """Handle fertilizer application commands"""
        try:
            fertilizer_type = payload.get("fertilizer_type", "general")
            amount_ml = payload.get("amount_ml", 100)
            
            logger.info(f"Applying {amount_ml}ml of {fertilizer_type} fertilizer in {zone_id}")
            
            status_topic = f"farm/{zone_id}/devices/fertilizer_system/status"
            
            # Send start status
            start_status = {
                "device_id": "fertilizer_system",
                "status": "applying",
                "fertilizer_type": fertilizer_type,
                "amount_ml": amount_ml,
                "started_at": datetime.utcnow().isoformat()
            }
            
            self.client.publish(status_topic, json.dumps(start_status))
            
            # Simulate application time
            await asyncio.sleep(10)  # 10 seconds simulation
            
            # Send completion status
            end_status = {
                "device_id": "fertilizer_system",
                "status": "completed",
                "completed_at": datetime.utcnow().isoformat()
            }
            
            self.client.publish(status_topic, json.dumps(end_status))
            logger.info(f"Fertilizer application completed in {zone_id}")
            
        except Exception as e:
            logger.error(f"Error handling fertilizer command: {e}")

    async def _check_device_health(self, device_key: str, device: Dict[str, Any]):
        """Check device health and generate alerts if needed"""
        try:
            battery_level = device.get("battery_level")
            signal_strength = device.get("signal_strength")
            
            alerts = []
            
            # Check battery level
            if battery_level is not None:
                if battery_level < 20:
                    alerts.append({
                        "alert_type": "low_battery",
                        "severity": "warning" if battery_level > 10 else "critical",
                        "message": f"Device {device['device_id']} battery level is low: {battery_level}%"
                    })
            
            # Check signal strength
            if signal_strength is not None:
                if signal_strength < -80:  # Very weak signal
                    alerts.append({
                        "alert_type": "weak_signal",
                        "severity": "warning",
                        "message": f"Device {device['device_id']} has weak signal: {signal_strength} dBm"
                    })
            
            # Publish alerts
            for alert in alerts:
                alert_data = {
                    "zone_id": device["zone_id"],
                    "device_id": device["device_id"],
                    "timestamp": datetime.utcnow().isoformat(),
                    **alert
                }
                
                topic = f"farm/alerts/{alert['alert_type']}"
                self.client.publish(topic, json.dumps(alert_data))
                logger.info(f"Published device health alert: {alert['alert_type']}")
                
        except Exception as e:
            logger.error(f"Error checking device health: {e}")

    async def monitor_device_connectivity(self):
        """Monitor device connectivity and detect offline devices"""
        logger.info("Starting device connectivity monitoring...")
        
        while self.is_running:
            try:
                current_time = datetime.utcnow()
                offline_threshold = timedelta(minutes=5)  # Consider offline after 5 minutes
                
                for device_key, last_seen in list(self.device_last_seen.items()):
                    if current_time - last_seen > offline_threshold:
                        device = self.devices.get(device_key)
                        if device and device.get("online", True):  # Was online, now offline
                            device["online"] = False
                            
                            # Generate offline alert
                            alert_data = {
                                "zone_id": device["zone_id"],
                                "device_id": device["device_id"],
                                "alert_type": "device_offline",
                                "severity": "warning",
                                "message": f"Device {device['device_id']} is offline",
                                "timestamp": current_time.isoformat()
                            }
                            
                            topic = "farm/alerts/device_offline"
                            self.client.publish(topic, json.dumps(alert_data))
                            logger.warning(f"Device offline: {device['device_id']} in {device['zone_id']}")
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in connectivity monitoring: {e}")
                await asyncio.sleep(60)

    async def publish_device_summary(self):
        """Publish periodic device summary"""
        logger.info("Starting device summary publishing...")
        
        while self.is_running:
            try:
                summary = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "total_devices": len(self.devices),
                    "online_devices": sum(1 for d in self.devices.values() if d.get("online", True)),
                    "devices_by_zone": {},
                    "low_battery_devices": [],
                    "offline_devices": []
                }
                
                # Group devices by zone
                for device_key, device in self.devices.items():
                    zone_id = device["zone_id"]
                    if zone_id not in summary["devices_by_zone"]:
                        summary["devices_by_zone"][zone_id] = {
                            "total": 0,
                            "online": 0,
                            "offline": 0
                        }
                    
                    summary["devices_by_zone"][zone_id]["total"] += 1
                    
                    if device.get("online", True):
                        summary["devices_by_zone"][zone_id]["online"] += 1
                    else:
                        summary["devices_by_zone"][zone_id]["offline"] += 1
                        summary["offline_devices"].append({
                            "device_id": device["device_id"],
                            "zone_id": zone_id
                        })
                    
                    # Check for low battery
                    battery_level = device.get("battery_level")
                    if battery_level is not None and battery_level < 30:
                        summary["low_battery_devices"].append({
                            "device_id": device["device_id"],
                            "zone_id": zone_id,
                            "battery_level": battery_level
                        })
                
                # Publish summary
                topic = "farm/system/device_summary"
                self.client.publish(topic, json.dumps(summary))
                logger.debug("Published device summary")
                
                await asyncio.sleep(300)  # Every 5 minutes
                
            except Exception as e:
                logger.error(f"Error publishing device summary: {e}")
                await asyncio.sleep(300)

    async def start_device_manager(self):
        """Start the device manager"""
        self.is_running = True
        
        # Connect to MQTT
        if not await self.connect_mqtt():
            logger.error("Failed to connect to MQTT. Exiting.")
            return
        
        # Start monitoring tasks
        tasks = [
            asyncio.create_task(self.monitor_device_connectivity()),
            asyncio.create_task(self.publish_device_summary())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            logger.info("Device manager interrupted by user")
        finally:
            await self.stop_device_manager()

    async def stop_device_manager(self):
        """Stop the device manager"""
        self.is_running = False
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
        logger.info("Device manager stopped")

async def main():
    parser = argparse.ArgumentParser(description="Smart Farm IoT Device Manager")
    parser.add_argument("--mqtt-host", default="localhost", help="MQTT broker host")
    parser.add_argument("--mqtt-port", type=int, default=1883, help="MQTT broker port")
    
    args = parser.parse_args()
    
    manager = DeviceManager(args.mqtt_host, args.mqtt_port)
    await manager.start_device_manager()

if __name__ == "__main__":
    asyncio.run(main())