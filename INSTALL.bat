@echo off
title JARVIS v6.0 — Installer
color 0B
cls
echo.
echo  =========================================================
echo   JARVIS ULTIMATE AI INSTALLER v6.0
echo   Python 3.10+ Compatible
echo   Now with: Document Upload, Real-Time Data, Auto Mode
echo  =========================================================
echo.

echo  [1] Checking Python...
python --version
if %errorlevel% neq 0 (
    echo  [ERROR] Python not found! Download from python.org
    pause & exit /b 1
)

echo  [2] Upgrading pip...
python -m pip install --upgrade pip --quiet

echo  [3] Installing core packages...
pip install requests psutil pyttsx3 SpeechRecognition --quiet
echo  [OK] Core packages done.

echo  [4] Installing PyAudio for microphone...
echo      Trying pipwin...
pip install pipwin --quiet
pipwin install pyaudio 2>nul
if %errorlevel% equ 0 (
    echo  [OK] PyAudio installed!
    goto :doclibs
)
echo      Trying sounddevice fallback...
pip install sounddevice numpy --quiet
echo  [OK] sounddevice installed.

:doclibs
echo  [5] Installing document parsing libraries...
echo      PDF support...
pip install PyPDF2 pdfplumber --quiet
echo  [OK] PDF support installed.

echo      Word document support...
pip install python-docx --quiet
echo  [OK] DOCX support installed.

echo      Excel and data support...
pip install pandas openpyxl --quiet
echo  [OK] Pandas/Excel support installed.

echo      Image support...
pip install Pillow --quiet
echo  [OK] Image support installed.

echo  [6] Checking Ollama...
ollama --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo  =========================================================
    echo   OLLAMA NOT FOUND
    echo   1. Go to: https://ollama.com
    echo   2. Download and install Ollama for Windows
    echo   3. Re-run this installer
    echo  =========================================================
    set /p OO="Open ollama.com now? (y/n): "
    if /i "%OO%"=="y" start https://ollama.com
    pause & exit /b 0
)
echo  [OK] Ollama found!

echo  [7] Downloading Mistral AI model (~4GB one-time)...
set /p DL="Download Mistral AI model now? (y/n): "
if /i "%DL%"=="y" (
    ollama pull mistral
    echo  [OK] Mistral ready!
)

echo  [8] Creating launcher on Desktop...
(
echo @echo off
echo title JARVIS AI v6.0
echo start /min cmd /c "ollama serve"
echo timeout /t 3 /nobreak ^>nul
echo cd /d "%~dp0"
echo python jarvis.py
) > "%USERPROFILE%\Desktop\START JARVIS.bat"
echo  [OK] Shortcut created on Desktop!

echo.
echo  =========================================================
echo   INSTALLATION COMPLETE!
echo.
echo   NEW in v6.0:
echo     * Document Upload (PDF, DOCX, TXT, CSV, XLSX, images)
echo     * Real-Time Stocks, Crypto, Currency, News
echo     * Wikipedia Quick-Look
echo     * Auto Web Search + Auto Summarize
echo     * Background Reminder System
echo.
echo   Press F4 in JARVIS to upload a document!
echo  =========================================================
echo.
set /p GO="Launch JARVIS now? (y/n): "
if /i "%GO%"=="y" (
    start /min cmd /c "ollama serve"
    timeout /t 3 /nobreak >nul
    python jarvis.py
)
pause
