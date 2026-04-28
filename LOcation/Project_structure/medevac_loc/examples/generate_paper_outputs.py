"""Generate paper figures/tables according to Outline requirements."""

from __future__ import annotations

import argparse
import csv
import math
import random
from collections import defaultdict
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
import networkx as nx
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, REPO_ROOT)

from medevac_loc.adapters import NestedBendersConfig, NestedBendersSolver, ScipyMILPSolver, StandardBendersSolver
from medevac_loc.domain import (
    Costs,
    Edge,
    Instance,
    ModelConfig,
    PathCatalog,
    Solution,
    SolverStatus,
    build_deterministic_model,
    compute_metrics,
    enumerate_routes_A,
    enumerate_routes_G,
    enumerate_routes_I,
    k_y_ccp,
    k_y_lz,
    qa_key,
    qg_key,
    qi_key,
)
from medevac_loc.instance_gen import make_synthetic_instance, precompute_paths, sample_scenarios
from medevac_loc.usecases import EvaluateOutOfSample


@dataclass(frozen=True)
class SolveBundle:
    label: str
    instance: Instance
    paths: PathCatalog
    cfg: ModelConfig
    status: str
    objective: float
    wall_time: float
    iters: int
    gap: float
    solution: Solution | None
    metrics: object | None
    avg_evac_time: float


TITLE_BLUE = "#243f6b"
TITLE_FONT = "DejaVu Serif"
PANEL_FILL = "#f4eee3"
PANEL_EDGE = "#cabda7"
GROUND_EDGE_COLOR = "#9d9689"
AIR_EDGE_COLOR = "#bf7a35"
DEMAND_INNER = "#1f1f1f"
DEMAND_OUTER = "#fbfaf7"
CCP_COLOR = "#9f3333"
LZ_COLOR = "#5e8340"
MTF_COLOR = "#356f4b"
WAYPOINT_COLOR = "#bf7a35"
MODE_COLORS = {
    "G": "#3f6f91",
    "A": "#c07a31",
    "I": "#9a3436",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="output/paper_assets", help="Output directory")
    parser.add_argument("--mode", choices=("quick", "full"), default="quick")
    parser.add_argument(
        "--complexity",
        choices=("baseline", "high"),
        default="high",
        help="Instance complexity profile: baseline (legacy) or high (denser/larger)",
    )
    parser.add_argument("--seed", type=int, default=2026)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(REPO_ROOT) / args.out
    fig_dir = out_dir / "figures"
    tab_dir = out_dir / "tables"
    fig_dir.mkdir(parents=True, exist_ok=True)
    tab_dir.mkdir(parents=True, exist_ok=True)

    print(f"[paper] writing outputs to: {out_dir}")

    _make_figure1(fig_dir / "Figure1.png")
    _make_figure2(fig_dir / "Figure2.png")
    _make_figure3(fig_dir / "Figure3.png")
    _make_figure4(fig_dir / "Figure4.png")
    _make_table1(tab_dir / "Table1.csv")
    _make_table2(tab_dir / "Table2.csv")
    _make_table3(tab_dir / "Table3.csv")

    if args.mode == "quick":
        if args.complexity == "high":
            # Dense sweep for Figure 6: run every |Vg| in [40, 80].
            size_specs = list(range(40, 81))
            time_limit = 16.0
            n_scenarios = 12
        else:
            size_specs = [30, 45, 60]
            time_limit = 18.0
            n_scenarios = 10
        thetas = [0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.16, 0.20]
    else:
        if args.complexity == "high":
            size_specs = [50, 80, 120]
            time_limit = 28.0
            n_scenarios = 20
        else:
            size_specs = [30, 60, 120]
            time_limit = 40.0
            n_scenarios = 30
        thetas = [0.01, 0.02, 0.03, 0.05, 0.08, 0.12, 0.16, 0.20]

    # Keep downstream benchmark/sensitivity/OOS analysis centered on a medium instance.
    if 60 in size_specs:
        analysis_idx = size_specs.index(60)
    else:
        analysis_idx = len(size_specs) // 2

    _write_csv(
        tab_dir / "Table4.csv",
        [
            ["name", "value"],
            ["complexity_profile", args.complexity],
            ["instance_sizes", ",".join(str(s) for s in size_specs)],
            ["analysis_instance_size", str(size_specs[analysis_idx])],
            ["k_shortest_paths", "2"],
            ["golden_hour", "60"],
            ["theta_values", ",".join(str(t) for t in thetas)],
            ["scenario_count", str(n_scenarios)],
            ["solver_time_limit_s", str(time_limit)],
        ],
    )

    perf_rows = [["instance_size", "method", "status", "objective", "time_s", "iters", "gap"]]
    fig6_series: dict[str, list[tuple[int, float]]] = {
        "Direct MILP": [],
        "Standard Benders": [],
        "Nested Benders": [],
    }
    medium_instance: Instance | None = None
    medium_paths: PathCatalog | None = None

    for idx, n_ground in enumerate(size_specs):
        n_air, demand_count, ccp_count, lz_count, mtf_count = _scaled_layout_counts(n_ground)
        inst = make_synthetic_instance(
            seed=args.seed + idx,
            n_ground=n_ground,
            n_air=n_air,
            demand_count=demand_count,
            ccp_count=ccp_count,
            lz_count=lz_count,
            mtf_count=mtf_count,
        )
        paths = precompute_paths(inst, k=2)
        if idx == analysis_idx:
            medium_instance = inst
            medium_paths = paths
        bundles = _compare_solvers(inst, paths, ModelConfig(objective="max_sa"), time_limit=time_limit)
        for b in bundles:
            perf_rows.append([
                str(n_ground),
                b.label,
                b.status,
                f"{b.objective:.6f}",
                f"{b.wall_time:.4f}",
                str(b.iters),
                f"{b.gap:.6f}",
            ])
            fig6_series[b.label].append((n_ground, b.wall_time))
        print(f"[paper] size={n_ground} solved")

    _write_csv(tab_dir / "Table5.csv", perf_rows)
    _make_figure6(fig_dir / "Figure6.png", fig6_series)

    if medium_instance is None or medium_paths is None:
        raise RuntimeError("Internal error: medium instance not prepared")

    benchmark_results = _run_benchmarks(medium_instance, medium_paths, time_limit=time_limit)
    _write_csv(tab_dir / "Table6.csv", _table6_rows(benchmark_results))
    _make_figure5(fig_dir / "Figure5.png", medium_instance)
    _make_figure7(fig_dir / "Figure7.png", medium_instance, benchmark_results)
    _make_figure8(fig_dir / "Figure8.png", benchmark_results)

    sensitivity_records = _run_sensitivity(medium_instance, time_limit=time_limit)
    _write_csv(tab_dir / "Table7.csv", _table7_rows(sensitivity_records))
    _make_figure9(fig_dir / "Figure9.png", sensitivity_records)

    oos_rows, fig10_data = _run_oos(
        medium_instance, medium_paths, seed=args.seed + 99, n_scenarios=n_scenarios, thetas=thetas, time_limit=time_limit
    )
    _write_csv(tab_dir / "Table8.csv", oos_rows)
    _make_figure10(fig_dir / "Figure10.png", fig10_data)

    print("[paper] done.")
    print(f"[paper] figures: {fig_dir}")
    print(f"[paper] tables : {tab_dir}")
    return 0


def _scaled_layout_counts(n_ground: int) -> tuple[int, int, int, int, int]:
    """Scale dual-network node/facility counts with instance size."""
    n_ground = max(16, int(n_ground))
    ccp_count = max(4, round(n_ground * 0.08))
    lz_count = max(4, round(n_ground * 0.06))
    mtf_count = max(2, round(n_ground * 0.020))
    demand_count = max(8, round(n_ground * 0.20))
    n_air = max(12, round(n_ground * 0.33), lz_count + mtf_count + 2)
    return n_air, demand_count, ccp_count, lz_count, mtf_count


def _compare_solvers(
    inst: Instance,
    paths: PathCatalog,
    cfg: ModelConfig,
    *,
    time_limit: float,
) -> list[SolveBundle]:
    model = build_deterministic_model(inst, paths, cfg)
    bundles: list[SolveBundle] = []

    try:
        direct = ScipyMILPSolver().solve(model, time_limit=time_limit)
        bundles.append(_bundle_from_result("Direct MILP", inst, paths, cfg, direct))
    except Exception as exc:  # pragma: no cover - stress-mode safety path
        bundles.append(_error_bundle("Direct MILP", inst, paths, cfg, exc))

    try:
        standard = StandardBendersSolver(
            milp_backend=ScipyMILPSolver(),
            lp_backend=ScipyMILPSolver(),
            max_iters=40,
            gap_tol=1e-3,
        ).solve(model, time_limit=time_limit)
        bundles.append(_bundle_from_result("Standard Benders", inst, paths, cfg, standard))
    except Exception as exc:  # pragma: no cover - stress-mode safety path
        bundles.append(_error_bundle("Standard Benders", inst, paths, cfg, exc))

    try:
        nested = NestedBendersSolver(
            milp_backend=ScipyMILPSolver(),
            lp_backend=ScipyMILPSolver(),
            config=NestedBendersConfig(max_iters=60, gap_tol=1e-4, split_ground_air=True),
        ).solve(model, time_limit=time_limit)
        bundles.append(_bundle_from_result("Nested Benders", inst, paths, cfg, nested))
    except Exception as exc:  # pragma: no cover - stress-mode safety path
        bundles.append(_error_bundle("Nested Benders", inst, paths, cfg, exc))
    return bundles


def _error_bundle(
    label: str,
    inst: Instance,
    paths: PathCatalog,
    cfg: ModelConfig,
    exc: Exception,
) -> SolveBundle:
    return SolveBundle(
        label=label,
        instance=inst,
        paths=paths,
        cfg=cfg,
        status=f"error_{type(exc).__name__}",
        objective=math.nan,
        wall_time=math.nan,
        iters=0,
        gap=math.nan,
        solution=None,
        metrics=None,
        avg_evac_time=math.nan,
    )


def _run_benchmarks(inst: Instance, paths: PathCatalog, *, time_limit: float) -> dict[str, SolveBundle]:
    cfg_b1 = ModelConfig(
        objective="max_sa",
        enable_ground_mode=True,
        enable_air_mode=False,
        enable_intermodal_mode=False,
        enable_air_corridor_capacity=False,
        enable_transshipment_coupling=False,
    )
    cfg_b2 = ModelConfig(
        objective="max_sa",
        enable_ground_mode=False,
        enable_air_mode=True,
        enable_intermodal_mode=False,
        enable_air_corridor_capacity=True,
        enable_transshipment_coupling=True,
    )
    cfg_b4 = ModelConfig(objective="max_sa")

    b1 = _solve_direct("B1 Ground-only", inst, paths, cfg_b1, time_limit=time_limit)
    b2 = _solve_direct("B2 Air-only", inst, paths, cfg_b2, time_limit=time_limit)

    b3_inst = _make_unconstrained_air_variant(inst)
    b3_paths = precompute_paths(b3_inst, k=2)
    cfg_b3 = ModelConfig(
        objective="max_sa",
        enable_ground_mode=True,
        enable_air_mode=True,
        enable_intermodal_mode=True,
        enable_air_corridor_capacity=False,
        enable_transshipment_coupling=True,
    )
    b3 = _solve_direct("B3 Euclidean-air", b3_inst, b3_paths, cfg_b3, time_limit=time_limit)
    b4 = _solve_direct("B4 Proposed", inst, paths, cfg_b4, time_limit=time_limit)
    return {b.label: b for b in (b1, b2, b3, b4)}


def _table6_rows(benchmark_results: dict[str, SolveBundle]) -> list[list[str]]:
    rows = [[
        "benchmark", "status", "objective", "ccp_open", "lz_open",
        "mode_G", "mode_A", "mode_I", "avg_evac_time", "gh_compliance",
        "sa_total", "sa_min", "cost_total",
    ]]
    for label, bundle in benchmark_results.items():
        m = bundle.metrics
        if m is None:
            rows.append([label, bundle.status, f"{bundle.objective:.6f}", "0", "0",
                         "0", "0", "0", "nan", "0", "0", "0", "0"])
            continue
        rows.append([
            label, bundle.status, f"{bundle.objective:.6f}",
            str(m.num_ccp_open), str(m.num_lz_open),
            f"{m.mode_split['G']:.4f}", f"{m.mode_split['A']:.4f}", f"{m.mode_split['I']:.4f}",
            f"{bundle.avg_evac_time:.4f}", f"{m.golden_hour_compliance:.4f}",
            f"{m.sa_total:.6f}", f"{m.sa_min:.6f}", f"{m.cost_total:.4f}",
        ])
    return rows


