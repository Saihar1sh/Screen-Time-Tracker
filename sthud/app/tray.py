"""System tray."""
import queue
import tkinter as tk
import traceback

from .. import version
from ..optional import HAS_TRAY, Image, ImageDraw, pystray
from ..storage import day_type, log_error, today_key
from ..version import APP_AUTHOR


class TrayMixin:
    # ── Optional System Tray ────────────────────────────────────────────────

    # Tray callbacks run on pystray's own thread.  Touching Tk from there is unreliable, so they only
    # queue a function; the Tk thread picks it up every ~120 ms (see _drain_tray).
    def _tray_post(self, fn):
        self._tray_q.put(fn)

    def _drain_tray(self):
        try:
            while True:
                fn = self._tray_q.get_nowait()
                try:
                    fn()
                except Exception:
                    log_error("tray action:\n" + traceback.format_exc())
        except queue.Empty:
            pass
        except Exception:
            log_error("drain_tray:\n" + traceback.format_exc())
        if self._running:
            self.root.after(120, self._drain_tray)

    def _tray_mark(self, t):
        return lambda icon, item: self._tray_post(lambda: self._mark_day(today_key(), t))

    def _tray_checked(self, t):
        return lambda item: day_type(today_key()) == t

    def _tray_refresh(self):
        try:
            if self.tray is not None:
                self.tray.update_menu()
        except Exception:
            pass

    def _tray_notify(self, title, msg):
        try:
            if self.tray is not None:
                self.tray.notify(msg, title)
        except Exception:
            pass

    def toggle_overlay(self, show=None):
        """Hide the HUD window (the timer keeps counting) or bring it back.  Used by the tray menu."""
        show = self._overlay_hidden if show is None else show
        if show:
            self._overlay_hidden = False
            try:
                self.root.deiconify()
                self._hide_from_taskbar(self.root)
                self.root.attributes("-topmost", True)
                self.root.lift()
                self.apply_geometry()                       # re-place, re-clip and redraw
            except tk.TclError:
                pass
        else:
            if self.tray is None:                           # no tray icon = no way back, so never hide
                self.toast("Hiding needs the tray icon (pystray)", "#ff9d00", 2.4, sfx="warn")
                return
            self._close_popup()
            self._overlay_hidden = True
            try:
                self.root.withdraw()
            except tk.TclError:
                pass
        self._tray_refresh()

    def _open_settings(self):
        if self._overlay_hidden:
            self.toggle_overlay(True)
        if self.popup is None:
            self._show_popup()

    def _tray_loop(self):
        if not HAS_TRAY:
            return
        try:
            img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.ellipse([4, 4, 60, 60], fill="#0b1120", outline="#00e5ff", width=4)
            d.line([32, 32, 32, 13], fill="#ffffff", width=4)
            d.line([32, 32, 47, 39], fill="#ff2a85", width=4)
            post = self._tray_post
            self.tray = pystray.Icon(
                "ScreenTimeHUD", img, "Screen Time HUD",
                pystray.Menu(
                    pystray.MenuItem(lambda item: "Show Overlay" if self._overlay_hidden else "Hide Overlay",
                                     lambda i, it: post(self.toggle_overlay), default=True),
                    pystray.MenuItem("Bring to Front", lambda i, it: post(self._bring_to_front),
                                     visible=lambda item: not self._overlay_hidden),
                    pystray.MenuItem("Open Settings…", lambda i, it: post(self._open_settings)),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem(lambda item: f"Install update v{self._pending_version()} and restart",
                                     lambda i, it: post(self.install_update),
                                     visible=lambda item: bool(self.updater.pending())),
                    pystray.MenuItem("Check for Updates", lambda i, it: post(lambda: self.check_updates(True))),
                    pystray.MenuItem("Pause / Resume", lambda i, it: post(self._toggle_pause)),
                    pystray.MenuItem("Mark Today", pystray.Menu(
                        pystray.MenuItem("Working day", self._tray_mark(None),      checked=self._tray_checked(None),      radio=True),
                        pystray.MenuItem("Leave",       self._tray_mark("leave"),   checked=self._tray_checked("leave"),   radio=True),
                        pystray.MenuItem("Holiday",     self._tray_mark("holiday"), checked=self._tray_checked("holiday"), radio=True),
                        pystray.MenuItem("Weekend",     self._tray_mark("weekend"), checked=self._tray_checked("weekend"), radio=True),
                    )),
                    pystray.MenuItem("Next Clock Style", lambda i, it: post(self.next_clock_style)),
                    pystray.MenuItem("Surprise Me", lambda i, it: post(self.surprise_me)),
                    pystray.MenuItem("Toggle Sound", lambda i, it: post(lambda: self._pref("sfx", not self.prefs.get("sfx", True), tab=True))),
                    pystray.MenuItem("Window Hopper (open / close)", lambda i, it: post(self.toggle_hopper)),
                    pystray.MenuItem("Test Celebration", lambda i, it: post(lambda: self._celebrate(test=True))),
                    pystray.MenuItem("Reset Today",    lambda i, it: post(self._reset_today)),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem(f"Version {version.APP_VERSION}  ·  {APP_AUTHOR}", lambda i, it: None, enabled=False),
                    pystray.MenuItem("Quit",           lambda i, it: post(self._quit)),
                )
            )
            self.tray.run()
        except Exception as e:
            log_error(f"tray error: {e}")
