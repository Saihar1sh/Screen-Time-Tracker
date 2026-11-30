@echo off
REM Run Screen Time HUD straight from the Python source (developers).  End users: use ScreenTimeHUD.exe from the Releases page.
cd /d "%~dp0"
python -m pip install -q -r requirements.txt
start "" pythonw screen_time_hud.py --restart
