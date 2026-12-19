@echo off
rem Baut Ares als eigenstaendiges Windows-Programm: dist\Ares\Ares.exe
rem Der fertige Ordner dist\Ares laesst sich auf jeden Windows-PC kopieren
rem (dort muss kein Python installiert sein).

setlocal
cd /d "%~dp0"
set "PROJ=%CD%"

echo.
echo === Ares.exe bauen ===
echo.

set "PYCMD="
py -3 --version >nul 2>&1 && set "PYCMD=py -3"
if not defined PYCMD (
  python --version >nul 2>&1 && set "PYCMD=python"
)
if not defined PYCMD (
  echo Python wurde nicht gefunden. Bitte Python 3.12 installieren ^(mit "Add to PATH"^).
  goto ende
)

if not exist "%PROJ%\.venv\Scripts\python.exe" (
  echo 1/3  Python-Umgebung anlegen
  %PYCMD% -m venv "%PROJ%\.venv"
  if errorlevel 1 goto fehler
)
set "PY=%PROJ%\.venv\Scripts\python.exe"

echo 2/3  Pakete und PyInstaller installieren
"%PY%" -m pip install --upgrade pip >nul 2>&1
"%PY%" -m pip install --only-binary :all: -r "%PROJ%\requirements.txt" pyinstaller
if errorlevel 1 goto fehler

echo 3/3  Ares.exe bauen (dauert ein paar Minuten)
"%PY%" -m PyInstaller ares.spec --noconfirm --clean
if errorlevel 1 goto fehler

if exist "%PROJ%\.env" copy /Y "%PROJ%\.env" "%PROJ%\dist\Ares\.env" >nul

echo.
echo Fertig: %PROJ%\dist\Ares\Ares.exe
echo Die Datei .env mit dem GEMINI_API_KEY liegt (falls vorhanden) bereits daneben.
echo Sonst eine .env neben Ares.exe oder in %APPDATA%\Ares\ anlegen.
goto ende

:fehler
echo.
echo Der Bau ist fehlgeschlagen. Bitte die Meldung oben kopieren und an Claude schicken.

:ende
echo.
pause
endlocal
