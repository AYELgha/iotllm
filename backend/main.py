import asyncio
import json
import os
from datetime import datetime, timezone, timedelta
from typing import Optional, List

from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Float, DateTime, create_engine, text
from sqlalchemy.orm import declarative_base, Session, sessionmaker
import aiomqtt

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./data/farm.db")
MQTT_BROKER_HOST = os.environ.get("MQTT_BROKER_HOST", "localhost")
MQTT_BROKER_PORT = int(os.environ.get("MQTT_BROKER_PORT", "1883"))
MQTT_USERNAME = os.environ.get("MQTT_USERNAME", "")
MQTT_PASSWORD = os.environ.get("MQTT_PASSWORD", "")

LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "ollama")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Reading(Base):
    __tablename__ = "readings"
    id = Column(Integer, primary_key=True, index=True)
    site = Column(String, index=True, nullable=False)
    sensor_type = Column(String, index=True, nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String, nullable=True)
    timestamp = Column(DateTime(timezone=True), index=True, nullable=False)


def init_db() -> None:
    os.makedirs("data", exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class AnalyzeRequest(BaseModel):
    site: str
    question: str
    sensor_type: Optional[str] = None
    hours: int = 24


class ReadingOut(BaseModel):
    site: str
    sensor_type: str
    value: float
    unit: Optional[str]
    timestamp: datetime


app = FastAPI(title="Farm IoT Backend")


async def mqtt_consumer_task():
    topic = "farm/+/sensor/+"
    connect_kwargs = {}
    if MQTT_USERNAME:
        connect_kwargs["username"] = MQTT_USERNAME
    if MQTT_PASSWORD:
        connect_kwargs["password"] = MQTT_PASSWORD

    while True:
        try:
            async with aiomqtt.Client(MQTT_BROKER_HOST, MQTT_BROKER_PORT, **connect_kwargs) as client:
                async with client.messages() as messages:
                    await client.subscribe(topic)
                    async for message in messages:
                        try:
                            payload = json.loads(message.payload.decode("utf-8"))
                            site = payload.get("site")
                            sensor_type = payload.get("sensor_type")
                            value = float(payload.get("value"))
                            unit = payload.get("unit")
                            ts_str = payload.get("timestamp")
                            timestamp = (
                                datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                                if ts_str
                                else datetime.now(timezone.utc)
                            )
                            with SessionLocal() as db:
                                db.add(
                                    Reading(
                                        site=site,
                                        sensor_type=sensor_type,
                                        value=value,
                                        unit=unit,
                                        timestamp=timestamp,
                                    )
                                )
                                db.commit()
                        except Exception:
                            # ignore malformed messages
                            continue
        except Exception:
            await asyncio.sleep(3)
            continue


@app.on_event("startup")
async def on_startup():
    init_db()
    asyncio.create_task(mqtt_consumer_task())


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get("/sensors")
def list_sensors(db: Session = Depends(get_db)):
    rows = (
        db.query(Reading.site, Reading.sensor_type)
        .distinct()
        .order_by(Reading.site, Reading.sensor_type)
        .all()
    )
    return [
        {"site": site, "sensor_type": sensor_type}
        for site, sensor_type in rows
    ]


@app.get("/data", response_model=List[ReadingOut])
def get_data(
    site: str = Query(...),
    sensor_type: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    q = db.query(Reading)
    q = q.filter(Reading.site == site)
    if sensor_type:
        q = q.filter(Reading.sensor_type == sensor_type)
    rows = q.order_by(Reading.timestamp.desc()).limit(limit).all()
    return [
        ReadingOut(
            site=r.site,
            sensor_type=r.sensor_type,
            value=r.value,
            unit=r.unit,
            timestamp=r.timestamp,
        )
        for r in rows
    ]


# LLM abstraction
async def call_llm(prompt: str) -> str:
    provider = LLM_PROVIDER.lower()
    if provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY")
        model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        if not api_key:
            raise HTTPException(status_code=400, detail="OPENAI_API_KEY not set")
        import httpx

        headers = {"Authorization": f"Bearer {api_key}"}
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are an agronomy assistant."},
                {"role": "user", "content": prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"].strip()

    # default ollama
    ollama_host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    model = os.environ.get("OLLAMA_MODEL", "llama3.1:8b")
    import httpx

    body = {"model": model, "prompt": prompt, "stream": False}
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(f"{ollama_host}/api/generate", json=body)
        r.raise_for_status()
        data = r.json()
        return data.get("response", "")


@app.post("/analyze")
async def analyze(req: AnalyzeRequest, db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(hours=req.hours)
    q = db.query(Reading).filter(Reading.site == req.site, Reading.timestamp >= since)
    if req.sensor_type:
        q = q.filter(Reading.sensor_type == req.sensor_type)
    rows = q.order_by(Reading.timestamp.asc()).all()
    if not rows:
        raise HTTPException(status_code=404, detail="No data available for analysis")

    def summarize(rows):
        vals = [r.value for r in rows]
        if not vals:
            return {}
        return {
            "count": len(vals),
            "min": min(vals),
            "max": max(vals),
            "avg": sum(vals) / len(vals),
            "first_ts": rows[0].timestamp.isoformat(),
            "last_ts": rows[-1].timestamp.isoformat(),
            "sensor_type": rows[0].sensor_type,
        }

    summary = summarize(rows)

    prompt = (
        "You are an agronomy assistant for a farm. Given recent sensor readings, "
        "provide practical, concise recommendations. Use thresholds and be specific.\n\n"
        f"Site: {req.site}\n"
        f"Sensor: {summary.get('sensor_type')}\n"
        f"Samples: {summary.get('count')}, Avg: {summary.get('avg'):.2f}, Min: {summary.get('min'):.2f}, Max: {summary.get('max'):.2f}\n"
        f"Time window: {summary.get('first_ts')} to {summary.get('last_ts')}\n\n"
        f"User question: {req.question}\n"
        "Return bullet points with clear actions."
    )

    answer = await call_llm(prompt)
    return {"summary": summary, "answer": answer}

