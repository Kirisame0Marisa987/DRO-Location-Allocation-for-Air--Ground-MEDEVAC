"""Lightweight adapters for the cross-cutting ports.

These are deliberately thin -- a few lines each -- so the abstraction
overhead is minimal. The point is interface conformance, not richness.
"""

from __future__ import annotations

import json
import os
import time
from typing import Iterable

from medevac_loc.domain import RunResult


# --------------------------------------------------------------------------- #
# RNG
# --------------------------------------------------------------------------- #

class NumpyRNG:
    """Implements `RNGPort` using `numpy.random.Generator`."""

    def __init__(self, seed: int) -> None:
        import numpy as np
        self._seed = seed
        self._gen = np.random.default_rng(seed)

    def normal(self, mean, std, size=1):    return self._gen.normal(mean, std, size)
    def uniform(self, low, high, size=1):   return self._gen.uniform(low, high, size)
    def integers(self, low, high, size=1):  return self._gen.integers(low, high, size)

    def spawn(self) -> "NumpyRNG":
        # Derive a child seed deterministically.
        child_seed = int(self._gen.integers(0, 2**31 - 1, 1)[0])
        return NumpyRNG(child_seed)


# --------------------------------------------------------------------------- #
# Clock
# --------------------------------------------------------------------------- #

class SystemClock:
    def now(self) -> float:
        return time.perf_counter()


# --------------------------------------------------------------------------- #
# Stores
# --------------------------------------------------------------------------- #

class InMemoryStore:
    """Implements `ResultStorePort`. Used in tests and small experiments."""
    def __init__(self) -> None:
        self._data: dict[str, RunResult] = {}

    def put(self, key: str, result: RunResult) -> None:
        self._data[key] = result

    def get(self, key: str) -> RunResult:
        return self._data[key]

    def list(self, prefix: str = "") -> Iterable[str]:
        return [k for k in self._data if k.startswith(prefix)]

    def has(self, key: str) -> bool:
        return key in self._data


class FileResultStore:
    """JSON-on-disk store. One file per result, keyed by result.key."""
    def __init__(self, root: str) -> None:
        self._root = root
        os.makedirs(root, exist_ok=True)

    def _path(self, key: str) -> str:
        return os.path.join(self._root, f"{key}.json")

    def put(self, key: str, result: RunResult) -> None:
        with open(self._path(key), "w", encoding="utf-8") as f:
            f.write(_serialize_runresult(result))

    def get(self, key: str) -> RunResult:
        with open(self._path(key), "r", encoding="utf-8") as f:
            return _deserialize_runresult(f.read())

    def list(self, prefix: str = "") -> Iterable[str]:
        if not os.path.isdir(self._root):
            return []
        return [fn[:-5] for fn in os.listdir(self._root)
                if fn.endswith(".json") and fn.startswith(prefix)]

    def has(self, key: str) -> bool:
        return os.path.exists(self._path(key))


def _serialize_runresult(rr: RunResult) -> str:
    return json.dumps({
        "instance_hash": rr.instance_hash,
        "config_summary": dict(rr.config_summary),
        "elapsed_seconds": rr.elapsed_seconds,
        "solver_result": {
            "incumbent": rr.solver_result.incumbent,
            "bound": rr.solver_result.bound,
            "gap": rr.solver_result.gap,
            "iters": rr.solver_result.iters,
            "wall_time": rr.solver_result.wall_time,
            "status": rr.solver_result.status.value,
        },
        "metrics": (None if rr.metrics is None else {
            "sa_total": rr.metrics.sa_total,
            "sa_min": rr.metrics.sa_min,
            "cost_total": rr.metrics.cost_total,
            "golden_hour_compliance": rr.metrics.golden_hour_compliance,
            "mode_split": dict(rr.metrics.mode_split),
            "num_ccp_open": rr.metrics.num_ccp_open,
            "num_lz_open": rr.metrics.num_lz_open,
        }),
    }, sort_keys=True, indent=2)


def _deserialize_runresult(s: str) -> RunResult:
    """Round-trip helper. We deliberately drop the primal Solution -- that
    is a derived artifact, recomputable by re-running the solver."""
    from medevac_loc.domain import Metrics, SolverStatus, SolverResult
    raw = json.loads(s)
    sr = raw["solver_result"]
    solver_result = SolverResult(
        solution=None,
        incumbent=sr["incumbent"], bound=sr["bound"],
        gap=sr["gap"], iters=sr["iters"], wall_time=sr["wall_time"],
        status=SolverStatus(sr["status"]),
    )
    m = raw["metrics"]
    metrics = None if m is None else Metrics(
        sa_total=m["sa_total"], sa_min=m["sa_min"],
        cost_total=m["cost_total"],
        golden_hour_compliance=m["golden_hour_compliance"],
        mode_split=m["mode_split"],
        num_ccp_open=m["num_ccp_open"], num_lz_open=m["num_lz_open"],
    )
    return RunResult(
        instance_hash=raw["instance_hash"],
        config_summary=raw["config_summary"],
        solver_result=solver_result,
        metrics=metrics,
        elapsed_seconds=raw["elapsed_seconds"],
    )


