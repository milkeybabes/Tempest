@echo off
cd /d "%~dp0..\.."
python play.py --glow --spikes %*
if errorlevel 1 pause
