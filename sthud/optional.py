"""Optional Windows features: sound playback and the system tray."""

try:                                    # Windows-only sound playback
    import winsound
except ImportError:
    winsound = None

try:                                    # optional system-tray support
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    pystray = Image = ImageDraw = None
    HAS_TRAY = False