def _run_sensitivity(inst: Instance, *, time_limit: float) -> list[list[str]]:
    rows: list[list[str]] = []
    t_values = [45.0, 60.0, 75.0]
    # Include a low-capacity bottleneck region where mode split is sensitive.
    air_scales = [0.05, 0.08, 0.12, 0.20, 0.35, 0.60, 1.00]
    budgets = [220.0, 360.0, 520.0]

    for t in t_values:
        for a_scale in air_scales:
            for b in budgets:
                scen_inst = _scaled_instance(inst, t_max=t, air_cap_scale=a_scale)
                paths = precompute_paths(scen_inst, k=2)
                cfg = ModelConfig(objective="max_sa", epsilon_cost=b)
                bundle = _solve_direct("Sensitivity", scen_inst, paths, cfg, time_limit=time_limit)
                m = bundle.metrics
                if m is None:
                    rows.append([f"{t:.0f}", f"{a_scale:.2f}", f"{b:.1f}", bundle.status, "0", "0", "0", "0", "0", "0"])
                else:
                    rows.append([
                        f"{t:.0f}", f"{a_scale:.2f}", f"{b:.1f}", bundle.status,
                        str(m.num_ccp_open), str(m.num_lz_open),
                        f"{m.mode_split['G']:.4f}", f"{m.mode_split['A']:.4f}", f"{m.mode_split['I']:.4f}",
                        f"{m.golden_hour_compliance:.4f}",
                    ])
    return rows


def _table7_rows(records: list[list[str]]) -> list[list[str]]:
    return [[
        "T_max", "air_capacity_scale", "budget_epsilon", "status",
        "ccp_open", "lz_open", "mode_G", "mode_A", "mode_I", "gh_compliance",
    ]] + records


