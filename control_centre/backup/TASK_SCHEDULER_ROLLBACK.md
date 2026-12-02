# Windows Task Scheduler Backup & Rollback Guide

- **Backup created:** `control_centre/backup/Videos_Master_Automation.xml`
- **Status:** Existing `Videos_Master_Automation` task was **NOT modified or deleted**.

## Independent Launcher Verification
Run the Control Centre directly without touching Task Scheduler:
```cmd
control_centre\start_control_centre.bat
```
Then open `http://127.0.0.1:8787` in your browser.

## Rollback Procedure (If You Later Switch Tasks)
To restore the exact original `Videos_Master_Automation` task at any time:
```powershell
Register-ScheduledTask -Xml (Get-Content "C:\Files\Python automation\Videos\control_centre\backup\Videos_Master_Automation.xml" -Raw) -TaskName "Videos_Master_Automation" -Force
```
