@echo off
rem Open the control panel only (settings window). No console stays open.
setlocal
cd /d "%~dp0"

set "PYW=D:\pythonw.exe"
if not exist "%PYW%" set "PYW=pythonw.exe"

if exist "%~dp0restart_server.ps1" goto ps
goto direct

:ps
powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0restart_server.ps1"
goto panel

:direct
start "xiaoba" /min "%PYW%" "%~dp0cursor_server.py"
timeout /t 3 /nobreak >nul
goto panel

:panel
set "P=%~dp0index.html"
set "U=file:///%P:\=/%"
set "CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" goto app
start "" "%U%"
goto done

:app
start "" "%CHROME%" --app="%U%?v=%RANDOM%%RANDOM%" --window-size=1180,940

:done
exit /b