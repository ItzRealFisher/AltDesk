@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto fail
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || goto fail
python -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all customtkinter --name AltDesk app.py || goto fail
echo Built dist\AltDesk.exe
pause
exit /b 0
:fail
echo Build failed. Install Python 3.11 or 3.12 and retry.
pause
exit /b 1
