@echo off
rem 启动小八指针：先起本地联动服务，再用 Chrome 应用窗口打开控制面板
cd /d "%~dp0"

rem 找 pythonw：优先 PATH，其次常见的本地安装
set "PYW=pythonw.exe"
where pythonw.exe >nul 2>nul || (
  if exist "D:\pythonw.exe" set "PYW=D:\pythonw.exe"
)

rem 每次都重启服务：确保用上刚刚更新过的 .py（只 reload cursor_set 不够，cursor_build 也要重新加载）
if exist "%~dp0重启服务.ps1" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0重启服务.ps1"
) else (
  start "" /min "%PYW%" "%~dp0cursor_server.py"
  timeout /t 3 /nobreak >nul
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