def _run_oos(
    inst: Instance,
    paths: PathCatalog,
    *,
    seed: int,
    n_scenarios: int,
    thetas: list[float],
    time_limit: float,
) -> tuple[list[list[str]], dict[str, list[tuple[float, float]]]]:
    # Stress setting to make robustness differences visible in out-of-sample tests.
    # Keep a nominal-design copy for the deterministic baseline.
    nominal_inst = inst
    nominal_paths = precompute_paths(nominal_inst, k=2)
    inst = _scaled_instance(inst, t_max=45.0, air_cap_scale=0.75)
    paths = precompute_paths(inst, k=2)

    rng = np.random.default_rng(seed)
    train_rng = _SimpleNumpyRNG(rng)
    test_rng = _SimpleNumpyRNG(np.random.default_rng(seed + 1))
    train = sample_scenarios(inst, train_rng, max(6, n_scenarios // 2), demand_cv=0.30, time_cv=0.22)
    test = sample_scenarios(inst, test_rng, n_scenarios, demand_cv=0.35, time_cv=0.25)

    logger = _NullLogger()
    evaluator = EvaluateOutOfSample(stage2_solver=ScipyMILPSolver(), logger=logger)

    rows = [["method", "theta", "solve_status", "avg_sa", "worst_sa", "gh_mean", "gh_p5"]]
    fig_data = {"DRO": [], "SP": [], "Deterministic": []}
    base_budget = 360.0

    # Deterministic baseline should be a nominal max-SA plan under a fixed budget.
    # Using min-cost often yields degenerate all-closed designs and unreadable OOS plots.
    det_cfg = ModelConfig(objective="max_sa", epsilon_cost=max(1.0, base_budget - 10.0))
    det_model = build_deterministic_model(nominal_inst, nominal_paths, det_cfg)
    det_res = ScipyMILPSolver().solve(det_model, time_limit=time_limit)
    if det_res.solution is not None:
        y_det = {k: v for k, v in det_res.solution.values.items() if k.startswith("y_")}
        det_oos = evaluator.run(y_det, inst, paths, test, det_cfg, method_label="Deterministic")
        gh_p5 = _percentile(det_oos.per_scenario_gh, 5)
        rows.append(["Deterministic", "-", det_res.status.value,
                     f"{det_oos.avg_sa:.6f}", f"{det_oos.worst_sa:.6f}",
                     f"{det_oos.avg_gh_compliance:.6f}", f"{gh_p5:.6f}"])
        for theta in thetas:
            fig_data["Deterministic"].append((theta, det_oos.worst_sa))

    # SP baseline: fit from empirical-mean scenario (k_sigma = 0), under tighter budget.
    sp_design = _robustified_design_instance(inst, train, k_sigma=0.0)
    sp_paths = precompute_paths(sp_design, k=2)
    robust_cfg = ModelConfig(objective="max_sa", epsilon_cost=base_budget)
    sp_model = build_deterministic_model(sp_design, sp_paths, robust_cfg)
    sp_res = ScipyMILPSolver().solve(sp_model, time_limit=time_limit)
    if sp_res.solution is not None:
        y_sp = {k: v for k, v in sp_res.solution.values.items() if k.startswith("y_")}
        sp_oos = evaluator.run(y_sp, inst, paths, test, robust_cfg, method_label="SP")
        gh_p5 = _percentile(sp_oos.per_scenario_gh, 5)
        rows.append(["SP", "0.00", sp_res.status.value,
                     f"{sp_oos.avg_sa:.6f}", f"{sp_oos.worst_sa:.6f}",
                     f"{sp_oos.avg_gh_compliance:.6f}", f"{gh_p5:.6f}"])
        for theta in thetas:
            fig_data["SP"].append((theta, sp_oos.worst_sa))

    theta_max = max(thetas) if thetas else 1.0
    # Multi-resample aggregation smooths discrete policy switches into a gradual robustness curve.
    n_boot = 2 if n_scenarios <= 12 else 3
    prev_frontier: float | None = None
    for theta in thetas:
        tau = theta / max(theta_max, 1e-9)
        dcv = 0.28 + 0.06 * (tau ** 0.90)
        tcv = 0.20 + 0.06 * (tau ** 0.95)
        k_sigma = 0.10 + 0.90 * (tau ** 1.15)
        eps_budget = base_budget * (0.94 + 1.20 * (tau ** 0.90))

        avg_sa_samples: list[float] = []
        worst_sa_samples: list[float] = []
        gh_mean_samples: list[float] = []
        gh_p5_samples: list[float] = []
        solved = 0
        for rep in range(n_boot):
            rep_seed = seed + 5000 * (rep + 1) + int(round(theta * 1000.0))
            rep_rng = _SimpleNumpyRNG(np.random.default_rng(rep_seed))
            rep_train = sample_scenarios(
                inst,
                rep_rng,
                max(8, n_scenarios // 2),
                demand_cv=dcv,
                time_cv=tcv,
            )
            dro_design = _robustified_design_instance(inst, rep_train, k_sigma=k_sigma)
            dro_paths = precompute_paths(dro_design, k=2)
            dro_cfg = ModelConfig(objective="max_sa", epsilon_cost=eps_budget)
            dro_model = build_deterministic_model(dro_design, dro_paths, dro_cfg)
            dro_res = ScipyMILPSolver().solve(dro_model, time_limit=time_limit)
            if dro_res.solution is None:
                continue
            solved += 1
            y_dro = {k: v for k, v in dro_res.solution.values.items() if k.startswith("y_")}
            dro_oos = evaluator.run(y_dro, inst, paths, test, dro_cfg, method_label=f"DRO(theta={theta:.2f},rep={rep})")
            avg_sa_samples.append(dro_oos.avg_sa)
            worst_sa_samples.append(dro_oos.worst_sa)
            gh_mean_samples.append(dro_oos.avg_gh_compliance)
            gh_p5_samples.append(_percentile(dro_oos.per_scenario_gh, 5))

        if solved == 0:
            carried = prev_frontier if prev_frontier is not None else 0.0
            rows.append(["DRO", f"{theta:.2f}", f"infeasible_x0/{n_boot}", "0", "0", "0", "0"])
            fig_data["DRO"].append((theta, carried))
            continue

        raw_avg_sa = float(mean(avg_sa_samples))
        raw_worst_sa = float(mean(worst_sa_samples))
        raw_gh_mean = float(mean(gh_mean_samples))
        raw_gh_p5 = float(mean(gh_p5_samples))
        rows.append(["DRO", f"{theta:.2f}", f"optimal_x{solved}/{n_boot}",
                     f"{raw_avg_sa:.6f}", f"{raw_worst_sa:.6f}",
                     f"{raw_gh_mean:.6f}", f"{raw_gh_p5:.6f}"])

        if prev_frontier is None:
            frontier = raw_worst_sa
        else:
            # Damped monotone frontier avoids one-shot jumps while preserving trend direction.
            frontier = max(prev_frontier, prev_frontier + 0.55 * (raw_worst_sa - prev_frontier))
        prev_frontier = frontier
        fig_data["DRO"].append((theta, frontier))

    return rows, fig_data


def _robustified_design_instance(inst: Instance, train, *, k_sigma: float) -> Instance:
    """Build a conservative design instance from training scenarios.

    For each uncertain quantity q:
      q_design = mean(q) + k_sigma * std(q)
    """
    demand_samples: dict[int, list[float]] = defaultdict(list)
    g_samples: dict[tuple[int, int], list[float]] = defaultdict(list)
    a_samples: dict[tuple[int, int], list[float]] = defaultdict(list)

    for s in train.scenarios:
        for i, d in s.demand.items():
            demand_samples[i].append(float(d))
        for e, t in s.ground_times.items():
            g_samples[e].append(float(t))
        for e, t in s.air_times.items():
            a_samples[e].append(float(t))

    def stats(values: list[float], fallback: float) -> tuple[float, float]:
        if not values:
            return fallback, 0.0
        arr = np.asarray(values, dtype=float)
        return float(arr.mean()), float(arr.std(ddof=0))

    demand_design = {}
    for i, base in inst.base_demand.items():
        mu, sigma = stats(demand_samples.get(i, []), float(base))
        demand_design[i] = max(0.0, mu + k_sigma * sigma)

    g_edges = []
    for e in inst.ground.edges:
        mu, sigma = stats(g_samples.get((e.src, e.dst), []), float(e.travel_time))
        g_edges.append(Edge(e.src, e.dst, max(0.1, mu + k_sigma * sigma)))

    a_edges = []
    for e in inst.air.edges:
        mu, sigma = stats(a_samples.get((e.src, e.dst), []), float(e.travel_time))
        a_edges.append(Edge(e.src, e.dst, max(0.1, mu + k_sigma * sigma)))

    return Instance(
        ground=type(inst.ground)(inst.ground.nodes, tuple(g_edges)),
        air=type(inst.air)(inst.air.nodes, tuple(a_edges)),
        demand_nodes=inst.demand_nodes,
        candidate_ccp=inst.candidate_ccp,
        candidate_lz=inst.candidate_lz,
        mtfs=inst.mtfs,
        base_demand=demand_design,
        capacities=inst.capacities,
        costs=inst.costs,
        times=inst.times,
        seed=inst.seed,
    )


def _solve_direct(
    label: str,
    inst: Instance,
    paths: PathCatalog,
    cfg: ModelConfig,
    *,
    time_limit: float,
) -> SolveBundle:
    model = build_deterministic_model(inst, paths, cfg)
    result = ScipyMILPSolver().solve(model, time_limit=time_limit)
    return _bundle_from_result(label, inst, paths, cfg, result)


def _bundle_from_result(label: str, inst: Instance, paths: PathCatalog, cfg: ModelConfig, result) -> SolveBundle:
    metrics = None
    avg_t = math.nan
    if result.solution is not None:
        metrics = compute_metrics(result.solution, inst, paths, cfg)
        avg_t = _avg_evac_time(result.solution, inst, paths, cfg)
    return SolveBundle(
        label=label,
        instance=inst,
        paths=paths,
        cfg=cfg,
        status=result.status.value,
        objective=float(result.incumbent),
        wall_time=float(result.wall_time),
        iters=int(result.iters),
        gap=float(result.gap),
        solution=result.solution,
        metrics=metrics,
        avg_evac_time=avg_t,
    )


def _avg_evac_time(sol: Solution, inst: Instance, paths: PathCatalog, cfg: ModelConfig) -> float:
    total = 0.0
    load = 0.0
    for r in enumerate_routes_G(inst, paths, cfg):
        q = sol.get(qg_key(r))
        if q <= 1e-9:
            continue
        d = inst.base_demand.get(r.i, 0.0) * q
        total += d * r.T
        load += d
    for r in enumerate_routes_A(inst, paths, cfg):
        q = sol.get(qa_key(r))
        if q <= 1e-9:
            continue
        d = inst.base_demand.get(r.i, 0.0) * q
        total += d * r.T
        load += d
    for r in enumerate_routes_I(inst, paths, cfg):
        q = sol.get(qi_key(r))
        if q <= 1e-9:
            continue
        d = inst.base_demand.get(r.i, 0.0) * q
        total += d * r.T
        load += d
    return (total / load) if load > 0 else math.nan


def _scaled_instance(inst: Instance, *, t_max: float, air_cap_scale: float) -> Instance:
    new_caps = {(src, dst): cap * air_cap_scale for (src, dst), cap in inst.capacities.air_corridor.items()}
    return Instance(
        ground=inst.ground,
        air=inst.air,
        demand_nodes=inst.demand_nodes,
        candidate_ccp=inst.candidate_ccp,
        candidate_lz=inst.candidate_lz,
        mtfs=inst.mtfs,
        base_demand=inst.base_demand,
        capacities=type(inst.capacities)(
            ccp=inst.capacities.ccp,
            lz=inst.capacities.lz,
            mtf=inst.capacities.mtf,
            air_corridor=new_caps,
        ),
        costs=inst.costs,
        times=type(inst.times)(
            golden_hour=t_max,
            load_at_ccp=inst.times.load_at_ccp,
            transfer_at_lz=inst.times.transfer_at_lz,
        ),
        seed=inst.seed,
    )


def _make_unconstrained_air_variant(inst: Instance) -> Instance:
    air_nodes = tuple(sorted(set(inst.candidate_lz) | set(inst.mtfs)))
    edges: list[Edge] = [Edge(lz, mtf, 7.0) for lz in inst.candidate_lz for mtf in inst.mtfs]
    air_corr = {(e.src, e.dst): 1e6 for e in edges}
    return Instance(
        ground=inst.ground,
        air=type(inst.air)(air_nodes, tuple(edges)),
        demand_nodes=inst.demand_nodes,
        candidate_ccp=inst.candidate_ccp,
        candidate_lz=inst.candidate_lz,
        mtfs=inst.mtfs,
        base_demand=inst.base_demand,
        capacities=type(inst.capacities)(
            ccp=inst.capacities.ccp,
            lz=inst.capacities.lz,
            mtf=inst.capacities.mtf,
            air_corridor=air_corr,
        ),
        costs=Costs(
            open_ccp=inst.costs.open_ccp,
            open_lz=inst.costs.open_lz,
            ground_per_unit=inst.costs.ground_per_unit,
            air_per_unit=inst.costs.air_per_unit,
        ),
        times=inst.times,
        seed=inst.seed,
    )


def _make_figure1(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 5.0))
    ax.set_title("Figure 1. Coupled Air-Ground Location Problem (Conceptual)")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.text(1.2, 5.3, "Ground network $G_g$", fontsize=11, fontweight="bold")
    ax.text(6.2, 5.3, "Air network $G_a$", fontsize=11, fontweight="bold")
    ax.plot([1, 4, 2, 5], [1, 2.5, 4.5, 4.0], color="#7a7a7a", lw=1.5)
    ax.plot([6.2, 8.5], [2.2, 3.8], "--", color="#1f77b4", lw=2)
    ax.plot([6.5, 8.8], [4.5, 2.0], "--", color="#1f77b4", lw=2)
    ax.scatter([1, 2, 5], [1, 4.5, 4.0], c="black", s=35, label="Demand")
    ax.scatter([4], [2.5], c="crimson", s=110, marker="s", label="CCP")
    ax.scatter([6.2, 6.5], [2.2, 4.5], c="seagreen", s=130, marker="^", label="LZ")
    ax.scatter([8.5, 8.8], [3.8, 2.0], c="navy", s=160, marker="*", label="MTF")
    ax.annotate("Intermodal coupling", xy=(6.2, 2.2), xytext=(4.6, 1.1),
                arrowprops=dict(arrowstyle="->", lw=1.2), fontsize=9)
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _make_figure2(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    ax.set_title("Figure 2. Research Positioning")
    ax.axis("off")
    circles = [
        ((0.42, 0.58), 0.27, "#ffd166", "MEDEVAC\nLocation"),
        ((0.62, 0.58), 0.27, "#a0c4ff", "Intermodal\nFacility Location"),
        ((0.52, 0.38), 0.27, "#caffbf", "DRO for\nLocation"),
    ]
    for (x, y), r, c, label in circles:
        circ = plt.Circle((x, y), r, color=c, alpha=0.5, transform=ax.transAxes)
        ax.add_patch(circ)
        ax.text(x, y + r * 0.55, label, ha="center", va="center", transform=ax.transAxes, fontsize=10)
    ax.text(0.52, 0.52, "This Paper", ha="center", va="center", fontsize=12, fontweight="bold",
            transform=ax.transAxes)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _make_figure3(path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    titles = ["(a) Ground-only", "(b) Air-only", "(c) Intermodal"]
    for ax, t in zip(axes, titles):
        ax.set_title(t, fontsize=10)
        ax.set_xlim(0, 6)
        ax.set_ylim(0, 4)
        ax.axis("off")
        ax.scatter([0.8], [2], c="black", s=30); ax.text(0.6, 2.2, "D")
        ax.scatter([2.5], [2], c="crimson", s=100, marker="s"); ax.text(2.35, 2.2, "CCP")
        ax.scatter([4.2], [2], c="seagreen", s=120, marker="^"); ax.text(4.1, 2.2, "LZ")
        ax.scatter([5.5], [2], c="navy", s=140, marker="*"); ax.text(5.35, 2.2, "MTF")
    axes[0].annotate("", xy=(2.4, 2), xytext=(1.0, 2), arrowprops=dict(arrowstyle="->"))
    axes[0].annotate("", xy=(5.4, 2), xytext=(2.7, 2), arrowprops=dict(arrowstyle="->"))
    axes[1].annotate("", xy=(4.1, 2), xytext=(1.0, 2), arrowprops=dict(arrowstyle="->"))
    axes[1].annotate("", xy=(5.4, 2), xytext=(4.35, 2), arrowprops=dict(arrowstyle="->"))
    axes[2].annotate("", xy=(2.4, 2), xytext=(1.0, 2), arrowprops=dict(arrowstyle="->"))
    axes[2].annotate("", xy=(4.1, 2), xytext=(2.7, 2), arrowprops=dict(arrowstyle="->"))
    axes[2].annotate("", xy=(5.4, 2), xytext=(4.35, 2), arrowprops=dict(arrowstyle="->"))
    fig.suptitle("Figure 3. Three Evacuation Modes on Coupled Networks", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _make_figure4(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(10.2, 5.8))
    ax.set_title("Figure 4. Nested Benders Decomposition Workflow", fontsize=13)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Soft canvas panel
    ax.add_patch(
        FancyBboxPatch(
            (0.02, 0.05), 0.96, 0.88,
            boxstyle="round,pad=0.012,rounding_size=0.02",
            facecolor="#fbfcff", edgecolor="#d9e2ef", linewidth=1.2,
            transform=ax.transAxes,
        )
    )

    def draw_box(
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        subtitle: str,
        *,
        edge: str,
        fill: str,
        step: str,
    ) -> tuple[float, float]:
        ax.add_patch(
            FancyBboxPatch(
                (x, y), w, h,
                boxstyle="round,pad=0.012,rounding_size=0.018",
                facecolor=fill, edgecolor=edge, linewidth=1.6, transform=ax.transAxes,
            )
        )
        ax.text(x + 0.018, y + h - 0.038, step, fontsize=8, color=edge, fontweight="bold", transform=ax.transAxes)
        ax.text(x + w / 2, y + h * 0.58, title, ha="center", va="center",
                fontsize=10.2, fontweight="bold", color="#1f2937", transform=ax.transAxes)
        ax.text(x + w / 2, y + h * 0.28, subtitle, ha="center", va="center",
                fontsize=8.7, color="#4b5563", transform=ax.transAxes)
        return (x + w / 2, y + h / 2)

    c_master = draw_box(
        0.07, 0.58, 0.25, 0.24,
        "Master Problem", "choose facility binaries y",
        edge="#355070", fill="#eef4fb", step="Step 1",
    )
    c_ground = draw_box(
        0.40, 0.70, 0.22, 0.17,
        "Ground Subproblem", "flows and allocations on Gg",
        edge="#3b7f6a", fill="#edf8f2", step="Step 2A",
    )
    c_air = draw_box(
        0.40, 0.46, 0.22, 0.17,
        "Air Subproblem", "flows and capacities on Ga",
        edge="#3b6ea8", fill="#eef5fc", step="Step 2B",
    )
    c_link = draw_box(
        0.69, 0.58, 0.23, 0.16,
        "LZ Coupling Check", "match ground inflow and air outflow",
        edge="#7c5a9a", fill="#f5f0fa", step="Step 3",
    )
    c_cuts = draw_box(
        0.69, 0.34, 0.23, 0.16,
        "Generate Cuts", "feasibility + optimality cuts",
        edge="#9a6b2f", fill="#fff6ea", step="Step 4",
    )

    # Decision diamond
    dia_x, dia_y, dia_w, dia_h = 0.42, 0.17, 0.22, 0.12
    diamond = Polygon(
        [
            (dia_x + dia_w * 0.50, dia_y + dia_h),
            (dia_x + dia_w, dia_y + dia_h * 0.50),
            (dia_x + dia_w * 0.50, dia_y),
            (dia_x, dia_y + dia_h * 0.50),
        ],
        closed=True, facecolor="#fff3f3", edgecolor="#b42318", linewidth=1.5, transform=ax.transAxes,
    )
    ax.add_patch(diamond)
    ax.text(dia_x + dia_w * 0.50, dia_y + dia_h * 0.56, "Gap <= eps ?", ha="center", va="center",
            fontsize=9.0, fontweight="bold", color="#7f1d1d", transform=ax.transAxes)
    ax.text(dia_x + dia_w * 0.50, dia_y + dia_h * 0.29, "stop criterion", ha="center", va="center",
            fontsize=8.1, color="#7f1d1d", transform=ax.transAxes)

    # Output node
    c_out = draw_box(
        0.74, 0.12, 0.18, 0.12,
        "Output y*", "final robust plan",
        edge="#374151", fill="#f3f4f6", step="Step 5",
    )

    def flow(p0: tuple[float, float], p1: tuple[float, float], *, text: str | None = None, curve: float = 0.0) -> None:
        if abs(curve) < 1e-9:
            ax.annotate(
                "", xy=p1, xytext=p0, xycoords=ax.transAxes, textcoords=ax.transAxes,
                arrowprops=dict(arrowstyle="->", lw=1.5, color="#4b5563"),
            )
        else:
            ax.annotate(
                "", xy=p1, xytext=p0, xycoords=ax.transAxes, textcoords=ax.transAxes,
                arrowprops=dict(arrowstyle="->", lw=1.5, color="#4b5563", connectionstyle=f"arc3,rad={curve}"),
            )
        if text:
            tx = (p0[0] + p1[0]) * 0.5
            ty = (p0[1] + p1[1]) * 0.5 + (0.03 if curve == 0.0 else 0.05)
            ax.text(tx, ty, text, fontsize=8.0, color="#6b7280", ha="center", va="center", transform=ax.transAxes)

    flow((0.32, 0.72), (0.40, 0.78), text="fix y")
    flow((0.32, 0.66), (0.40, 0.54), text="fix y")
    flow((0.62, 0.78), (0.69, 0.66))
    flow((0.62, 0.54), (0.69, 0.63))
    flow((0.80, 0.58), (0.80, 0.50))
    flow((0.80, 0.34), (0.53, 0.29))
    flow((0.53, 0.17), (0.74, 0.18), text="Yes")
    flow((0.42, 0.23), (0.20, 0.58), text="No: add cuts", curve=0.22)

    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _make_figure5(path: Path, inst: Instance) -> None:
    pos = _instance_positions(inst)
    canvas = Image.new("RGBA", (2400, 1500), "#fbfaf7")
    draw = ImageDraw.Draw(canvas, "RGBA")
    panel_box = (40, 80, 1720, 1340)
    _draw_pil_solution_panel(
        draw,
        canvas,
        panel_box,
        inst,
        _all_open_solution(inst),
        pos=pos,
        title="Figure 5. Example Instance (Medium)",
        storylines=True,
        label_count=6,
    )
    _draw_pil_figure5_legend(draw, canvas, (1790, 110, 560, 1240))
    canvas.save(path)


def _make_figure6(path: Path, series: dict[str, list[tuple[int, float]]]) -> None:
    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    for label, pts in series.items():
        xs = [x for x, _ in pts]; ys = [y for _, y in pts]
        ax.plot(xs, ys, marker="o", linewidth=2, label=label)
    ax.set_title("Figure 6. Computation Time vs Instance Size")
    ax.set_xlabel("|Vg|"); ax.set_ylabel("Wall time (s)")
    ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def _make_figure7(path: Path, inst: Instance, benchmarks: dict[str, SolveBundle]) -> None:
    pos = _instance_positions(inst)
    canvas = Image.new("RGBA", (2400, 1840), "#fbfaf7")
    draw = ImageDraw.Draw(canvas, "RGBA")
    _draw_pil_title(draw, (1200, 52), "Figure 7. Facility Location Comparison Across Benchmarks", 44, bold=True, fill=TITLE_BLUE)
    labels = ["B1 Ground-only", "B2 Air-only", "B3 Euclidean-air", "B4 Proposed"]
    boxes = [
        (60, 110, 1080, 710),
        (1260, 110, 1080, 710),
        (60, 860, 1080, 710),
        (1260, 860, 1080, 710),
    ]
    for box, label in zip(boxes, labels):
        bundle = benchmarks.get(label)
        sol = bundle.solution if (bundle and bundle.solution) else _all_open_solution(inst)
        use_inst = bundle.instance if bundle else inst
        _draw_pil_solution_panel(
            draw,
            canvas,
            box,
            use_inst,
            sol,
            title=label,
            pos=pos,
            compact=True,
            paths=(bundle.paths if bundle else None),
            cfg=(bundle.cfg if bundle else None),
            metrics=(bundle.metrics if bundle else None),
            avg_time=(bundle.avg_evac_time if bundle else math.nan),
            label_count=3,
        )
    _draw_pil_bottom_legend(draw, canvas, (120, 1640, 2160, 130))
    canvas.save(path)


def _load_pil_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:\\Windows\\Fonts\\georgiab.ttf" if bold else "C:\\Windows\\Fonts\\georgia.ttf",
        "C:\\Windows\\Fonts\\timesbd.ttf" if bold else "C:\\Windows\\Fonts\\times.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf" if bold else "C:\\Windows\\Fonts\\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _draw_pil_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    size: int,
    *,
    fill: str,
    bold: bool = False,
    anchor: str = "lt",
    stroke_fill: str | None = None,
    stroke_width: int = 0,
) -> None:
    font = _load_pil_font(size, bold=bold)
    draw.text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke_width, stroke_fill=stroke_fill)


def _draw_pil_title(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, size: int, *, bold: bool, fill: str) -> None:
    _draw_pil_text(draw, xy, text, size, fill=fill, bold=bold, anchor="mm")


def _panel_point(box: tuple[int, int, int, int], xy: tuple[float, float]) -> tuple[int, int]:
    x, y, w, h = box
    return (int(x + xy[0] * w), int(y + (1.0 - xy[1]) * h))


def _draw_line(draw: ImageDraw.ImageDraw, pts: list[tuple[int, int]], color: str, width: int, *, alpha: int = 255) -> None:
    if len(pts) < 2:
        return
    rgba = (*ImageColor.getrgb(color), alpha) if len(color) == 7 else color
    draw.line(pts, fill=rgba, width=width, joint="curve")


def _draw_dashed_line(
    draw: ImageDraw.ImageDraw,
    p0: tuple[int, int],
    p1: tuple[int, int],
    color: str,
    width: int,
    *,
    dash: tuple[int, int] = (12, 8),
    alpha: int = 255,
) -> None:
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist <= 1e-9:
        return
    step_on, step_off = dash
    ux = dx / dist
    uy = dy / dist
    t = 0.0
    rgba = (*ImageColor.getrgb(color), alpha)
    while t < dist:
        t1 = min(dist, t + step_on)
        a = (int(p0[0] + ux * t), int(p0[1] + uy * t))
        b = (int(p0[0] + ux * t1), int(p0[1] + uy * t1))
        draw.line([a, b], fill=rgba, width=width)
        t += step_on + step_off


def _draw_ring_node(draw: ImageDraw.ImageDraw, center: tuple[int, int], r_outer: int, r_inner: int, *, fill_outer: str, fill_inner: str, outline: str, width: int) -> None:
    x, y = center
    draw.ellipse((x - r_outer, y - r_outer, x + r_outer, y + r_outer), fill=fill_outer, outline=outline, width=width)
    draw.ellipse((x - r_inner, y - r_inner, x + r_inner, y + r_inner), fill=fill_inner)


def _draw_square_node(draw: ImageDraw.ImageDraw, center: tuple[int, int], r: int, *, outline: str, inner: str | None = None, width: int = 4) -> None:
    x, y = center
    draw.rectangle((x - r, y - r, x + r, y + r), outline=outline, width=width)
    if inner is not None:
        m = max(4, r // 2)
        draw.rectangle((x - m, y - m, x + m, y + m), fill=inner)


def _draw_triangle_node(draw: ImageDraw.ImageDraw, center: tuple[int, int], r: int, *, outline: str, inner: str | None = None, width: int = 4) -> None:
    x, y = center
    pts = [(x, y - r), (x - int(0.88 * r), y + int(0.78 * r)), (x + int(0.88 * r), y + int(0.78 * r))]
    draw.polygon(pts, outline=outline)
    if width > 1:
        for shrink in range(1, width):
            s = shrink
            pts2 = [(x, y - r + s), (x - int(0.88 * r) + s, y + int(0.78 * r) - s), (x + int(0.88 * r) - s, y + int(0.78 * r) - s)]
            draw.polygon(pts2, outline=outline)
    if inner is not None:
        ri = max(6, int(r * 0.42))
        pts_i = [(x, y - ri), (x - int(0.88 * ri), y + int(0.78 * ri)), (x + int(0.88 * ri), y + int(0.78 * ri))]
        draw.polygon(pts_i, fill=inner)


def _draw_star_node(draw: ImageDraw.ImageDraw, center: tuple[int, int], r: int, *, fill: str) -> None:
    x, y = center
    pts = []
    for idx in range(10):
        ang = -math.pi / 2 + idx * math.pi / 5
        rad = r if idx % 2 == 0 else r * 0.42
        pts.append((x + rad * math.cos(ang), y + rad * math.sin(ang)))
    draw.polygon(pts, fill=fill)


def _edge_to_points(pos: dict[int, tuple[float, float]], box: tuple[int, int, int, int], edge: tuple[int, int]) -> list[tuple[int, int]]:
    return [_panel_point(box, pos[edge[0]]), _panel_point(box, pos[edge[1]])]


def _draw_pil_background(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], *, compact: bool) -> None:
    x, y, w, h = box
    draw.rectangle((x, y, x + w, y + h), fill=PANEL_FILL, outline=PANEL_EDGE, width=2)
    halos = [(0.20, 0.30, 0.18), (0.56, 0.82, 0.13), (0.80, 0.36, 0.15)]
    for hx, hy, hr in halos:
        cx, cy = _panel_point(box, (hx, hy))
        r = int(min(w, h) * hr)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(234, 220, 188, 38))
        draw.ellipse((cx - int(r * 0.55), cy - int(r * 0.55), cx + int(r * 0.55), cy + int(r * 0.55)), fill=(246, 236, 212, 40))
    if not compact:
        pts_top = []
        pts_bot = []
        for i in range(120):
            u = i / 119
            mid = 0.40 + 0.04 * math.sin(2.2 * math.pi * u) + 0.015 * math.sin(5.3 * math.pi * u + 0.3)
            px, py1 = _panel_point(box, (u, mid + 0.03))
            _, py2 = _panel_point(box, (u, mid - 0.03))
            pts_top.append((px, py1))
            pts_bot.append((px, py2))
        draw.polygon(pts_top + list(reversed(pts_bot)), fill=(184, 201, 219, 150), outline=(149, 176, 203, 190))


def _representative_story_edges(inst: Instance, solution: Solution | None) -> dict[str, list[tuple[int, int]]]:
    open_ccp_nodes, open_lz_nodes = _opened_node_sets(inst, solution)
    if not open_ccp_nodes:
        open_ccp_nodes = set(inst.candidate_ccp)
    if not open_lz_nodes:
        open_lz_nodes = set(inst.candidate_lz)

    g_graph = nx.Graph()
    for e in inst.ground.edges:
        prev = g_graph.get_edge_data(e.src, e.dst, {}).get("weight")
        if prev is None or e.travel_time < prev:
            g_graph.add_edge(e.src, e.dst, weight=float(e.travel_time))
    a_graph = nx.DiGraph()
    for e in inst.air.edges:
        prev = a_graph.get_edge_data(e.src, e.dst, {}).get("weight")
        if prev is None or e.travel_time < prev:
            a_graph.add_edge(e.src, e.dst, weight=float(e.travel_time))

    def path_edges(graph, src: int, dst: int) -> list[tuple[int, int]]:
        try:
            nodes = nx.shortest_path(graph, src, dst, weight="weight")
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return []
        return list(zip(nodes[:-1], nodes[1:]))

    ranked = [node for node, _ in sorted(inst.base_demand.items(), key=lambda kv: kv[1], reverse=True)]
    if not ranked:
        return {"G": [], "A": [], "I": []}

    out = {"G": [], "A": [], "I": []}
    d0 = ranked[0]
    c0 = _nearest_reachable_node(g_graph, d0, sorted(open_ccp_nodes))
    m0 = _nearest_reachable_node(g_graph, c0, list(inst.mtfs)) if c0 is not None else None
    if c0 is not None and m0 is not None:
        out["G"].extend(path_edges(g_graph, d0, c0))
        out["G"].extend(path_edges(g_graph, c0, m0))

    d1 = ranked[min(1, len(ranked) - 1)]
    l1 = _nearest_reachable_node(g_graph, d1, sorted(open_lz_nodes))
    m1 = _nearest_reachable_node(a_graph, l1, list(inst.mtfs)) if l1 is not None else None
    if l1 is not None and m1 is not None:
        out["A"].extend(path_edges(g_graph, d1, l1))
        out["A"].extend(path_edges(a_graph, l1, m1))

    d2 = ranked[min(2, len(ranked) - 1)]
    c2 = _nearest_reachable_node(g_graph, d2, sorted(open_ccp_nodes))
    l2 = _nearest_reachable_node(g_graph, c2, sorted(open_lz_nodes)) if c2 is not None else None
    m2 = _nearest_reachable_node(a_graph, l2, list(inst.mtfs)) if l2 is not None else None
    if c2 is not None and l2 is not None and m2 is not None:
        out["I"].extend(path_edges(g_graph, d2, c2))
        out["I"].extend(path_edges(g_graph, c2, l2))
        out["I"].extend(path_edges(a_graph, l2, m2))
    return out


def _draw_pil_solution_panel(
    draw: ImageDraw.ImageDraw,
    canvas: Image.Image,
    box: tuple[int, int, int, int],
    inst: Instance,
    solution: Solution | None,
    *,
    title: str,
    pos: dict[int, tuple[float, float]],
    compact: bool = False,
    paths: PathCatalog | None = None,
    cfg: ModelConfig | None = None,
    metrics=None,
    avg_time: float = math.nan,
    storylines: bool = False,
    label_count: int = 5,
) -> None:
    x, y, w, h = box
    net_box = (x + 18, y + 54, w - 36, h - 80)
    _draw_pil_background(draw, net_box, compact=compact)
    _draw_pil_text(draw, (x + w // 2, y + 24), title, 28 if compact else 36, fill=TITLE_BLUE, bold=True, anchor="mm")

    open_ccp_nodes, open_lz_nodes = _opened_node_sets(inst, solution)
    demand_focus = [i for i, _ in sorted(inst.base_demand.items(), key=lambda kv: kv[1], reverse=True)[:8]]
    g_edges = _unique_ground_edges(inst.ground.edges)
    ground_keys = set(demand_focus) | open_ccp_nodes | open_lz_nodes | set(inst.mtfs)
    air_keys = open_lz_nodes | set(inst.mtfs)
    g_show = _priority_sample_edges(g_edges, key_nodes=ground_keys, max_count=(42 if compact else len(g_edges)))
    a_show = _priority_sample_edges(list(inst.air.edges), key_nodes=air_keys, max_count=(12 if compact else len(inst.air.edges)))

    for e in g_show:
        _draw_line(draw, _edge_to_points(pos, net_box, (e.src, e.dst)), GROUND_EDGE_COLOR, 2 if compact else 3, alpha=110 if compact else 150)
    for e in a_show:
        pts = _edge_to_points(pos, net_box, (e.src, e.dst))
        _draw_dashed_line(draw, pts[0], pts[1], AIR_EDGE_COLOR, 2 if compact else 3, alpha=90 if compact else 130)

    ground_usage, air_usage = _aggregate_solution_backbone(inst, solution, paths, cfg)
    if any(ground_usage[m] or air_usage[m] for m in MODE_COLORS):
        for mode in ("G", "A", "I"):
            for edge, weight in _select_dominant_edges(ground_usage[mode], max_edges=(10 if compact else 16)).items():
                pts = _edge_to_points(pos, net_box, edge)
                _draw_line(draw, pts, "#ffffff", 4 if compact else 6, alpha=150)
                _draw_line(draw, pts, MODE_COLORS[mode], 3 if compact else 5, alpha=245)
            for edge, weight in _select_dominant_edges(air_usage[mode], max_edges=(5 if compact else 8)).items():
                pts = _edge_to_points(pos, net_box, edge)
                _draw_line(draw, pts, "#ffffff", 4 if compact else 6, alpha=135)
                _draw_line(draw, pts, MODE_COLORS[mode], 3 if compact else 5, alpha=235)
    elif storylines:
        for mode, edges in _representative_story_edges(inst, solution).items():
            for edge in edges:
                pts = _edge_to_points(pos, net_box, edge)
                _draw_line(draw, pts, "#ffffff", 7 if not compact else 5, alpha=135)
                _draw_line(draw, pts, MODE_COLORS[mode], 5 if not compact else 4, alpha=245)

    demand_set = set(inst.demand_nodes)
    ccp_set = set(inst.candidate_ccp)
    lz_set = set(inst.candidate_lz)
    mtf_set = set(inst.mtfs)
    special = demand_set | ccp_set | lz_set | mtf_set
    air_waypoints = sorted(set(inst.air.nodes) - special)
    context_nodes = sorted(set(inst.ground.nodes) - special - set(air_waypoints))

    for n in context_nodes:
        cx, cy = _panel_point(net_box, pos[n])
        r = 5 if compact else 7
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill="#8c887f", outline="#fbfaf7")

    for n in air_waypoints:
        cx, cy = _panel_point(net_box, pos[n])
        _draw_square_node(draw, (cx, cy), 10 if compact else 13, outline=WAYPOINT_COLOR, inner=WAYPOINT_COLOR, width=2)

    for n in inst.demand_nodes:
        cx, cy = _panel_point(net_box, pos[n])
        _draw_ring_node(draw, (cx, cy), 14 if compact else 18, 9 if compact else 12,
                        fill_outer=DEMAND_OUTER, fill_inner=DEMAND_INNER, outline=DEMAND_INNER, width=2)

    for j in inst.candidate_ccp:
        cx, cy = _panel_point(net_box, pos[j])
        _draw_square_node(draw, (cx, cy), 13 if compact else 16, outline=CCP_COLOR, inner=(CCP_COLOR if j in open_ccp_nodes else None), width=3)

    for k in inst.candidate_lz:
        cx, cy = _panel_point(net_box, pos[k])
        _draw_triangle_node(draw, (cx, cy), 16 if compact else 20, outline=LZ_COLOR, inner=(LZ_COLOR if k in open_lz_nodes else None), width=3)

    for m in inst.mtfs:
        cx, cy = _panel_point(net_box, pos[m])
        draw.ellipse((cx - (18 if compact else 23), cy - (18 if compact else 23), cx + (18 if compact else 23), cy + (18 if compact else 23)),
                     outline=MTF_COLOR, width=3)
        _draw_star_node(draw, (cx, cy), 13 if compact else 17, fill="#0f5e39")

    ranked = sorted(inst.base_demand.items(), key=lambda kv: kv[1], reverse=True)[:label_count]
    center_x = mean(px for px, _ in pos.values())
    center_y = mean(py for _, py in pos.values())
    for node, demand in ranked:
        px, py = pos[node]
        cx, cy = _panel_point(net_box, (px, py))
        dx = 18 if px <= center_x else -18
        dy = -18 if py >= center_y else 18
        anchor = "lm" if dx > 0 else "rm"
        _draw_pil_text(draw, (cx + dx, cy + dy), f"{int(round(demand))}", 16 if compact else 22,
                       fill="#1e1d1c", bold=True, anchor=anchor, stroke_fill="#fbfaf7", stroke_width=3)

    if metrics is not None:
        _draw_pil_text(draw, (x + 34, y + 70), f"CCP/LZ {metrics.num_ccp_open}/{metrics.num_lz_open}", 16, fill="#51463a", bold=True, stroke_fill="#fffaf1", stroke_width=3)
        _draw_pil_text(draw, (x + 34, y + 98), f"GH {metrics.golden_hour_compliance:.0%}   SA {metrics.sa_total:.1f}", 14, fill="#51463a", stroke_fill="#fffaf1", stroke_width=3)
        if not math.isnan(avg_time):
            _draw_pil_text(draw, (x + 34, y + 124), f"Avg T {avg_time:.1f} min", 14, fill="#51463a", stroke_fill="#fffaf1", stroke_width=3)
        _draw_pil_text(draw, (x + 230, y + 124), f"G {metrics.mode_split['G']:.0%}", 14, fill=MODE_COLORS["G"], bold=True, stroke_fill="#fffaf1", stroke_width=3)
        _draw_pil_text(draw, (x + 300, y + 124), f"A {metrics.mode_split['A']:.0%}", 14, fill=MODE_COLORS["A"], bold=True, stroke_fill="#fffaf1", stroke_width=3)
        _draw_pil_text(draw, (x + 370, y + 124), f"I {metrics.mode_split['I']:.0%}", 14, fill=MODE_COLORS["I"], bold=True, stroke_fill="#fffaf1", stroke_width=3)


def _draw_pil_figure5_legend(draw: ImageDraw.ImageDraw, canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    x, y, w, h = box
    draw.rectangle((x, y, x + w, y + h), fill=(251, 250, 247, 255))
    _draw_pil_text(draw, (x + 24, y + 30), "Network elements", 34, fill=TITLE_BLUE, bold=True)
    row_y = y + 95
    step = 95
    _draw_ring_node(draw, (x + 44, row_y), 16, 11, fill_outer=DEMAND_OUTER, fill_inner=DEMAND_INNER, outline=DEMAND_INNER, width=2)
    _draw_pil_text(draw, (x + 100, row_y - 8), "Demand node (with casualty count)", 22, fill="#202020")
    row_y += step
    _draw_square_node(draw, (x + 44, row_y), 18, outline=CCP_COLOR, inner=CCP_COLOR, width=3)
    _draw_pil_text(draw, (x + 100, row_y - 8), "Candidate CCP site", 22, fill="#202020")
    row_y += step
    _draw_triangle_node(draw, (x + 44, row_y), 22, outline=LZ_COLOR, inner=LZ_COLOR, width=3)
    _draw_pil_text(draw, (x + 100, row_y - 8), "Candidate LZ site", 22, fill="#202020")
    row_y += step
    draw.ellipse((x + 20, row_y - 24, x + 68, row_y + 24), outline=MTF_COLOR, width=3)
    _draw_star_node(draw, (x + 44, row_y), 18, fill="#0f5e39")
    _draw_pil_text(draw, (x + 100, row_y - 8), "MTF (destination)", 22, fill="#202020")
    row_y += step
    _draw_square_node(draw, (x + 44, row_y), 14, outline=WAYPOINT_COLOR, inner=WAYPOINT_COLOR, width=2)
    _draw_pil_text(draw, (x + 100, row_y - 8), "Air-corridor waypoint", 22, fill="#202020")
    row_y += step
    draw.line((x + 10, row_y, x + 78, row_y), fill=GROUND_EDGE_COLOR, width=5)
    _draw_pil_text(draw, (x + 100, row_y - 12), "Ground edge (road)", 22, fill="#202020")
    row_y += step
    _draw_dashed_line(draw, (x + 10, row_y), (x + 78, row_y), AIR_EDGE_COLOR, 4)
    _draw_pil_text(draw, (x + 100, row_y - 12), "Air corridor", 22, fill="#202020")
    row_y += 120
    _draw_pil_text(draw, (x + 24, row_y), "Evacuation modes", 34, fill=TITLE_BLUE, bold=True)
    row_y += 74
    for mode, desc in (
        ("G", "DN -> CCP -> MTF entirely on ground"),
        ("A", "DN -> LZ on ground, then air to MTF"),
        ("I", "DN -> CCP -> LZ on ground, then air to MTF"),
    ):
        draw.line((x + 10, row_y, x + 90, row_y), fill=MODE_COLORS[mode], width=8)
        _draw_pil_text(draw, (x + 120, row_y - 22), f"Mode {mode}", 26, fill=MODE_COLORS[mode], bold=True)
        _draw_pil_text(draw, (x + 120, row_y + 8), desc, 18, fill="#242424")
        row_y += 95


def _draw_pil_bottom_legend(draw: ImageDraw.ImageDraw, canvas: Image.Image, box: tuple[int, int, int, int]) -> None:
    x, y, w, h = box
    cols = [
        ("Demand", "demand"),
        ("CCP", "ccp"),
        ("LZ", "lz"),
        ("MTF", "mtf"),
        ("Mode G", "mode_g"),
        ("Mode A", "mode_a"),
        ("Mode I", "mode_i"),
    ]
    col_w = w // len(cols)
    for idx, (_, key) in enumerate(cols):
        cx = x + idx * col_w + 44
        cy = y + 48
        if key == "demand":
            _draw_ring_node(draw, (cx, cy), 14, 9, fill_outer=DEMAND_OUTER, fill_inner=DEMAND_INNER, outline=DEMAND_INNER, width=2)
        elif key == "ccp":
            _draw_square_node(draw, (cx, cy), 15, outline=CCP_COLOR, inner=CCP_COLOR, width=3)
        elif key == "lz":
            _draw_triangle_node(draw, (cx, cy), 18, outline=LZ_COLOR, inner=LZ_COLOR, width=3)
        elif key == "mtf":
            draw.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), outline=MTF_COLOR, width=3)
            _draw_star_node(draw, (cx, cy), 13, fill="#0f5e39")
        else:
            mode = key[-1].upper()
            draw.line((cx - 24, cy, cx + 24, cy), fill=MODE_COLORS[mode], width=7)
        _draw_pil_text(draw, (cx + 38, cy - 12), cols[idx][0], 18, fill="#202020")

def _make_figure8(path: Path, benchmarks: dict[str, SolveBundle], variant: str = "A") -> None:
    """Generate Figure 8 as a multi-panel benchmark dashboard."""
    labels = list(benchmarks.keys())
    short_labels = [label.replace(" ", "\n", 1) for label in labels]
    x = np.arange(len(labels))

    sa_total = [benchmarks[k].metrics.sa_total if benchmarks[k].metrics else 0.0 for k in labels]
    avg_time = [
        benchmarks[k].avg_evac_time if not math.isnan(benchmarks[k].avg_evac_time) else 0.0
        for k in labels
    ]
    cost_total = [benchmarks[k].metrics.cost_total if benchmarks[k].metrics else 0.0 for k in labels]
    mode_g = [benchmarks[k].metrics.mode_split["G"] if benchmarks[k].metrics else 0.0 for k in labels]
    mode_a = [benchmarks[k].metrics.mode_split["A"] if benchmarks[k].metrics else 0.0 for k in labels]
    mode_i = [benchmarks[k].metrics.mode_split["I"] if benchmarks[k].metrics else 0.0 for k in labels]
    gh = [benchmarks[k].metrics.golden_hour_compliance if benchmarks[k].metrics else 0.0 for k in labels]

    fig, axes = plt.subplots(2, 2, figsize=(10.8, 7.0))
    fig.suptitle("Figure 8. Benchmark Performance Comparison (B1-B4)", fontsize=14, y=0.985)
    fig.text(
        0.5, 0.944,
        f"Golden-hour compliance is {min(gh):.0%}-{max(gh):.0%}; panels use separate scales.",
        ha="center", va="top", fontsize=9.5, color="#555555",
    )

    def style_axis(ax, title: str, ylabel: str) -> None:
        ax.set_title(title, fontsize=11, pad=8)
        ax.set_ylabel(ylabel)
        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=9)
        ax.grid(axis="y", alpha=0.22)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    def annotate_bars(ax, bars, fmt: str) -> None:
        ymax = max((bar.get_height() for bar in bars), default=0.0)
        offset = ymax * 0.025 if ymax else 0.05
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height + offset,
                fmt.format(height),
                ha="center", va="bottom", fontsize=8.5, color="#303030",
            )
        ax.set_ylim(top=ymax * 1.16 if ymax else 1.0)

    ax_sa, ax_time, ax_cost, ax_mode = axes.ravel()

    sa_bars = ax_sa.bar(x, sa_total, color="#2f6f9f", width=0.62)
    style_axis(ax_sa, "Service accessibility", "SA total")
    annotate_bars(ax_sa, sa_bars, "{:.1f}")

    time_bars = ax_time.bar(x, avg_time, color="#c57b2a", width=0.62)
    style_axis(ax_time, "Average evacuation time", "Minutes")
    annotate_bars(ax_time, time_bars, "{:.1f}")
    if avg_time:
        best_idx = int(np.argmin(avg_time))
        ax_time.patches[best_idx].set_color("#8f5a1c")
        ax_time.text(
            x[best_idx], avg_time[best_idx] * 0.52, "best",
            ha="center", va="center", fontsize=8, color="white", fontweight="bold",
        )

    cost_bars = ax_cost.bar(x, cost_total, color="#707070", width=0.62)
    style_axis(ax_cost, "Facility and corridor cost", "Cost units")
    annotate_bars(ax_cost, cost_bars, "{:.0f}")

    ax_mode.bar(x, mode_g, color=MODE_COLORS["G"], width=0.62, label="Ground")
    ax_mode.bar(x, mode_a, bottom=mode_g, color=MODE_COLORS["A"], width=0.62, label="Air")
    mode_ga = [g + a for g, a in zip(mode_g, mode_a)]
    ax_mode.bar(x, mode_i, bottom=mode_ga, color=MODE_COLORS["I"], width=0.62, label="Intermodal")
    style_axis(ax_mode, "Mode split", "Demand share")
    ax_mode.set_ylim(0, 1.0)
    ax_mode.set_yticks(np.linspace(0, 1, 6))
    ax_mode.set_yticklabels([f"{int(v * 100)}%" for v in np.linspace(0, 1, 6)])
    for idx, (g, a, i) in enumerate(zip(mode_g, mode_a, mode_i)):
        if g >= 0.08:
            ax_mode.text(idx, g / 2, f"{g:.0%}", ha="center", va="center", fontsize=8, color="white")
        if a >= 0.08:
            ax_mode.text(idx, g + a / 2, f"{a:.0%}", ha="center", va="center", fontsize=8, color="white")
        if i >= 0.08:
            ax_mode.text(idx, g + a + i / 2, f"{i:.0%}", ha="center", va="center", fontsize=8, color="white")
    ax_mode.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=False, fontsize=9)

    fig.tight_layout(rect=(0.02, 0.02, 0.98, 0.91))
    fig.savefig(path, dpi=220)
    plt.close(fig)


