import asyncio
import json
import logging
from typing import Dict, Any, Callable, Optional
from datetime import datetime
import paho.mqtt.client as mqtt
from paho.mqtt.client import MQTTMessage
import os

logger = logging.getLogger(__name__)

class MQTTClient:
    def __init__(self):
        self.broker_host = os.getenv("MQTT_BROKER_HOST", "localhost")
        self.broker_port = int(os.getenv("MQTT_BROKER_PORT", 1883))
        self.username = os.getenv("MQTT_USERNAME")
        self.password = os.getenv("MQTT_PASSWORD")
        self.client_id = os.getenv("MQTT_CLIENT_ID", "smart_farm_backend")
        
        self.client: Optional[mqtt.Client] = None
        self.is_connected = False
        self.message_handlers: Dict[str, Callable] = {}
        
        # Topic structure
        self.topics = {
            "sensor_data": "farm/+/sensors/+/data",  # farm/{zone_id}/sensors/{sensor_type}/data
            "device_status": "farm/+/devices/+/status",  # farm/{zone_id}/devices/{device_id}/status
            "commands": "farm/+/commands/+",  # farm/{zone_id}/commands/{command_type}
            "alerts": "farm/alerts/+"  # farm/alerts/{alert_type}
        }

    async def start(self):
        """Start MQTT client connection"""
        try:
            self.client = mqtt.Client(client_id=self.client_id)
            
            # Set callbacks
            self.client.on_connect = self._on_connect
            self.client.on_disconnect = self._on_disconnect
            self.client.on_message = self._on_message
            self.client.on_subscribe = self._on_subscribe
            
            # Set credentials if provided
            if self.username and self.password:
                self.client.username_pw_set(self.username, self.password)
            
            # Connect to broker
            logger.info(f"Connecting to MQTT broker at {self.broker_host}:{self.broker_port}")
            self.client.connect_async(self.broker_host, self.broker_port, 60)
            
            # Start the network loop
            self.client.loop_start()
            
            # Wait for connection (with timeout)
            for _ in range(50):  # 5 seconds timeout
                if self.is_connected:
                    break
                await asyncio.sleep(0.1)
            
            if not self.is_connected:
                logger.warning("MQTT connection timeout - continuing without MQTT")
            else:
                logger.info("MQTT client started successfully")
                
        except Exception as e:
            logger.error(f"Failed to start MQTT client: {e}")
            logger.info("Continuing without MQTT connectivity")

    async def stop(self):
        """Stop MQTT client"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("MQTT client stopped")

    def _on_connect(self, client, userdata, flags, rc):
        """Callback for when the client connects to the broker"""
        if rc == 0:
            self.is_connected = True
            logger.info("Connected to MQTT broker")
            
            # Subscribe to all topics
            for topic_name, topic_pattern in self.topics.items():
                client.subscribe(topic_pattern)
                logger.info(f"Subscribed to {topic_name}: {topic_pattern}")
                
        else:
            logger.error(f"Failed to connect to MQTT broker. Return code: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        """Callback for when the client disconnects from the broker"""
        self.is_connected = False
        if rc != 0:
            logger.warning("Unexpected MQTT disconnection")
        else:
            logger.info("Disconnected from MQTT broker")

    def _on_subscribe(self, client, userdata, mid, granted_qos):
        """Callback for when subscription is confirmed"""
        logger.debug(f"Subscription confirmed with QoS: {granted_qos}")

    def _on_message(self, client, userdata, msg: MQTTMessage):
        """Callback for when a message is received"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            logger.debug(f"Received MQTT message on {topic}: {payload}")
            
            # Parse JSON payload
            try:
                data = json.loads(payload)
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON in MQTT message: {payload}")
                return
            
            # Route message based on topic
            asyncio.create_task(self._handle_message(topic, data))
            
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    async def _handle_message(self, topic: str, data: Dict[str, Any]):
        """Handle incoming MQTT messages"""
        try:
            topic_parts = topic.split('/')
            
            if len(topic_parts) >= 4 and topic_parts[0] == "farm":
                zone_id = topic_parts[1]
                message_type = topic_parts[2]
                
                if message_type == "sensors":
                    await self._handle_sensor_data(zone_id, topic_parts[3], data)
                elif message_type == "devices":
                    await self._handle_device_status(zone_id, topic_parts[3], data)
                elif message_type == "commands":
                    await self._handle_command(zone_id, topic_parts[3], data)
                    
            elif topic.startswith("farm/alerts/"):
                await self._handle_alert(topic_parts[2], data)
                
        except Exception as e:
            logger.error(f"Error handling MQTT message for topic {topic}: {e}")

    async def _handle_sensor_data(self, zone_id: str, sensor_type: str, data: Dict[str, Any]):
        """Handle sensor data messages"""
        try:
            # Import here to avoid circular imports
            from database import SessionLocal
            from models import SensorData
            
            # Create sensor data entry
            sensor_data = SensorData(
                zone_id=zone_id,
                sensor_type=sensor_type,
                value=data.get('value', 0),
                unit=data.get('unit', ''),
                device_id=data.get('device_id'),
                timestamp=datetime.fromisoformat(data.get('timestamp', datetime.utcnow().isoformat()))
            )
            
            # Save to database
            db = SessionLocal()
            try:
                db.add(sensor_data)
                db.commit()
                logger.info(f"Saved sensor data: {zone_id}/{sensor_type} = {data.get('value')}")
                
                # TODO: Trigger real-time updates via WebSocket
                # This would be handled by the main application
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error handling sensor data: {e}")

    async def _handle_device_status(self, zone_id: str, device_id: str, data: Dict[str, Any]):
        """Handle device status messages"""
        try:
            from database import SessionLocal
            from models import DeviceStatus
            
            db = SessionLocal()
            try:
                # Update or create device status
                device_status = db.query(DeviceStatus).filter(
                    DeviceStatus.device_id == device_id
                ).first()
                
                if device_status:
                    # Update existing
                    device_status.is_online = data.get('online', True)
                    device_status.last_seen = datetime.utcnow()
                    device_status.battery_level = data.get('battery_level')
                    device_status.signal_strength = data.get('signal_strength')
                else:
                    # Create new
                    device_status = DeviceStatus(
                        device_id=device_id,
                        zone_id=zone_id,
                        device_type=data.get('device_type', 'sensor'),
                        is_online=data.get('online', True),
                        last_seen=datetime.utcnow(),
                        battery_level=data.get('battery_level'),
                        signal_strength=data.get('signal_strength'),
                        firmware_version=data.get('firmware_version')
                    )
                    db.add(device_status)
                
                db.commit()
                logger.info(f"Updated device status: {device_id} in {zone_id}")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error handling device status: {e}")

    async def _handle_command(self, zone_id: str, command_type: str, data: Dict[str, Any]):
        """Handle command messages"""
        try:
            logger.info(f"Received command for {zone_id}: {command_type} = {data}")
            
            # Handle different command types
            if command_type == "irrigation":
                await self._handle_irrigation_command(zone_id, data)
            elif command_type == "ventilation":
                await self._handle_ventilation_command(zone_id, data)
            elif command_type == "lighting":
                await self._handle_lighting_command(zone_id, data)
            else:
                logger.warning(f"Unknown command type: {command_type}")
                
        except Exception as e:
            logger.error(f"Error handling command: {e}")

    async def _handle_irrigation_command(self, zone_id: str, data: Dict[str, Any]):
        """Handle irrigation commands"""
        try:
            from database import SessionLocal
            from models import IrrigationEvent
            
            duration = data.get('duration_minutes', 0)
            if duration > 0:
                db = SessionLocal()
                try:
                    irrigation_event = IrrigationEvent(
                        zone_id=zone_id,
                        start_time=datetime.utcnow(),
                        duration_minutes=duration,
                        trigger_type='automatic',
                        triggered_by='mqtt_command'
                    )
                    db.add(irrigation_event)
                    db.commit()
                    
                    logger.info(f"Started irrigation in {zone_id} for {duration} minutes")
                    
                finally:
                    db.close()
                    
        except Exception as e:
            logger.error(f"Error handling irrigation command: {e}")

    async def _handle_ventilation_command(self, zone_id: str, data: Dict[str, Any]):
        """Handle ventilation commands"""
        logger.info(f"Ventilation command for {zone_id}: {data}")
        # Implementation would depend on specific ventilation system

    async def _handle_lighting_command(self, zone_id: str, data: Dict[str, Any]):
        """Handle lighting commands"""
        logger.info(f"Lighting command for {zone_id}: {data}")
        # Implementation would depend on specific lighting system

    async def _handle_alert(self, alert_type: str, data: Dict[str, Any]):
        """Handle alert messages"""
        try:
            from database import SessionLocal
            from models import Alert
            
            db = SessionLocal()
            try:
                alert = Alert(
                    zone_id=data.get('zone_id', 'unknown'),
                    sensor_type=data.get('sensor_type'),
                    alert_type=alert_type,
                    message=data.get('message', f'{alert_type} alert'),
                    severity=data.get('severity', 'warning'),
                    is_active=True,
                    created_at=datetime.utcnow()
                )
                db.add(alert)
                db.commit()
                
                logger.info(f"Created alert: {alert_type} for zone {data.get('zone_id')}")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"Error handling alert: {e}")

    async def publish(self, topic: str, payload: Dict[str, Any], qos: int = 0, retain: bool = False):
        """Publish message to MQTT topic"""
        if not self.is_connected or not self.client:
            logger.warning(f"Cannot publish to {topic}: MQTT not connected")
            return False
        
        try:
            message = json.dumps(payload)
            result = self.client.publish(topic, message, qos=qos, retain=retain)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.debug(f"Published to {topic}: {message}")
                return True
            else:
                logger.error(f"Failed to publish to {topic}: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"Error publishing to {topic}: {e}")
            return False

    async def publish_command(self, zone_id: str, command_type: str, command_data: Dict[str, Any]):
        """Publish command to a specific zone"""
        topic = f"farm/{zone_id}/commands/{command_type}"
        return await self.publish(topic, command_data)

    async def publish_alert(self, alert_type: str, alert_data: Dict[str, Any]):
        """Publish alert message"""
        topic = f"farm/alerts/{alert_type}"
        return await self.publish(topic, alert_data)