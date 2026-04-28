"""Streamlit front-end -- the F1/F2/F3 components from the architecture doc.

Run with:
    pip install streamlit
    streamlit run frontend/streamlit_app.py

This is the rich, interactive alternative to `html_report.py`. Phase 3 will
flesh out the Pareto explorer and convergence view; Phase 1 ships F1
(Configuration console) + a minimal F2 (network view) so you can iterate on
parameters interactively.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile

# Allow running from the repo root without installing.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

try:
    import streamlit as st
except ImportError as e:
    raise SystemExit(
        "Streamlit is not installed. Install with `pip install streamlit`,\n"
        "or use the stdlib alternative `frontend.html_report` instead."
    ) from e

from medevac_loc.adapters import MatplotlibPlotter
from medevac_loc.compose import production_solve_instance
from medevac_loc.instance_gen import (
    load_instance_from_json,
    make_tiny_instance,
    precompute_paths,
)
from medevac_loc.run_config import SolveRunConfig


st.set_page_config(page_title="MEDEVAC location-allocation", layout="wide")
st.title("Air-ground intermodal MEDEVAC location-allocation")
st.caption("Phase 1 walking skeleton -- DRO + nested Benders coming in Phase 2")

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _run_python_tool(title: str, script_name: str, extra: list[str] | None = None) -> None:
    script_path = os.path.join(REPO_ROOT, "examples", script_name)
    cmd = [sys.executable, script_path]
    if extra:
        cmd.extend(extra)
    proc = subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    out = (proc.stdout or "") + (("\n" + proc.stderr) if proc.stderr else "")
    if not out.strip():
        out = "(no output)\n"
    out += f"\n[exit code] {proc.returncode}\n"
    st.session_state["tool_title"] = title
    st.session_state["tool_output"] = out


# --------------------------------------------------------------------------- #
# F1: Configuration console (sidebar)
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.header("Configuration")

    uploaded = st.file_uploader("Load run config (.json)", type=["json"])
    loaded_cfg = None
    if uploaded is not None:
        try:
            loaded_cfg = SolveRunConfig.from_mapping(
                json.loads(uploaded.getvalue().decode("utf-8"))
            )
            st.success("Config loaded from file")
        except Exception as exc:
            st.error(f"Invalid config: {exc}")

    base_cfg = loaded_cfg or SolveRunConfig()
    default_custom_path = os.path.join(
        os.path.dirname(__file__), "..", "examples", "custom_map_template.json"
    )

    instance_source = st.selectbox(
        "Instance source",
        ["tiny", "custom"],
        index=(1 if base_cfg.instance_source == "custom" else 0),
    )
    instance_path = st.text_input(
        "Custom map JSON path",
        value=base_cfg.instance_path or default_custom_path,
        disabled=(instance_source != "custom"),
    )
    seed = st.number_input("Instance seed", min_value=0, value=int(base_cfg.seed), step=1)
    k_paths = st.number_input("K shortest paths", min_value=1, value=int(base_cfg.k_paths), step=1)
    objective = st.selectbox(
        "Objective",
        ["max_sa", "max_equity", "min_cost"],
        index=["max_sa", "max_equity", "min_cost"].index(base_cfg.objective),
    )
    sa_lambda = st.slider("SA decay lambda", 0.01, 0.20, float(base_cfg.sa_decay_lambda), 0.01)

    st.subheader("Benchmark switches (B1-B4)")
    enable_C5 = st.checkbox("(C5) Air corridor capacity", value=base_cfg.enable_c5)
    enable_C6 = st.checkbox("(C6) Transshipment coupling", value=base_cfg.enable_c6)
    enable_G = st.checkbox("Ground mode (G)", value=base_cfg.enable_ground_mode)
    enable_A = st.checkbox("Air mode (A)", value=base_cfg.enable_air_mode)
    enable_I = st.checkbox("Intermodal mode (I)", value=base_cfg.enable_intermodal_mode)

    st.subheader("Multi-objective epsilons")
    eps_eq_on = st.checkbox("Constrain equity F2 >= eps", value=base_cfg.epsilon_equity is not None)
    eps_eq = st.number_input("eps_equity", value=float(base_cfg.epsilon_equity or 0.0), step=0.01,
                             disabled=not eps_eq_on)
    eps_cost_on = st.checkbox("Constrain cost F3 <= eps", value=base_cfg.epsilon_cost is not None)
    eps_cost = st.number_input("eps_cost", value=float(base_cfg.epsilon_cost or 1000.0), step=50.0,
                                disabled=not eps_cost_on)
    time_limit = st.number_input("Time limit (s)", min_value=1.0, value=float(base_cfg.time_limit or 60.0), step=1.0)
    gap_tolerance = st.number_input(
        "Gap tolerance",
        min_value=1e-8,
        max_value=1.0,
        value=float(base_cfg.gap_tolerance),
        format="%.6f",
    )

    run_cfg = SolveRunConfig(
        instance_source=instance_source,
        instance_path=(instance_path if instance_source == "custom" else None),
        seed=int(seed),
        k_paths=int(k_paths),
        objective=objective,
        sa_decay_lambda=float(sa_lambda),
        enable_c5=enable_C5,
        enable_c6=enable_C6,
        enable_ground_mode=enable_G,
        enable_air_mode=enable_A,
        enable_intermodal_mode=enable_I,
        epsilon_equity=(float(eps_eq) if eps_eq_on else None),
        epsilon_cost=(float(eps_cost) if eps_cost_on else None),
        time_limit=float(time_limit),
        gap_tolerance=float(gap_tolerance),
    )

    st.download_button(
        "Download current config",
        data=json.dumps(run_cfg.to_mapping(), ensure_ascii=True, sort_keys=True, indent=2),
        file_name="solve_config.json",
        mime="application/json",
    )

    run_button = st.button("Solve", type="primary")

    st.markdown("---")
    st.subheader("Utility Actions")
    c1, c2 = st.columns(2)
    with c1:
        run_tiny_btn = st.button("Run Tiny Demo", key="tool_tiny")
        run_phase2_btn = st.button("Run Phase2 Demo", key="tool_phase2")
        run_custom_btn = st.button("Run Custom Map", key="tool_custom")
        run_tests_btn = st.button("Run Tests Feedback", key="tool_tests")
        paper_mode = st.selectbox("Paper mode", ["quick", "full"], index=0, key="tool_paper_mode")
    with c2:
        run_phase3_btn = st.button("Run Phase3 Demo", key="tool_phase3")
        run_report_btn = st.button("Generate HTML Report", key="tool_report")
        run_cfg_btn = st.button("Run With Config", key="tool_cfg")
        paper_complexity = st.selectbox("Complexity", ["high", "baseline"], index=0, key="tool_paper_complexity")
    run_paper_btn = st.button("Generate Paper Outputs", key="tool_paper")

if run_tiny_btn:
    _run_python_tool("Run Tiny Demo", "run_tiny.py")
if run_phase2_btn:
    _run_python_tool("Run Phase2 Demo", "run_phase2.py")
if run_phase3_btn:
    _run_python_tool("Run Phase3 Demo", "run_phase3.py")
if run_report_btn:
    _run_python_tool("Generate HTML Report", "run_with_report.py")
if run_custom_btn:
    custom_path = run_cfg.instance_path or os.path.join(REPO_ROOT, "examples", "custom_map_template.json")
    _run_python_tool(
        "Run Custom Map",
        "run_custom_map.py",
        ["--instance", custom_path, "--objective", run_cfg.objective, "--k", str(run_cfg.k_paths)],
    )
if run_tests_btn:
    _run_python_tool("Run Tests With Feedback", "run_tests_feedback.py")
if run_cfg_btn:
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        cfg_path = f.name
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(run_cfg.to_mapping(), f, ensure_ascii=True, sort_keys=True, indent=2)
    _run_python_tool(
        "Run With Config",
        "run_with_config.py",
        ["--config", cfg_path, "--report", os.path.join(REPO_ROOT, "output", "config_report.html")],
    )
if run_paper_btn:
    _run_python_tool(
        f"Generate Paper Outputs ({paper_mode}, {paper_complexity})",
        "generate_paper_outputs.py",
        ["--mode", paper_mode, "--complexity", paper_complexity, "--out", "output/paper_assets"],
    )


# --------------------------------------------------------------------------- #
# Run pipeline
# --------------------------------------------------------------------------- #
if run_button:
    log_buffer = io.StringIO()
    uc = production_solve_instance(log_stream=log_buffer)
    if run_cfg.instance_source == "tiny":
        instance = make_tiny_instance(seed=int(run_cfg.seed))
    else:
        instance = load_instance_from_json(run_cfg.instance_path or "")
    paths = precompute_paths(instance, k=run_cfg.k_paths)
    rr = uc.run(instance, paths, run_cfg.to_solve_instance_config())

    # ------------------------------------------------------------------ #
    # F2: Solution Visualizer (network view + summary)
    # ------------------------------------------------------------------ #
    col_a, col_b = st.columns([1.2, 1.0])

    with col_a:
        st.subheader("Solution network")
        plotter = MatplotlibPlotter()
        if rr.solver_result.solution is not None:
            fig = plotter.plot_network(instance=instance,
                                       solution=rr.solver_result.solution)
            st.pyplot(fig, use_container_width=True)
        else:
            st.warning("No primal solution to visualize.")

    with col_b:
        st.subheader("Headline metrics")
        if rr.metrics is not None:
            m = rr.metrics
            st.metric("SA total (F1)",    f"{m.sa_total:.4f}")
            st.metric("SA min (F2)",       f"{m.sa_min:.4f}")
            st.metric("Cost (F3)",         f"{m.cost_total:.2f}")
            st.metric("Golden Hour %",     f"{m.golden_hour_compliance:.1%}")
            st.metric("CCPs / LZs opened",
                      f"{m.num_ccp_open} / {m.num_lz_open}")
            st.write("Mode split:",
                     {k: round(v, 3) for k, v in m.mode_split.items()})

        st.subheader("Solver")
        sr = rr.solver_result
        st.code(
            f"status     : {sr.status.value}\n"
            f"incumbent  : {sr.incumbent:.6f}\n"
            f"bound      : {sr.bound:.6f}\n"
            f"gap        : {sr.gap:.2e}\n"
            f"wall time  : {sr.wall_time*1000:.1f} ms\n",
            language="text")

    # ------------------------------------------------------------------ #
    # F3: Experiment dashboard preview (single row for now)
    # ------------------------------------------------------------------ #
    st.subheader("Run record")
    st.json({
        "instance_hash": rr.instance_hash,
        "key": rr.key,
        "config_summary": dict(rr.config_summary),
        "elapsed_seconds": rr.elapsed_seconds,
    })

    with st.expander("Structured event log"):
        st.code(log_buffer.getvalue() or "(empty)", language="json")

else:
    st.info("Configure parameters in the sidebar and press **Solve** to run.")

if "tool_output" in st.session_state:
    st.subheader(st.session_state.get("tool_title", "Tool Output"))
    st.code(st.session_state["tool_output"], language="text")
