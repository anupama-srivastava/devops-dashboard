@echo off
echo ========================================
echo DevOps Dashboard - Phase 6 Enhanced Error Handling
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if Redis is running
redis-cli ping >nul 2>&1
if errorlevel 1 (
    echo Warning: Redis server is not running
    echo Please start Redis server before running the application
    echo.
    echo To start Redis on Windows:
    echo   redis-server.exe
    echo.
    echo To start Redis on macOS/Linux:
    echo   redis-server
    echo.
    pause
)

REM Install dependencies
echo Installing dependencies...
pip install -r requirements_phase6.txt

REM Set environment variables
set FLASK_APP=app_phase6.py
set FLASK_ENV=development

REM Start the application
echo Starting DevOps Dashboard with enhanced error handling...
echo.
echo The application will be available at: http://localhost:5000
echo.
echo Features available:
echo - Enhanced error handling with circuit breakers
echo - Real-time system health monitoring
echo - Comprehensive error logging
echo - Retry mechanisms with exponential backoff
echo.
python app_phase6.py

pause
