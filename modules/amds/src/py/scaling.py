"""The wheel in the windows of the SOLPS-ITER Python tools (DivGeo, AMDS):
it never changes a menu or a number box, and over a plot inside a scrolled
area it goes on scrolling (guard_wheel)."""

import time

from .qt import QtCore, QtWidgets

WHEEL_GAP = 0.8                     # s between the wheel steps of one scroll


class WheelGuard(QtCore.QObject):
    """The wheel never changes a menu or a number box (the area around
    them scrolls instead); a plot inside a scrolled area zooms only when
    the wheel starts over it: while the area scrolls (steps less than
    WHEEL_GAP apart) it goes on scrolling over the plots it meets."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scrolled = 0.0             # time of the last step that scrolled

    def eventFilter(self, obj, event):
        if event.type() != QtCore.QEvent.Wheel or \
                not isinstance(obj, QtWidgets.QWidget):
            return False
        now = time.monotonic()
        if isinstance(obj, (QtWidgets.QComboBox,
                            QtWidgets.QAbstractSpinBox)):
            event.ignore()              # on to the widgets around it
            return True
        area = obj.parentWidget()
        if isinstance(area, QtWidgets.QAbstractScrollArea) and \
                obj is area.viewport():
            self.scrolled = now
            return False
        if hasattr(obj, "figure") and _scrolled_area(obj) is not None and \
                now - self.scrolled < WHEEL_GAP:
            self.scrolled = now
            event.ignore()              # the area goes on scrolling
            return True
        return False


def _scrolled_area(w):
    """The scroll area that w is inside, or None."""
    w = w.parentWidget()
    while w is not None:
        if isinstance(w, QtWidgets.QScrollArea):
            return w
        w = w.parentWidget()
    return None


def guard_wheel(app):
    """WheelGuard on the whole application (once)."""
    if getattr(app, "wheel_guard", None) is None:
        app.wheel_guard = WheelGuard(app)
        app.installEventFilter(app.wheel_guard)
