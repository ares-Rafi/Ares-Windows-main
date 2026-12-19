@echo off
rem Installiert Ares unter Windows: richtet die Python-Umgebung ein und legt
rem Verknuepfungen auf dem Desktop und im Startmenue an.
rem Aufruf: Doppelklick auf diese Datei (Python muss installiert sein).

setlocal
cd /d "%~dp0"
set "PROJ=%CD%"

echo.
echo === Ares fuer Windows einrichten ===
echo.

if not exist "%PROJ%\ares_app.py" goto fehlt
if not exist "%PROJ%\ui\index.html" goto fehlt
if not exist "%PROJ%\assets\icon.ico" goto fehlt

rem ---- Python suchen (bevorzugt der "py"-Starter)
set "PYCMD="
py -3 --version >nul 2>&1 && set "PYCMD=py -3"
if not defined PYCMD (
  python --version >nul 2>&1 && set "PYCMD=python"
)
if not defined PYCMD (
  echo Python wurde nicht gefunden.
  echo Bitte Python 3.12 von https://www.python.org/downloads/windows/ installieren.
  echo WICHTIG: Im Installer "Add python.exe to PATH" anhaken.
  echo Danach diese Datei erneut starten.
  goto ende
)

echo 1/4  Python-Umgebung anlegen
if not exist "%PROJ%\.venv\Scripts\python.exe" (
  %PYCMD% -m venv "%PROJ%\.venv"
  if errorlevel 1 (
    echo Die Umgebung konnte nicht angelegt werden.
    goto ende
  )
)
set "PY=%PROJ%\.venv\Scripts\python.exe"
set "PYW=%PROJ%\.venv\Scripts\pythonw.exe"

echo 2/4  Pakete installieren (pywebview, Gemini, ...)
"%PY%" -m pip install --upgrade pip >nul 2>&1
"%PY%" -m pip install --only-binary :all: -r "%PROJ%\requirements.txt"
if errorlevel 1 (
  echo.
  echo Die Installation ist fehlgeschlagen. Bitte die Meldung oben kopieren und an Claude schicken.
  echo Tipp: Python 3.12 oder 3.13 verwenden - sehr neue Versionen haben manchmal noch keine Pakete.
  goto ende
)
"%PY%" -c "import webview" >nul 2>&1
if errorlevel 1 (
  echo pywebview laesst sich nicht laden. Bitte 'python -c "import webview"' ausfuehren und die Meldung schicken.
  goto ende
)

echo 3/4  API-Schluessel
if exist "%PROJ%\.env" goto env_da
echo      Es gibt noch keine .env-Datei.
set "KEY="
set /p KEY="     GEMINI_API_KEY einfuegen (oder Enter zum Ueberspringen): "
if not defined KEY goto env_leer
>"%PROJ%\.env" echo GEMINI_API_KEY=%KEY%
echo      .env angelegt.
goto env_ende
:env_leer
echo      Uebersprungen. Spaeter eine Datei .env mit der Zeile GEMINI_API_KEY=... anlegen.
goto env_ende
:env_da
echo      .env gefunden - wird beibehalten.
:env_ende

echo 4/4  Verknuepfungen anlegen
powershell -NoProfile -ExecutionPolicy Bypass -File "%PROJ%\windows_verknuepfung.ps1" -Ziel "%PYW%" -Argumente "ares_app.py" -Ordner "%PROJ%" -Icon "%PROJ%\assets\icon.ico"
if errorlevel 1 (
  echo Die Verknuepfungen konnten nicht angelegt werden.
  echo Ares laesst sich trotzdem starten mit:  start_ares.bat
  goto ende
)

echo.
echo Fertig. Ares liegt jetzt auf dem Desktop und im Startmenue.
echo Fehlerausgaben stehen in: %APPDATA%\Ares\Ares.log
echo.
start "" "%PYW%" "%PROJ%\ares_app.py"
goto ende

:fehlt
echo ares_app.py, ui\, assets\ und requirements.txt muessen im selben Ordner wie diese Datei liegen.

:ende
echo.
pause
endlocal
