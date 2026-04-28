"""Structured unittest feedback with per-module timeout."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Sequence


_RAN_RE = re.compile(r"Ran\s+(\d+)\s+tests?", re.IGNORECASE)
_OK_RE = re.compile(r"\bOK\b(?:\s+\(skipped=(\d+)\))?", re.IGNORECASE)
_FAILED_RE = re.compile(
    r"FAILED\s+\((?:failures=(\d+))?(?:,\s*)?(?:errors=(\d+))?(?:,\s*)?(?:skipped=(\d+))?\)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ModuleTestResult:
    module: str
    status: str  # passed | failed | timeout | error
    duration_s: float
    tests_run: int
    failures: int
    errors: int
    skipped: int
    return_code: int
    output: str


@dataclass(frozen=True)
class TestRunReport:
    started_at: datetime
    finished_at: datetime
    results: tuple[ModuleTestResult, ...]

    @property
    def duration_s(self) -> float:
        return (self.finished_at - self.started_at).total_seconds()

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.status == "passed")

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if r.status == "failed")

    @property
    def timeouts(self) -> int:
        return sum(1 for r in self.results if r.status == "timeout")

    @property
    def errors(self) -> int:
        return sum(1 for r in self.results if r.status == "error")


def run_unittest_modules(
    modules: Sequence[str],
    *,
    timeout_s: float = 45.0,
    cwd: str | None = None,
) -> TestRunReport:
    started = datetime.now(timezone.utc)
    base_cwd = cwd if cwd is not None else str(Path.cwd())

    results: list[ModuleTestResult] = []
    for module in modules:
        t0 = time.perf_counter()
        cmd = [sys.executable, "-m", "unittest", module, "-v"]
        try:
            cp = subprocess.run(
                cmd,
                cwd=base_cwd,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
            output = (cp.stdout or "") + (cp.stderr or "")
            parsed = _parse_unittest_output(output)
            status = "passed" if cp.returncode == 0 else "failed"
            results.append(
                ModuleTestResult(
                    module=module,
                    status=status,
                    duration_s=time.perf_counter() - t0,
                    tests_run=parsed["tests_run"],
                    failures=parsed["failures"],
                    errors=parsed["errors"],
                    skipped=parsed["skipped"],
                    return_code=cp.returncode,
                    output=output.strip(),
                )
            )
        except subprocess.TimeoutExpired as exc:
            output = ((exc.stdout or "") + (exc.stderr or "")).strip()
            results.append(
                ModuleTestResult(
                    module=module,
                    status="timeout",
                    duration_s=time.perf_counter() - t0,
                    tests_run=0,
                    failures=0,
                    errors=1,
                    skipped=0,
                    return_code=124,
                    output=output,
                )
            )
        except Exception as exc:  # pragma: no cover - defensive
            results.append(
                ModuleTestResult(
                    module=module,
                    status="error",
                    duration_s=time.perf_counter() - t0,
                    tests_run=0,
                    failures=0,
                    errors=1,
                    skipped=0,
                    return_code=1,
                    output=f"{type(exc).__name__}: {exc}",
                )
            )

    finished = datetime.now(timezone.utc)
    return TestRunReport(started_at=started, finished_at=finished, results=tuple(results))


def render_text_report(report: TestRunReport) -> str:
    lines = [
        "MEDEVAC Test Feedback",
        f"Started (UTC): {report.started_at.isoformat()}",
        f"Finished (UTC): {report.finished_at.isoformat()}",
        f"Duration: {report.duration_s:.2f}s",
        (
            "Modules: "
            f"passed={report.passed}, failed={report.failed}, "
            f"timeouts={report.timeouts}, errors={report.errors}"
        ),
        "",
    ]
    for result in report.results:
        lines.append(
            f"[{result.status.upper():7}] {result.module}  "
            f"(tests={result.tests_run}, fail={result.failures}, "
            f"err={result.errors}, skip={result.skipped}, "
            f"{result.duration_s:.2f}s)"
        )
    return "\n".join(lines)


def _parse_unittest_output(output: str) -> dict[str, int]:
    tests_run = 0
    failures = 0
    errors = 0
    skipped = 0

    ran = _RAN_RE.search(output)
    if ran:
        tests_run = int(ran.group(1))

    failed = _FAILED_RE.search(output)
    if failed:
        failures = int(failed.group(1) or 0)
        errors = int(failed.group(2) or 0)
        skipped = int(failed.group(3) or 0)
    else:
        ok = _OK_RE.search(output)
        if ok:
            skipped = int(ok.group(1) or 0)

    return {
        "tests_run": tests_run,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
    }


__all__ = [
    "ModuleTestResult",
    "TestRunReport",
    "render_text_report",
    "run_unittest_modules",
]
