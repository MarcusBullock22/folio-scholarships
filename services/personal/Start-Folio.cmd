@echo off
setlocal
cd /d "%~dp0..\.." || goto fail
if exist ".venv\Scripts\python.exe" goto dependencies
where py >nul 2>&1
if errorlevel 1 goto fallback
py -3.12 -m venv .venv
if not errorlevel 1 goto dependencies
:fallback
python -m venv .venv
if errorlevel 1 goto fail
:dependencies
if not exist ".venv\folio-requirements.txt" goto install
fc /b infrastructure\python\requirements.txt .venv\folio-requirements.txt >nul
if not errorlevel 1 goto start
:install
".venv\Scripts\python.exe" -m pip install -r infrastructure\python\requirements.txt
if errorlevel 1 goto fail
copy /y infrastructure\python\requirements.txt .venv\folio-requirements.txt >nul
:start
".venv\Scripts\python.exe" -m folio.personal
if errorlevel 1 goto fail
exit /b 0
:fail
echo Folio could not start. Python 3.12 is recommended. See the message above.
pause
exit /b 1
