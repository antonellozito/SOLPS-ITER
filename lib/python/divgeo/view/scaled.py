"""The raster drawing of raster.py at a finer resolution: the same records,
modes, erasing and XOR, with the picture computed at F = dpr * ss pixels
per pixel of the view (dpr: device pixels per pixel of the window, 2 on
high-resolution screens; ss: supersampling, 1 or 2) and shown at the
resolution of the device (the ss x ss blocks averaged, which smooths the
edges).

Screen positions are not rounded to whole pixels of the view: a position s
of the view maps to s * F - 1/2 in fine pixels (centres of fine pixels at
whole numbers), on average the place where the X server puts it. Lines are
one device pixel wide when the resource width is 0 and width device pixels
otherwise; texts are the glyphs of the X font, each pixel a block."""

import numpy as np
from PySide6 import QtGui

from . import raster, themes


class Scaled(raster.Raster):
    def __init__(self, res, width, height, use_squares, dpr=1, ss=1):
        self.dpr = max(1, int(round(dpr)))
        self.ss = ss
        self.F = self.dpr * ss
        super().__init__(res, width, height, use_squares)

    def resize(self, width, height, keep=False):
        old = getattr(self, "img", None)
        self.lw = max(1, width)
        self.lh = max(1, height)
        self.w = self.lw * self.F
        self.h = self.lh * self.F
        self.img = np.empty((self.h, self.w), np.uint32)
        self.clear()
        if keep and old is not None:
            h = min(self.h, old.shape[0])
            w = min(self.w, old.shape[1])
            self.img[:h, :w] = old[:h, :w]

    def _pos(self, v):
        return np.asarray(v, np.float64) * self.F - 0.5

    def _fine(self, v):
        return self._pos(v)

    @property
    def C_SCALE(self):
        return (1, self.F, self.dpr, self.ss)

    def _text_pixels(self, k, recs, text):
        s = recs["s"]
        F = self.F
        off, length = int(recs["i"][k]), int(recs["j"][k])
        t = text[off:off + max(length, 0)].decode("latin-1")
        if self.res.get("modernText"):
            return themes.text_pixels(raster._i16(s[k, 0]) * F,
                                      raster._i16(s[k, 1]) * F, t, F)
        gx, gy = raster.text_pixels(raster._i16(s[k, 0]),
                                    raster._i16(s[k, 1]), t)
        bx, by = np.meshgrid(np.arange(F), np.arange(F))
        return ((gx[:, None] * F + bx.ravel()[None, :]).ravel(),
                (gy[:, None] * F + by.ravel()[None, :]).ravel())

    def image(self):
        """The picture at the resolution of the device (QImage with its
        device pixel ratio)."""
        img = self.img
        if self.ss > 1:
            h, w = img.shape
            out = np.empty((h // self.ss, w // self.ss), np.uint32)
            raster.CLIB.PyRasterAverage(img.ctypes.data, w, h, self.ss,
                                        out.ctypes.data)
        else:
            out = img
        self._shown = np.ascontiguousarray(out)
        q = QtGui.QImage(self._shown.data, self._shown.shape[1],
                         self._shown.shape[0], self._shown.strides[0],
                         QtGui.QImage.Format_RGB32)
        q.setDevicePixelRatio(self.dpr)
        return q
