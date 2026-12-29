@echo off
rem Double-click to stop this project's services.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop.ps1"
pause
