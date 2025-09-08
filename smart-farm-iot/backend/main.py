from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import asyncio
import json
from datetime import datetime, timedelta
import logging

from database import get_db, init_db
from models import SensorData, Alert, FarmZone
from schemas import SensorDataCreate, SensorDataResponse, AlertResponse, LLMInsightRequest, LLMInsightResponse
from mqtt_client import MQTTClient
from llm_service import LLMService
from websocket_manager import ConnectionManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Smart Farm IoT API",
    description="IoT Farm Management System with LLM Integration",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
mqtt_client = MQTTClient()
llm_service = LLMService()
websocket_manager = ConnectionManager()

@app.on_event("startup")
async def startup_event():
    """Initialize database and start MQTT client"""
    init_db()
    await mqtt_client.start()
    logger.info("Smart Farm IoT API started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    await mqtt_client.stop()
    logger.info("Smart Farm IoT API stopped")

@app.get("/")
async def root():
    return {"message": "Smart Farm IoT API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

# Sensor Data Endpoints
@app.post("/api/sensor-data", response_model=SensorDataResponse)
async def create_sensor_data(sensor_data: SensorDataCreate, db: Session = Depends(get_db)):
    """Create new sensor data entry"""
    try:
        db_sensor_data = SensorData(**sensor_data.dict())
        db.add(db_sensor_data)
        db.commit()
        db.refresh(db_sensor_data)
        
        # Broadcast to WebSocket clients
        await websocket_manager.broadcast(json.dumps({
            "type": "sensor_data",
            "data": SensorDataResponse.from_orm(db_sensor_data).dict()
        }))
        
        # Check for alerts
        await check_and_create_alerts(db_sensor_data, db)
        
        return SensorDataResponse.from_orm(db_sensor_data)
    except Exception as e:
        logger.error(f"Error creating sensor data: {e}")
        raise HTTPException(status_code=500, detail="Failed to create sensor data")

@app.get("/api/sensor-data", response_model=List[SensorDataResponse])
async def get_sensor_data(
    zone_id: str = None,
    sensor_type: str = None,
    hours: int = 24,
    db: Session = Depends(get_db)
):
    """Get sensor data with optional filtering"""
    try:
        query = db.query(SensorData)
        
        if zone_id:
            query = query.filter(SensorData.zone_id == zone_id)
        if sensor_type:
            query = query.filter(SensorData.sensor_type == sensor_type)
        
        # Filter by time range
        since = datetime.utcnow() - timedelta(hours=hours)
        query = query.filter(SensorData.timestamp >= since)
        
        sensor_data = query.order_by(SensorData.timestamp.desc()).limit(1000).all()
        return [SensorDataResponse.from_orm(data) for data in sensor_data]
    except Exception as e:
        logger.error(f"Error fetching sensor data: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch sensor data")

@app.get("/api/sensor-data/latest")
async def get_latest_sensor_data(db: Session = Depends(get_db)):
    """Get latest sensor readings for each zone and sensor type"""
    try:
        # This would be more efficient with a proper SQL query
        zones = db.query(FarmZone).all()
        latest_data = {}
        
        for zone in zones:
            zone_data = {}
            sensor_types = ['temperature', 'humidity', 'soil_moisture', 'ph', 'light_intensity']
            
            for sensor_type in sensor_types:
                latest = db.query(SensorData)\
                    .filter(SensorData.zone_id == zone.id)\
                    .filter(SensorData.sensor_type == sensor_type)\
                    .order_by(SensorData.timestamp.desc())\
                    .first()
                
                if latest:
                    zone_data[sensor_type] = SensorDataResponse.from_orm(latest).dict()
            
            latest_data[zone.id] = zone_data
        
        return latest_data
    except Exception as e:
        logger.error(f"Error fetching latest sensor data: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch latest sensor data")

# Alert Endpoints
@app.get("/api/alerts", response_model=List[AlertResponse])
async def get_alerts(active_only: bool = True, db: Session = Depends(get_db)):
    """Get alerts"""
    try:
        query = db.query(Alert)
        if active_only:
            query = query.filter(Alert.is_active == True)
        
        alerts = query.order_by(Alert.created_at.desc()).limit(100).all()
        return [AlertResponse.from_orm(alert) for alert in alerts]
    except Exception as e:
        logger.error(f"Error fetching alerts: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch alerts")

@app.put("/api/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    """Acknowledge an alert"""
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert.is_active = False
        alert.acknowledged_at = datetime.utcnow()
        db.commit()
        
        return {"message": "Alert acknowledged successfully"}
    except Exception as e:
        logger.error(f"Error acknowledging alert: {e}")
        raise HTTPException(status_code=500, detail="Failed to acknowledge alert")

# LLM Integration Endpoints
@app.post("/api/llm/insights", response_model=LLMInsightResponse)
async def get_llm_insights(request: LLMInsightRequest, db: Session = Depends(get_db)):
    """Get AI-powered farm insights and recommendations"""
    try:
        # Fetch recent sensor data for context
        sensor_data = db.query(SensorData)\
            .filter(SensorData.timestamp >= datetime.utcnow() - timedelta(hours=24))\
            .all()
        
        # Get current alerts
        alerts = db.query(Alert)\
            .filter(Alert.is_active == True)\
            .all()
        
        # Generate insights using LLM
        insights = await llm_service.generate_insights(
            sensor_data=sensor_data,
            alerts=alerts,
            query=request.query,
            zone_id=request.zone_id
        )
        
        return LLMInsightResponse(
            insights=insights,
            timestamp=datetime.utcnow()
        )
    except Exception as e:
        logger.error(f"Error generating LLM insights: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate insights")

@app.post("/api/llm/chat")
async def chat_with_llm(request: dict, db: Session = Depends(get_db)):
    """Chat interface with farm management AI"""
    try:
        message = request.get("message", "")
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        response = await llm_service.chat(message, db)
        return {"response": response, "timestamp": datetime.utcnow()}
    except Exception as e:
        logger.error(f"Error in LLM chat: {e}")
        raise HTTPException(status_code=500, detail="Failed to process chat message")

# Farm Zone Endpoints
@app.get("/api/zones")
async def get_farm_zones(db: Session = Depends(get_db)):
    """Get all farm zones"""
    try:
        zones = db.query(FarmZone).all()
        return [{"id": zone.id, "name": zone.name, "description": zone.description, "crop_type": zone.crop_type} for zone in zones]
    except Exception as e:
        logger.error(f"Error fetching farm zones: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch farm zones")

@app.post("/api/zones")
async def create_farm_zone(zone_data: dict, db: Session = Depends(get_db)):
    """Create a new farm zone"""
    try:
        zone = FarmZone(**zone_data)
        db.add(zone)
        db.commit()
        db.refresh(zone)
        return {"id": zone.id, "name": zone.name, "description": zone.description, "crop_type": zone.crop_type}
    except Exception as e:
        logger.error(f"Error creating farm zone: {e}")
        raise HTTPException(status_code=500, detail="Failed to create farm zone")

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await websocket_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo back for now, can be extended for bidirectional communication
            await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)

# Helper functions
async def check_and_create_alerts(sensor_data: SensorData, db: Session):
    """Check sensor data against thresholds and create alerts if needed"""
    try:
        alerts_to_create = []
        
        # Define thresholds (these could be stored in database)
        thresholds = {
            'temperature': {'min': 10, 'max': 35},
            'humidity': {'min': 30, 'max': 80},
            'soil_moisture': {'min': 20, 'max': 80},
            'ph': {'min': 6.0, 'max': 7.5},
            'light_intensity': {'min': 200, 'max': 50000}
        }
        
        if sensor_data.sensor_type in thresholds:
            threshold = thresholds[sensor_data.sensor_type]
            value = sensor_data.value
            
            if value < threshold['min']:
                alerts_to_create.append(Alert(
                    zone_id=sensor_data.zone_id,
                    sensor_type=sensor_data.sensor_type,
                    alert_type='low_threshold',
                    message=f"{sensor_data.sensor_type.title()} is too low: {value}",
                    severity='warning' if value > threshold['min'] * 0.8 else 'critical',
                    is_active=True,
                    created_at=datetime.utcnow()
                ))
            elif value > threshold['max']:
                alerts_to_create.append(Alert(
                    zone_id=sensor_data.zone_id,
                    sensor_type=sensor_data.sensor_type,
                    alert_type='high_threshold',
                    message=f"{sensor_data.sensor_type.title()} is too high: {value}",
                    severity='warning' if value < threshold['max'] * 1.2 else 'critical',
                    is_active=True,
                    created_at=datetime.utcnow()
                ))
        
        # Create alerts in database
        for alert in alerts_to_create:
            db.add(alert)
        
        if alerts_to_create:
            db.commit()
            
            # Broadcast alerts via WebSocket
            for alert in alerts_to_create:
                db.refresh(alert)
                await websocket_manager.broadcast(json.dumps({
                    "type": "alert",
                    "data": AlertResponse.from_orm(alert).dict()
                }))
                
    except Exception as e:
        logger.error(f"Error checking alerts: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)