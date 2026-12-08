# 重启小八指针联动服务（每次启动都重新读一遍 .py，避免用旧代码）
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

# 找 pythonw
$pyw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $pyw) {
    foreach ($p in @('D:\pythonw.exe', 'C:\Python313\pythonw.exe', 'C:\Python312\pythonw.exe')) {
        if (Test-Path -LiteralPath $p) { $pyw = $p; break }
    }
}
if (-not $pyw) { Write-Host '没找到 pythonw.exe'; exit 1 }

# 只杀掉跑 cursor_server.py 的那个 pythonw，不动别的
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like '*cursor_server.py*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

Start-Sleep -Milliseconds 600
Start-Process -FilePath $pyw -ArgumentList 'cursor_server.py' -WorkingDirectory $here
Start-Sleep -Seconds 3

# 等服务起来，确认版本
try {
    $r = Invoke-RestMethod -Uri 'http://127.0.0.1:8791/ping' -TimeoutSec 10
    Write-Host ("服务已就绪：{0}px / {1}x" -f $r.size, $r.speed)
} catch {
    Write-Host '服务没起来，检查 D:\pythonw.exe 与 8791 端口'
}