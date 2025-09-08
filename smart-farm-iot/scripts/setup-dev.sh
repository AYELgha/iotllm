#!/bin/bash

# Development Environment Setup Script

set -e

echo "🛠️  Setting up Smart Farm IoT Development Environment..."

# Check Python version
if ! command -v python3 > /dev/null 2>&1; then
    echo "❌ Python 3 is not installed. Please install Python 3.8+ and try again."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "🐍 Python version: $PYTHON_VERSION"

# Check Node.js version
if ! command -v node > /dev/null 2>&1; then
    echo "❌ Node.js is not installed. Please install Node.js 16+ and try again."
    exit 1
fi

NODE_VERSION=$(node --version)
echo "📦 Node.js version: $NODE_VERSION"

# Setup Backend
echo ""
echo "🔧 Setting up Backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Backend setup complete"

# Setup Frontend
echo ""
echo "🎨 Setting up Frontend..."
cd ../frontend

# Install Node.js dependencies
echo "Installing Node.js dependencies..."
npm install

echo "✅ Frontend setup complete"

# Setup IoT Devices
echo ""
echo "📡 Setting up IoT Device Simulators..."
cd ../iot-devices

# Create virtual environment for IoT devices
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment for IoT devices..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
echo "Installing IoT device dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ IoT devices setup complete"

# Return to root directory
cd ..

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your configuration."
fi

echo ""
echo "🎉 Development environment setup complete!"
echo ""
echo "🚀 To start development servers:"
echo ""
echo "Backend (in backend/ directory):"
echo "  source venv/bin/activate"
echo "  uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "Frontend (in frontend/ directory):"
echo "  npm run dev"
echo ""
echo "IoT Simulators (in iot-devices/ directory):"
echo "  source venv/bin/activate"
echo "  python sensor_simulator.py"
echo "  python device_manager.py"
echo ""
echo "🐳 Or use Docker: ./scripts/start.sh"
echo ""

# Check for MQTT broker
if command -v mosquitto > /dev/null 2>&1; then
    echo "✅ Mosquitto MQTT broker is available"
    echo "   Start with: mosquitto -c mqtt-broker/mosquitto.conf"
else
    echo "⚠️  Mosquitto MQTT broker not found. Install with:"
    echo "   Ubuntu/Debian: sudo apt-get install mosquitto mosquitto-clients"
    echo "   macOS: brew install mosquitto"
    echo "   Or use Docker: docker-compose up mosquitto"
fi