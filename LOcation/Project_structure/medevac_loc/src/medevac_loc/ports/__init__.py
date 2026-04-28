"""Cross-cutting ports: RNG, Clock, Store, Plotter, Logger.

All are minimal `Protocol`s. The domain only depends on these abstractions.
"""

from __future__ import annotations

from typing import Iterable, Mapping, Protocol, runtime_checkable

from medevac_loc.domain import RunResult


@runtime_checkable
class RNGPort(Protocol):
    """Random number generator. Sub-streams via `spawn` for parallelism."""

    def normal(self, mean: float, std: float, size: int | tuple[int, ...] = 1): ...
    def uniform(self, low: float, high: float, size: int | tuple[int, ...] = 1): ...
    def integers(self, low: int, high: int, size: int | tuple[int, ...] = 1): ...
    def spawn(self) -> "RNGPort": ...


@runtime_checkable
class ClockPort(Protocol):
    """Monotonic seconds since some epoch -- only used for timing measurements."""
    def now(self) -> float: ...


@runtime_checkable
class ResultStorePort(Protocol):
    def put(self, key: str, result: RunResult) -> None: ...
    def get(self, key: str) -> RunResult: ...
    def list(self, prefix: str = "") -> Iterable[str]: ...
    def has(self, key: str) -> bool: ...


@runtime_checkable
class PlotterPort(Protocol):
    """Emits visual artifacts. Adapter decides where they land (file, stdout, ...)."""
    def plot_network(self, *, instance, solution, out_path: str | None = None): ...
    def plot_convergence(self, *, ub_history, lb_history,
                         out_path: str | None = None): ...


@runtime_checkable
class LoggerPort(Protocol):
    """Structured event stream. Tests can capture & assert on emitted events."""
    def info(self, msg: str, **fields: object) -> None: ...
    def warn(self, msg: str, **fields: object) -> None: ...
    def event(self, name: str, **fields: object) -> None: ...
