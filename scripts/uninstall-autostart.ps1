# Removes the AV PcDeck startup task and stops the server it started.
$ErrorActionPreference = 'Stop'
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Start-Process powershell -Verb RunAs -Wait -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`""
    exit
}
if (Get-ScheduledTask -TaskName 'AVPcDeck' -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName 'AVPcDeck' -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName 'AVPcDeck' -Confirm:$false
    Write-Host 'Tarea AV PcDeck eliminada.'
} else {
    Write-Host 'No habia tarea AV PcDeck.'
}
# The firewall rule for WiFi stays; to remove it too:
#   Remove-NetFirewallRule -DisplayName 'AV PcDeck (WiFi)'
