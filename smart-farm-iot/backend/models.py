from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text
from database import Base
from datetime import datetime

class SensorData(Base):
    __tablename__ = "sensor_data"
    
    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(String, nullable=False, index=True)
    sensor_type = Column(String, nullable=False, index=True)  # temperature, humidity, soil_moisture, ph, light_intensity
    value = Column(Float, nullable=False)
    unit = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    device_id = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<SensorData(zone={self.zone_id}, type={self.sensor_type}, value={self.value})>"

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(String, nullable=False, index=True)
    sensor_type = Column(String, nullable=True)
    alert_type = Column(String, nullable=False)  # threshold, device_offline, anomaly
    message = Column(Text, nullable=False)
    severity = Column(String, nullable=False, default="warning")  # info, warning, critical
    is_active = Column(Boolean, default=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    acknowledged_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<Alert(zone={self.zone_id}, type={self.alert_type}, severity={self.severity})>"

class FarmZone(Base):
    __tablename__ = "farm_zones"
    
    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    crop_type = Column(String, nullable=True)
    area_hectares = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<FarmZone(id={self.id}, name={self.name}, crop={self.crop_type})>"

class DeviceStatus(Base):
    __tablename__ = "device_status"
    
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, nullable=False, unique=True, index=True)
    zone_id = Column(String, nullable=False, index=True)
    device_type = Column(String, nullable=False)  # sensor, actuator, gateway
    is_online = Column(Boolean, default=True, index=True)
    last_seen = Column(DateTime, default=datetime.utcnow)
    battery_level = Column(Float, nullable=True)  # percentage
    signal_strength = Column(Float, nullable=True)  # RSSI
    firmware_version = Column(String, nullable=True)
    
    def __repr__(self):
        return f"<DeviceStatus(id={self.device_id}, zone={self.zone_id}, online={self.is_online})>"

class WeatherData(Base):
    __tablename__ = "weather_data"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    temperature = Column(Float, nullable=True)  # Celsius
    humidity = Column(Float, nullable=True)  # percentage
    pressure = Column(Float, nullable=True)  # hPa
    wind_speed = Column(Float, nullable=True)  # m/s
    wind_direction = Column(Float, nullable=True)  # degrees
    precipitation = Column(Float, nullable=True)  # mm
    uv_index = Column(Float, nullable=True)
    weather_condition = Column(String, nullable=True)  # sunny, cloudy, rainy, etc.
    
    def __repr__(self):
        return f"<WeatherData(temp={self.temperature}, humidity={self.humidity}, condition={self.weather_condition})>"

class IrrigationEvent(Base):
    __tablename__ = "irrigation_events"
    
    id = Column(Integer, primary_key=True, index=True)
    zone_id = Column(String, nullable=False, index=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    water_amount_liters = Column(Float, nullable=True)
    trigger_type = Column(String, nullable=False)  # manual, scheduled, automatic
    triggered_by = Column(String, nullable=True)  # user_id or sensor_type
    
    def __repr__(self):
        return f"<IrrigationEvent(zone={self.zone_id}, duration={self.duration_minutes}min)>"