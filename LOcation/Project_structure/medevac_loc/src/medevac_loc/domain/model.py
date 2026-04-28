"""Algebraic model -- solver-agnostic representation of a (MI)LP.

A `Model` is a value object describing variables, linear constraints, and a
linear objective. It does NOT know about Gurobi, scipy, PuLP, or any solver.
Adapters (in medevac_loc.adapters) compile a `Model` into solver-specific
form when needed.

Design notes
------------
* Variables are referenced by string keys constructed from a structured tag,
  e.g. ``"y_ccp[3]"`` or ``"q_I[2,5,7,1]"``. The `VariableIndex` keeps the
  bijection between these keys and integer column indices, which is what most
  numeric solvers want.
* Constraints are sparse: a `LinearConstraint` is a dict {var_key: coeff}
  plus sense and rhs. We avoid dense matrices in the domain layer entirely.
* Multiple objectives are handled by the use case (epsilon-constraint), not
  by the model -- a Model has exactly one objective at a time.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


class VarKind(str, Enum):
    BINARY = "binary"
    CONTINUOUS = "continuous"
    INTEGER = "integer"


class Sense(str, Enum):
    LE = "<="
    GE = ">="
    EQ = "=="


class ObjSense(str, Enum):
    MIN = "min"
    MAX = "max"


@dataclass(frozen=True)
class Variable:
    key: str
    kind: VarKind
    lb: float = 0.0
    ub: float = float("inf")


@dataclass(frozen=True)
class LinearConstraint:
    """sum_k coeffs[k] * var(k)  sense  rhs."""
    coeffs: Mapping[str, float]
    sense: Sense
    rhs: float
    name: str = ""


@dataclass(frozen=True)
class LinearObjective:
    coeffs: Mapping[str, float]
    sense: ObjSense
    constant: float = 0.0


@dataclass(frozen=True)
class Model:
    """A complete (MI)LP in solver-agnostic form."""
    variables: tuple[Variable, ...]
    constraints: tuple[LinearConstraint, ...]
    objective: LinearObjective
    metadata: Mapping[str, str] = field(default_factory=dict)

    @property
    def num_variables(self) -> int:
        return len(self.variables)

    @property
    def num_constraints(self) -> int:
        return len(self.constraints)

    @property
    def num_binary(self) -> int:
        return sum(1 for v in self.variables if v.kind == VarKind.BINARY)


# --------------------------------------------------------------------------- #
# Variable index -- mutable builder helper, NOT part of the frozen Model.
# Used while building a model. The resulting Model embeds variables as a tuple.
# --------------------------------------------------------------------------- #

class VariableIndex:
    """Mutable bijection: structured key -> position. Use only inside builders."""

    def __init__(self) -> None:
        self._vars: list[Variable] = []
        self._pos: dict[str, int] = {}

    def add(self, key: str, kind: VarKind,
            lb: float = 0.0, ub: float = float("inf")) -> str:
        if key in self._pos:
            raise ValueError(f"Duplicate variable key {key!r}")
        self._pos[key] = len(self._vars)
        self._vars.append(Variable(key, kind, lb, ub))
        return key

    def has(self, key: str) -> bool:
        return key in self._pos

    def keys(self) -> tuple[str, ...]:
        return tuple(self._pos.keys())

    def freeze(self) -> tuple[Variable, ...]:
        return tuple(self._vars)


# --------------------------------------------------------------------------- #
# Key naming helpers: keep the conventions consistent across builders/tests.
# --------------------------------------------------------------------------- #

def k_y_ccp(j: int) -> str:                          return f"y_ccp[{j}]"
def k_y_lz(k: int) -> str:                            return f"y_lz[{k}]"
def k_z(omega: str, i: int) -> str:                   return f"z_{omega}[{i}]"
def k_q_g(i: int, j: int, m: int, p: int) -> str:     return f"q_G[{i},{j},{m},{p}]"
def k_q_a(i: int, k: int, m: int, p: int) -> str:     return f"q_A[{i},{k},{m},{p}]"
def k_q_i(i: int, j: int, k: int, m: int,
          pg: int, pa: int) -> str:                   return f"q_I[{i},{j},{k},{m},{pg},{pa}]"
def k_f_a(src: int, dst: int) -> str:                 return f"f_a[{src},{dst}]"
def k_phi(k: int) -> str:                              return f"phi[{k}]"
def k_eta() -> str:                                    return "eta"  # maximin auxiliary
