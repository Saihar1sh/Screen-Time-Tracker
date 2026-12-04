"""Small custom Tk widgets."""
import tkinter as tk


class SlimSlider(tk.Canvas):
    """Small custom-drawn slider: rounded track, accent fill and a round knob."""

    def __init__(self, parent, lo, hi, res, value, command, bg, track, fill, knob="#ffffff", height=20):
        super().__init__(parent, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self._lo, self._hi, self._res, self._cmd = lo, hi, res, command
        self._track, self._fill, self._knob, self._bgc = track, fill, knob, bg
        self._value = max(lo, min(hi, value))
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Button-1>", self._on_mouse)
        self.bind("<B1-Motion>", self._on_mouse)

    def set(self, value):
        """Move the knob without firing the command."""
        self._value = max(self._lo, min(self._hi, value))
        self._draw()

    def _on_mouse(self, e):
        pad = 10
        t = (e.x - pad) / max(1, self.winfo_width() - 2 * pad)
        t = max(0.0, min(1.0, t))
        v = self._lo + t * (self._hi - self._lo)
        v = round(round((v - self._lo) / self._res) * self._res + self._lo, 4)
        self._value = max(self._lo, min(self._hi, v))
        self._draw()
        self._cmd(self._value)
        return "break"

    def _draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 24:
            return
        pad, y = 10, h / 2
        x = pad + (self._value - self._lo) / max(1e-9, self._hi - self._lo) * (w - 2 * pad)
        self.create_line(pad, y, w - pad, y, width=5, fill=self._track, capstyle="round")
        if x > pad + 1:
            self.create_line(pad, y, x, y, width=5, fill=self._fill, capstyle="round")
        self.create_oval(x - 8, y - 8, x + 8, y + 8, fill=self._fill, outline="")
        self.create_oval(x - 5, y - 5, x + 5, y + 5, fill=self._knob, outline="")
