"""Shim: re-exported from cornerstone.domain.register (ADR-0112)."""

import sys as _sys
import importlib as _il

_sys.modules[__name__] = _il.import_module("cornerstone.domain.register")
