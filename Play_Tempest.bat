@echo off
cd /d "%~dp0"
python play.py --glow %*
if errorlevel 1 pause