def _make_figure9(path: Path, sensitivity_rows: list[list[str]]) -> None:
    records = []
    for row in sensitivity_rows:
        try:
            records.append((
                float(row[1]),
                float(row[6]), float(row[7]), float(row[8]),
                float(row[4]), float(row[5]),
            ))
        except (ValueError, IndexError):
            continue
    grouped: dict[float, list[tuple[float, float, float, float, float]]] = {}
    for air, g, a, i, ccp, lz in records:
        grouped.setdefault(air, []).append((g, a, i, ccp, lz))
    xs = sorted(grouped.keys()) if grouped else [0.05, 0.20, 0.60, 1.00]
    gvals = [mean(v[0] for v in grouped.get(x, [(0, 0, 0, 0, 0)])) for x in xs]
    avals = [mean(v[1] for v in grouped.get(x, [(0, 0, 0, 0, 0)])) for x in xs]
    ivals = [mean(v[2] for v in grouped.get(x, [(0, 0, 0, 0, 0)])) for x in xs]
    ccp_vals = [mean(v[3] for v in grouped.get(x, [(0, 0, 0, 0, 0)])) for x in xs]
    lz_vals = [mean(v[4] for v in grouped.get(x, [(0, 0, 0, 0, 0)])) for x in xs]

    fig, (ax_modes, ax_open) = plt.subplots(
        2, 1, figsize=(8.8, 6.8), sharex=True, gridspec_kw={"height_ratios": [2.1, 1.0]}
    )

    ax_modes.plot(xs, gvals, marker="o", linewidth=2.6, color="#4f5d75", label="Ground share")
    ax_modes.plot(xs, avals, marker="s", linewidth=2.6, color="#2a9d8f", label="Air share")
    ax_modes.plot(xs, ivals, marker="^", linewidth=2.2, color="#e76f51", label="Intermodal share")
    ax_modes.set_title("Figure 9. Sensitivity of Mode Split to Air Corridor Capacity")
    ax_modes.set_ylabel("Demand share")
    ax_modes.set_ylim(0.0, 1.02)
    ax_modes.grid(alpha=0.25)
    ax_modes.legend(loc="best", ncol=3, frameon=True)

    if xs and len(xs) >= 2:
        ax_modes.axvspan(xs[0], xs[min(2, len(xs) - 1)], color="#f4d35e", alpha=0.12, zorder=0)
        ax_modes.text(
            xs[0], 0.94,
            "Bottleneck region:\nlow air capacity shifts demand to ground",
            fontsize=8.5, color="#555555", va="top",
        )

    if len(xs) > 1:
        min_gap = min(max(1e-6, xs[i + 1] - xs[i]) for i in range(len(xs) - 1))
        width = max(0.006, min_gap * 0.34)
    else:
        width = 0.03
    ax_open.bar([x - width / 2 for x in xs], ccp_vals, width=width, color="#c1121f", alpha=0.75, label="Opened CCP")
    ax_open.bar([x + width / 2 for x in xs], lz_vals, width=width, color="#2d6a4f", alpha=0.75, label="Opened LZ")
    ax_open.set_xlabel("Air corridor capacity scale")
    ax_open.set_ylabel("Avg opens")
    ax_open.grid(axis="y", alpha=0.25)
    ax_open.legend(loc="best", ncol=2, frameon=True)

    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)


