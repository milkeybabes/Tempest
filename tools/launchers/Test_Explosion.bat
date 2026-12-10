@echo off
cd /d "%~dp0..\.."
python play.py --combat --glow --death-test bullet %*
if errorlevel 1 pause
