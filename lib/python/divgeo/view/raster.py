"""Raster drawing of the view records with the semantics of the X server
that the Motif view draws on:
- integer screen coordinates, 16-bit in the protocol;
- zero-width lines as Bresenham lines with the end point drawn;
- wide lines and rectangles as the pixels whose centres lie inside the
  shape (a centre on the border counts when the inside is to its right, or
  below it for a horizontal border);
- texts in the default font of the X servers (fixedfont);
- XOR on pixel values (0xRRGGBB), erasing by drawing in the background
  colour;
- full ellipses (circles when the resource useSquares is off) sampled
  along the curve, not with the arc algorithm of the X server.

The picture is a numpy array of uint32 (0xFFRRGGBB), shown as a QImage."""

import ctypes

import numpy as np
from PySide6 import QtCore, QtGui

from . import fixedfont, modes, themes

OPAQUE = np.uint32(0xFF000000)

# the rasterizer of the library (src/py/py_raster.c), when it has one
CLIB = None


def use_library(dll):
    """The rasterizer of the library for every picture."""
    global CLIB
    CLIB = dll


def _i16(v):
    """Coordinate as the X protocol carries it (INT16)."""
    return ((int(v) + 32768) & 0xFFFF) - 32768


def text_pixels(x, y, s):
    """Pixels of a text drawn with its base line at y (XDrawString)."""
    pxs, pys = [], []
    for ch in s.encode("latin-1", "replace"):
        g = fixedfont.GLYPHS.get(ch, fixedfont.GLYPHS.get(
            fixedfont.DEFAULT_CHAR))
        if g is None:
            continue
        lsb, ascent, advance, wbits, rows = g
        for r, bits in enumerate(rows):
            for c in range(wbits):
                if bits >> (wbits - 1 - c) & 1:
                    pxs.append(x + lsb + c)
                    pys.append(y - ascent + r)
        x += advance
    return np.array(pxs, np.int64), np.array(pys, np.int64)


def _clip(poly, x0, y0, x1, y1):
    """A polygon clipped to a rectangle (Sutherland-Hodgman), so that a
    view zoomed far in never gives the painter coordinates it cannot
    handle."""
    pts = [tuple(p) for p in poly]
    for axis, bound, keep_low in ((0, x0, False), (0, x1, True),
                                  (1, y0, False), (1, y1, True)):
        if not pts:
            break
        out = []
        for i, cur in enumerate(pts):
            prev = pts[i - 1]
            cin = cur[axis] <= bound if keep_low else cur[axis] >= bound
            pin = prev[axis] <= bound if keep_low else prev[axis] >= bound
            if cin != pin:
                t = (bound - prev[axis]) / (cur[axis] - prev[axis])
                out.append(tuple(prev[a] + t * (cur[a] - prev[a])
                                 for a in (0, 1)))
            if cin:
                out.append(cur)
        pts = out
    return pts


