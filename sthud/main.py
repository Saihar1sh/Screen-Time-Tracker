"""Entry point."""
from tkinter import messagebox
import os
import sys
import traceback

from . import config
from . import version
from .app.hud import ScreenTimeHUD
from .storage import log_error
from .system import RESTART_SIGNAL, acquire_single_instance, request_restart
from .updater import Updater, upd_log


def main():
    if "--hopper" in sys.argv:           # the Window Hopper game runs as its own process
        from .hopper.game import run
        run()
        return
    if "--version" in sys.argv:
        try:
            sys.stdout.write(version.APP_VERSION + "\n")
        except Exception:
            pass
        sys.exit(0)
    if not acquire_single_instance():
        # Already running. With --restart (used by run_screen_time_hud.bat) ask it to save
        # and quit, then take over; otherwise exit silently (no extra window).
        if "--restart" not in sys.argv or not request_restart():
            sys.exit(0)
    try:
        RESTART_SIGNAL.unlink()          # never inherit a stale signal
    except Exception:
        pass
    upd_log(f"start v{version.APP_VERSION} frozen={config.FROZEN}")
    if config.FROZEN and Updater(lambda k: None).startup_apply():
        os._exit(0)                      # a downloaded update was installed and started - this copy is done

    try:
        ScreenTimeHUD().run()
    except Exception:
        log_error("Startup:\n" + traceback.format_exc())
        try:
            messagebox.showerror("Screen Time HUD — startup failed",
                                  traceback.format_exc()[-1000:])
        except Exception:
            pass
