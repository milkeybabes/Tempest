@echo off
cd /d "%~dp0..\.."
python play.py --glow --highscore-test %*
if errorlevel 1 pause
