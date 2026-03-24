@echo off
title ARKHAN Guardian v3.0
color 0A
echo ARKHAN Guardian v3.0 - Supervisor Perpetuo
echo ==========================================
echo.
cd /d "%~dp0\.."
python guardian\guardian.py
pause
