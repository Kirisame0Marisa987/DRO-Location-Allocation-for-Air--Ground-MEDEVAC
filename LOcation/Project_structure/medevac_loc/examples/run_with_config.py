"""Run a solve pipeline from a single JSON config file.

Usage:
    python examples/run_with_config.py --config examples/solve_config_template.json
"""

from __future__ import annotations

import argparse
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from frontend.html_report import write_report
from medevac_loc.compose import production_solve_instance
from medevac_loc.instance_gen import load_instance_from_json, make_tiny_instance, precompute_paths
from medevac_loc.run_config import SolveRunConfig, load_run_config


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        default=os.path.join(os.path.dirname(__file__), "solve_config_template.json"),
        help="Path to run config JSON",
    )
    parser.add_argument(
        "--report",
        default="output/config_report.html",
        help="HTML report output path",
    )
    return parser.parse_args()


def _load_instance(cfg: SolveRunConfig, cfg_path: str):
    if cfg.instance_source == "tiny":
        return make_tiny_instance(seed=cfg.seed)

    raw_path = cfg.instance_path or ""
    if not os.path.isabs(raw_path):
        raw_path = os.path.join(os.path.dirname(os.path.abspath(cfg_path)), raw_path)
    return load_instance_from_json(raw_path)


def main() -> int:
    args = _parse_args()
    cfg = load_run_config(args.config)
    log_buffer = io.StringIO()
    uc = production_solve_instance(log_stream=log_buffer)

    instance = _load_instance(cfg, args.config)
    paths = precompute_paths(instance, k=cfg.k_paths)
    result = uc.run(instance, paths, cfg.to_solve_instance_config())

    print("Solve completed")
    print(f"config: {os.path.abspath(args.config)}")
    print(f"status: {result.solver_result.status.value}")
    print(f"incumbent: {result.solver_result.incumbent:.6f}")
    if result.metrics:
        print(f"SA total: {result.metrics.sa_total:.4f}")
        print(f"cost: {result.metrics.cost_total:.2f}")
        print(f"golden-hour compliance: {result.metrics.golden_hour_compliance:.1%}")

    if result.solver_result.solution is not None:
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
