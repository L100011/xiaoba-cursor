@echo off
rem 启动小八指针：先起本地联动服务，再用 Chrome 应用窗口打开控制面板
cd /d "%~dp0"

rem 找 pythonw：优先 PATH，其次常见的本地安装
set "PYW=pythonw.exe"
where pythonw.exe >nul 2>nul || (
  if exist "D:\pythonw.exe" set "PYW=D:\pythonw.exe"
)

tasklist /FI "IMAGENAME eq pythonw.exe" | find /I "pythonw.exe" >nul
if errorlevel 1 (
  start "" /min "%PYW%" "%~dp0cursor_server.py"
  timeout /t 2 /nobreak >nul
)

rem 面板路径转成 file:/// 形式，带随机参数避免读到旧缓存
set "P=%~dp0index.html"
set "U=file:///%P:\=/%"

set "CHROME=C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"

if exist "%CHROME%" (
  start "" "%CHROME%" --app="%U%?v=%RANDOM%%RANDOM%" --window-size=1180,940
) else (
  start "" "%U%"
)
exit