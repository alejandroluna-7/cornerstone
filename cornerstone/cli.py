"""Shim: cornerstone.cli → cornerstone.adapters.inbound.cli (ADR-0091).

sys.modules aliasing makes attribute lookup and unittest.mock.patch work
transparently — patching 'cornerstone.cli.X' patches the real module.
"""

import sys as _sys
import importlib as _il

_target = _il.import_module("cornerstone.adapters.inbound.cli")
_sys.modules["cornerstone.cli"] = _target  # alias so patch("cornerstone.cli.X") works

if __name__ == "__main__":
    _target.main()
