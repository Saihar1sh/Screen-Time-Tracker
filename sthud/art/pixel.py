"""Pixel sprites: rows of letters, one letter per pixel, '.' for see-through."""


def sprite(c, x, base, rows, palette, px, face=1, tone=None):
    """Draw a sprite centred on x, standing on base.  Runs of one colour become one rectangle."""
    wide = len(rows[0])
    left, top = x - wide * px / 2, base - len(rows) * px
    for j, row in enumerate(rows):
        if face < 0:
            row = row[::-1]
        i = 0
        while i < wide:
            ch, k = row[i], i
            while k < wide and row[k] == ch:
                k += 1
            if ch != ".":
                color = tone(palette[ch]) if tone else palette[ch]
                c.create_rectangle(left + i * px, top + j * px, left + k * px + 0.6, top + (j + 1) * px + 0.6, fill=color, outline="")
            i = k
