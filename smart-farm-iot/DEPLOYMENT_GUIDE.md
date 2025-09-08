# 🚀 Smart Farm IoT Deployment Guide

This guide provides step-by-step instructions for deploying the Smart Farm IoT system in different environments.

## 📋 Prerequisites

### System Requirements
- **OS**: Linux, macOS, or Windows with WSL2
- **RAM**: Minimum 4GB, Recommended 8GB+
- **Storage**: 10GB free space
- **Network**: Internet connection for initial setup

### Required Software
- **Docker**: Version 20.10+
- **Docker Compose**: Version 2.0+
- **Git**: For repository cloning
- **curl**: For health checks (usually pre-installed)

### Optional Requirements
- **OpenAI API Key**: For AI features
- **SMTP Server**: For email alerts
- **Domain Name**: For production deployment

## 🐳 Docker Deployment (Recommended)

### 1. Clone and Setup
```bash
# Clone the repository
git clone <your-repo-url> smart-farm-iot
cd smart-farm-iot

# Make scripts executable
chmod +x scripts/*.sh

# Create environment file
cp .env.example .env
```

### 2. Configure Environment
Edit `.env` file with your settings:
```bash
# Essential Configuration
OPENAI_API_KEY=your_openai_api_key_here  # Optional but recommended
DATABASE_URL=sqlite:///./smart_farm.db

# MQTT Configuration
MQTT_BROKER_HOST=mosquitto
MQTT_BROKER_PORT=1883

# Frontend Configuration
REACT_APP_API_URL=http://localhost:8000
```

### 3. Start Services
```bash
# Quick start with automatic setup
./scripts/start.sh

# Or manual start
docker-compose up -d
```

### 4. Verify Deployment
```bash
# Check service status
docker-compose ps

# View logs
docker-compose logs -f

# Test endpoints
curl http://localhost:8000/health
curl http://localhost:3000
```

### 5. Generate Sample Data
```bash
# Wait for services to be ready (30 seconds)
sleep 30

# Generate sample data for testing
python scripts/generate-sample-data.py
```

## 💻 Development Deployment

### 1. Setup Development Environment
```bash
# Run setup script
./scripts/setup-dev.sh

# Or manual setup
cd backend && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt
cd ../frontend && npm install
cd ../iot-devices && python -m venv venv && source venv/bin/activate && pip install -r requirements.txt
```

### 2. Start MQTT Broker
```bash
# Option 1: Using Docker
docker run -it -p 1883:1883 -p 9001:9001 eclipse-mosquitto:latest

# Option 2: Local installation
mosquitto -c mqtt-broker/mosquitto.conf
```

### 3. Start Backend
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Start Frontend
```bash
cd frontend
npm run dev
```

### 5. Start IoT Simulators
```bash
# Terminal 1: Sensor simulator
cd iot-devices
source venv/bin/activate
python sensor_simulator.py

# Terminal 2: Device manager
cd iot-devices
source venv/bin/activate
python device_manager.py
```

## 🌐 Production Deployment

### 1. Server Preparation
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. Security Configuration
```bash
# Create production environment file
cp .env.example .env.production

# Generate secure secrets
openssl rand -hex 32  # Use for JWT_SECRET_KEY
openssl rand -hex 32  # Use for SECRET_KEY
```

### 3. Production Environment Variables
```bash
# .env.production
NODE_ENV=production
DATABASE_URL=postgresql://farm_user:secure_password@postgres:5432/smart_farm
OPENAI_API_KEY=your_production_api_key
JWT_SECRET_KEY=your_secure_jwt_secret
SECRET_KEY=your_secure_secret_key

# Email Configuration
SMTP_HOST=smtp.your-provider.com
SMTP_PORT=587
SMTP_USERNAME=your_email@domain.com
SMTP_PASSWORD=your_email_password
FROM_EMAIL=noreply@yourfarm.com

# Security
CORS_ORIGINS=https://yourfarm.com,https://www.yourfarm.com
```

### 4. SSL/TLS Setup
```bash
# Using Let's Encrypt with Nginx
sudo apt install certbot python3-certbot-nginx

# Generate certificates
sudo certbot --nginx -d yourfarm.com -d www.yourfarm.com
```

### 5. Production Docker Compose
Create `docker-compose.prod.yml`:
```yaml
version: '3.8'
services:
  frontend:
    environment:
      - NODE_ENV=production
      - REACT_APP_API_URL=https://yourfarm.com/api
    ports:
      - "443:443"
      - "80:80"
    volumes:
      - /etc/letsencrypt:/etc/letsencrypt:ro
  
  backend:
    environment:
      - DATABASE_URL=postgresql://farm_user:${POSTGRES_PASSWORD}@postgres:5432/smart_farm
    restart: unless-stopped
  
  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=smart_farm
      - POSTGRES_USER=farm_user
      - POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

volumes:
  postgres_data:
```

