"""The finale window and the frame pipeline."""
import time
import tkinter as tk
import traceback

from .. import config
from ..clocks.registry import clock_finale
from .registry import finale_spec
from ..storage import log_error
from ..util import hm_label


FINALE_SECONDS = 11.0


def _bez(p0, p1, p2, u):
    return ((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0],
            (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1])


class FinaleEngine:
    # ── window handling ─────────────────────────────────────────────────────
    _finale = None

    _finale_pending = False

    def _finale_sound(self, shown):
        return finale_spec(self.finale_scene()).sound if shown else "win"

    def _play_pending_finale(self):
        """The target was met while the PC was locked: show the scene once someone is back."""
        if not self._finale_pending or self._locked or self._asleep:
            return
        self._finale_pending = False
        if self.prefs.get("celebrate", True):
            self._snd(self._finale_sound(self.play_finale()))

    def finale_scene(self, style=None):
        return clock_finale(style or self.prefs.get("clock_style", "digital"))

    def play_finale(self, style=None, test=False):
        """Open the large themed celebration for a clock style (default: the selected one)."""
        if not self.prefs.get("finale", True):
            return False
        if not test:
            if self._overlay_hidden:                     # the tray notification covers this case
                return False
            if self._locked or self._asleep:             # nobody would see it: play it on unlock
                self._finale_pending = True
                return False
        self.close_finale()
        try:
            scene = self.finale_scene(style)
            m = self._hud_monitor()
            W = int(max(420, min(820, (m["r"] - m["l"]) * 0.52)))
            H = int(W * 0.58)
            x = m["l"] + (m["r"] - m["l"] - W) // 2
            y = m["t"] + max(0, (m["b"] - m["t"] - H) // 2 - 20)
            win = tk.Toplevel(self.root)
            win.withdraw()
            win.overrideredirect(True)
            win.geometry(f"{W}x{H}+{x}+{y}")
            cv = tk.Canvas(win, width=W, height=H, bd=0, highlightthickness=0, bg="#000000", cursor="hand2")
            cv.pack(fill="both", expand=True)
            cv.bind("<Button-1>", lambda e: self.close_finale())
            win.bind("<Escape>", lambda e: self.close_finale())
            self._hide_from_taskbar(win)
            win.attributes("-topmost", True)
            win.attributes("-alpha", 0.0)
            win.deiconify()
            self._hide_from_taskbar(win)
            self._finale = {"win": win, "cv": cv, "scene": scene, "t0": time.time(), "W": W, "H": H,
                            "info": self._finale_info(scene), "job": None}
            self._finale_tick()
            return True
        except Exception:
            log_error("play_finale:\n" + traceback.format_exc())
            self.close_finale()
            return False

    def close_finale(self):
        f, self._finale = self._finale, None
        if not f:
            return
        try:
            if f.get("job"):
                self.root.after_cancel(f["job"])
            f["win"].destroy()
        except Exception:
            pass

    def _finale_tick(self):
        f = self._finale
        if not f:
            return
        t = time.time() - f["t0"]
        if t >= FINALE_SECONDS or not self._running:
            self.close_finale()
            return
        try:
            f["win"].attributes("-alpha", max(0.0, min(1.0, t / 0.45, (FINALE_SECONDS - t) / 0.7)))
            self.draw_finale(f["cv"], f["W"], f["H"], t, f["scene"], f["info"])
        except Exception:
            log_error(f"finale_{f['scene']}:\n" + traceback.format_exc())
            self.close_finale()
            return
        f["job"] = self.root.after(40, self._finale_tick)

    def _finale_info(self, scene):
        """Facts a scene may show.  A scene adds its own with a ``_fin_<key>_info(info)`` method."""
        info = {"worked": hm_label(int(max(self._elapsed(), config.TARGET_SECONDS) // 60)), "place": "", "team": None,
                "jersey": "#f97316", "title": None, "sub": None}
        try:
            extra = getattr(self, f"_fin_{scene}_info", None)
            if extra:
                extra(info)
        except Exception:
            log_error("finale_info:\n" + traceback.format_exc())
        return info

    def draw_finale(self, c, W, H, t, scene, info):
        """Draw one frame (t = seconds since the start).  Used by the window and by tests."""
        c.delete("all")
        P = dict(self._palette(self._state()))
        P["running"] = True                               # the finale is always in full colour
        u = H / 420.0
        spec = finale_spec(scene)
        getattr(self, "_fin_" + spec.key)(c, W, H, u, t, P, info)
        title, sub, appear = info.get("title") or spec.title, info.get("sub") or spec.subtitle, spec.appear
        if t >= appear:
            k = min(1.0, (t - appear) / 0.35)
            pop = 1.0 + 0.35 * (1 - k)
            px = self._fit_exact(title, W * 0.90, 46 * u * pop)
            self._fin_text(c, W / 2, 46 * u, title, px, "#ffe45c")
            self._fin_text(c, W / 2, 46 * u + px * 0.95, f"{sub}   ·   {info['worked']} logged",
                           self._fit_exact(f"{sub}   ·   {info['worked']} logged", W * 0.9, 17 * u), "#ffffff")
        c.create_text(W - 8, H - 8, text="click to close", anchor="se", fill="#c9c9d6", font=("Segoe UI", -max(10, int(11 * u))))
