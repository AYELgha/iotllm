#!/usr/bin/env python3
"""
IoT Sensor Simulator for Smart Farm
Simulates various farm sensors and publishes data via MQTT
"""

import asyncio
import json
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any
import logging
import argparse
import paho.mqtt.client as mqtt
import os
from dataclasses import dataclass
import math

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SensorConfig:
    sensor_type: str
    unit: str
    min_value: float
    max_value: float
    base_value: float
    variance: float
    seasonal_factor: float = 0.0
    daily_factor: float = 0.0

class FarmSensorSimulator:
    def __init__(self, mqtt_host: str = "localhost", mqtt_port: int = 1883):
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.client = None
        self.is_running = False
        
        # Farm zones configuration
        self.zones = {
            "zone_1": {
                "name": "Greenhouse A",
                "crop_type": "tomatoes",
                "sensors": self._get_greenhouse_sensors()
            },
            "zone_2": {
                "name": "Field B", 
                "crop_type": "corn",
                "sensors": self._get_field_sensors()
            },
            "zone_3": {
                "name": "Greenhouse C",
                "crop_type": "lettuce",
                "sensors": self._get_greenhouse_sensors()
            },
            "zone_4": {
                "name": "Orchard D",
                "crop_type": "apples",
                "sensors": self._get_orchard_sensors()
            }
        }
        
        # Device configurations
        self.devices = {}
        self._initialize_devices()
        
    def _get_greenhouse_sensors(self) -> Dict[str, SensorConfig]:
        """Get sensor configuration for greenhouse environment"""
        return {
            "temperature": SensorConfig("temperature", "°C", 15, 35, 24, 3, 0.3, 0.5),
            "humidity": SensorConfig("humidity", "%", 40, 85, 65, 8, 0.2, 0.3),
            "soil_moisture": SensorConfig("soil_moisture", "%", 20, 80, 55, 10, 0.1, 0.2),
            "ph": SensorConfig("ph", "pH", 5.5, 8.0, 6.8, 0.3, 0.05, 0.1),
            "light_intensity": SensorConfig("light_intensity", "lux", 0, 50000, 25000, 5000, 0.4, 0.8)
        }
    
    def _get_field_sensors(self) -> Dict[str, SensorConfig]:
        """Get sensor configuration for outdoor field"""
        return {
            "temperature": SensorConfig("temperature", "°C", 5, 40, 22, 5, 0.5, 0.7),
            "humidity": SensorConfig("humidity", "%", 30, 90, 60, 12, 0.3, 0.4),
            "soil_moisture": SensorConfig("soil_moisture", "%", 15, 75, 45, 12, 0.2, 0.3),
            "ph": SensorConfig("ph", "pH", 6.0, 7.8, 7.0, 0.2, 0.03, 0.08),
            "light_intensity": SensorConfig("light_intensity", "lux", 0, 80000, 40000, 8000, 0.5, 1.0)
        }
    
    def _get_orchard_sensors(self) -> Dict[str, SensorConfig]:
        """Get sensor configuration for orchard environment"""
        return {
            "temperature": SensorConfig("temperature", "°C", 0, 35, 20, 4, 0.4, 0.6),
            "humidity": SensorConfig("humidity", "%", 35, 85, 70, 10, 0.25, 0.35),
            "soil_moisture": SensorConfig("soil_moisture", "%", 25, 70, 50, 8, 0.15, 0.25),
            "ph": SensorConfig("ph", "pH", 6.0, 7.5, 6.5, 0.25, 0.04, 0.06),
            "light_intensity": SensorConfig("light_intensity", "lux", 0, 70000, 35000, 7000, 0.45, 0.9)
        }
    
    def _initialize_devices(self):
        """Initialize device configurations for each zone"""
        device_counter = 1
        
        for zone_id, zone_config in self.zones.items():
            self.devices[zone_id] = {}
            
            for sensor_type in zone_config["sensors"].keys():
                device_id = f"{sensor_type}_sensor_{device_counter:03d}"
                self.devices[zone_id][sensor_type] = {
                    "device_id": device_id,
                    "battery_level": random.uniform(70, 100),
                    "signal_strength": random.uniform(-60, -30),
                    "firmware_version": "1.2.3",
                    "last_maintenance": datetime.now() - timedelta(days=random.randint(1, 30))
                }
                device_counter += 1

    async def connect_mqtt(self):
        """Connect to MQTT broker"""
        try:
            self.client = mqtt.Client(client_id=f"sensor_simulator_{int(time.time())}")
            self.client.on_connect = self._on_connect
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
        else:
            logger.error(f"Failed to connect to MQTT broker. Return code: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback"""
        if rc != 0:
            logger.warning("Unexpected MQTT disconnection")

    def _calculate_sensor_value(self, config: SensorConfig, zone_id: str, current_time: datetime) -> float:
        """Calculate realistic sensor value based on time and environmental factors"""
        base = config.base_value
        
        # Add random variance
        random_factor = random.gauss(0, config.variance / 3)
        
        # Add daily cycle (e.g., temperature varies throughout day)
        hour = current_time.hour
        daily_cycle = math.sin((hour - 6) * math.pi / 12) * config.daily_factor * config.base_value
        
        # Add seasonal factor (simplified)
        day_of_year = current_time.timetuple().tm_yday
        seasonal_cycle = math.sin((day_of_year - 80) * 2 * math.pi / 365) * config.seasonal_factor * config.base_value
        
        # Special adjustments for specific sensor types
        if config.sensor_type == "light_intensity":
            # Light intensity should be near zero at night
            if hour < 6 or hour > 20:
                base = config.min_value + random.uniform(0, 100)
            else:
                # Peak around noon
                light_factor = math.sin((hour - 6) * math.pi / 14)
                base = config.min_value + (config.max_value - config.min_value) * light_factor
        
        elif config.sensor_type == "soil_moisture":
            # Soil moisture decreases over time without irrigation
            # Add some irrigation events randomly
            if random.random() < 0.05:  # 5% chance of irrigation
                base = min(config.max_value, base + random.uniform(10, 20))
            else:
                # Gradual decrease
                base = max(config.min_value, base - random.uniform(0, 0.5))
        
        # Calculate final value
        value = base + random_factor + daily_cycle + seasonal_cycle
        
        # Ensure value is within bounds
        value = max(config.min_value, min(config.max_value, value))
        
        return round(value, 2)

    async def publish_sensor_data(self, zone_id: str, sensor_type: str, value: float, unit: str, device_id: str):
        """Publish sensor data to MQTT"""
        if not self.client or not self.client.is_connected():
            logger.warning("MQTT client not connected, skipping publish")
            return
        
        topic = f"farm/{zone_id}/sensors/{sensor_type}/data"
        
        payload = {
            "value": value,
            "unit": unit,
            "device_id": device_id,
            "timestamp": datetime.utcnow().isoformat(),
            "zone_id": zone_id,
            "sensor_type": sensor_type
        }
        
        try:
            self.client.publish(topic, json.dumps(payload), qos=1)
            logger.debug(f"Published {sensor_type} data for {zone_id}: {value} {unit}")
        except Exception as e:
            logger.error(f"Error publishing sensor data: {e}")

    async def publish_device_status(self, zone_id: str, device_info: Dict[str, Any]):
        """Publish device status to MQTT"""
        if not self.client or not self.client.is_connected():
            return
        
        topic = f"farm/{zone_id}/devices/{device_info['device_id']}/status"
        
        # Simulate battery drain and signal fluctuation
        device_info["battery_level"] = max(0, device_info["battery_level"] - random.uniform(0, 0.1))
        device_info["signal_strength"] = device_info["signal_strength"] + random.uniform(-5, 5)
        
        payload = {
            "device_id": device_info["device_id"],
            "online": True,
            "battery_level": round(device_info["battery_level"], 1),
            "signal_strength": round(device_info["signal_strength"], 1),
            "firmware_version": device_info["firmware_version"],
            "timestamp": datetime.utcnow().isoformat()
        }
        
        try:
            self.client.publish(topic, json.dumps(payload), qos=1)
            logger.debug(f"Published device status for {device_info['device_id']}")
        except Exception as e:
            logger.error(f"Error publishing device status: {e}")

    async def simulate_sensor_readings(self):
        """Main simulation loop for sensor readings"""
        logger.info("Starting sensor simulation...")
        
        while self.is_running:
            current_time = datetime.now()
            
            for zone_id, zone_config in self.zones.items():
                for sensor_type, sensor_config in zone_config["sensors"].items():
                    # Calculate sensor value
                    value = self._calculate_sensor_value(sensor_config, zone_id, current_time)
                    
                    # Get device info
                    device_info = self.devices[zone_id][sensor_type]
                    device_id = device_info["device_id"]
                    
                    # Publish sensor data
                    await self.publish_sensor_data(
                        zone_id, sensor_type, value, sensor_config.unit, device_id
                    )
                    
                    # Occasionally publish device status
                    if random.random() < 0.1:  # 10% chance
                        await self.publish_device_status(zone_id, device_info)
            
            # Wait before next reading cycle
            await asyncio.sleep(random.uniform(5, 15))  # 5-15 seconds between readings

    async def simulate_alerts(self):
        """Simulate occasional alert conditions"""
        logger.info("Starting alert simulation...")
        
        while self.is_running:
            await asyncio.sleep(random.uniform(60, 300))  # 1-5 minutes between potential alerts
            
            if random.random() < 0.1:  # 10% chance of generating an alert
                zone_id = random.choice(list(self.zones.keys()))
                alert_types = ["high_temperature", "low_soil_moisture", "device_offline", "pest_detected"]
                alert_type = random.choice(alert_types)
                
                alert_data = {
                    "zone_id": zone_id,
                    "alert_type": alert_type,
                    "message": self._generate_alert_message(alert_type, zone_id),
                    "severity": random.choice(["info", "warning", "critical"]),
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                topic = f"farm/alerts/{alert_type}"
                
                try:
                    self.client.publish(topic, json.dumps(alert_data), qos=1)
                    logger.info(f"Published alert: {alert_type} for {zone_id}")
                except Exception as e:
                    logger.error(f"Error publishing alert: {e}")

    def _generate_alert_message(self, alert_type: str, zone_id: str) -> str:
        """Generate alert message based on type"""
        zone_name = self.zones[zone_id]["name"]
        
        messages = {
            "high_temperature": f"High temperature detected in {zone_name}. Check ventilation system.",
            "low_soil_moisture": f"Low soil moisture in {zone_name}. Irrigation may be needed.",
            "device_offline": f"Sensor device offline in {zone_name}. Check device connectivity.",
            "pest_detected": f"Potential pest activity detected in {zone_name}. Inspection recommended."
        }
        
        return messages.get(alert_type, f"Alert in {zone_name}: {alert_type}")

    async def start_simulation(self):
        """Start the sensor simulation"""
        self.is_running = True
        
        # Connect to MQTT
        if not await self.connect_mqtt():
            logger.error("Failed to connect to MQTT. Exiting.")
            return
        
        # Start simulation tasks
        tasks = [
            asyncio.create_task(self.simulate_sensor_readings()),
            asyncio.create_task(self.simulate_alerts())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            logger.info("Simulation interrupted by user")
        finally:
            await self.stop_simulation()

    async def stop_simulation(self):
        """Stop the sensor simulation"""
        self.is_running = False
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
        logger.info("Sensor simulation stopped")

async def main():
    parser = argparse.ArgumentParser(description="Smart Farm IoT Sensor Simulator")
    parser.add_argument("--mqtt-host", default="localhost", help="MQTT broker host")
    parser.add_argument("--mqtt-port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--duration", type=int, help="Simulation duration in seconds")
    
    args = parser.parse_args()
    
    simulator = FarmSensorSimulator(args.mqtt_host, args.mqtt_port)
    
    if args.duration:
        # Run for specified duration
        logger.info(f"Running simulation for {args.duration} seconds")
        task = asyncio.create_task(simulator.start_simulation())
        await asyncio.sleep(args.duration)
        simulator.is_running = False
        await task
    else:
        # Run indefinitely
        logger.info("Running simulation indefinitely (Ctrl+C to stop)")
        await simulator.start_simulation()

if __name__ == "__main__":
    asyncio.run(main())