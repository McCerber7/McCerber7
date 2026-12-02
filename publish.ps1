# Publishes this folder as the McCerber7/McCerber7 profile repository.
# Run:  powershell -ExecutionPolicy Bypass -File .\publish.ps1

$ErrorActionPreference = "Stop"

$git = "C:\Program Files\Git\cmd\git.exe"
$gh  = "C:\Program Files\GitHub CLI\gh.exe"

# gh shells out to git, so make sure it is discoverable even when not on PATH
$env:PATH = "C:\Program Files\Git\cmd;" + $env:PATH

Set-Location $PSScriptRoot

Write-Host "==> Checking GitHub CLI auth..." -ForegroundColor Cyan
$probe = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $gh auth status *> $null
$authOk = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $probe

if (-not $authOk) {
    Write-Host ""
    Write-Host "GitHub CLI is not authenticated (token expired)." -ForegroundColor Yellow
    Write-Host "Run this first:" -ForegroundColor Yellow
    Write-Host "    & `"$gh`" auth login -h github.com" -ForegroundColor White
    Write-Host ""
    Write-Host "Then re-run this script." -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path ".git")) {
    & $git init -b main | Out-Null
    Write-Host "==> git repository initialized" -ForegroundColor Cyan
}

& $git add .

$pending = & $git status --porcelain
if ($pending) {
    & $git -c user.name="McCerber7" -c user.email="68659357+McCerber7@users.noreply.github.com" `
        commit -m "init: terminal-style GitHub profile" | Out-Null
    Write-Host "==> commit created" -ForegroundColor Cyan
}

$repoExists = $false
$probe = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $gh repo view McCerber7/McCerber7 *> $null
$repoExists = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $probe

$remotes = & $git remote
if (-not $repoExists) {
    Write-Host "==> creating public repo McCerber7/McCerber7..." -ForegroundColor Cyan
    & $gh repo create McCerber7/McCerber7 --public --source=. --remote=origin --push
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Repo creation/push failed (exit $LASTEXITCODE)." -ForegroundColor Red
        exit 1
    }
} else {
    if ($remotes -notcontains "origin") {
        & $git remote add origin "https://github.com/McCerber7/McCerber7.git"
    }
    Write-Host "==> pushing to existing repo..." -ForegroundColor Cyan
    & $git push -u origin main
}

Write-Host ""
Write-Host "Done. Open: https://github.com/McCerber7" -ForegroundColor Green
