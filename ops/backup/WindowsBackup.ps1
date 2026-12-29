# Windows PowerShell 5.1+. Default is a local preflight only.
[CmdletBinding(SupportsShouldProcess)]
param(
  [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9.-]*$')][string]$Distro,
  [Parameter(Mandatory)][ValidatePattern('^[a-z_][a-z0-9_-]*$')][string]$LinuxUser,
  [ValidateSet('Check','Register')][string]$Mode = 'Check'
)
$ErrorActionPreference = 'Stop'
$wsl = Join-Path $env:SystemRoot 'System32\wsl.exe'
$arguments = @('--distribution', $Distro, '--user', $LinuxUser, '--exec',
               '/bin/bash', "/home/$LinuxUser/.local/lib/sakura-backup/windows-wsl.sh")
& $wsl @arguments --check
if ($LASTEXITCODE -ne 0) { throw 'WSL preflight failed. No task registered.' }
if ($Mode -eq 'Check') { return }
$name = 'SAKURA-ONE-beta-encrypted'
if (Get-ScheduledTask -TaskPath "\" -ErrorAction Stop | Where-Object TaskName -eq $name) { throw "Existing task preserved." }
if ($PSCmdlet.ShouldProcess($name,'Register daily backup at 04:00 local time')) {
  $who = [Security.Principal.WindowsIdentity]::GetCurrent().Name
  $principal = New-ScheduledTaskPrincipal -UserId $who -LogonType Interactive -RunLevel Limited
  $action = New-ScheduledTaskAction -Execute $wsl -Argument (($arguments -join ' ') + ' --run')
  $trigger = New-ScheduledTaskTrigger -Daily -At '04:00'
  $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 50)
  Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal
}
