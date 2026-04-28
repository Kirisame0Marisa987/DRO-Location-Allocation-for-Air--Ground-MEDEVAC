"""Domain layer -- pure, I/O-free core."""

from .entities import (
    Capacities, Costs, Edge, Instance, Network, Path, TimeConstants,
)
from .model import (
    LinearConstraint, LinearObjective, Model, ObjSense, Sense,
    Variable, VarKind, VariableIndex,
    k_eta, k_f_a, k_phi, k_q_a, k_q_g, k_q_i, k_y_ccp, k_y_lz, k_z,
)
from .scenarios import Scenario, ScenarioSet
from .solution import Metrics, RunResult, Solution, SolverResult, SolverStatus
from .builders import (
    ModelConfig, PathCatalog, RouteG, RouteA, RouteI,
    enumerate_routes_G, enumerate_routes_A, enumerate_routes_I,
    qg_key, qa_key, qi_key,
    build_deterministic_model,
)
from .metrics import compute_metrics
from .dro import apply_wasserstein_dro
from .cuts import Cut, make_optimality_cut, make_feasibility_cut, split_master_subproblem

__all__ = [
    "Capacities", "Costs", "Edge", "Instance", "Network", "Path", "TimeConstants",
    "LinearConstraint", "LinearObjective", "Model", "ObjSense", "Sense",
    "Variable", "VarKind", "VariableIndex",
    "k_eta", "k_f_a", "k_phi", "k_q_a", "k_q_g", "k_q_i", "k_y_ccp", "k_y_lz", "k_z",
    "Scenario", "ScenarioSet",
    "Metrics", "RunResult", "Solution", "SolverResult", "SolverStatus",
    "ModelConfig", "PathCatalog", "RouteG", "RouteA", "RouteI",
    "enumerate_routes_G", "enumerate_routes_A", "enumerate_routes_I",
    "qg_key", "qa_key", "qi_key",
    "build_deterministic_model",
    "compute_metrics",
]
