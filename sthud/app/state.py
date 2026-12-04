"""Visual state and palette."""
import math
import random
import time

from .. import config
from ..fx import CHEERS
from ..storage import DAY_TYPES, day_type, ist_now, today_key
from ..themes import PAUSED_FG, TARGET_MET_FG, TARGET_MET_FG2, THEMES, WAIT_TEXT
from ..util import fmt_secs, hsv_hex, lerp_color


class StateMixin:
    # ── Visual state & palette ──────────────────────────────────────────────

    def _snd(self, name):
        try:
            self.snd.play(name)
        except Exception:
            pass

    def _target(self):
        return config.TARGET_SECONDS

    def _welcome(self):
        self._snd("boot")
        self.fx_transition()
        if self._active():
            self.toast(random.choice(CHEERS), None, 2.0, sfx=None)

    def _state(self):
        """Snapshot of everything the draw functions need for this instant."""
        active  = self._active()
        off     = day_type(today_key())          # leave / holiday / weekend / None
        waiting = (off is not None or ist_now().hour < config.IST_START_HOUR) and not active
        el      = self._elapsed()
        met     = (not waiting) and off is None and el >= config.TARGET_SECONDS
        over    = False
        if waiting:
            shown = 0.0
        elif self.prefs.get("display_mode") == "remaining":
            if met:
                shown, over = el - config.TARGET_SECONDS, True
            else:
                shown = config.TARGET_SECONDS - el
        else:
            shown = el
        shown = max(0.0, shown)
        fmt   = self.prefs.get("time_format", "hms")
        si    = int(shown)
        return {
            "now": time.time(), "active": active, "waiting": waiting, "off": off,
            "el": el, "met": met, "over": over, "shown": shown,
            "pct": 0.0 if waiting else min(el / config.TARGET_SECONDS, 1.0),
            "text":  (DAY_TYPES[off][0].upper() if off else WAIT_TEXT) if waiting else fmt_secs(shown, fmt, plus=over),
            "clock": fmt_secs(shown, "hm" if fmt == "hm" else "hms"),
            "h": si // 3600, "m": (si % 3600) // 60, "s": si % 60,
        }

    def _palette(self, S):
        """Resolve every colour for this frame (theme + custom + rainbow + state)."""
        p = self.prefs
        t = THEMES.get(p.get("theme", "green"), THEMES["green"])
        bg     = p.get("custom_bg")     or t["bg"]
        border = p.get("custom_border") or t["border"]
        fg     = p.get("custom_fg")     or t["fg"]
        fg2    = p.get("custom_accent") or t["fg2"]
        accent = p.get("custom_accent") or t["accent"]
        bar    = p.get("slider_color")  or t["slider_color"]
        track  = lerp_color(bg, fg, 0.14) if p.get("custom_bg") else t["bar_track"]

        if p.get("rainbow"):
            hue    = (S["now"] * float(p.get("rainbow_speed", 0.08))) % 1.0
            fg     = hsv_hex(hue, 0.80, 1.0)
            fg2    = hsv_hex(hue + 0.20, 0.85, 1.0)
            accent = hsv_hex(hue + 0.08, 0.90, 1.0)
            bar    = hsv_hex(hue + 0.50, 0.80, 1.0)

        running = S["active"] and not S["waiting"]
        if S.get("off") and S["waiting"]:
            fg = fg2 = bar = DAY_TYPES[S["off"]][2]      # day off: tint with its colour
        elif not running:
            fg = fg2 = bar = PAUSED_FG
        elif S["met"]:
            fg, fg2, bar = TARGET_MET_FG, TARGET_MET_FG2, TARGET_MET_FG
        return {
            "fg": fg, "fg2": fg2, "bar": bar, "bar2": fg2, "accent": accent,
            "bg": bg, "border": border, "track": track,
            "card": lerp_color(bg, fg, 0.12), "dim": lerp_color(bg, fg, 0.22),
            "ghost": lerp_color(bg, fg, 0.09), "muted": "#64748b",
            "white": "#ffffff", "running": running,
            "glowing": running and bool(p.get("glow", True)),
        }

    def _border_color(self, P, S):
        b, now = P["border"], S["now"]
        if now < self._flash_until:
            return lerp_color(b, TARGET_MET_FG, 0.40 + 0.60 * (0.5 + 0.5 * math.sin(now * 14)))
        if self.prefs.get("rainbow"):
            return lerp_color(b, P["accent"], 0.55)
        if self.prefs.get("border_pulse", True) and P["running"]:
            return lerp_color(b, P["fg"], 0.10 + 0.40 * (0.5 + 0.5 * math.sin(now * 1.6)))
        return b
