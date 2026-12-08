# 还原为系统默认指针（导入安装前的备份）
$bak = Get-ChildItem "C:\Users\Administrator\Doubao\xiaoba-cursor\backup\cursors-backup-*.reg" |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $bak) { Write-Output "找不到备份文件"; exit 1 }
reg import $bak.FullName
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class CurReset {
  [DllImport("user32.dll", SetLastError=true)]
  public static extern bool SystemParametersInfo(uint a, uint b, IntPtr c, uint d);
}
'@
[CurReset]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 0) | Out-Null
Write-Output "已从 $($bak.Name) 还原默认指针"