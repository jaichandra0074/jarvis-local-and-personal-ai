@echo off
title JARVIS - Mic Diagnostic
color 0B
echo.
echo  =========================================================
echo   JARVIS Microphone Diagnostic
echo  =========================================================
echo.
echo  This will test your microphone step by step.
echo  Follow each instruction carefully.
echo.

echo  [TEST 1] Checking internet (needed for Google Speech)...
ping -n 1 google.com >nul 2>&1
if %errorlevel% equ 0 (
    echo  [OK] Internet is working!
) else (
    echo  [FAIL] No internet! Google Speech needs internet.
    echo         Connect to WiFi/ethernet and try again.
    pause & exit /b
)

echo.
echo  [TEST 2] Checking microphone devices...
python -c "import sounddevice as sd; devs=sd.query_devices(); mics=[d for d in devs if d['max_input_channels']>0]; print(f'  Found {len(mics)} microphone(s):'); [print(f'    [{i}] {d[chr(110)+(chr(97)+chr(109)+chr(101))]}: {d[chr(109)+(chr(97)+chr(120)+chr(95)+(chr(105)+chr(110)+chr(112)+chr(117)+chr(116)+chr(95)+chr(99)+chr(104)+chr(97)+chr(110)+chr(110)+chr(101)+chr(108)+chr(115))]}ch') for i,d in enumerate(mics)]"
echo.

echo  [TEST 3] Recording 4 seconds - SPEAK NOW after the beep...
echo.
echo         >>> SPEAK AFTER THIS LINE <<<
python -c "
import sounddevice as sd, numpy as np, wave, io, speech_recognition as sr, sys

RATE=16000
print('  Recording 4 seconds...')
data = sd.rec(int(4*RATE), samplerate=RATE, channels=1, dtype='int16')
sd.wait()
print('  Done recording.')

rms = int(np.sqrt(np.mean(data.astype(float)**2)))
peak = int(np.max(np.abs(data)))
print(f'  RMS level : {rms}  (>200 is good, <50 means mic is silent)')
print(f'  Peak level: {peak} (>500 is good)')

if rms < 30:
    print('  [FAIL] Mic is silent - wrong device or mic not connected')
    sys.exit()

wav_buf = io.BytesIO()
with wave.open(wav_buf,'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(RATE)
    wf.writeframes(data.tobytes())
wav_buf.seek(0)

rec = sr.Recognizer()
with sr.AudioFile(wav_buf) as src:
    audio = rec.record(src)

print('  Sending to Google Speech API...')
try:
    text = rec.recognize_google(audio)
    print(f'  [OK] Recognized: {text}')
except sr.UnknownValueError:
    print('  [FAIL] Google could not understand - try speaking louder/clearer')
except sr.RequestError as e:
    print(f'  [FAIL] Google API error: {e}')
"

echo.
echo  =========================================================
echo  Diagnostic complete. Share the results above.
echo  =========================================================
pause
