#!/bin/bash

# Smart Farm IoT Startup Script

set -e

echo "🌱 Starting Smart Farm IoT System..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if docker-compose is available
if ! command -v docker-compose > /dev/null 2>&1; then
    echo "❌ docker-compose is not installed. Please install docker-compose and try again."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration before running the system."
    echo "   Especially set your OPENAI_API_KEY if you want to use LLM features."
fi

# Build and start services
echo "🔨 Building Docker images..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 10

# Check service health
echo "🔍 Checking service health..."

# Check MQTT broker
if docker-compose ps mosquitto | grep -q "Up"; then
    echo "✅ MQTT Broker is running"
else
    echo "❌ MQTT Broker failed to start"
fi

# Check backend
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Backend API is running"
else
    echo "❌ Backend API is not responding"
fi

# Check frontend
if curl -s http://localhost:3000 > /dev/null; then
    echo "✅ Frontend is running"
else
    echo "❌ Frontend is not responding"
fi

echo ""
echo "🎉 Smart Farm IoT System is ready!"
echo ""
echo "📊 Access the dashboard at: http://localhost:3000"
echo "🔧 API documentation at: http://localhost:8000/docs"
echo "📡 MQTT broker at: localhost:1883"
echo ""
echo "📋 To view logs: docker-compose logs -f"
echo "🛑 To stop system: docker-compose down"
echo ""

# Show running containers
echo "🐳 Running containers:"
docker-compose ps