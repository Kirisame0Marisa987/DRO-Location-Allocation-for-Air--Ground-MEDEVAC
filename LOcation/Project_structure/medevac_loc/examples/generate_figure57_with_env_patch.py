from __future__ import annotations

import importlib.util
import os
import sys
import time
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ANACONDA_ROOT = Path(r"D:\Anaconda")


def _prepend_runtime_path() -> None:
    parts = [
        str(ANACONDA_ROOT),
        str(ANACONDA_ROOT / "Library" / "mingw-w64" / "bin"),
        str(ANACONDA_ROOT / "Library" / "usr" / "bin"),
        str(ANACONDA_ROOT / "Library" / "bin"),
        str(ANACONDA_ROOT / "Scripts"),
    ]
    os.environ["PATH"] = ";".join(parts + [os.environ.get("PATH", "")])


def _bootstrap_numpy() -> None:
    pkg_dir = ANACONDA_ROOT / "Lib" / "site-packages" / "numpy"
    init_py = pkg_dir / "__init__.py"
    source = init_py.read_text(encoding="utf-8")
    source = source.replace(
        "\n    blas_fpe_check()\n    del blas_fpe_check\n",
        "\n    # patched out for this environment: blas_fpe_check()\n    del blas_fpe_check\n",
    )
    spec = importlib.util.spec_from_file_location("numpy", init_py, submodule_search_locations=[str(pkg_dir)])
    if spec is None or spec.loader is None:
        raise RuntimeError("failed to create import spec for numpy")
    module = importlib.util.module_from_spec(spec)
    sys.modules["numpy"] = module
    exec(compile(source, str(init_py), "exec"), module.__dict__)


def main() -> int:
    _prepend_runtime_path()
    sys.path.insert(0, str(REPO_ROOT))
    sys.path.insert(0, str(REPO_ROOT / "src"))
    _bootstrap_numpy()

    import examples.generate_paper_outputs as paper

    out = REPO_ROOT / "out" / "paper_assets" / "figures"
    out.mkdir(parents=True, exist_ok=True)

    seed = 2026 + list(range(40, 81)).index(60)
    n_air, demand_count, ccp_count, lz_count, mtf_count = paper._scaled_layout_counts(60)
    inst = paper.make_synthetic_instance(
        seed=seed,
        n_ground=60,
        n_air=n_air,
        demand_count=demand_count,
        ccp_count=ccp_count,
        lz_count=lz_count,
        mtf_count=mtf_count,
    )
    t0 = time.time()
    benchmarks = paper._run_benchmarks(inst, paper.precompute_paths(inst, k=2), time_limit=16.0)
    print(f"[figure57] benchmarks ready in {time.time() - t0:.2f}s")

    paper._make_figure5(out / "Figure5.png", inst)
    print(f"[figure57] wrote {out / 'Figure5.png'}")
    paper._make_figure7(out / "Figure7.png", inst, benchmarks)
    print(f"[figure57] wrote {out / 'Figure7.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
