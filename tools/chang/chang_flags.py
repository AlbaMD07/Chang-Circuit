"""Thailand's flag for the menus and the race-intro waver (KMT painted Kuwait's; Aragón's aragon_flags.py, adapted).

Five horizontal stripes, red / white / blue / white / red, heights 1:1:2:1:1 (the blue twice as tall), official
colours (red #A51931, white #F4F5F8, blue #2D2A4A; never desaturated).  Symmetric top to bottom, so it cannot be
hung upside down.
"""
import numpy as np

RED = (0xA5, 0x19, 0x31)
WHITE = (0xF4, 0xF5, 0xF8)
BLUE = (0x2D, 0x2A, 0x4A)


def paint_thai(flag: np.ndarray) -> None:
    """In place, as KMT's paint_kuwait: rows = the flag's height (row 0 at the top), columns from the hoist."""
    h = flag.shape[0]
    e = [int(round(h * f / 6)) for f in (0, 1, 2, 4, 5, 6)]
    for (a, b), c in zip(zip(e[:-1], e[1:]), (RED, WHITE, BLUE, WHITE, RED)):
        flag[a:b, :, :3] = c


def thai_image(w: int, h: int):
    from PIL import Image
    arr = np.zeros((h, w, 3), np.uint8)
    paint_thai(arr)
    return Image.fromarray(arr, "RGB")
