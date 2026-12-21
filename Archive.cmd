@echo off
cd /d "%LOCALAPPDATA%\MJMark" || exit /b 1
"env\Scripts\python.exe" viewer.py || pause
