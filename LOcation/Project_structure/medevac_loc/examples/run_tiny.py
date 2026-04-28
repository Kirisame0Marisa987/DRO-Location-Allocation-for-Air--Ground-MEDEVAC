"""End-to-end smoke run on the tiny canonical instance.

Demonstrates the full pipeline: instance generation, path precomputation,
production-wired SolveInstance, result storage, and metrics reporting.

Usage:
    python -m examples.run_tiny
"""

from __future__ import annotations

import io
import os
import sys

# Allow running from the repo root without installing.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from medevac_loc.compose import production_solve_instance
from medevac_loc.domain import ModelConfig
from medevac_loc.instance_gen import make_tiny_instance, precompute_paths
from medevac_loc.usecases import SolveInstanceConfig


def main() -> None:
    log_buffer = io.StringIO()
    uc = production_solve_instance(log_stream=log_buffer)

    instance = make_tiny_instance(seed=42)
    paths = precompute_paths(instance, k=2)

    cfg = SolveInstanceConfig(
        model=ModelConfig(objective="max_sa", sa_decay_lambda=0.05),
        time_limit=60.0,
    )

    result = uc.run(instance, paths, cfg)

    print("=" * 60)
    print("Walking-skeleton run -- DRO MEDEVAC location-allocation")
    print("=" * 60)
    print(f"Instance hash       : {result.instance_hash}")
    print(f"Solver status       : {result.solver_result.status.value}")
    print(f"Objective (max SA)  : {result.solver_result.incumbent:.4f}")
    print(f"Wall time           : {result.solver_result.wall_time*1000:.1f} ms")
    print(f"Total elapsed       : {result.elapsed_seconds*1000:.1f} ms")
    if result.metrics:
        m = result.metrics
        print()
        print("Metrics")
        print("-" * 60)
        print(f"  SA total                : {m.sa_total:.4f}")
        print(f"  SA min (equity)         : {m.sa_min:.4f}")
        print(f"  Cost (open facilities)  : {m.cost_total:.2f}")
        print(f"  Golden-Hour compliance  : {m.golden_hour_compliance:.2%}")
        print(f"  CCPs opened             : {m.num_ccp_open}")
        print(f"  LZs opened              : {m.num_lz_open}")
        print(f"  Mode split              : "
              f"G={m.mode_split['G']:.2f} A={m.mode_split['A']:.2f} "
              f"I={m.mode_split['I']:.2f}")
    print()
    print("Structured event log (JSON-line):")
    print("-" * 60)
    print(log_buffer.getvalue().rstrip())


if __name__ == "__main__":
    main()
