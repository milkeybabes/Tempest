@echo off
cd /d "%~dp0..\.."
python play.py --combat --glow --invincible --level 17 %*
if errorlevel 1 pause
