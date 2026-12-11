"""The hand-drawn character pictures (made by the scripts in artwork/) and how they get onto a canvas."""
from pathlib import Path

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = ImageTk = None

FOLDER = Path(__file__).resolve().parent / "pictures"
GREY = (107, 114, 128)                       # what the HUD fades towards while paused
_sources, _photos = {}, {}


def _source(name):
    if name not in _sources:
        path = FOLDER / f"{name}.png"
        _sources[name] = Image.open(path).convert("RGBA") if Image and path.is_file() else None
    return _sources[name]


def available(*names):
    return all(_source(n) is not None for n in names)


def size(name, height):
    """(width, height) the sprite takes when drawn that tall."""
    src = _source(name)
    return round(src.width * height / src.height), round(height)


def faded(tone):
    """How far to grey a picture, given the colour filter a clock is using (None, or its paused tone)."""
    return 0.55 if tone and tone("#ffffff") != "#ffffff" else 0.0


def draw(canvas, name, x, foot, height, flip=False, fade=0.0):
    """Put the sprite on the canvas, centred on x and standing on foot."""
    key = (id(canvas.tk), name, round(height), flip, round(fade, 2))
    photo = _photos.get(key)
    if photo is None:
        img = _source(name).resize(size(name, height), Image.LANCZOS)
        if flip:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        if fade:
            grey = Image.new("RGBA", img.size, GREY + (255,))
            grey.putalpha(img.getchannel("A"))
            img = Image.blend(img, grey, fade)
        if len(_photos) > 200:               # sizes change when the HUD is rescaled; drop only the oldest
            for old in list(_photos)[:60]:
                del _photos[old]
        photo = _photos[key] = ImageTk.PhotoImage(img, master=canvas)
    canvas.create_image(round(x), round(foot), image=photo, anchor="s")
