@echo off
cd /d "%~dp0"
echo Starting VoiceBox - Student Problem Management System...
if exist "%LOCALAPPDATA%\Programs\Python\Python315\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python315\python.exe" app.py
) else (
    python app.py
)
pause
