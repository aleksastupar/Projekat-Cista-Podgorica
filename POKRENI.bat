@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Najprije pokrenite INSTALIRAJ.bat.
    if /i not "%~1"=="--bez-pauze" pause
    exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m portal.local %*
if errorlevel 1 (
    echo Server nije pokrenut. Procitajte prikazanu poruku.
    if /i not "%~1"=="--bez-pauze" pause
    exit /b 1
)
