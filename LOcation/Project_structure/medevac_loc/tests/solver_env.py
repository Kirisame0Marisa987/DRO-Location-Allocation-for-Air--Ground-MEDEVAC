"""Helpers for guarding heavy solver-dependent tests."""

from __future__ import annotations

from functools import lru_cache
import subprocess
import sys
import unittest


@lru_cache(maxsize=1)
def probe_scipy_backend(timeout_s: float = 8.0) -> tuple[bool, str]:
    cmd = [sys.executable, "-c", "import numpy; import scipy; from scipy.optimize import milp; print('ok')"]
    try:
        cp = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return False, f"SciPy probe timed out after {timeout_s:.1f}s"
    if cp.returncode != 0:
        msg = ((cp.stdout or "") + (cp.stderr or "")).strip()
        return False, msg or "SciPy probe failed"
    return True, "ok"


def require_scipy_backend() -> None:
    ok, msg = probe_scipy_backend()
    if not ok:
        raise unittest.SkipTest(f"Skipping solver-heavy tests: {msg}")


__all__ = ["probe_scipy_backend", "require_scipy_backend"]
