# 🌱 Smart Farm IoT with LLM Integration

A comprehensive IoT solution for modern farm management with AI-powered insights and real-time monitoring capabilities.

![Smart Farm Dashboard](https://img.shields.io/badge/Status-Production%20Ready-green)
![License](https://img.shields.io/badge/License-MIT-blue)
![Docker](https://img.shields.io/badge/Docker-Supported-blue)

## ✨ Features

### 🔍 Real-time Monitoring
- **Multi-sensor Support**: Temperature, humidity, soil moisture, pH levels, light intensity
- **Live Dashboard**: Real-time data visualization with responsive charts
- **WebSocket Updates**: Instant notifications and data updates
- **Multi-zone Management**: Monitor multiple farm zones independently

### 🤖 AI-Powered Intelligence
- **LLM Integration**: OpenAI GPT-4 integration for intelligent insights
- **Smart Recommendations**: AI-driven crop management suggestions
- **Predictive Analysis**: Trend analysis and future condition predictions
- **Natural Language Interface**: Chat with your farm AI assistant

### 📊 Advanced Analytics
- **Historical Data Analysis**: Comprehensive data trends and patterns
- **Custom Reports**: Generate detailed analytics reports
- **Export Capabilities**: Download data in multiple formats
- **Performance Metrics**: Track farm performance over time

### 🚨 Intelligent Alerting
- **Threshold Monitoring**: Automatic alerts for critical conditions
- **Multi-level Severity**: Info, warning, and critical alert levels
- **Real-time Notifications**: Instant alerts via web interface
- **Alert Management**: Acknowledge and track alert resolution

### 📱 Modern Interface
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Dark/Light Mode**: Comfortable viewing in any lighting
- **Intuitive Navigation**: Easy-to-use interface for all skill levels
- **Real-time Updates**: Live data without page refreshes

## 🏗 Architecture

```
smart-farm-iot/
├── 🖥 backend/              # FastAPI backend server
│   ├── main.py             # Main application entry
│   ├── models.py           # Database models
│   ├── schemas.py          # Pydantic schemas
│   ├── database.py         # Database configuration
│   ├── llm_service.py      # AI/LLM integration
│   ├── mqtt_client.py      # MQTT communication
│   └── websocket_manager.py # Real-time updates
├── 🎨 frontend/             # React web dashboard
│   ├── src/pages/          # Dashboard pages
│   ├── src/components/     # Reusable components
│   ├── src/services/       # API services
│   └── src/hooks/          # Custom React hooks
├── 📡 iot-devices/          # IoT sensor simulation
│   ├── sensor_simulator.py # Realistic sensor data
│   └── device_manager.py   # Device management
├── 🔌 mqtt-broker/          # MQTT broker config
├── 📜 scripts/              # Utility scripts
└── 🐳 docker-compose.yml    # Container orchestration
```

## 🚀 Quick Start

### Option 1: Docker (Recommended)
```bash
# Clone the repository
git clone <repository-url>
cd smart-farm-iot

# Start all services
./scripts/start.sh

# Access the dashboard
open http://localhost:3000
```

### Option 2: Development Setup
```bash
# Setup development environment
./scripts/setup-dev.sh

# Start backend (terminal 1)
cd backend
source venv/bin/activate
uvicorn main:app --reload

# Start frontend (terminal 2)
cd frontend
npm run dev

# Start IoT simulators (terminal 3)
cd iot-devices
source venv/bin/activate
python sensor_simulator.py
```

### Option 3: Manual Installation
```bash
# Backend dependencies
cd backend
pip install -r requirements.txt

# Frontend dependencies
cd frontend
npm install

# IoT devices dependencies
cd iot-devices
pip install -r requirements.txt
```

## 📋 Configuration

### Environment Variables
Copy `.env.example` to `.env` and configure:

```bash
# LLM Integration (Optional)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4

# Database
DATABASE_URL=sqlite:///./smart_farm.db

# MQTT Broker
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883

# API Configuration
REACT_APP_API_URL=http://localhost:8000
```

### Sample Data Generation
```bash
# Generate sample data for testing
python scripts/generate-sample-data.py
```

## 🔧 Technology Stack

### Backend
- **FastAPI**: High-performance Python web framework
- **SQLAlchemy**: Database ORM with SQLite/PostgreSQL support
- **Pydantic**: Data validation and serialization
- **MQTT**: IoT device communication protocol
- **WebSocket**: Real-time bidirectional communication

### Frontend
- **React 18**: Modern UI framework with hooks
- **TypeScript**: Type-safe development
- **Tailwind CSS**: Utility-first CSS framework
- **Recharts**: Beautiful and responsive charts
- **React Query**: Data fetching and caching

### IoT & Communication
- **Mosquitto**: MQTT broker for device communication
- **Paho MQTT**: Python MQTT client library
- **WebSocket**: Real-time web communication

### AI & Analytics
- **OpenAI GPT-4**: Advanced language model integration
- **Custom Analytics**: Built-in data analysis tools
- **Predictive Modeling**: Trend analysis capabilities

### Deployment
- **Docker**: Containerized deployment
- **Docker Compose**: Multi-service orchestration
- **Nginx**: Production web server

## 📊 Dashboard Features

### Main Dashboard
- **Zone Overview**: Status of all farm zones
- **Real-time Charts**: Live sensor data visualization
- **Alert Summary**: Current alerts and notifications
- **Weather Integration**: External weather data (configurable)

### Zone Management
- **Individual Zone Views**: Detailed zone-specific data
- **Crop Information**: Track different crop types
- **Historical Trends**: Long-term data analysis
- **Device Status**: Monitor sensor health

### Analytics
- **Custom Time Ranges**: Flexible data analysis periods
- **Multi-sensor Comparison**: Compare different metrics
- **Export Functionality**: Download reports and data
- **Trend Analysis**: Identify patterns and anomalies

### AI Insights
- **Natural Language Queries**: Ask questions about your farm
- **Automated Recommendations**: AI-generated advice
- **Problem Diagnosis**: Identify and solve issues
- **Predictive Analysis**: Future condition forecasting

## 🔌 API Endpoints

### Sensor Data
- `GET /api/sensor-data` - Retrieve sensor readings
- `POST /api/sensor-data` - Create new sensor data
- `GET /api/sensor-data/latest` - Get latest readings

### Alerts
- `GET /api/alerts` - List alerts
- `PUT /api/alerts/{id}/acknowledge` - Acknowledge alert

### AI Integration
- `POST /api/llm/insights` - Generate AI insights
- `POST /api/llm/chat` - Chat with AI assistant

### Farm Management
- `GET /api/zones` - List farm zones
- `POST /api/zones` - Create new zone

Full API documentation available at: `http://localhost:8000/docs`

## 🔧 Customization

### Adding New Sensors
1. Update sensor configurations in `iot-devices/sensor_simulator.py`
2. Add database models in `backend/models.py`
3. Create frontend components for visualization

### Custom Alerts
1. Define thresholds in `backend/main.py`
2. Implement alert logic in MQTT handlers
3. Add frontend alert displays

### AI Model Integration
1. Configure LLM service in `backend/llm_service.py`
2. Add custom prompts and responses
3. Implement fallback responses

## 🐳 Docker Deployment

### Production Deployment
```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Update services
docker-compose pull && docker-compose up -d
```

### Scaling Services
```bash
# Scale sensor simulators
docker-compose up -d --scale sensor-simulator=3

# Scale with custom configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## 📈 Monitoring & Maintenance

### Health Checks
- Backend: `http://localhost:8000/health`
- Frontend: `http://localhost:3000/health`
- MQTT: Check port 1883 connectivity

### Log Management
```bash
# View all logs
docker-compose logs

# Follow specific service logs
docker-compose logs -f backend

# Export logs
docker-compose logs > farm-logs.txt
```

### Database Backup
```bash
# Backup SQLite database
cp backend/smart_farm.db backup/smart_farm_$(date +%Y%m%d).db

# For PostgreSQL
docker-compose exec postgres pg_dump -U farm_user smart_farm > backup.sql
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Documentation**: Check the `/docs` folder for detailed guides
- **Issues**: Report bugs via GitHub Issues
- **Discussions**: Join community discussions
- **Email**: Contact support for enterprise features

## 🎯 Roadmap

- [ ] Mobile app development
- [ ] Advanced ML models for prediction
- [ ] Integration with external weather APIs
- [ ] Multi-tenant support
- [ ] Advanced security features
- [ ] Cloud deployment templates

---

**Built with ❤️ for modern farming**