### 6. Deploy to Production
```bash
# Deploy with production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Monitor deployment
docker-compose logs -f
```

## ☁️ Cloud Deployment

### AWS Deployment
```bash
# Install AWS CLI
pip install awscli

# Configure AWS credentials
aws configure

# Deploy using ECS or EC2
# (Detailed AWS deployment scripts available in /scripts/aws/)
```

### Google Cloud Deployment
```bash
# Install gcloud CLI
curl https://sdk.cloud.google.com | bash

# Deploy to Google Cloud Run
gcloud run deploy smart-farm --source .
```

### Azure Deployment
```bash
# Install Azure CLI
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash

# Deploy to Azure Container Instances
az container create --resource-group myResourceGroup --name smart-farm --image smart-farm:latest
```

## 🔧 Configuration Options

### Database Options
```bash
# SQLite (Development)
DATABASE_URL=sqlite:///./smart_farm.db

# PostgreSQL (Production)
DATABASE_URL=postgresql://user:password@localhost:5432/smart_farm

# MySQL
DATABASE_URL=mysql://user:password@localhost:3306/smart_farm
```

### MQTT Broker Options
```bash
# Local Mosquitto
MQTT_BROKER_HOST=localhost
MQTT_BROKER_PORT=1883

# AWS IoT Core
MQTT_BROKER_HOST=your-endpoint.iot.region.amazonaws.com
MQTT_BROKER_PORT=8883

# Google Cloud IoT
MQTT_BROKER_HOST=mqtt.googleapis.com
MQTT_BROKER_PORT=8883
```

### LLM Integration Options
```bash
# OpenAI GPT-4
OPENAI_API_KEY=sk-your-key
OPENAI_MODEL=gpt-4

# Azure OpenAI
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_KEY=your-key

# Local LLM (Ollama)
LOCAL_LLM_ENDPOINT=http://localhost:11434
LOCAL_LLM_MODEL=llama2
```

## 📊 Monitoring and Logging

### Health Monitoring
```bash
# Setup health check endpoints
curl -f http://localhost:8000/health || exit 1
curl -f http://localhost:3000/health || exit 1

# Monitor with cron
echo "*/5 * * * * curl -f http://localhost:8000/health || echo 'Backend down' | mail -s 'Farm Alert' admin@farm.com" | crontab -
```

### Log Management
```bash
# Configure log rotation
sudo nano /etc/logrotate.d/smart-farm

# Content:
/var/lib/docker/containers/*/*.log {
    rotate 7
    daily
    compress
    size=1M
    missingok
    delaycompress
    copytruncate
}
```

### Monitoring with Prometheus
```yaml
# docker-compose.monitoring.yml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
  
  grafana:
    image: grafana/grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
```

## 🔒 Security Best Practices

### 1. Network Security
```bash
# Configure firewall
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw --force enable

# Block direct access to internal services
sudo ufw deny 8000/tcp   # Backend API
sudo ufw deny 1883/tcp   # MQTT
```

### 2. Application Security
```bash
# Use environment variables for secrets
# Never commit .env files to version control
echo ".env*" >> .gitignore

# Rotate secrets regularly
openssl rand -hex 32 > new_secret.txt
```

### 3. Database Security
```bash
# Use strong passwords
POSTGRES_PASSWORD=$(openssl rand -base64 32)

# Enable SSL for database connections
DATABASE_URL=postgresql://user:pass@host:5432/db?sslmode=require
```

## 🚨 Troubleshooting

### Common Issues

#### Services Won't Start
```bash
# Check Docker daemon
sudo systemctl status docker

# Check port conflicts
sudo netstat -tulpn | grep :8000
sudo netstat -tulpn | grep :3000
sudo netstat -tulpn | grep :1883

# Check disk space
df -h
```

#### Database Connection Issues
```bash
# Check database container
docker-compose logs postgres

# Test database connection
docker-compose exec backend python -c "from database import engine; print(engine.execute('SELECT 1').scalar())"
```

#### MQTT Connection Issues
```bash
# Test MQTT broker
docker-compose logs mosquitto

# Test MQTT connectivity
mosquitto_pub -h localhost -t test/topic -m "test message"
mosquitto_sub -h localhost -t test/topic
```

#### Frontend Build Issues
```bash
# Clear npm cache
npm cache clean --force

# Rebuild node_modules
rm -rf node_modules package-lock.json
npm install
```

### Performance Optimization
```bash
# Optimize Docker images
docker system prune -a

# Monitor resource usage
docker stats

# Scale services
docker-compose up -d --scale sensor-simulator=3
```

## 📞 Support

For deployment issues:
1. Check the troubleshooting section above
2. Review logs: `docker-compose logs -f`
3. Check GitHub Issues
4. Contact support team

---

**Happy Farming! 🌱**