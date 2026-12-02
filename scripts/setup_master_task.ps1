# Registers ONE single Windows Task Scheduler job ("Videos_Master_Automation")
# Stopping or disabling this single task stops all video automations.
# Individual channels can also be stopped/resumed anytime in automation_control.json.

$TaskName = "Videos_Master_Automation"
$BatPath = "C:\Files\Python automation\Videos\scripts\run_master_automation.bat"

$Action = New-ScheduledTaskAction -Execute $BatPath
$TriggerMorning = New-ScheduledTaskTrigger -Daily -At "10:00"
$TriggerEvening = New-ScheduledTaskTrigger -Daily -At "19:00"
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# Remove old split task & existing master task so only 1 task exists
Unregister-ScheduledTask -TaskName "AutoVideoDailyUpload_7PM" -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger @($TriggerMorning, $TriggerEvening) -Settings $Settings -Description "Single 100% local master video automation (Qwen3.5:9B + Kokoro/EdgeTTS + Remotion/SDXL) with per-subtask stop switches in automation_control.json."
Write-Host "Registered single master task '$TaskName' (10:00 AM & 7:00 PM IST daily)."
