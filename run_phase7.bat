@echo off
echo Starting DevOps Dashboard - Phase 7: Multi-user Support & Security
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if requirements are installed
echo Checking dependencies...
pip install -r requirements_phase7.txt

REM Set environment variables
set FLASK_APP=phase7_multi_user_app.py
set FLASK_ENV=development
set SECRET_KEY=devops-dashboard-secret-key-change-in-production
set JWT_SECRET_KEY=jwt-secret-string-change-in-production

REM Start Redis (if available)
echo Starting Redis server...
start redis-server

REM Wait for Redis to start
timeout /t 3 /nobreak >nul

REM Start the application
echo Starting DevOps Dashboard...
echo.
echo Access URLs:
echo   Login:    http://localhost:5000/login
echo   Register: http://localhost:5000/register
echo   Admin:    http://localhost:5000/admin (admin/admin123)
echo   User:     http://localhost:5000/dashboard
echo.
echo Press Ctrl+C to stop the server

python phase7_multi_user_app.py

pause
