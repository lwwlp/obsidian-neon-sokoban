@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 goto no_python
python launcher.py
if errorlevel 1 goto failed
exit /b 0
:no_python
echo Python was not found. Install Python and add it to PATH.
pause
exit /b 1
:failed
echo Game failed to start. See the error above.
pause
exit /b 1
