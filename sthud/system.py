"""Single instance, start with Windows, relaunch."""
import ctypes
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from . import config
from .config import ENTRY_SCRIPT, LOG_DIR
from .version import APP_NAME


# ── Single-instance guard ───────────────────────────────────────────────────

_MUTEX_NAME   = "ScreenTimeHUD_v3_SingleInstance" + (
    "_" + hashlib.md5(os.environ["STHUD_HOME"].encode("utf-8")).hexdigest()[:8] if os.environ.get("STHUD_HOME") else "")
_mutex_handle = None

RESTART_SIGNAL = LOG_DIR / "quit.signal"     # written by "--restart" to ask the running HUD to save + exit

def acquire_single_instance() -> bool:
    global _mutex_handle
    handle = ctypes.windll.kernel32.CreateMutexW(None, True, _MUTEX_NAME)
    if ctypes.windll.kernel32.GetLastError() == 183:   # ERROR_ALREADY_EXISTS
        ctypes.windll.kernel32.CloseHandle(handle)     # don't keep the old instance's mutex alive
        return False
    _mutex_handle = handle   # keep alive with the process
    return True

def request_restart(wait_s=15.0) -> bool:
    """Ask the running HUD to save and quit, then wait until we can take over. True = we may start."""
    try:
        RESTART_SIGNAL.write_text("quit", encoding="utf-8")
    except Exception:
        return False
    end = time.time() + wait_s
    while time.time() < end:
        time.sleep(0.25)
        if acquire_single_instance():
            try:
                RESTART_SIGNAL.unlink()
            except Exception:
                pass
            return True
    return False


# ── Start with Windows / relaunch ───────────────────────────────────────────
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_NAME = APP_NAME + ("_" + hashlib.md5(os.environ["STHUD_HOME"].encode("utf-8")).hexdigest()[:8]
                        if os.environ.get("STHUD_HOME") else "")


def _autostart_cmd():
    if config.FROZEN:
        return f'"{sys.executable}"'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pyw if pyw.exists() else sys.executable}" "{ENTRY_SCRIPT}"'


def autostart_value():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as k:
            return winreg.QueryValueEx(k, _RUN_NAME)[0]
    except Exception:
        return None


def autostart_target_missing(value):
    """True only when a program or script named by a startup entry no longer exists."""
    paths = re.findall(r'"([^"]+)"', value or "") or [str(value or "").strip()]
    return not all(os.path.exists(p) for p in paths)


def set_autostart(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, _RUN_NAME, 0, winreg.REG_SZ, _autostart_cmd())
        else:
            try:
                winreg.DeleteValue(k, _RUN_NAME)
            except FileNotFoundError:
                pass


def spawn_self(extra=("--restart",)):
    """Start a fresh copy of the app (detached).  The new copy takes over from this one via --restart."""
    env = dict(os.environ)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"        # a onefile exe must unpack itself again, not reuse our temp dir
    if config.FROZEN:
        cmd = [sys.executable, *extra]
    else:
        cmd = [sys.executable, str(ENTRY_SCRIPT), *extra]
    flags = 0x00000008 | 0x00000200 | 0x08000000      # DETACHED_PROCESS | NEW_PROCESS_GROUP | NO_WINDOW
    subprocess.Popen(cmd, env=env, close_fds=True, creationflags=flags, cwd=str(Path(sys.executable).resolve().parent))
