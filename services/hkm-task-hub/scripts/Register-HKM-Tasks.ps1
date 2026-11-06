<# User-context Scheduled Tasks, no administrator elevation, no new external sync.
- capture imports source IDs, exports CLOUD_SAFE only, runs independent read-only review;
- backup encrypts PostgreSQL snapshot and restores it in a scratch database.
No agent LLM run is triggered by these scheduled jobs.
#>
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$base=Split-Path $PSScriptRoot -Parent
$current=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal=New-ScheduledTaskPrincipal -UserId $current -LogonType Interactive -RunLevel Limited
$settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
function Add-HkmTask($name,$script,$trigger,$description) {
    $existing=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if($existing){
        Write-Output ("EXISTS_NO_OVERWRITE="+$name)
        return
    }
    if(-not (Test-Path $script)){throw "Missing scheduled script $script"}
    $arg='-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "'+$script+'"'
    $action=New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arg -WorkingDirectory $base
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description $description | Out-Null
    Write-Output ("REGISTERED="+$name)
}
$captureScript=Join-Path $PSScriptRoot 'Invoke-HKM-Capture.ps1'
$backupScript=Join-Path $PSScriptRoot 'Invoke-HKM-Backup.ps1'
$captureTrigger=New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 30) -RepetitionDuration (New-TimeSpan -Days 365)
$backupTrigger=New-ScheduledTaskTrigger -Daily -At '03:30'
Add-HkmTask 'HKM-TaskHub-Capture' $captureScript $captureTrigger '30min local-only idempotent capture, safe mirror, independent read-only QA'
Add-HkmTask 'HKM-TaskHub-EncryptedBackup' $backupScript $backupTrigger 'Daily encrypted PostgreSQL backup with real isolated restore verification'
Get-ScheduledTask -TaskName 'HKM-TaskHub-*' | Select-Object TaskName,State,TaskPath | Format-Table -AutoSize
