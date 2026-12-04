"""Tray-only window style and always-on-top."""
import ctypes
import sys


class WindowsMixin:
    def _hide_from_taskbar(self, win=None):
        """Mark a window as a TOOLWINDOW (no taskbar button, no Alt+Tab) so the app lives in the tray only."""
        if sys.platform != "win32" or win is None:
            return
        try:
            u32 = ctypes.windll.user32
            u32.GetParent.argtypes = [ctypes.c_void_p]
            u32.GetParent.restype = ctypes.c_void_p
            u32.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
            u32.GetWindowLongW.restype = ctypes.c_long
            u32.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
            u32.SetWindowLongW.restype = ctypes.c_long
            u32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            wid  = win.winfo_id()
            hwnd = u32.GetParent(wid) or wid
            ex   = u32.GetWindowLongW(hwnd, -20)                     # GWL_EXSTYLE
            new  = (ex | 0x00000080) & ~0x00040000                   # +TOOLWINDOW  -APPWINDOW
            if new != ex:
                u32.SetWindowLongW(hwnd, -20, new)
                # NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED
                u32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0037)
        except Exception:
            pass

    def _taskbar_guard(self):
        """Safety net: re-apply the tray-only style every few seconds (cheap no-op when already set)."""
        try:
            if not self._overlay_hidden:
                self._hide_from_taskbar(self.root)
            if self.popup is not None:
                self._hide_from_taskbar(self.popup)
        except Exception:
            pass
        try:
            self.root.after(5000, self._taskbar_guard)
        except Exception:
            pass

    def _keep_on_top(self):
        """Re-assert TOPMOST so the HUD stays above the taskbar (Windows raises the taskbar when it is clicked)."""
        if sys.platform != "win32" or getattr(self, "_no_top", False):
            return
        try:
            u32 = ctypes.windll.user32
            u32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                         ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            for w in (self.root, self.popup):
                if w is None:
                    continue
                wid = w.winfo_id()
                hwnd = u32.GetParent(wid) or wid
                u32.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x0013)   # HWND_TOPMOST, NOSIZE|NOMOVE|NOACTIVATE
        except Exception:
            pass

    def _bring_to_front(self):
        if self._overlay_hidden:
            self.toggle_overlay(True)
            return
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.root.lift()
