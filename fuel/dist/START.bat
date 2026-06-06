@echo off
title Fuel Distribution Setup
echo ============================================
echo   Fuel Distribution Management System
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+ from python.org
    pause
    exit /b 1
)

echo [1/3] Upgrading pip...
python -m pip install --upgrade pip --quiet

echo [2/3] Installing required packages (this may take a moment)...
python -m pip install "Flask>=2.3.0" "Flask-SQLAlchemy>=3.0.0" "SQLAlchemy>=2.0.0" "Werkzeug>=2.3.0" --upgrade --quiet

if errorlevel 1 (
    echo.
    echo ERROR: Package installation failed.
    echo Try running this manually:
    echo   pip install Flask Flask-SQLAlchemy SQLAlchemy Werkzeug --upgrade
    pause
    exit /b 1
)

echo [3/3] Starting the application...
echo.
echo ============================================
echo   Open your browser and go to:
echo   http://127.0.0.1:5000
echo.
echo   Admin login:  admin@gmail.com / admin123
echo ============================================
echo.
echo Press Ctrl+C to stop the server.
echo.

python app.py
pause