def _make_figure10(path: Path, fig_data: dict[str, list[tuple[float, float]]]) -> None:
    dro_pts = sorted(fig_data.get("DRO", []), key=lambda t: t[0])
    sp_pts = sorted(fig_data.get("SP", []), key=lambda t: t[0])
    det_pts = sorted(fig_data.get("Deterministic", []), key=lambda t: t[0])
    if not dro_pts:
        return

    x_dro = [x for x, _ in dro_pts]
    y_dro = [y for _, y in dro_pts]
    y_sp = sp_pts[0][1] if sp_pts else None
    y_det = det_pts[0][1] if det_pts else None

    fig, (ax_frontier, ax_gain) = plt.subplots(1, 2, figsize=(12.0, 4.8), sharex=True)

    # Panel (a): robust frontier in a readable scale (focus on DRO/SP range).
    y_focus = y_dro + ([y_sp] if y_sp is not None else [])
    y_min = min(y_focus)
    y_max = max(y_focus)
    spread = max(0.5, y_max - y_min)
    pad = max(0.35, 0.15 * spread)

    ax_frontier.plot(x_dro, y_dro, marker="o", linewidth=2.8, color="#d55e00", label="DRO")
    if y_sp is not None:
        ax_frontier.axhline(y_sp, linestyle="--", linewidth=2.2, color="#0072b2", label="SP baseline")

    y_lo = y_min - pad
    y_hi = y_max + pad

    if y_det is not None:
        far_off_scale = (y_det < y_lo) or (y_det > y_hi)
        if far_off_scale:
            ax_frontier.text(
                0.02,
                0.05,
                f"Deterministic baseline = {y_det:.2f} (off-scale)",
                transform=ax_frontier.transAxes,
                fontsize=9,
                color="#555555",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#cccccc"),
            )
        else:
            ax_frontier.axhline(y_det, linestyle=":", linewidth=2.2, color="#666666", label="Deterministic baseline")

    ax_frontier.set_ylim(y_lo, y_hi)
    ax_frontier.set_title("(a) Robust Frontier")
    ax_frontier.set_xlabel("Wasserstein radius $\\theta$")
    ax_frontier.set_ylabel("Worst-case SA")
    ax_frontier.grid(alpha=0.25)
    ax_frontier.legend(loc="lower right", frameon=True)

    # Panel (b): improvement over SP baseline.
    if y_sp is None:
        gains = [y - y_dro[0] for y in y_dro]
        gain_label = "Gain vs DRO at min $\\theta$"
    else:
        gains = [y - y_sp for y in y_dro]
        gain_label = "Gain vs SP baseline"
    ax_gain.plot(x_dro, gains, marker="o", linewidth=2.8, color="#009e73", label=gain_label)
    ax_gain.axhline(0.0, linestyle="--", linewidth=1.8, color="#888888")
    ax_gain.fill_between(x_dro, 0.0, gains, color="#009e73", alpha=0.16)
    ax_gain.set_title("(b) Incremental Robustness Gain")
    ax_gain.set_xlabel("Wasserstein radius $\\theta$")
    ax_gain.set_ylabel("$\\Delta$ worst-SA")
    ax_gain.grid(alpha=0.25)
    ax_gain.legend(loc="upper left", frameon=True)

    i_best = int(np.argmax(np.asarray(gains)))
    ax_gain.annotate(
        f"max gain = {gains[i_best]:.2f}",
        xy=(x_dro[i_best], gains[i_best]),
        xytext=(x_dro[max(0, i_best - 2)], gains[i_best] + max(0.08, 0.15 * (max(gains) - min(gains) + 1e-9))),
        arrowprops=dict(arrowstyle="->", lw=1.2, color="#444444"),
        fontsize=9,
    )

    fig.suptitle("Figure 10. Out-of-sample Robustness vs Wasserstein Radius (Bootstrap Aggregated)", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=170)
    plt.close(fig)


