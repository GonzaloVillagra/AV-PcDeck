# Restarts the AV PcDeck server started by the Windows task (needed after updating server code).
# Stopping the task alone leaves python.exe running (it outlives its hidden console), so stop it explicitly.
$ErrorActionPreference = 'Stop'
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`""
    exit
}
$root = Split-Path -Parent $PSScriptRoot
Stop-ScheduledTask -TaskName 'AVPcDeck' -ErrorAction SilentlyContinue
# Only this project's server: python running run.py from this folder
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -match 'run\.py' -and ($_.ExecutablePath -like "$root*" -or $_.CommandLine -like "*$root*" -or (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.ParentProcessId)").ExecutablePath -like "$root*") } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 1
Start-ScheduledTask -TaskName 'AVPcDeck'
