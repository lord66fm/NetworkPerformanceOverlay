@echo off
setlocal
cd /d "%~dp0"
py -3 -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --onefile --windowed --name NetworkPerformanceOverlay src\main.py
echo.
echo Build complete: dist\NetworkPerformanceOverlay.exe
pause
