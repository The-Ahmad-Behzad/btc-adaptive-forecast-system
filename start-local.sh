#!/bin/bash
# Bitcoin Forecast - Local Development Startup Script
# This script starts all services without Docker

echo "========================================"
echo "Bitcoin Forecast - Local Development"
echo "========================================"
echo ""

# Check if MongoDB is running
echo "Checking MongoDB connection..."
if nc -z localhost 27017 2>/dev/null; then
    echo "✓ MongoDB is running on port 27017"
else
    echo "✗ MongoDB is not running on port 27017"
    echo "Please start MongoDB first:"
    echo "  Option 1: Install MongoDB locally and start the service"
    echo "  Option 2: Run: docker run -d -p 27017:27017 --name mongodb mongo:6.0"
    exit 1
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
MONGO_URI=mongodb://localhost:27017/
MONGO_DB=bitcoin_forecast
EOF
    echo "✓ Created .env file with default settings"
else
    echo "✓ .env file exists"
fi

# Check Python
echo ""
echo "Checking Python installation..."
if command -v python3 &> /dev/null; then
    PYTHON_CMD=python3
    echo "✓ $(python3 --version)"
elif command -v python &> /dev/null; then
    PYTHON_CMD=python
    echo "✓ $(python --version)"
else
    echo "✗ Python not found. Please install Python 3.8+"
    exit 1
fi

# Check Node.js
echo ""
echo "Checking Node.js installation..."
if command -v node &> /dev/null; then
    echo "✓ Node.js $(node --version)"
else
    echo "✗ Node.js not found. Please install Node.js 16+"
    exit 1
fi

# Install Python dependencies if needed
echo ""
echo "Checking Python dependencies..."
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON_CMD -m venv venv
    echo "✓ Virtual environment created"
fi

echo "Activating virtual environment and installing dependencies..."
source venv/bin/activate
pip install -q -r requirements.txt
echo "✓ Python dependencies installed"

# Install Node.js dependencies if needed
echo ""
echo "Checking frontend dependencies..."
if [ ! -d "frontend/node_modules" ]; then
    echo "Installing frontend dependencies..."
    cd frontend
    npm install
    cd ..
    echo "✓ Frontend dependencies installed"
else
    echo "✓ Frontend dependencies already installed"
fi

# Start services
echo ""
echo "========================================"
echo "Starting Services..."
echo "========================================"
echo ""
echo "Starting Backend API on http://localhost:5000"
echo "Starting Frontend on http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Start backend in background
source venv/bin/activate
python -m backend.app &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 3

# Start frontend in background
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✓ Services started"
echo ""
echo "Backend API: http://localhost:5000"
echo "Frontend: http://localhost:5173"
echo ""
echo "Backend PID: $BACKEND_PID"
echo "Frontend PID: $FRONTEND_PID"
echo ""
echo "To stop services, run: kill $BACKEND_PID $FRONTEND_PID"
echo "Or press Ctrl+C and then run the kill command above"

# Wait for user interrupt
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait


