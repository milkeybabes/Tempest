@echo off
cd /d "%~dp0"
python play.py --glow --fullscreen --bezel artwork\tempest.zip %*
if errorlevel 1 pause
