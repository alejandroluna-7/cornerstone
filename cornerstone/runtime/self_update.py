"""Shim: re-exported from cornerstone.domain.self_update (ADR-0091)."""

import sys as _sys
import importlib as _il

_sys.modules[__name__] = _il.import_module("cornerstone.domain.self_update")
