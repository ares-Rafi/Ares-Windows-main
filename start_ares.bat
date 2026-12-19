@echo off
rem Startet Ares mit Konsole (praktisch zum Testen; Fehlermeldungen sind sichtbar).
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" ares_app.py
) else (
  py -3 ares_app.py
)
if errorlevel 1 pause
