$EngineDir = Split-Path -Parent $PSScriptRoot
$PythonExe = (Get-Command python).Source
$ScriptPath = Join-Path $EngineDir "scripts\run_daily.py"

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "`"$ScriptPath`"" -WorkingDirectory $EngineDir
$Trigger = New-ScheduledTaskTrigger -Daily -At 8:00AM
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName "PredwitDailyVideoEngine" -Action $Action -Trigger $Trigger -Settings $Settings -Force
Write-Host "Registered Windows Scheduled Task 'PredwitDailyVideoEngine' (daily at 08:00, StartWhenAvailable enabled)."
