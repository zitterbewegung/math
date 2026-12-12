"""Isolated loader for the project's retained exact algebraic primitives.

The original research files use short absolute imports.  A per-module import
function resolves those dependencies under this package without adding their
directories to sys.path or populating top-level names such as ``algebra``.
The archive-extraction bootstrap is unnecessary and is an inert shim here.
"""
from __future__ import annotations

import builtins
from pathlib import Path
import sys
from threading import RLock
from types import ModuleType


_ROOT = Path(__file__).resolve().parent / "originals"
_NAMES = frozenset(path.stem for path in _ROOT.glob("*.py"))
_LOCK = RLock()
_PACKAGE = __package__ + ".retained"
_IMPORT = builtins.__import__


def _import(name, globals=None, locals=None, fromlist=(), level=0):
    if not level and name in _NAMES:
        return load_module(name)
    if not level and name in {"portfolio", "algebra_coherent"}:
        raise ImportError("Historical dispatcher APIs are not part of the unified engine")
    return _IMPORT(name, globals, locals, fromlist, level)


def load_module(name: str) -> ModuleType:
    """Load a retained module under a private qualified name, once per process."""
    if name not in _NAMES:
        raise ImportError(f"Unknown retained module: {name}")
    qualified = _PACKAGE + "." + name
    with _LOCK:
        if qualified in sys.modules:
            return sys.modules[qualified]
        if _PACKAGE not in sys.modules:
            package = ModuleType(_PACKAGE)
            package.__path__ = [str(_ROOT)]
            package.__package__ = _PACKAGE
            sys.modules[_PACKAGE] = package
        module = ModuleType(qualified)
        module.__file__ = str(_ROOT / (name + ".py"))
        module.__package__ = _PACKAGE
        module.__dict__["__builtins__"] = dict(vars(builtins), __import__=_import)
        sys.modules[qualified] = module
        try:
            if name != "bootstrap":
                source = Path(module.__file__).read_bytes()
                exec(compile(source, module.__file__, "exec"), module.__dict__)
        except BaseException:
            sys.modules.pop(qualified, None)
            raise
        return module
