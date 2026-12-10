@echo off
cd /d "%~dp0..\.."
python play.py --glow --attract-seed 3 %*
if errorlevel 1 pause
