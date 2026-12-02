# Registers a daily Windows Task Scheduler job at 7:00 PM IST (19:00)
$TaskName = "AutoVideoDailyUpload_7PM"
$Action = New-ScheduledTaskAction -Execute "C:\Files\Python automation\Videos\scripts\automation\daily_auto_upload.bat"
$Trigger = New-ScheduledTaskTrigger -Daily -At "19:00"
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# Unregister if already exists
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Daily automated 1-video production and upload at 7:00 PM IST for WhatIf Verse and Draw The Concept."
Write-Host "Successfully registered Windows Task '$TaskName' to run every day at 19:00 IST!"