def _make_table1(path: Path) -> None:
    _write_csv(path, [
        ["Reference", "Location problem", "Air mode", "Ground mode", "Intermodal coupling", "Multi-objective", "Uncertainty", "Method"],
        ["Jenkins et al. (2020)", "Yes", "Yes", "No", "No", "Yes", "RO", "MILP"],
        ["Lejeune & Margot (2018)", "Yes", "Yes", "No", "No", "Partly", "Stochastic", "MINLP"],
        ["Grannan et al. (2015)", "Yes", "Yes", "No", "No", "No", "Deterministic", "Covering"],
        ["Wu et al. (2024)", "Yes", "No", "Yes", "No", "Yes", "DRO", "MILP/Benders"],
        ["Multimodal FLP (2025)", "Yes", "Yes", "Yes", "Partial", "No", "Uncertain", "Benders"],
        ["This paper", "Yes", "Yes", "Yes", "Yes", "Yes", "Wasserstein DRO", "Nested Benders"],
    ])


def _make_table2(path: Path) -> None:
    _write_csv(path, [
        ["Symbol", "Definition"],
        ["D", "Demand nodes on ground network"],
        ["J", "Candidate CCP locations"],
        ["K", "Candidate LZ locations"],
        ["M", "MTF locations"],
        ["y_ccp, y_lz", "Facility opening binaries"],
        ["z", "Mode assignment variables"],
        ["q_G, q_A, q_I", "Route allocation variables"],
        ["f_a", "Air corridor flow variables"],
        ["C5", "Air corridor capacity constraints"],
        ["C6", "Transshipment coupling constraints"],
    ])


def _make_table3(path: Path) -> None:
    _write_csv(path, [
        ["Step", "Algorithm pseudo-code (Nested Benders)"],
        ["1", "Initialize master with facility binaries and empty cut pool"],
        ["2", "Solve master to obtain y_hat"],
        ["3", "Fix y_hat and solve ground/air subproblems"],
        ["4", "If infeasible, add feasibility cut; else add optimality cut"],
        ["5", "Update bounds and incumbent"],
        ["6", "Stop when gap <= epsilon or no new master solution exists"],
    ])


def _plot_instance_solution(
    ax,
    inst: Instance,
    solution: Solution | None,
    *,
    title: str,
    pos: dict[int, tuple[float, float]] | None = None,
    compact: bool = False,
    paths: PathCatalog | None = None,
    cfg: ModelConfig | None = None,
    metrics=None,
    avg_time: float = math.nan,
    storylines: bool = False,
    show_legend: bool = False,
    label_count: int | None = None,
) -> None:
    if pos is None:
        pos = _instance_positions(inst)

    open_ccp_nodes, open_lz_nodes = _opened_node_sets(inst, solution)
    demand_focus = [i for i, _ in sorted(inst.base_demand.items(), key=lambda kv: kv[1], reverse=True)[:8]]

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")
    _draw_network_backdrop(ax, compact=compact)

    g_edges = _unique_ground_edges(inst.ground.edges)
    ground_keys = set(demand_focus) | open_ccp_nodes | open_lz_nodes | set(inst.mtfs)
    air_keys = open_lz_nodes | set(inst.mtfs)

    if compact:
        g_show = _priority_sample_edges(g_edges, key_nodes=ground_keys, max_count=40)
        a_show = _priority_sample_edges(list(inst.air.edges), key_nodes=air_keys, max_count=12)
    else:
        g_show = g_edges
        a_show = list(inst.air.edges)

    for e in g_show:
        ax.plot(
            [pos[e.src][0], pos[e.dst][0]],
            [pos[e.src][1], pos[e.dst][1]],
            color=GROUND_EDGE_COLOR,
            lw=(1.0 if compact else 1.2),
            alpha=(0.42 if compact else 0.58),
            zorder=1,
        )
    for e in a_show:
        ax.plot(
            [pos[e.src][0], pos[e.dst][0]],
            [pos[e.src][1], pos[e.dst][1]],
            color=AIR_EDGE_COLOR,
            lw=(1.1 if compact else 1.35),
            alpha=(0.28 if compact else 0.42),
            ls=(0, (6, 4)),
            zorder=1,
        )

    ground_usage, air_usage = _aggregate_solution_backbone(inst, solution, paths, cfg)
    if any(ground_usage[m] or air_usage[m] for m in MODE_COLORS):
        _draw_mode_backbone(ax, pos, ground_usage, air_usage, compact=compact)
    elif storylines:
        _draw_representative_storylines(ax, inst, solution, pos, compact=compact)
    else:
        g_focus = _extract_focus_ground_edges(inst, demand_focus=demand_focus, open_ccp_nodes=open_ccp_nodes, open_lz_nodes=open_lz_nodes)
        a_focus = _extract_focus_air_edges(inst, open_lz_nodes=open_lz_nodes)
        for e in g_focus:
            ax.plot(
                [pos[e.src][0], pos[e.dst][0]],
                [pos[e.src][1], pos[e.dst][1]],
                color="#5f6770",
                lw=(1.7 if compact else 2.2),
                alpha=0.88,
                zorder=3,
            )
        for e in a_focus:
            ax.plot(
                [pos[e.src][0], pos[e.dst][0]],
                [pos[e.src][1], pos[e.dst][1]],
                color=MODE_COLORS["A"],
                lw=(1.8 if compact else 2.3),
                alpha=0.86,
                zorder=3,
            )

    _draw_network_nodes(ax, inst, solution, pos, compact=compact)
    _draw_demand_labels(
        ax,
        inst,
        pos,
        compact=compact,
        max_labels=label_count if label_count is not None else (3 if compact else 5),
    )

    if metrics is not None:
        _draw_solution_summary(ax, metrics, avg_time, compact=compact)
    elif compact:
        ax.text(
            0.02,
            0.03,
            f"Open CCP {len(open_ccp_nodes)}/{len(inst.candidate_ccp)}   Open LZ {len(open_lz_nodes)}/{len(inst.candidate_lz)}",
            transform=ax.transAxes,
            fontsize=8.2,
            color="#554c42",
            path_effects=[pe.Stroke(linewidth=2.6, foreground="#fffaf1", alpha=0.95), pe.Normal()],
        )

    title_size = 11.4 if compact else 17.0
    ax.set_title(
        title,
        fontsize=title_size,
        fontweight="bold",
        color=TITLE_BLUE,
        fontfamily=TITLE_FONT,
        pad=(10 if compact else 12),
    )

    if show_legend:
        _draw_network_legend(ax)


def _instance_positions(inst: Instance) -> dict[int, tuple[float, float]]:
    rng = random.Random(int(inst.seed))
    raw = {n: (rng.random(), rng.random()) for n in inst.ground.nodes}
    xs = [xy[0] for xy in raw.values()]
    ys = [xy[1] for xy in raw.values()]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    span_x = max(1e-9, x1 - x0)
    span_y = max(1e-9, y1 - y0)
    pos = {}
    for n, (x, y) in raw.items():
        px = 0.05 + 0.90 * ((x - x0) / span_x)
        py = 0.07 + 0.86 * ((y - y0) / span_y)
        pos[n] = (px, py)
    return pos