class Raster:
    """The picture of one view and the graphics context of its drawing
    area."""

    # light and dark themes: the elements of the model as screen segments
    # for the fill of their closed parts (set by the canvas), and a
    # repaint of the whole view coming without a clear (an exposure)
    fill_source = None
    fill_next = False

    def __init__(self, res, width, height, use_squares):
        self.res = res
        self.use_squares = use_squares
        self.function = modes.COPY
        self.fg = 0
        self.width = 0
        self.resize(width, height)

    def resize(self, width, height, keep=False):
        old = getattr(self, "img", None)
        self.w = max(1, width)
        self.h = max(1, height)
        self.img = np.empty((self.h, self.w), np.uint32)
        self.clear()
        if keep and old is not None:
            h = min(self.h, old.shape[0])
            w = min(self.w, old.shape[1])
            self.img[:h, :w] = old[:h, :w]

    def clear(self):
        self.img.fill(OPAQUE | np.uint32(self.res["pxBackground"]))

    def draw(self, recs, text, view, hl_flag, hidden_flag, clipped_flag):
        """Draws the records of this view (structured array of the library
        records, in order) with the graphics context the records set: the
        records walked by the rasterizer of the library, texts and (light
        and dark themes) the closed parts of the elements here."""
        recs = np.ascontiguousarray(recs)
        n = len(recs)
        if not n:
            return
        nm, valid, func, fg, wd = self._gc_table(hl_flag)
        st_f = ctypes.c_int(int(self.function))
        st_c = ctypes.c_uint(int(self.fg))
        st_w = ctypes.c_int(int(self.width))
        fill = self.res.get("pxFill")
        args = (view, hidden_flag, clipped_flag, hl_flag,
                int(bool(self.use_squares)), int(fill is not None),
                int(self.res["pxBackground"]), valid.ctypes.data,
                func.ctypes.data, fg.ctypes.data, wd.ctypes.data, nm,
                ctypes.byref(st_f), ctypes.byref(st_c),
                ctypes.byref(st_w)) + tuple(self.C_SCALE)
        model = fill is not None and self.fill_source is not None
        if model and self.fill_next:
            self._fill_model(fill)
        self.fill_next = False
        k = 0
        while True:
            k = CLIB.PyRasterDraw(self.img.ctypes.data, self.w, self.h,
                                  recs.ctypes.data, n, k, *args)
            if k >= n:
                break
            if recs["op"][k] == ord("T"):
                px, py = self._text_pixels(k, recs, text)
                self._put(np.full(len(px), k), px, py,
                          np.full(len(px), st_c.value, np.uint32),
                          st_f.value)
            else:
                self.clear()
                if model:
                    self._fill_model(fill)
            k += 1
        self.function, self.fg, self.width = (st_f.value, st_c.value,
                                              st_w.value)

    def _gc_table(self, hl_flag):
        """The graphics context of every mode, without and with highlight
        (modes.gc), for the rasterizer of the library: valid, function,
        colour, width, index 2 * mode + highlight."""
        if getattr(self, "_gc_res", None) is not self.res or \
                self._gc_hl != hl_flag:
            n = modes.VMX12_MESHELEMENT + 1
            valid = np.zeros(2 * n, np.int32)
            func = np.zeros(2 * n, np.int32)
            fg = np.zeros(2 * n, np.uint32)
            wd = np.zeros(2 * n, np.int32)
            for m in range(n):
                for hl in (0, 1):
                    g = modes.gc(self.res, m, bool(hl))
                    if g is not None:
                        valid[2 * m + hl] = 1
                        func[2 * m + hl], fg[2 * m + hl], wd[2 * m + hl] = g
            self._gc_tab = (n, valid, func, fg, wd)
            self._gc_res, self._gc_hl = self.res, hl_flag
        return self._gc_tab

    def _fill_model(self, colour):
        """The closed parts of the elements of the model (fill_source:
        all elements, whatever the view shows of them)."""
        segs = self.fill_source()
        if segs is not None and len(segs):
            self._fill_closed(segs, colour)

    def _fine(self, v):
        """Screen positions as positions of the picture."""
        return np.asarray(v, np.float64)

    def _fill_closed(self, s, colour):
        """Light and dark themes: the closed polygons of the element lines
        s (screen positions x1, y1, x2, y2) drawn after a clear, all but
        the outermost (largest), filled under everything drawn after."""
        if len(s) < 3:
            return
        ends = np.round(np.asarray(s, np.float64)[:, :4] * 1000).astype(
            np.int64)
        adj = {}
        for e, (x1, y1, x2, y2) in enumerate(ends):
            if (x1, y1) != (x2, y2):
                adj.setdefault((x1, y1), []).append((e, (x2, y2)))
                adj.setdefault((x2, y2), []).append((e, (x1, y1)))
        used, loops = set(), []
        for e0, (x1, y1, x2, y2) in enumerate(ends):
            if e0 in used or (x1, y1) == (x2, y2):
                continue
            used.add(e0)
            start, cur, path = (x1, y1), (x2, y2), [(x1, y1), (x2, y2)]
            while cur != start:
                step = [(e, k) for e, k in adj[cur] if e not in used]
                if not step:
                    break
                used.add(step[0][0])
                cur = step[0][1]
                path.append(cur)
            if cur == start and len(path) > 3:
                loops.append(np.array(path[:-1], np.float64) / 1000.0)
        if len(loops) < 2:
            return
        area = [abs(np.dot(p[:, 0], np.roll(p[:, 1], -1))
                    - np.dot(p[:, 1], np.roll(p[:, 0], -1))) for p in loops]
        outer = int(np.argmax(area))
        mask = QtGui.QImage(self.w, self.h, QtGui.QImage.Format_Grayscale8)
        mask.fill(0)
        p = QtGui.QPainter(mask)
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor(255, 255, 255))
        for k, loop in enumerate(loops):
            if k != outer:
                f = _clip(self._fine(loop), -4.0, -4.0, self.w + 4.0,
                          self.h + 4.0)
                if len(f) > 2:
                    p.drawPolygon(QtGui.QPolygonF(
                        [QtCore.QPointF(x, y) for x, y in f]))
        p.end()
        m = np.frombuffer(mask.constBits(), np.uint8).reshape(
            self.h, mask.bytesPerLine())[:, :self.w]
        self.img[m != 0] = OPAQUE | np.uint32(colour)

    # the picture for the rasterizer of the library: scaled, f, dpr, ss
    C_SCALE = (0, 1, 1, 1)

    def _text_pixels(self, k, recs, text):
        s = recs["s"]
        off, length = int(recs["i"][k]), int(recs["j"][k])
        t = text[off:off + max(length, 0)].decode("latin-1")
        if self.res.get("modernText"):
            return themes.text_pixels(_i16(s[k, 0]), _i16(s[k, 1]), t)
        return text_pixels(_i16(s[k, 0]), _i16(s[k, 1]), t)

    def _put(self, key, px, py, col, function):
        """The pixels of a run (key: the record drawing each pixel, the
        records in drawing order). XOR in any order, as XOR commutes;
        otherwise the last write of a pixel wins: the record with the
        highest key, found through an image of keys."""
        ok = (px >= 0) & (px < self.w) & (py >= 0) & (py < self.h)
        flat = py[ok] * self.w + px[ok]
        img = self.img.reshape(-1)
        col = col[ok].astype(np.uint32)
        if function == modes.XOR:
            np.bitwise_xor.at(img, flat, col)
            return
        key = key[ok].astype(np.int32)
        keys = getattr(self, "_keys", None)
        if keys is None or keys.size != img.size:
            keys = self._keys = np.full(img.size, -1, np.int32)
        np.maximum.at(keys, flat, key)
        last = keys[flat] == key
        img[flat[last]] = OPAQUE | col[last]
        keys[flat] = -1
