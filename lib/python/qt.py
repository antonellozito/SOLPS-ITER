"""PySide6 and the matplotlib Qt canvas for the shared modules (theme,
scaling) and the run plot windows (run_plots/window.py)."""

import os

os.environ["QT_API"] = "pyside6"

import matplotlib  # noqa: E402

matplotlib.use("QtAgg")

from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402,F401
from PySide6.QtCore import Qt  # noqa: E402,F401
from matplotlib.backends.backend_qtagg import (  # noqa: E402,F401
    FigureCanvasQTAgg, NavigationToolbar2QT)