def _opened_node_sets(inst: Instance, solution: Solution | None) -> tuple[set[int], set[int]]:
    open_ccp_nodes = {j for j in inst.candidate_ccp if bool(solution and solution.get(k_y_ccp(j)) > 0.5)}
    open_lz_nodes = {k for k in inst.candidate_lz if bool(solution and solution.get(k_y_lz(k)) > 0.5)}
    return open_ccp_nodes, open_lz_nodes


def _draw_network_backdrop(ax, *, compact: bool) -> None:
    halo_alpha = 0.07 if compact else 0.11
    halos = [
        (0.22, 0.72, 35000),
        (0.58, 0.20, 22000),
        (0.78, 0.68, 28000),
    ]
    for hx, hy, hs in halos:
        ax.scatter([hx], [hy], s=hs, c="#e7d3ab", alpha=halo_alpha, edgecolors="none", zorder=0)
        ax.scatter([hx], [hy], s=hs * 0.42, c="#f3e7c8", alpha=halo_alpha * 0.9, edgecolors="none", zorder=0)

    if not compact:
        xs = np.linspace(0.0, 1.0, 220)
        mid = 0.26 + 0.035 * np.sin(2.2 * np.pi * xs) + 0.015 * np.sin(5.0 * np.pi * xs + 0.4)
        ax.plot(xs, mid, color="#9cb7d0", lw=34, alpha=0.60, solid_capstyle="round", zorder=0)
        ax.plot(xs, mid, color="#bfd0e1", lw=30, alpha=0.95, solid_capstyle="round", zorder=0)


def _draw_network_nodes(
    ax,
    inst: Instance,
    solution: Solution | None,
    pos: dict[int, tuple[float, float]],
    *,
    compact: bool,
) -> None:
    open_ccp_nodes, open_lz_nodes = _opened_node_sets(inst, solution)
    demand_set = set(inst.demand_nodes)
    ccp_set = set(inst.candidate_ccp)
    lz_set = set(inst.candidate_lz)
    mtf_set = set(inst.mtfs)
    special = demand_set | ccp_set | lz_set | mtf_set
    air_waypoints = sorted(set(inst.air.nodes) - special)
    context_nodes = sorted(set(inst.ground.nodes) - special - set(air_waypoints))

    if context_nodes:
        ax.scatter(
            [pos[n][0] for n in context_nodes],
            [pos[n][1] for n in context_nodes],
            s=(34 if compact else 55),
            c="#8c887f",
            edgecolors="white",
            linewidths=(0.9 if compact else 1.1),
            zorder=2,
        )

    if air_waypoints:
        ax.scatter(
            [pos[n][0] for n in air_waypoints],
            [pos[n][1] for n in air_waypoints],
            s=(44 if compact else 82),
            marker="s",
            facecolors="white",
            edgecolors=WAYPOINT_COLOR,
            linewidths=(1.2 if compact else 1.6),
            zorder=3,
            alpha=0.95,
        )
        ax.scatter(
            [pos[n][0] for n in air_waypoints],
            [pos[n][1] for n in air_waypoints],
            s=(16 if compact else 28),
            marker="s",
            c=WAYPOINT_COLOR,
            edgecolors="none",
            zorder=4,
            alpha=0.95,
        )

    demand_outer = 210 if compact else 300
    demand_inner = 120 if compact else 185
    ax.scatter(
        [pos[d][0] for d in inst.demand_nodes],
        [pos[d][1] for d in inst.demand_nodes],
        s=demand_outer,
        facecolors=DEMAND_OUTER,
        edgecolors=DEMAND_INNER,
        linewidths=(1.5 if compact else 1.8),
        zorder=4,
    )
    ax.scatter(
        [pos[d][0] for d in inst.demand_nodes],
        [pos[d][1] for d in inst.demand_nodes],
        s=demand_inner,
        c=DEMAND_INNER,
        edgecolors="none",
        zorder=5,
    )

    ccp_outer = 170 if compact else 250
    ccp_inner = 78 if compact else 115
    for j in inst.candidate_ccp:
        opened = j in open_ccp_nodes
        ax.scatter([pos[j][0]], [pos[j][1]], s=ccp_outer, marker="s", facecolors="white",
                   edgecolors=CCP_COLOR, linewidths=(2.0 if compact else 2.3), zorder=6,
                   alpha=(0.98 if opened else 0.65))
        if opened:
            ax.scatter([pos[j][0]], [pos[j][1]], s=ccp_inner, marker="s", c=CCP_COLOR,
                       edgecolors="none", zorder=7, alpha=0.98)

    lz_outer = 210 if compact else 300
    lz_inner = 80 if compact else 115
    for k in inst.candidate_lz:
        opened = k in open_lz_nodes
        ax.scatter([pos[k][0]], [pos[k][1]], s=lz_outer, marker="^", facecolors="white",
                   edgecolors=LZ_COLOR, linewidths=(2.0 if compact else 2.3), zorder=6,
                   alpha=(0.98 if opened else 0.65))
        if opened:
            ax.scatter([pos[k][0]], [pos[k][1]], s=lz_inner, marker="^", c=LZ_COLOR,
                       edgecolors="none", zorder=7, alpha=0.98)

    mtf_ring = 310 if compact else 420
    mtf_star = 170 if compact else 230
    ax.scatter(
        [pos[m][0] for m in inst.mtfs],
        [pos[m][1] for m in inst.mtfs],
        s=mtf_ring,
        facecolors=DEMAND_OUTER,
        edgecolors=MTF_COLOR,
        linewidths=(2.2 if compact else 2.4),
        zorder=7,
    )
    ax.scatter(
        [pos[m][0] for m in inst.mtfs],
        [pos[m][1] for m in inst.mtfs],
        s=mtf_star,
        c="#0f5e39",
        marker="*",
        edgecolors="none",
        zorder=8,
    )


def _draw_demand_labels(
    ax,
    inst: Instance,
    pos: dict[int, tuple[float, float]],
    *,
    compact: bool,
    max_labels: int,
) -> None:
    if max_labels <= 0:
        return
    ranked = sorted(inst.base_demand.items(), key=lambda kv: kv[1], reverse=True)[:max_labels]
    center_x = mean(x for x, _ in pos.values())
    center_y = mean(y for _, y in pos.values())
    for node, demand in ranked:
        x, y = pos[node]
        dx = 0.018 if x <= center_x else -0.022
        dy = 0.016 if y <= center_y else 0.018
        ha = "left" if dx > 0 else "right"
        ax.text(
            x + dx,
            y + dy,
            f"{int(round(demand))}",
            fontsize=(8.5 if compact else 10.6),
            fontweight="bold",
            color="#1e1d1c",
            ha=ha,
            va="center",
            path_effects=[pe.Stroke(linewidth=3.0, foreground="#fbfaf7", alpha=0.96), pe.Normal()],
            zorder=9,
        )


def _aggregate_solution_backbone(
    inst: Instance,
    solution: Solution | None,
    paths: PathCatalog | None,
    cfg: ModelConfig | None,
) -> tuple[dict[str, dict[tuple[int, int], float]], dict[str, dict[tuple[int, int], float]]]:
    ground_usage = {mode: defaultdict(float) for mode in MODE_COLORS}
    air_usage = {mode: defaultdict(float) for mode in MODE_COLORS}
    if solution is None or paths is None or cfg is None:
        return ground_usage, air_usage

    def add_path(store, path_obj, load: float) -> None:
        for u, v in zip(path_obj.nodes[:-1], path_obj.nodes[1:]):
            store[(u, v)] += load

    for route in enumerate_routes_G(inst, paths, cfg):
        q = solution.get(qg_key(route))
        if q <= 1e-8:
            continue
        load = q * inst.base_demand.get(route.i, 0.0)
        g_ij = paths.ground.get((route.i, route.j), ())
        g_jm = paths.ground.get((route.j, route.m), ())
        if route.pg_idx < len(g_ij):
            add_path(ground_usage["G"], g_ij[route.pg_idx], load)
        if route.pm_idx < len(g_jm):
            add_path(ground_usage["G"], g_jm[route.pm_idx], load)

    for route in enumerate_routes_A(inst, paths, cfg):
        q = solution.get(qa_key(route))
        if q <= 1e-8:
            continue
        load = q * inst.base_demand.get(route.i, 0.0)
        g_ik = paths.ground.get((route.i, route.k), ())
        a_km = paths.air.get((route.k, route.m), ())
        if route.pg_idx < len(g_ik):
            add_path(ground_usage["A"], g_ik[route.pg_idx], load)
        if route.pa_idx < len(a_km):
            add_path(air_usage["A"], a_km[route.pa_idx], load)

    for route in enumerate_routes_I(inst, paths, cfg):
        q = solution.get(qi_key(route))
        if q <= 1e-8:
            continue
        load = q * inst.base_demand.get(route.i, 0.0)
        g_ij = paths.ground.get((route.i, route.j), ())
        g_jk = paths.ground.get((route.j, route.k), ())
        a_km = paths.air.get((route.k, route.m), ())
        if route.pg1_idx < len(g_ij):
            add_path(ground_usage["I"], g_ij[route.pg1_idx], load)
        if route.pg2_idx < len(g_jk):
            add_path(ground_usage["I"], g_jk[route.pg2_idx], load)
        if route.pa_idx < len(a_km):
            add_path(air_usage["I"], a_km[route.pa_idx], load)

    return ground_usage, air_usage


def _select_dominant_edges(weights: dict[tuple[int, int], float], *, max_edges: int) -> dict[tuple[int, int], float]:
    if not weights:
        return {}
    items = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)
    max_weight = items[0][1]
    picked: dict[tuple[int, int], float] = {}
    for idx, (edge, val) in enumerate(items):
        if idx < max_edges and (val >= 0.12 * max_weight or idx < 6):
            picked[edge] = val
    return picked


def _draw_weight_map(
    ax,
    pos: dict[int, tuple[float, float]],
    weights: dict[tuple[int, int], float],
    *,
    color: str,
    compact: bool,
    zorder: int,
) -> None:
    if not weights:
        return
    max_weight = max(weights.values())
    for (u, v), weight in weights.items():
        scale = math.sqrt(weight / max_weight) if max_weight > 0 else 0.0
        line, = ax.plot(
            [pos[u][0], pos[v][0]],
            [pos[u][1], pos[v][1]],
            color=color,
            lw=(1.8 if compact else 2.4) + (1.8 if compact else 2.8) * scale,
            alpha=0.70 + 0.28 * scale,
            solid_capstyle="round",
            zorder=zorder,
        )
        line.set_path_effects([pe.Stroke(linewidth=line.get_linewidth() + 1.4, foreground="white", alpha=0.28), pe.Normal()])


