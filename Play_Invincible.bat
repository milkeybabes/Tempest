@echo off
cd /d "%~dp0"
python play.py --combat --glow --invincible %*
if errorlevel 1 pause
