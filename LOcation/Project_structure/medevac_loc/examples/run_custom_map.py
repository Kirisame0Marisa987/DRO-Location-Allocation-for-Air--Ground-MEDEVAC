"""Solve from a custom map JSON file."""

from __future__ import annotations

import argparse
import io
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
sys.path.insert(0, REPO_ROOT)

from frontend.html_report import write_report
from medevac_loc.compose import production_solve_instance
from medevac_loc.domain import ModelConfig
from medevac_loc.instance_gen import load_instance_from_json, precompute_paths
from medevac_loc.usecases import SolveInstanceConfig


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--instance",
        default=os.path.join(os.path.dirname(__file__), "custom_map_template.json"),
        help="Path to custom map JSON",
    )
    parser.add_argument("--objective", choices=("max_sa", "max_equity", "min_cost"), default="max_sa")
    parser.add_argument("--k", type=int, default=2, help="Number of shortest paths")
    parser.add_argument("--report", default="output/custom_map_report.html")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    log_buffer = io.StringIO()
    uc = production_solve_instance(log_stream=log_buffer)
    instance = load_instance_from_json(args.instance)
    paths = precompute_paths(instance, k=args.k)
    cfg = SolveInstanceConfig(model=ModelConfig(objective=args.objective))
    result = uc.run(instance, paths, cfg)

    print("Solve completed")
    print(f"status: {result.solver_result.status.value}")
    print(f"incumbent: {result.solver_result.incumbent:.6f}")
    if result.metrics:
        print(f"SA total: {result.metrics.sa_total:.4f}")
        print(f"cost: {result.metrics.cost_total:.2f}")
        print(f"golden-hour compliance: {result.metrics.golden_hour_compliance:.1%}")

    if result.solver_result.solution:
        report_path = write_report(
            result,
            instance,
            result.solver_result.solution,
            args.report,
            log_text=log_buffer.getvalue(),
        )
        print(f"report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
