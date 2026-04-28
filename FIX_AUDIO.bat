@echo off
title JARVIS v6.0 — Full Repair
color 0B
cls
echo.
echo  =========================================================
echo   JARVIS v6.0 - Full Dependency Repair
echo   Fixes: audio, document parsing, real-time data
echo  =========================================================
echo.

echo  [0] Fixing Python Scripts PATH...
set "PY_SCRIPTS=%APPDATA%\Python\Python314\Scripts"
if exist "%PY_SCRIPTS%" (
    set "PATH=%PY_SCRIPTS%;%PATH%"
    echo  [OK] Added to PATH for this session.
) else (
    echo  [INFO] Python314 Scripts not found, skipping.
)

echo.
echo  [1] Installing numpy...
python -m pip install numpy --quiet
echo  [OK] numpy done.

echo.
echo  [2] Installing sounddevice...
python -m pip install sounddevice --quiet
echo  [OK] sounddevice done.

echo.
echo  [3] Installing SpeechRecognition...
python -m pip install SpeechRecognition --quiet
echo  [OK] SpeechRecognition done.

echo.
echo  [4] Installing core packages...
python -m pip install requests psutil pyttsx3 --quiet
echo  [OK] Core packages done.

echo.
echo  [5] Installing document parsing libraries...
python -m pip install PyPDF2 pdfplumber python-docx pandas openpyxl Pillow --quiet
echo  [OK] Document libraries done.

echo.
echo  [6] PyAudio (better voice quality)...
python -m pip install pipwin --quiet
pipwin install pyaudio 2>nul
if %errorlevel% equ 0 (
    echo  [OK] PyAudio installed!
) else (
    echo  [INFO] PyAudio unavailable - sounddevice will be used.
)

echo.
echo  [7] Verifying imports...
python -c "import numpy; print('  [OK] numpy', numpy.__version__)"
python -c "import sounddevice; print('  [OK] sounddevice')"
python -c "import requests; print('  [OK] requests')"
python -c "import pandas; print('  [OK] pandas', pandas.__version__)"
python -c "import PyPDF2; print('  [OK] PyPDF2')"
python -c "from docx import Document; print('  [OK] python-docx')"
python -c "from PIL import Image; print('  [OK] Pillow')"

echo.
echo  =========================================================
echo   ALL DONE! Run START_JARVIS.bat now.
echo   Press F4 in JARVIS to upload documents!
echo  =========================================================
echo.
pause
