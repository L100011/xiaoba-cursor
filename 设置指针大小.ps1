# 修改 Windows 鼠标指针大小（32~256），改完立即生效
param([ValidateRange(32, 256)][int]$Size = 64)

$key = 'HKCU:\Control Panel\Cursors'
Set-ItemProperty -Path $key -Name 'CursorBaseSize' -Value $Size -Type DWord

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class CurSize {
  [DllImport("user32.dll", SetLastError=true)]
  public static extern bool SystemParametersInfo(uint a, uint b, IntPtr c, uint d);
}
'@
[CurSize]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 0) | Out-Null

# 通知无障碍设置同步（部分版本需要）
$r = [CurSize]::SystemParametersInfo(0x2029, $Size, [IntPtr]::Zero, 3)
Write-Output "指针大小已设为 $Size px（SystemParametersInfo=$([CurSize]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 0))）"