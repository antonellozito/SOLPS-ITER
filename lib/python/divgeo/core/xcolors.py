"""Colour names of the X window system that the DivGeo and AMDS
resources use, with the values an X server with a 24-bit display gives
(X green is 00ff00, not the 008000 of Qt); other names are those Qt
knows (resources.to_pixel)."""

NAMES = {"white": 0xffffff, "black": 0x000000, "red": 0xff0000,
         "green": 0x00ff00, "blue": 0x0000ff, "yellow": 0xffff00,
         "magenta": 0xff00ff, "cyan": 0x00ffff}
