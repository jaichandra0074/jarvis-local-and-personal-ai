@echo off
title JARVIS AI System
color 0B
echo  Starting Ollama local AI server...
start /min cmd /c "ollama serve"
timeout /t 3 /nobreak >nul
echo  Launching JARVIS...
cd /d "%~dp0"
python jarvis.py
if %errorlevel% neq 0 (
    echo.
    echo  Could not start JARVIS. Run INSTALL.bat first!
    pause
)
