"""Find, start and close the Window Hopper game.  It is a separate process, so it never slows the HUD."""
import ctypes
import ctypes.wintypes as wt

GAME_TITLE = "Window Hopper Game"      # the game's window title: how the HUD finds it
WM_CLOSE = 0x0010

_user32 = ctypes.WinDLL("user32")      # our own handle: leaves the shared ctypes.windll.user32 untouched
_user32.FindWindowW.restype = wt.HWND
_user32.FindWindowW.argtypes = [wt.LPCWSTR, wt.LPCWSTR]
_user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]


def is_running():
    return bool(_user32.FindWindowW(None, GAME_TITLE))


def close():
    """Ask a running game to save and quit.  True if there was one."""
    hwnd = _user32.FindWindowW(None, GAME_TITLE)
    if hwnd:
        _user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    return bool(hwnd)


def toggle(spawn):
    """Close the game if it is running, else start it with spawn(("--hopper",)).  Returns True when it was started."""
    if close():
        return False
    spawn(("--hopper",))
    return True
