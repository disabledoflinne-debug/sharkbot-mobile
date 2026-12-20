@echo off
cd /d "%~dp0"
where node >nul 2>nul
if %errorlevel%==0 (
  node servidor.js
  goto :eof
)
where python >nul 2>nul
if %errorlevel%==0 (
  python servidor.py
  goto :eof
)
echo Instale o Node.js (nodejs.org) ou o Python (python.org) e tente de novo.
pause
