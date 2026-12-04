"""Dragging, wheel and clicks."""
import random

from ..fx import CHEERS
from ..settings import MARGIN, SNAP_PX
from ..storage import save_prefs
from ..win32 import clamp_to_desktop, monitor_for_point


class InteractionMixin:
    # ── Dragging, wheel & middle-click ──────────────────────────────────────

    def _drag_start(self, e):
        self._shake_home = None
        self._drag_offset = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())
        self._drag_origin = (e.x_root, e.y_root)
        self._dragged = False
        return "break"

    def _drag_move(self, e):
        ox, oy = getattr(self, "_drag_origin", (e.x_root, e.y_root))
        if not self._dragged and abs(e.x_root - ox) + abs(e.y_root - oy) < 4:
            return "break"
        self._dragged = True
        x = e.x_root - self._drag_offset[0]
        y = e.y_root - self._drag_offset[1]
        w, h = self.root.winfo_width(), self.root.winfo_height()
        mons = self._monitors()
        m = monitor_for_point(mons, x + w / 2, y + h / 2)      # snap to the screen the HUD is mostly on
        l, t, r, b = m["l"], m["t"], m["r"], m["b"]
        if abs(x - (l + MARGIN)) < SNAP_PX:       x = l + MARGIN
        if abs(x - (r - w - MARGIN)) < SNAP_PX:   x = r - w - MARGIN
        if abs(y - (t + MARGIN)) < SNAP_PX:       y = t + MARGIN
        if abs(y - (b - h - MARGIN)) < SNAP_PX:   y = b - h - MARGIN
        x, y = clamp_to_desktop(mons, x, y, w, h)               # free movement across ALL monitors
        self.root.geometry(f"+{x}+{y}")
        return "break"

    def _drag_end(self, e):
        if self._dragged:                         # a plain click no longer overwrites the preset corner
            self.prefs["position"] = "custom"
            self.prefs["custom_x"] = self.root.winfo_x()
            self.prefs["custom_y"] = self.root.winfo_y()
            try:                                  # remember which screen it landed on
                self.prefs["monitor"] = self._monitor_index_at(self.root.winfo_x() + self.root.winfo_width() / 2,
                                                               self.root.winfo_y() + self.root.winfo_height() / 2)
            except Exception:
                pass
            save_prefs(self.prefs)
        elif e is not None:                       # plain click → ripple at the cursor
            try:
                c = self.style_canvas
                self.fx_ripple(e.x_root - c.winfo_rootx(), e.y_root - c.winfo_rooty())
                self._snd("ripple")
            except Exception:
                pass
        self._dragged = False
        return "break"

    def _on_double(self, e):
        c = self.style_canvas
        self.fx_ripple(e.x_root - c.winfo_rootx(), e.y_root - c.winfo_rooty())
        self._mini_burst()
        self.toast(random.choice(CHEERS), None, 2.0, sfx="notify")
        return "break"

    def _on_wheel(self, e):
        if e.state & 0x0004:                      # Ctrl + wheel = cycle clock styles
            self.next_clock_style(1 if e.delta < 0 else -1)
            return "break"
        step = 0.05 if e.delta > 0 else -0.05
        self.set_scale(max(0.6, min(2.0, self.prefs["scale"] + step)))
        return "break"

    def _on_middle_click(self, e):
        self.next_clock_style()
        return "break"
