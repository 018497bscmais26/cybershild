@echo off
cd /d "%~dp0"
python scripts\build_windows.py
if errorlevel 1 pause
