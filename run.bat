@echo off
REM Single command to run everything without Docker
REM Usage: run.bat

echo ========================================
echo Bitcoin Forecast - Starting All Services
echo ========================================
echo.

REM Check MongoDB
echo [1/4] Checking MongoDB...
powershell -Command "$result = Test-NetConnection -ComputerName localhost -Port 27017 -WarningAction SilentlyContinue -InformationLevel Quiet 2>$null; if (-not $result) { Write-Host 'MongoDB not running. Starting MongoDB in Docker...'; docker run -d -p 27017:27017 --name mongodb mongo:6.0 2>$null; Start-Sleep -Seconds 3 }" >nul 2>&1
if %errorlevel% equ 0 (
    echo     MongoDB is ready
) else (
    echo     MongoDB check skipped (install MongoDB or use Docker)
)

REM Setup .env
if not exist ".env" (
    echo [2/4] Creating .env file...
    (echo MONGO_URI=mongodb://localhost:27017/ & echo MONGO_DB=bitcoin_forecast) > .env
)

REM Setup Python environment
if not exist "venv" (
    echo [3/4] Setting up Python environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -q -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

REM Setup Node environment
if not exist "frontend\node_modules" (
    echo [4/4] Setting up Node environment...
    cd frontend
    call npm install >nul 2>&1
    cd ..
)

echo.
echo ========================================
echo Starting Services...
echo ========================================
echo.
echo Backend:  http://localhost:5000
echo Frontend: http://localhost:5173
echo.
echo Press Ctrl+C in this window to stop all services
echo.

REM Start backend
start /B "Backend" cmd /c "call venv\Scripts\activate.bat && python -m backend.app"
timeout /t 2 /nobreak >nul

REM Start frontend
start /B "Frontend" cmd /c "cd frontend && npm run dev"

echo Services started! Check the windows that opened.
echo.
echo To stop: Close this window or press Ctrl+C
pause


