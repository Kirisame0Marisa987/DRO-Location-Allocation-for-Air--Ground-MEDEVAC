"""Solve the tiny instance and emit a self-contained HTML report.

Usage:
    python -m examples.run_with_report
"""

from __future__ import annotations

import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from frontend.html_report import write_report
from medevac_loc.compose import production_solve_instance
from medevac_loc.domain import ModelConfig
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths
from medevac_loc.usecases import SolveInstanceConfig


def main() -> None:
    log_buffer = io.StringIO()
    uc = production_solve_instance(log_stream=log_buffer)

    instance = make_tiny_instance(seed=42)
    paths = precompute_paths(instance, k=2)
    cfg = SolveInstanceConfig(model=ModelConfig(objective="max_sa"),
                              time_limit=60.0)
    rr = uc.run(instance, paths, cfg)

    out_path = os.path.join(os.path.dirname(__file__), "..", "output", "report.html")
    abs_path = write_report(rr, instance, rr.solver_result.solution,
                            out_path, log_text=log_buffer.getvalue())
    print(f"HTML report written to: {abs_path}")
    print(f"Open it with:  file://{abs_path}")


if __name__ == "__main__":
    main()
