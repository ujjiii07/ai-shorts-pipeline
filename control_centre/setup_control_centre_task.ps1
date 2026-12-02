# Replaces Videos_Master_Automation with the Local Automation Control Centre startup task.
# Backup of the original task is preserved at: control_centre\backup\Videos_Master_Automation.xml

$OldTask = "Videos_Master_Automation"
$NewTask = "ControlCentre_Local_Automation"
$BatPath = "C:\Files\Python automation\Videos\control_centre\start_control_centre_headless.bat"

$Action = New-ScheduledTaskAction -Execute $BatPath
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Days 365)

Unregister-ScheduledTask -TaskName $OldTask -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName $NewTask -Confirm:$false -ErrorAction SilentlyContinue

Register-ScheduledTask -TaskName $NewTask -Action $Action -Trigger $Trigger -Settings $Settings -Description "Starts Local Automation Control Centre (127.0.0.1:8787) running the 16-slot Asia/Kolkata staggered scheduler for all 9 channels."
Write-Host "Replaced '$OldTask' with '$NewTask' (AtLogOn)."
