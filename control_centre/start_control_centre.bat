@echo off
cd /d "C:\Files\Python automation\Videos"
echo Starting Local Automation Control Centre on http://127.0.0.1:8787 ...
start "" "http://127.0.0.1:8787"
python control_centre\backend\main.py
