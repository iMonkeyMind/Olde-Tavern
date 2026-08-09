"""Zero-dependency test runner. Discovers test_* functions in
tests/test_acceptance.py and runs them. Provides a pytest.raises shim so the
suite also runs unmodified under real pytest when available."""

from __future__ import annotations

import contextlib
import sys
import traceback
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# ---- pytest shim (only if pytest is genuinely absent) ---------------------
try:
    import pytest  # noqa: F401
except ImportError:
    shim = types.ModuleType("pytest")

    @contextlib.contextmanager
    def _raises(exc_type):
        try:
            yield
        except exc_type:
            return
        raise AssertionError(f"expected {exc_type.__name__} to be raised")

    shim.raises = _raises
    sys.modules["pytest"] = shim

from tests import test_acceptance  # noqa: E402


def main() -> int:
    tests = [
        (name, fn)
        for name, fn in vars(test_acceptance).items()
        if name.startswith("test_") and callable(fn)
    ]
    passed, failed = 0, 0
    for name, fn in tests:
        try:
            fn()
            passed += 1
            print(f"PASS  {name}")
        except Exception:
            failed += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{passed} passed, {failed} failed, {len(tests)} total")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
