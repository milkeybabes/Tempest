@echo off
cd /d "%~dp0..\.."
python play.py --combat --glow --invincible --level 11 %*
if errorlevel 1 pause
