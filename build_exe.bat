@echo off
REM Usage: double-click this file after installing Python and required packages
REM 1) Install dependencies (once):
REM    pip install -r requirements.txt
REM 2) Install PyInstaller:
REM    pip install pyinstaller
REM 3) Build the app:
pyinstaller --noconfirm --onefile --windowed highlight_gui.py
REM The produced .exe will be in the "dist" folder. Run dist\highlight_gui.exe
pause