# --------------------------------------------------------------------------- #
# Logger -- structured event stream
# --------------------------------------------------------------------------- #

class StructuredLogger:
    """Writes JSON-line events to stderr (or any text-mode file)."""
    def __init__(self, stream=None) -> None:
        import sys
        self._stream = stream or sys.stderr

    def info(self, msg: str, **fields: object) -> None:
        self._emit("info", msg, fields)

    def warn(self, msg: str, **fields: object) -> None:
        self._emit("warn", msg, fields)

    def event(self, name: str, **fields: object) -> None:
        self._emit("event", name, fields)

    def _emit(self, level: str, name: str, fields: dict) -> None:
        rec = {"level": level, "name": name, "ts": time.time(), **fields}
        self._stream.write(json.dumps(rec, default=str) + "\n")


# --------------------------------------------------------------------------- #
# Plotter -- matplotlib-backed
# --------------------------------------------------------------------------- #

class MatplotlibPlotter:
    """Phase-1 minimal: emits PNG files. Phase 3 will add the rich Pareto view."""

    def plot_network(self, *, instance, solution, out_path: str | None = None):
        import numpy as np
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from medevac_loc.domain import k_y_ccp, k_y_lz

        fig, ax = plt.subplots(figsize=(8, 6))
        # Place nodes on a circle for visual layout (no real coordinates in Phase 1).
        all_nodes = sorted(set(instance.ground.nodes) | set(instance.air.nodes))
        n = len(all_nodes)
        coords = {nd: (np.cos(2*np.pi*i/n), np.sin(2*np.pi*i/n))
                  for i, nd in enumerate(all_nodes)}

        # Edges
        for e in instance.ground.edges:
            x = [coords[e.src][0], coords[e.dst][0]]
            y = [coords[e.src][1], coords[e.dst][1]]
            ax.plot(x, y, color="lightgray", lw=1, zorder=1)
        for e in instance.air.edges:
            x = [coords[e.src][0], coords[e.dst][0]]
            y = [coords[e.src][1], coords[e.dst][1]]
            ax.plot(x, y, color="steelblue", lw=1.5, ls="--", zorder=1)

        # Demand nodes
        for d in instance.demand_nodes:
            x, y = coords[d]
            ax.scatter([x], [y], s=80, c="black", zorder=3)
        # CCPs
        for j in instance.candidate_ccp:
            x, y = coords[j]
            opened = solution.get(k_y_ccp(j)) > 0.5
            ax.scatter([x], [y], s=180, c=("crimson" if opened else "lightcoral"),
                       marker="s", edgecolors="black", zorder=4)
            ax.annotate(f"CCP{j}", (x, y), xytext=(6, 6),
                        textcoords="offset points", fontsize=8)
        # LZs
        for k in instance.candidate_lz:
            x, y = coords[k]
            opened = solution.get(k_y_lz(k)) > 0.5
            ax.scatter([x], [y], s=180, c=("seagreen" if opened else "lightgreen"),
                       marker="^", edgecolors="black", zorder=4)
            ax.annotate(f"LZ{k}", (x, y), xytext=(6, -10),
                        textcoords="offset points", fontsize=8)
        # MTFs
        for m in instance.mtfs:
            x, y = coords[m]
            ax.scatter([x], [y], s=200, c="navy", marker="*",
                       edgecolors="black", zorder=4)
            ax.annotate(f"MTF{m}", (x, y), xytext=(6, 6),
                        textcoords="offset points", fontsize=8)

        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title("Coupled air-ground network")
        if out_path:
            fig.savefig(out_path, bbox_inches="tight", dpi=120)
            plt.close(fig)
            return out_path
        return fig

    def plot_convergence(self, *, ub_history, lb_history, out_path=None):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(ub_history, label="Upper bound", color="crimson")
        ax.plot(lb_history, label="Lower bound", color="navy")
        ax.set_xlabel("Iteration")
        ax.set_ylabel("Objective bound")
        ax.legend()
        ax.grid(True, alpha=0.3)
        if out_path:
            fig.savefig(out_path, bbox_inches="tight", dpi=120)
            plt.close(fig)
            return out_path
        return fig


__all__ = [
    "NumpyRNG", "SystemClock",
    "InMemoryStore", "FileResultStore",
    "StructuredLogger", "MatplotlibPlotter",
    "ScipyMILPSolver", "StandardBendersSolver", "NestedBendersSolver", "NestedBendersConfig",
]


def __getattr__(name: str):
    if name == "ScipyMILPSolver":
        from .scipy_solver import ScipyMILPSolver
        return ScipyMILPSolver
    if name == "StandardBendersSolver":
        from .benders_solver import StandardBendersSolver
        return StandardBendersSolver
    if name in ("NestedBendersSolver", "NestedBendersConfig"):
        from .nested_benders_solver import NestedBendersConfig, NestedBendersSolver
        if name == "NestedBendersSolver":
            return NestedBendersSolver
        return NestedBendersConfig
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
