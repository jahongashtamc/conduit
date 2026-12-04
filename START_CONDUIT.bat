@echo off
chcp 65001 >nul
set "ROOT=C:\Users\user\WorkBuddy AI\2026-11-23-14-51-42\conduit"
start "" "%ROOT%\.venv\Scripts\pythonw.exe" "%ROOT%\conduit_app.py"
