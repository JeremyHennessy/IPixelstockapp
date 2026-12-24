@echo off
cd /d "%~dp0"
title Market Tape - keep this window open
if exist runtime\python.exe (
  runtime\python.exe ticker.py
) else (
  if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
  if not exist .venv\Scripts\python.exe goto missing
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto failed
  .venv\Scripts\python.exe ticker.py
)
if errorlevel 1 goto failed
exit /b
:missing
echo Install Python 3.12 with the Windows launcher or use the portable ZIP.
:failed
pause
