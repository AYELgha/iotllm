#!/usr/bin/env python3
"""
Generate sample data for Smart Farm IoT system
This script populates the database with realistic sensor data for demonstration
"""

import asyncio
import requests
import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import time

API_BASE_URL = "http://localhost:8000"

# Sample farm zones
ZONES = [
    {"id": "zone_1", "name": "Greenhouse A", "description": "Main greenhouse for tomatoes", "crop_type": "tomatoes"},
    {"id": "zone_2", "name": "Field B", "description": "Outdoor field for corn", "crop_type": "corn"},
    {"id": "zone_3", "name": "Greenhouse C", "description": "Controlled environment for lettuce", "crop_type": "lettuce"},
    {"id": "zone_4", "name": "Orchard D", "description": "Apple orchard section", "crop_type": "apples"},
]

# Sensor types with realistic ranges
SENSOR_CONFIGS = {
    "temperature": {"unit": "°C", "min": 10, "max": 35, "base": 22},
    "humidity": {"unit": "%", "min": 30, "max": 90, "base": 60},
    "soil_moisture": {"unit": "%", "min": 20, "max": 80, "base": 50},
    "ph": {"unit": "pH", "min": 5.5, "max": 8.0, "base": 6.8},
    "light_intensity": {"unit": "lux", "min": 0, "max": 50000, "base": 25000},
}

def generate_sensor_value(sensor_type: str, base_time: datetime) -> float:
    """Generate realistic sensor value based on type and time"""
    config = SENSOR_CONFIGS[sensor_type]
    base_value = config["base"]
    
    # Add time-based variations
    hour = base_time.hour
    
    if sensor_type == "temperature":
        # Temperature varies with time of day
        daily_variation = 5 * (0.5 + 0.5 * (1 - abs(hour - 14) / 14))  # Peak at 2 PM
        value = base_value + daily_variation + random.gauss(0, 2)
    
    elif sensor_type == "humidity":
        # Humidity inversely related to temperature
        daily_variation = -10 * (0.5 + 0.5 * (1 - abs(hour - 14) / 14))
        value = base_value + daily_variation + random.gauss(0, 8)
    
    elif sensor_type == "soil_moisture":
        # Soil moisture decreases during day, increases at night (dew)
        daily_variation = -5 if 6 <= hour <= 18 else 3
        value = base_value + daily_variation + random.gauss(0, 5)
    
    elif sensor_type == "ph":
        # pH relatively stable with small variations
        value = base_value + random.gauss(0, 0.3)
    
    elif sensor_type == "light_intensity":
        # Light intensity follows sun pattern
        if 6 <= hour <= 20:
            # Daylight hours - bell curve peaking at noon
            sun_factor = max(0, 1 - abs(hour - 13) / 7)
            value = config["min"] + (config["max"] - config["min"]) * sun_factor
        else:
            # Night time - minimal light
            value = config["min"] + random.uniform(0, 100)
    
    else:
        value = base_value + random.gauss(0, base_value * 0.1)
    
    # Ensure value is within bounds
    return max(config["min"], min(config["max"], round(value, 2)))

def create_zone(zone_data: Dict[str, Any]) -> bool:
    """Create a farm zone"""
    try:
        response = requests.post(f"{API_BASE_URL}/api/zones", json=zone_data, timeout=10)
        if response.status_code == 200:
            print(f"✅ Created zone: {zone_data['name']}")
            return True
        else:
            print(f"❌ Failed to create zone {zone_data['name']}: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error creating zone {zone_data['name']}: {e}")
        return False

def create_sensor_data(zone_id: str, sensor_type: str, value: float, unit: str, timestamp: datetime) -> bool:
    """Create sensor data entry"""
    try:
        data = {
            "zone_id": zone_id,
            "sensor_type": sensor_type,
            "value": value,
            "unit": unit,
            "device_id": f"{sensor_type}_sensor_{zone_id}"
        }
        
        response = requests.post(f"{API_BASE_URL}/api/sensor-data", json=data, timeout=10)
        if response.status_code == 200:
            return True
        else:
            print(f"❌ Failed to create sensor data: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error creating sensor data: {e}")
        return False

def wait_for_api():
    """Wait for API to be available"""
    print("🔄 Waiting for API to be available...")
    max_attempts = 30
    
    for attempt in range(max_attempts):
        try:
            response = requests.get(f"{API_BASE_URL}/health", timeout=5)
            if response.status_code == 200:
                print("✅ API is available")
                return True
        except:
            pass
        
        print(f"   Attempt {attempt + 1}/{max_attempts}...")
        time.sleep(2)
    
    print("❌ API is not available after 60 seconds")
    return False

def generate_historical_data(hours_back: int = 24, interval_minutes: int = 15):
    """Generate historical sensor data"""
    print(f"📊 Generating {hours_back} hours of historical data...")
    
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=hours_back)
    current_time = start_time
    
    total_points = hours_back * 60 // interval_minutes * len(ZONES) * len(SENSOR_CONFIGS)
    created_points = 0
    
    while current_time <= end_time:
        for zone in ZONES:
            for sensor_type in SENSOR_CONFIGS:
                value = generate_sensor_value(sensor_type, current_time)
                unit = SENSOR_CONFIGS[sensor_type]["unit"]
                
                if create_sensor_data(zone["id"], sensor_type, value, unit, current_time):
                    created_points += 1
                
                # Small delay to avoid overwhelming the API
                time.sleep(0.01)
        
        current_time += timedelta(minutes=interval_minutes)
        
        # Progress indicator
        if created_points % 100 == 0:
            progress = (created_points / total_points) * 100
            print(f"   Progress: {progress:.1f}% ({created_points}/{total_points} data points)")
    
    print(f"✅ Generated {created_points} historical data points")

def main():
    print("🌱 Smart Farm IoT - Sample Data Generator")
    print("=" * 50)
    
    # Wait for API
    if not wait_for_api():
        return
    
    # Create zones
    print("\n🏗️  Creating farm zones...")
    for zone in ZONES:
        create_zone(zone)
    
    # Generate historical data
    print("\n📈 Generating sensor data...")
    try:
        hours = int(input("Enter hours of historical data to generate (default 24): ") or "24")
        interval = int(input("Enter interval in minutes (default 15): ") or "15")
    except ValueError:
        hours = 24
        interval = 15
    
    generate_historical_data(hours, interval)
    
    print("\n🎉 Sample data generation complete!")
    print(f"   Visit http://localhost:3000 to view the dashboard")
    print(f"   API docs available at http://localhost:8000/docs")

if __name__ == "__main__":
    main()