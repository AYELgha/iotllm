from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any

class SensorDataCreate(BaseModel):
    zone_id: str = Field(..., description="Zone identifier")
    sensor_type: str = Field(..., description="Type of sensor (temperature, humidity, soil_moisture, ph, light_intensity)")
    value: float = Field(..., description="Sensor reading value")
    unit: str = Field(..., description="Unit of measurement")
    device_id: Optional[str] = Field(None, description="Device identifier")
    
    class Config:
        schema_extra = {
            "example": {
                "zone_id": "zone_1",
                "sensor_type": "temperature",
                "value": 25.5,
                "unit": "°C",
                "device_id": "temp_sensor_001"
            }
        }

class SensorDataResponse(BaseModel):
    id: int
    zone_id: str
    sensor_type: str
    value: float
    unit: str
    timestamp: datetime
    device_id: Optional[str]
    
    class Config:
        orm_mode = True

class AlertResponse(BaseModel):
    id: int
    zone_id: str
    sensor_type: Optional[str]
    alert_type: str
    message: str
    severity: str
    is_active: bool
    created_at: datetime
    acknowledged_at: Optional[datetime]
    resolved_at: Optional[datetime]
    
    class Config:
        orm_mode = True

class LLMInsightRequest(BaseModel):
    query: str = Field(..., description="Question or request for insights")
    zone_id: Optional[str] = Field(None, description="Specific zone to focus on")
    include_recommendations: bool = Field(True, description="Include actionable recommendations")
    
    class Config:
        schema_extra = {
            "example": {
                "query": "What's the current status of my tomato greenhouse?",
                "zone_id": "zone_1",
                "include_recommendations": True
            }
        }

class LLMInsightResponse(BaseModel):
    insights: str = Field(..., description="AI-generated insights and recommendations")
    timestamp: datetime = Field(..., description="When the insights were generated")
    confidence: Optional[float] = Field(None, description="Confidence score of the insights")
    
    class Config:
        schema_extra = {
            "example": {
                "insights": "Your tomato greenhouse is performing well with optimal temperature (24°C) and humidity (65%). However, soil moisture is slightly low at 35%. I recommend increasing irrigation by 15% for the next 3 days.",
                "timestamp": "2024-01-15T10:30:00Z",
                "confidence": 0.85
            }
        }

class FarmZoneCreate(BaseModel):
    id: str = Field(..., description="Unique zone identifier")
    name: str = Field(..., description="Zone name")
    description: Optional[str] = Field(None, description="Zone description")
    crop_type: Optional[str] = Field(None, description="Type of crop grown in this zone")
    area_hectares: Optional[float] = Field(None, description="Area in hectares")

class FarmZoneResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    crop_type: Optional[str]
    area_hectares: Optional[float]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        orm_mode = True

class DeviceStatusResponse(BaseModel):
    id: int
    device_id: str
    zone_id: str
    device_type: str
    is_online: bool
    last_seen: datetime
    battery_level: Optional[float]
    signal_strength: Optional[float]
    firmware_version: Optional[str]
    
    class Config:
        orm_mode = True

class WeatherDataResponse(BaseModel):
    id: int
    timestamp: datetime
    temperature: Optional[float]
    humidity: Optional[float]
    pressure: Optional[float]
    wind_speed: Optional[float]
    wind_direction: Optional[float]
    precipitation: Optional[float]
    uv_index: Optional[float]
    weather_condition: Optional[str]
    
    class Config:
        orm_mode = True

class IrrigationEventCreate(BaseModel):
    zone_id: str = Field(..., description="Zone to irrigate")
    duration_minutes: int = Field(..., description="Irrigation duration in minutes")
    trigger_type: str = Field(..., description="manual, scheduled, or automatic")
    triggered_by: Optional[str] = Field(None, description="User ID or sensor type that triggered this")

class IrrigationEventResponse(BaseModel):
    id: int
    zone_id: str
    start_time: datetime
    end_time: Optional[datetime]
    duration_minutes: Optional[int]
    water_amount_liters: Optional[float]
    trigger_type: str
    triggered_by: Optional[str]
    
    class Config:
        orm_mode = True

class DashboardSummary(BaseModel):
    total_zones: int
    active_alerts: int
    online_devices: int
    total_devices: int
    latest_readings: Dict[str, Any]
    weather_summary: Optional[Dict[str, Any]]
    
class AnalyticsRequest(BaseModel):
    zone_id: Optional[str] = None
    sensor_type: Optional[str] = None
    start_date: datetime
    end_date: datetime
    aggregation: str = Field(default="hourly", description="hourly, daily, weekly")

class AnalyticsResponse(BaseModel):
    data_points: List[Dict[str, Any]]
    summary_stats: Dict[str, float]
    trends: Dict[str, str]
    recommendations: List[str]