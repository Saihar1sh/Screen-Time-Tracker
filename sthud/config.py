"""Tracking policy and data folders.  Values changed at run time are read as config.NAME."""
import os
import shutil
import sys
from datetime import timedelta, timezone
from pathlib import Path

from .version import APP_NAME


# ── Policy & Timezone ───────────────────────────────────────────────────────
TARGET_SECONDS = 8 * 3600 + 30 * 60   # default 8 h 30 m (changeable in HUD Studio)
IST_START_HOUR = 9                 # no counting before 09:00 IST
IST_EOD_HOUR   = 18                # shutdown >= 18:00 resets next boot
IST            = timezone(timedelta(hours=5, minutes=30))
HEARTBEAT_S    = 30                            # crash-safe heartbeat cadence (seconds)
LOG_EXPORT_S   = 300                           # rebuild daily_log.* at least this often
MAX_EVENTS     = 600                           # cap of the per-day event trail

def _set_target(minutes):
    """Update the module-wide daily target (in minutes)."""
    global TARGET_SECONDS
    TARGET_SECONDS = max(1, min(int(minutes), 24 * 60)) * 60


# ── Packaging and data folders ──────────────────────────────────────────────
FROZEN      = bool(getattr(sys, "frozen", False))       # True inside the PyInstaller .exe

# the script that starts the app from source (data and "Start with Windows" are relative to it)
ENTRY_SCRIPT = Path(__file__).resolve().parent.parent / "screen_time_hud.py"


def _data_home():
    """Where settings and logs live: next to the script when run from source, %APPDATA%\\ScreenTimeHUD when packaged
    (so the .exe can be replaced by an update without touching your data).  Env STHUD_HOME overrides (tests / portable)."""
    env = os.environ.get("STHUD_HOME")
    if env:
        return Path(env)
    if FROZEN:
        return Path(os.environ.get("APPDATA") or Path.home()) / APP_NAME
    return ENTRY_SCRIPT.parent


SCRIPT_DIR = _data_home()                       # (name kept: it is the data folder)
SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR    = SCRIPT_DIR / "logs"


def _migrate_legacy_data():
    """First run of the packaged app: adopt the data of an older copy that sits next to the .exe (or one level up)."""
    try:
        if not FROZEN or os.environ.get("STHUD_HOME"):
            return
        if (SCRIPT_DIR / "prefs.json").exists() or (LOG_DIR / "session_data.json").exists():
            return
        exe_dir = Path(sys.executable).resolve().parent
        for cand in (exe_dir, exe_dir.parent):
            if (cand / "logs" / "session_data.json").exists():
                shutil.copytree(cand / "logs", LOG_DIR, dirs_exist_ok=True)
                if (cand / "prefs.json").exists():
                    shutil.copy2(cand / "prefs.json", SCRIPT_DIR / "prefs.json")
                return
    except Exception:
        pass


_migrate_legacy_data()
LOG_DIR.mkdir(parents=True, exist_ok=True)

PREFS_FILE = SCRIPT_DIR / "prefs.json"
DATA_FILE  = LOG_DIR / "session_data.json"
ERROR_LOG  = LOG_DIR / "error.log"
SFX_DIR    = SCRIPT_DIR / "sfx"
