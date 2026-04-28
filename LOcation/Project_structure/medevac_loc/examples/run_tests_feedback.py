"""Run tests module-by-module with timeout and concise feedback."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from medevac_loc.testing import render_text_report, run_unittest_modules


DEFAULT_MODULES = (
    "tests.test_l0_entities",
    "tests.test_l1_builder",
    "tests.test_l1_custom_map",
    "tests.test_l0_testing_feedback",
    "tests.test_l2_solver",
    "tests.test_l2_phase2",
    "tests.test_l2_nested_benders",
    "tests.test_l3_usecase",
)


def main() -> int:
    report = run_unittest_modules(
        DEFAULT_MODULES,
        timeout_s=30.0,
        cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
    )
    print(render_text_report(report))
    for result in report.results:
        if result.status != "passed":
            print()
            print(f"--- {result.module} raw output ---")
            print(result.output or "(no output)")
    if report.failed or report.errors or report.timeouts:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
