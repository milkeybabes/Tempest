@echo off
cd /d "%~dp0..\.."
python -m tempest.sound_test %*
if errorlevel 1 pause
