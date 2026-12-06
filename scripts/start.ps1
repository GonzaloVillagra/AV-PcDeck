# Starts the AV PcDeck server as Administrator (needed for CPU temperature, FPS and sending keys to elevated windows).
# Inicia el servidor AV PcDeck como Administrador (necesario para temperatura del CPU, FPS y teclas a ventanas elevadas).
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Start-Process powershell.exe -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -NoExit -File `"$PSCommandPath`""
    exit
}

Set-Location $root
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    python scripts\setup.py venv
}

$port = 8080
if (Test-Path 'config\settings.json') {
    $saved = Get-Content 'config\settings.json' -Raw | ConvertFrom-Json
    if ($saved.port) { $port = $saved.port }
}
Write-Host "AV PcDeck: http://localhost:$port" -ForegroundColor Cyan
& $py run.py
