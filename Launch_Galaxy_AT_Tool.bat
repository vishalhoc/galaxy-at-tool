@echo off
title Galaxy AT Tool Launcher
cd /d "%~dp0"
echo Starting Galaxy AT Tool...
start "" /B python "%~dp0galaxy_at_gui.py"
if errorlevel 1 (
    echo.
    echo [ERROR] Could not launch the app. Checking dependencies...
    python -c "import PyQt6" 2>nul
    if errorlevel 1 (
        echo PyQt6 not found. Installing...
        pip install pyqt6 pyserial
    )
    echo Retrying...
    python "%~dp0galaxy_at_gui.py"
    pause
)
