' 静默启动：不弹任何窗口、不打开网页，直接把小八指针装进系统
Option Explicit
Dim sh, fso, base, cmd
Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)

cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & base & "\restart_server.ps1"""
sh.Run cmd, 0, True