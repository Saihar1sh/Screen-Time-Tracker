"""Windows session and power events."""
import threading
import traceback

from .storage import log_error


# ── Windows session / power watcher ─────────────────────────────────────────

class SessionWatcher(threading.Thread):
    """Invisible Win32 window that receives lock/unlock/sleep/wake/shutdown."""

    def __init__(self, on_lock, on_unlock, on_sleep, on_wake, on_shutdown):
        super().__init__(daemon=True)
        self.on_lock     = on_lock
        self.on_unlock   = on_unlock
        self.on_sleep    = on_sleep
        self.on_wake     = on_wake
        self.on_shutdown = on_shutdown

    def run(self):
        try:
            import win32gui, win32ts
        except ImportError:
            log_error("pywin32 missing — lock/sleep detection disabled.")
            return

        slf = self
        WM_WTS = 0x02B1   # WM_WTSSESSION_CHANGE
        WM_PWR = 0x0218   # WM_POWERBROADCAST

        def proc(hwnd, msg, wp, lp):
            try:
                if msg == WM_WTS:
                    if wp == 0x7:          # SESSION_LOCK  (Win+L)
                        slf.on_lock("lock")
                    elif wp == 0x6:        # SESSION_LOGOFF
                        slf.on_lock("logoff")
                    elif wp == 0x8:        # UNLOCK
                        slf.on_unlock()
                elif msg == WM_PWR:
                    if wp == 0x4:          # PBT_APMSUSPEND
                        slf.on_sleep()
                    elif wp in (0x7, 0x12):  # RESUMESUSPEND / RESUMEAUTOMATIC
                        slf.on_wake()
                elif msg == 0x0011:        # WM_QUERYENDSESSION: just a question, another app may veto it
                    return True
                elif msg == 0x0016:        # WM_ENDSESSION
                    if wp != 0:            # the session really is ending
                        slf.on_shutdown("logoff" if (lp & 0x80000000) else "shutdown")
                    return 0
            except Exception:
                log_error("watcher proc:\n" + traceback.format_exc())
            return win32gui.DefWindowProc(hwnd, msg, wp, lp)

        try:
            wc = win32gui.WNDCLASS()
            wc.lpszClassName = "ScreenTimeHUDv3Watcher"
            wc.lpfnWndProc   = proc
            try:
                win32gui.RegisterClass(wc)
            except Exception:
                pass
            hwnd = win32gui.CreateWindow(
                "ScreenTimeHUDv3Watcher", "", 0,
                0, 0, 0, 0, 0, 0, None, None)
            win32ts.WTSRegisterSessionNotification(
                hwnd, win32ts.NOTIFY_FOR_THIS_SESSION)
            win32gui.PumpMessages()
        except Exception:
            log_error("SessionWatcher:\n" + traceback.format_exc())