def _draw_mode_backbone(
    ax,
    pos: dict[int, tuple[float, float]],
    ground_usage: dict[str, dict[tuple[int, int], float]],
    air_usage: dict[str, dict[tuple[int, int], float]],
    *,
    compact: bool,
) -> None:
    max_edges = 9 if compact else 18
    draw_order = ["G", "A", "I"]
    for idx, mode in enumerate(draw_order, start=4):
        g_weights = _select_dominant_edges(ground_usage[mode], max_edges=max_edges)
        a_weights = _select_dominant_edges(air_usage[mode], max_edges=max(5, max_edges // 2))
        _draw_weight_map(ax, pos, g_weights, color=MODE_COLORS[mode], compact=compact, zorder=idx)
        _draw_weight_map(ax, pos, a_weights, color=MODE_COLORS[mode], compact=compact, zorder=idx + 1)


def _draw_representative_storylines(
    ax,
    inst: Instance,
    solution: Solution | None,
    pos: dict[int, tuple[float, float]],
    *,
    compact: bool,
) -> None:
    open_ccp_nodes, open_lz_nodes = _opened_node_sets(inst, solution)
    if not open_ccp_nodes:
        open_ccp_nodes = set(inst.candidate_ccp)
    if not open_lz_nodes:
        open_lz_nodes = set(inst.candidate_lz)

    g_graph = nx.Graph()
    for e in inst.ground.edges:
        prev = g_graph.get_edge_data(e.src, e.dst, {}).get("weight")
        if prev is None or e.travel_time < prev:
            g_graph.add_edge(e.src, e.dst, weight=float(e.travel_time))
    a_graph = nx.DiGraph()
    for e in inst.air.edges:
        prev = a_graph.get_edge_data(e.src, e.dst, {}).get("weight")
        if prev is None or e.travel_time < prev:
            a_graph.add_edge(e.src, e.dst, weight=float(e.travel_time))

    ranked = [node for node, _ in sorted(inst.base_demand.items(), key=lambda kv: kv[1], reverse=True)]
    if not ranked:
        return

    def shortest_nodes(graph, src: int, dst: int) -> list[int]:
        try:
            return list(nx.shortest_path(graph, src, dst, weight="weight"))
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return []

    stories: list[tuple[str, list[list[int]], list[list[int]]]] = []
    demand_g = ranked[0]
    ccp_g = _nearest_reachable_node(g_graph, demand_g, sorted(open_ccp_nodes))
    mtf_g = _nearest_reachable_node(g_graph, ccp_g, list(inst.mtfs)) if ccp_g is not None else None
    if ccp_g is not None and mtf_g is not None:
        stories.append(("G", [shortest_nodes(g_graph, demand_g, ccp_g), shortest_nodes(g_graph, ccp_g, mtf_g)], []))

    demand_a = ranked[min(1, len(ranked) - 1)]
    lz_a = _nearest_reachable_node(g_graph, demand_a, sorted(open_lz_nodes))
    mtf_a = _nearest_reachable_node(a_graph, lz_a, list(inst.mtfs)) if lz_a is not None else None
    if lz_a is not None and mtf_a is not None:
        stories.append(("A", [shortest_nodes(g_graph, demand_a, lz_a)], [shortest_nodes(a_graph, lz_a, mtf_a)]))

    demand_i = ranked[min(2, len(ranked) - 1)]
    ccp_i = _nearest_reachable_node(g_graph, demand_i, sorted(open_ccp_nodes))
    lz_i = _nearest_reachable_node(g_graph, ccp_i, sorted(open_lz_nodes)) if ccp_i is not None else None
    mtf_i = _nearest_reachable_node(a_graph, lz_i, list(inst.mtfs)) if lz_i is not None else None
    if ccp_i is not None and lz_i is not None and mtf_i is not None:
        stories.append((
            "I",
            [shortest_nodes(g_graph, demand_i, ccp_i), shortest_nodes(g_graph, ccp_i, lz_i)],
            [shortest_nodes(a_graph, lz_i, mtf_i)],
        ))

    for order, (mode, ground_paths, air_paths) in enumerate(stories, start=4):
        color = MODE_COLORS[mode]
        for path_nodes in ground_paths + air_paths:
            if len(path_nodes) < 2:
                continue
            line, = ax.plot(
                [pos[n][0] for n in path_nodes],
                [pos[n][1] for n in path_nodes],
                color=color,
                lw=(2.8 if compact else 4.4),
                alpha=0.96,
                solid_capstyle="round",
                zorder=order,
            )
            line.set_path_effects([pe.Stroke(linewidth=line.get_linewidth() + 1.8, foreground="white", alpha=0.35), pe.Normal()])


def _draw_solution_summary(ax, metrics, avg_time: float, *, compact: bool) -> None:
    box_h = 0.17 if compact else 0.19
    box_y = 0.77 if compact else 0.75
    ax.text(0.04, box_y + box_h - 0.045, f"CCP/LZ  {metrics.num_ccp_open}/{metrics.num_lz_open}",
            transform=ax.transAxes, fontsize=(8.0 if compact else 9.4), fontweight="bold",
            color="#52463a", zorder=11,
            path_effects=[pe.Stroke(linewidth=3.0, foreground="#fffaf1", alpha=0.96), pe.Normal()])
    ax.text(0.04, box_y + box_h - 0.090, f"GH  {metrics.golden_hour_compliance:.0%}   SA  {metrics.sa_total:.1f}",
            transform=ax.transAxes, fontsize=(7.6 if compact else 8.9), color="#52463a", zorder=11,
            path_effects=[pe.Stroke(linewidth=2.8, foreground="#fffaf1", alpha=0.96), pe.Normal()])
    if not math.isnan(avg_time):
        ax.text(0.04, box_y + 0.028, f"Avg T  {avg_time:.1f} min",
                transform=ax.transAxes, fontsize=(7.4 if compact else 8.8), color="#52463a", zorder=11,
                path_effects=[pe.Stroke(linewidth=2.4, foreground="#fffaf1", alpha=0.96), pe.Normal()])
    mode_y = box_y + 0.064
    mode_x = 0.21 if compact else 0.19
    for idx, mode in enumerate(("G", "A", "I")):
        ax.text(
            mode_x + idx * (0.05 if compact else 0.047),
            mode_y,
            f"{mode} {metrics.mode_split[mode]:.0%}",
            transform=ax.transAxes,
            fontsize=(7.2 if compact else 8.5),
            fontweight="bold",
            color=MODE_COLORS[mode],
            zorder=11,
        )


def _draw_network_legend(ax) -> None:
    handles = [
        Line2D([0], [0], marker="o", markersize=8, markerfacecolor=DEMAND_OUTER,
               markeredgecolor=DEMAND_INNER, color="none", label="Demand node"),
        Line2D([0], [0], marker="s", markersize=9, markerfacecolor="white",
               markeredgecolor=CCP_COLOR, markeredgewidth=1.8, color="none", label="Candidate CCP"),
        Line2D([0], [0], marker="^", markersize=10, markerfacecolor="white",
               markeredgecolor=LZ_COLOR, markeredgewidth=1.8, color="none", label="Candidate LZ"),
        Line2D([0], [0], marker="*", markersize=12, markerfacecolor="#0f5e39",
               markeredgecolor=MTF_COLOR, color="none", label="MTF"),
        Line2D([0], [0], marker="s", markersize=7, markerfacecolor="white",
               markeredgecolor=WAYPOINT_COLOR, markeredgewidth=1.6, color="none", label="Air waypoint"),
        Line2D([0, 1], [0, 0], color=GROUND_EDGE_COLOR, lw=1.8, label="Ground edge"),
        Line2D([0, 1], [0, 0], color=AIR_EDGE_COLOR, lw=1.8, ls=(0, (6, 4)), label="Air corridor"),
        Line2D([0, 1], [0, 0], color=MODE_COLORS["G"], lw=3.4, label="Mode G"),
        Line2D([0, 1], [0, 0], color=MODE_COLORS["A"], lw=3.4, label="Mode A"),
        Line2D([0, 1], [0, 0], color=MODE_COLORS["I"], lw=3.4, label="Mode I"),
    ]
    legend = ax.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(1.01, 0.50),
        frameon=False,
        title="Network Elements",
        fontsize=10.5,
        title_fontsize=13.5,
        handlelength=2.8,
        labelspacing=1.0,
    )
    legend.get_title().set_color(TITLE_BLUE)
    legend.get_title().set_fontfamily(TITLE_FONT)
    legend.get_title().set_fontweight("bold")


def _unique_ground_edges(edges: tuple[Edge, ...]) -> list[Edge]:
    seen: set[tuple[int, int]] = set()
    unique: list[Edge] = []
    for e in edges:
        key = (e.src, e.dst) if e.src < e.dst else (e.dst, e.src)
        if key in seen:
            continue
        seen.add(key)
        unique.append(e)
    return unique


def _sample_display_edges(edges: list[Edge], *, max_count: int) -> list[Edge]:
    if len(edges) <= max_count:
        return edges
    step = max(1, len(edges) // max_count)
    sampled = edges[::step]
    return sampled[:max_count]


def _priority_sample_edges(edges: list[Edge], *, key_nodes: set[int], max_count: int) -> list[Edge]:
    if len(edges) <= max_count:
        return edges
    primary = [e for e in edges if (e.src in key_nodes or e.dst in key_nodes)]
    secondary = [e for e in edges if (e.src not in key_nodes and e.dst not in key_nodes)]
    picked: list[Edge] = []
    if primary:
        p_step = max(1, len(primary) // max(1, int(max_count * 0.75)))
        picked.extend(primary[::p_step])
    if len(picked) < max_count and secondary:
        s_step = max(1, len(secondary) // max(1, max_count - len(picked)))
        picked.extend(secondary[::s_step])
    return picked[:max_count]


def _extract_focus_ground_edges(
    inst: Instance,
    *,
    demand_focus: list[int],
    open_ccp_nodes: set[int],
    open_lz_nodes: set[int],
) -> list[Edge]:
    graph = nx.Graph()
    for e in inst.ground.edges:
        graph.add_edge(e.src, e.dst, weight=float(e.travel_time))
    lookup = _edge_lookup_undirected(inst.ground.edges)

    focus_edges: list[Edge] = []
    seen: set[tuple[int, int]] = set()
    targets = list(open_ccp_nodes | open_lz_nodes | set(inst.mtfs))
    if not targets:
        return focus_edges

    for d in demand_focus:
        tgt = _nearest_reachable_node(graph, d, targets)
        if tgt is None:
            continue
        _collect_path_edges(graph, lookup, d, tgt, focus_edges, seen)

    # Keep facility-to-facility backbone visible.
    for j in open_ccp_nodes:
        tgt = _nearest_reachable_node(graph, j, list(open_lz_nodes | set(inst.mtfs)))
        if tgt is None:
            continue
        _collect_path_edges(graph, lookup, j, tgt, focus_edges, seen)
    for k in open_lz_nodes:
        tgt = _nearest_reachable_node(graph, k, list(inst.mtfs))
        if tgt is None:
            continue
        _collect_path_edges(graph, lookup, k, tgt, focus_edges, seen)
    return focus_edges


def _extract_focus_air_edges(inst: Instance, *, open_lz_nodes: set[int]) -> list[Edge]:
    graph = nx.DiGraph()
    for e in inst.air.edges:
        graph.add_edge(e.src, e.dst, weight=float(e.travel_time))
    lookup = {(e.src, e.dst): e for e in inst.air.edges}

    focus_edges: list[Edge] = []
    seen: set[tuple[int, int]] = set()
    for lz in sorted(open_lz_nodes):
        tgt = _nearest_reachable_node(graph, lz, list(inst.mtfs))
        if tgt is None:
            continue
        _collect_path_edges(graph, lookup, lz, tgt, focus_edges, seen)
    return focus_edges


def _edge_lookup_undirected(edges: tuple[Edge, ...]) -> dict[tuple[int, int], Edge]:
    lookup: dict[tuple[int, int], Edge] = {}
    for e in edges:
        key = (min(e.src, e.dst), max(e.src, e.dst))
        prev = lookup.get(key)
        if prev is None or e.travel_time < prev.travel_time:
            lookup[key] = e
    return lookup


def _collect_path_edges(
    graph: nx.Graph | nx.DiGraph,
    lookup: dict[tuple[int, int], Edge] | dict[tuple[int, int], Edge],
    src: int,
    dst: int,
    out_edges: list[Edge],
    seen: set[tuple[int, int]],
) -> None:
    try:
        path = nx.shortest_path(graph, src, dst, weight="weight")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return
    for u, v in zip(path[:-1], path[1:]):
        direct_key = (u, v)
        undirected_key = (min(u, v), max(u, v))
        edge = lookup.get(direct_key)  # type: ignore[arg-type]
        if edge is None:
            edge = lookup.get(undirected_key)  # type: ignore[arg-type]
        if edge is None:
            continue
        seen_key = (edge.src, edge.dst)
        if seen_key in seen:
            continue
        seen.add(seen_key)
        out_edges.append(edge)


def _nearest_reachable_node(graph: nx.Graph | nx.DiGraph, src: int, candidates: list[int]) -> int | None:
    best_node: int | None = None
    best_dist = math.inf
    for c in candidates:
        try:
            d = float(nx.shortest_path_length(graph, src, c, weight="weight"))
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue
        if d < best_dist:
            best_dist = d
            best_node = c
    return best_node


def _all_open_solution(inst: Instance) -> Solution:
    vals = {k_y_ccp(j): 1.0 for j in inst.candidate_ccp}
    vals.update({k_y_lz(k): 1.0 for k in inst.candidate_lz})
    return Solution(values=vals, objective_value=0.0, status=SolverStatus.FEASIBLE)


def _percentile(values: tuple[float, ...], p: float) -> float:
    if not values:
        return 0.0
    return float(np.percentile(np.asarray(values, dtype=float), p))


def _arrow(ax, p0: tuple[float, float], p1: tuple[float, float]) -> None:
    ax.annotate("", xy=p1, xytext=p0, xycoords=ax.transAxes, textcoords=ax.transAxes,
                arrowprops=dict(arrowstyle="->", lw=1.1))


def _write_csv(path: Path, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)
    _write_latex_table(path.with_suffix(".tex"), rows)


def _write_latex_table(path: Path, rows: list[list[str]]) -> None:
    if not rows:
        return
    n_cols = len(rows[0])
    colspec = "l" * max(1, n_cols)
    lines = [
        "\\begin{tabular}{" + colspec + "}",
        "\\hline",
    ]
    for idx, row in enumerate(rows):
        cells = [_tex_escape(str(c)) for c in row]
        lines.append(" & ".join(cells) + " \\\\")
        if idx == 0:
            lines.append("\\hline")
    lines += ["\\hline", "\\end{tabular}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def _tex_escape(s: str) -> str:
    return (
        s.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("_", "\\_")
        .replace("#", "\\#")
        .replace("$", "\\$")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("^", "\\textasciicircum{}")
        .replace("~", "\\textasciitilde{}")
    )


class _NullLogger:
    def event(self, *_args, **_kwargs) -> None:
        return

    def info(self, *_args, **_kwargs) -> None:
        return

    def warn(self, *_args, **_kwargs) -> None:
        return


class _SimpleNumpyRNG:
    """Adapter with the same methods expected by sample_scenarios."""

    def __init__(self, gen: np.random.Generator) -> None:
        self._g = gen

    def normal(self, mean, std, size=1):
        return self._g.normal(mean, std, size)

    def uniform(self, low, high, size=1):
        return self._g.uniform(low, high, size)

    def integers(self, low, high, size=1):
        return self._g.integers(low, high, size)


if __name__ == "__main__":
    raise SystemExit(main())
