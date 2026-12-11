@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 -m venv .venv
    if not errorlevel 1 goto install
)
python -c "import sys; assert sys.version_info >= (3, 12)" >nul 2>nul
if errorlevel 1 (
    echo Potreban je Python 3.12 ili noviji dostupan u PATH-u.
    goto failed
)
python -m venv .venv
if errorlevel 1 goto failed

:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Instalacija zavisnosti nije uspjela. Provjerite vezu i ispis iznad.
    goto failed
)
".venv\Scripts\python.exe" -X utf8 -m portal.database
if errorlevel 1 goto failed
echo Instalacija je zavrsena. Pokrenite POKRENI.bat.
if /i not "%~1"=="--bez-pauze" pause
exit /b 0

:failed
echo Instalacija nije zavrsena.
if /i not "%~1"=="--bez-pauze" pause
exit /b 1
