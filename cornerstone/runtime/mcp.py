"""Shim: re-exported from cornerstone.adapters.inbound.mcp_runtime (ADR-0091)."""

import sys as _sys
import importlib as _il

_sys.modules[__name__] = _il.import_module("cornerstone.adapters.inbound.mcp_runtime")
