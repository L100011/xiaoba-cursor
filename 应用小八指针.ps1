# 应用「小八指针」到整个 Windows（含备份）
$ErrorActionPreference = 'Stop'
$DIR = "C:\Users\Administrator\Doubao\xiaoba-cursor\cursors"
$ROLES = [ordered]@{
  Arrow       = 'xiaoba_arrow.cur'
  Help        = 'xiaoba_help.cur'
  AppStarting = 'xiaoba_appstart.ani'
  Wait        = 'xiaoba_wait.ani'
  Crosshair   = 'xiaoba_cross.cur'
  IBeam       = 'xiaoba_ibeam.cur'
  NWPen       = 'xiaoba_pen.cur'
  No          = 'xiaoba_no.cur'
  SizeNS      = 'xiaoba_ns.cur'
  SizeWE      = 'xiaoba_we.cur'
  SizeNWSE    = 'xiaoba_nwse.cur'
  SizeNESW    = 'xiaoba_nesw.cur'
  SizeAll     = 'xiaoba_all.cur'
  UpArrow     = 'xiaoba_up.cur'
  Hand        = 'xiaoba_hand.cur'
  Pin         = 'xiaoba_pin.cur'
  Person      = 'xiaoba_person.cur'
}

$bakDir = 'C:\Users\Administrator\Doubao\xiaoba-cursor\backup'
New-Item -ItemType Directory -Force -Path $bakDir | Out-Null
$bak = Join-Path $bakDir ("cursors-backup-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + ".reg")
reg export "HKCU\Control Panel\Cursors" $bak /y | Out-Null

$key = 'HKCU:\Control Panel\Cursors'
foreach ($k in $ROLES.Keys) {
  $p = Join-Path $DIR $ROLES[$k]
  if (-not (Test-Path -LiteralPath $p)) { throw "缺少文件 $p" }
  Set-ItemProperty -Path $key -Name $k -Value $p
}
Set-ItemProperty -Path $key -Name '(default)' -Value '小八指针'

New-Item -Path "$key\Schemes" -Force | Out-Null
$scheme = ($ROLES.Keys | ForEach-Object { Join-Path $DIR $ROLES[$_] }) -join ','
Set-ItemProperty -Path "$key\Schemes" -Name '小八指针' -Value $scheme

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public class CurApply {
  [DllImport("user32.dll", SetLastError=true)]
  public static extern bool SystemParametersInfo(uint a, uint b, IntPtr c, uint d);
}
'@
[CurApply]::SystemParametersInfo(0x57, 0, [IntPtr]::Zero, 0) | Out-Null
Write-Output "已应用小八指针（备份：$bak）"