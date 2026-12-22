@echo off
chcp 65001 >nul
rem System Spisu Szkolen - uruchamianie na Windows.
rem Dwuklik na tym pliku startuje program i otwiera go w przegladarce.
rem Aby zatrzymac program, zamknij to okno.

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo Nie znaleziono programu Python 3.
  echo Zainstaluj go ze strony https://www.python.org/downloads/
  echo Podczas instalacji zaznacz opcje "Add Python to PATH".
  pause
  exit /b 1
)

if not defined PORT set "PORT=80"
if not defined HOST set "HOST=0.0.0.0"

if "%PORT%"=="80" (
  if "%KARTA_BEZ_PRZEGLADARKI%"=="" start "" http://127.0.0.1/
) else (
  if "%KARTA_BEZ_PRZEGLADARKI%"=="" start "" http://127.0.0.1:%PORT%/
)

python app.py
pause
