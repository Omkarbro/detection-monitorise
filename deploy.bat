@echo off
REM Deployment script for Detection & Monitoring System

echo ================================================================
echo Detection ^& Monitoring System - Deployment Script
echo ================================================================

REM Install dependencies
echo.
echo [1/5] Installing Python dependencies...
python -m pip install -q -r requirements.txt

REM Fix database schema
echo [2/5] Initializing database...
python src/database/db_manager.py

REM Run tests
echo [3/5] Running system tests...
python test_system.py

REM Start REST API (optional - background)
echo [4/5] Starting REST API server...
start /B python app.py

REM Start Web Dashboard (optional - background)
echo [5/5] Starting web dashboard...
start /B python dashboard.py

echo.
echo ================================================================
echo Deployment completed successfully!
echo ================================================================
echo.
echo Services:
echo   - REST API: http://localhost:5000
echo   - Dashboard: http://localhost:8000
echo   - Main System: Running
echo.
echo To view logs and monitor the system, check the terminal windows.
echo ================================================================

pause
