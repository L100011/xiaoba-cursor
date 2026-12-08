# 把本地仓库推送到 GitHub（首次会弹浏览器授权）
# 用法：
#   .\推送到GitHub.ps1 -User 你的GitHub用户名
#   .\推送到GitHub.ps1 -User 你的用户名 -Repo 自定义仓库名
param(
    [Parameter(Mandatory = $true)][string]$User,
    [string]$Repo = "xiaoba-cursor",
    [switch]$Private
)

$ErrorActionPreference = "Stop"
$git = "C:\Users\Administrator\Doubao\tools\PortableGit\cmd\git.exe"
if (-not (Test-Path $git)) { $git = "git" }

Set-Location -LiteralPath $PSScriptRoot

$url = "https://github.com/$User/$Repo.git"
Write-Host "远程地址：$url" -ForegroundColor Cyan

$remotes = & $git remote
if ($remotes -contains "origin") { & $git remote remove origin }
& $git remote add origin $url

# 让 Git Credential Manager 接管登录（便携版自带）
& $git config --local credential.helper manager

Write-Host "开始推送。如果弹出浏览器，登录 GitHub 并点 Authorize 即可。" -ForegroundColor Yellow
& $git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n推送成功：$url" -ForegroundColor Green
    Write-Host "仓库设置页：https://github.com/$User/$Repo/settings"
    Write-Host "如果还是 Private，去 Settings 底部改成 Public 才算公开开源。"
} else {
    Write-Host "`n推送失败。常见原因：" -ForegroundColor Red
    Write-Host "1) 远程仓库还没建：先去 https://github.com/new 建一个空的 $Repo（不要勾 README）"
    Write-Host "2) 用户名或仓库名拼错"
    Write-Host "3) 授权窗口被关掉了，重新运行本脚本即可"
}