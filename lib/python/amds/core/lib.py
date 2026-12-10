"""The library libamds: the core of AMDS with the C part of its Python
interface (modules/amds/src/py), built without Motif and loaded with
ctypes, as divgeo/core/lib.py loads libdivgeo (the field table of the
library, the resources compiled into it)."""

import ctypes
import os
import sys

from ...divgeo.core import lib as dglib
from . import api

text, cstr = dglib.text, dglib.cstr


def default_path():
    return dglib.default_path("amds", "amds")


def build_problems(path):
    return dglib.build_problems(path, "amds")


class Library(dglib.Fields):
    API = api
    RESOURCES = "amdsResources"

    def string(self, ptr, name):
        """A string field (char*) as text."""
        p = self.get(ptr, name)
        return None if not p else ctypes.string_at(p).decode("latin-1")

    def group(self, g):
        """The members of a core Group, in order."""
        dll = self.dll
        return [dll.GroupAt(g, k) for k in range(dll.PyGroupCount(g))]

    @staticmethod
    def positions(pos):
        """A C array of list positions."""
        return (ctypes.c_int * max(len(pos), 1))(*pos), len(pos)

    @staticmethod
    def exit(code):
        """The end as exit() of the Motif program: every stream written
        (Python, then the C streams of the core), then the process ends
        (the core leaves no exit handler that writes)."""
        sys.stdout.flush()
        sys.stderr.flush()
        ctypes.CDLL(None).fflush(None)
        os._exit(code)
