@echo off
REM Bitcoin Forecast - Local Development Startup Script (Batch)
REM This script starts all services without Docker

echo ========================================
echo Bitcoin Forecast - Local Development
echo ========================================
echo.

REM Check if MongoDB is running
echo Checking MongoDB connection...
powershell -Command "Test-NetConnection -ComputerName localhost -Port 27017 -WarningAction SilentlyContinue | Select-Object -ExpandProperty TcpTestSucceeded" >nul 2>&1
if %errorlevel% neq 0 (
    echo MongoDB is not running on port 27017
    echo Please start MongoDB first:
    echo   Option 1: Install MongoDB locally and start the service
    echo   Option 2: Run: docker run -d -p 27017:27017 --name mongodb mongo:6.0
    pause
    exit /b 1
)
echo MongoDB is running on port 27017

REM Check for .env file
if not exist ".env" (
    echo Creating .env file...
    (
        echo MONGO_URI=mongodb://localhost:27017/
        echo MONGO_DB=bitcoin_forecast
    ) > .env
    echo Created .env file with default settings
) else (
    echo .env file exists
)

REM Check Python
echo.
echo Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Python not found. Please install Python 3.8+
    pause
    exit /b 1
)
python --version

REM Check Node.js
echo.
echo Checking Node.js installation...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Node.js not found. Please install Node.js 16+
    pause
    exit /b 1
)
node --version

REM Install Python dependencies if needed
echo.
echo Checking Python dependencies...
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created
)

echo Activating virtual environment and installing dependencies...
call venv\Scripts\activate.bat
pip install -q -r requirements.txt
echo Python dependencies installed

REM Install Node.js dependencies if needed
echo.
echo Checking frontend dependencies...
if not exist "frontend\node_modules" (
    echo Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
    echo Frontend dependencies installed
) else (
    echo Frontend dependencies already installed
)

REM Start services
echo.
echo ========================================
echo Starting Services...
echo ========================================
echo.
echo Starting Backend API on http://localhost:5000
echo Starting Frontend on http://localhost:5173
echo.
echo Press Ctrl+C to stop all services
echo.

REM Start backend in a new window
start "Bitcoin Forecast - Backend" cmd /k "call venv\Scripts\activate.bat && python -m backend.app"

REM Wait a moment for backend to start
timeout /t 3 /nobreak >nul

REM Start frontend in a new window
start "Bitcoin Forecast - Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo Services started in separate windows
echo.
echo Backend API: http://localhost:5000
echo Frontend: http://localhost:5173
echo.
echo To stop services, close the command windows
echo.
pause


