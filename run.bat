@echo off
cd /d "%~dp0"
if not exist ".venv-podcast\Scripts\python.exe" (
    echo Khong tim thay moi truong .venv-podcast. Xem docs\DEPLOYMENT_GUIDE.md.
    exit /b 1
)
".venv-podcast\Scripts\python.exe" main.py
exit /b %errorlevel%
