## Farm IoT + LLM Reference Project

End-to-end IoT farm client stack with:
- MQTT broker (Mosquitto)
- Backend API (FastAPI) with MQTT ingestion and SQLite storage
- LLM analysis (OpenAI or local Ollama)
- Edge publisher example (simulated sensors)
- Streamlit dashboard

### Architecture
- Edge devices publish sensor data to MQTT topics: `farm/<site>/sensor/<sensor_type>`
- Backend subscribes to MQTT and stores messages in SQLite
- Dashboard queries backend for data and requests LLM insights
- LLM provider is pluggable: OpenAI or Ollama

### Quick Start (Docker Compose)
1. Copy and edit environment
```bash
cp .env.example .env
# edit .env as needed
```
2. Build and start services
```bash
docker compose up -d --build
```
3. Start the edge simulator (in another shell)
```bash
docker compose run --rm edge python edge/publisher.py --site demo-farm
```
4. Open the dashboard: http://localhost:8501

### Services
- Backend API: http://localhost:8000 (docs at `/docs`)
- Dashboard: http://localhost:8501
- Mosquitto MQTT broker: mqtt://localhost:1883

### Environment
See `.env.example` for all variables. Key ones:
- `MQTT_BROKER_HOST` (`mosquitto` in compose; `localhost` if running locally)
- `MQTT_BROKER_PORT` (default `1883`)
- `DATABASE_URL` (default `sqlite:///./data/farm.db`)
- `LLM_PROVIDER` (`openai` or `ollama`)
- `OPENAI_API_KEY` (required if `LLM_PROVIDER=openai`)
- `OPENAI_MODEL` (default `gpt-4o-mini`)
- `OLLAMA_HOST` (default `http://ollama:11434` in compose)
- `OLLAMA_MODEL` (default `llama3.1:8b`)

### Local Development (without Docker)
1. Create venv and install deps
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
pip install -r dashboard/requirements.txt
```
2. Start Mosquitto locally or point to a broker
3. Run backend
```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
4. Run dashboard
```bash
streamlit run dashboard/app.py --server.port 8501 --server.address 0.0.0.0
```
5. Run edge publisher
```bash
python edge/publisher.py --site demo-farm
```

### MQTT Topics
- Ingest: `farm/<site>/sensor/<sensor_type>`
- Message JSON schema:
```json
{
  "site": "demo-farm",
  "sensor_type": "soil_moisture",
  "value": 42.1,
  "unit": "%",
  "timestamp": "2025-01-01T12:00:00Z"
}
```

### API Highlights
- `GET /health` health check
- `GET /sensors` list sensors
- `GET /data?site=demo-farm&sensor_type=soil_moisture&limit=100` latest readings
- `POST /analyze` ask LLM for insights
  - body: `{ "site": "demo-farm", "question": "Any irrigation advice today?" }`

### Security Notes
- This is a reference. For production, add auth, TLS for MQTT and HTTP, and harden the broker and services.

### License
MIT

# iotllm
this is the new application