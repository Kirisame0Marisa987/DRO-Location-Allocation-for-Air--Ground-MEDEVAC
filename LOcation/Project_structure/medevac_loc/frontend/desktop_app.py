"""Desktop GUI front-end (Tkinter) for local interactive runs."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from medevac_loc.adapters import MatplotlibPlotter
from medevac_loc.compose import production_solve_instance
from medevac_loc.instance_gen import load_instance_from_json, make_tiny_instance, precompute_paths
from medevac_loc.run_config import SolveRunConfig, load_run_config, save_run_config
from medevac_loc.testing import render_text_report, run_unittest_modules


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_MODULES = (
    "tests.test_l0_entities",
    "tests.test_l0_testing_feedback",
    "tests.test_l1_builder",
    "tests.test_l1_custom_map",
    "tests.test_l2_solver",
    "tests.test_l2_phase2",
    "tests.test_l2_nested_benders",
    "tests.test_l3_usecase",
)


class DesktopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("MEDEVAC Optimizer Desktop")
        self.geometry("1280x800")

        self.instance_source = tk.StringVar(value="tiny")
        self.instance_path = tk.StringVar(
            value=os.path.join(REPO_ROOT, "examples", "custom_map_template.json")
        )
        self.seed = tk.IntVar(value=42)
        self.k_paths = tk.IntVar(value=2)
        self.objective = tk.StringVar(value="max_sa")
        self.sa_lambda = tk.DoubleVar(value=0.05)
        self.enable_c5 = tk.BooleanVar(value=True)
        self.enable_c6 = tk.BooleanVar(value=True)
        self.enable_g = tk.BooleanVar(value=True)
        self.enable_a = tk.BooleanVar(value=True)
        self.enable_i = tk.BooleanVar(value=True)
        self.time_limit = tk.DoubleVar(value=60.0)
        self.gap_tolerance = tk.DoubleVar(value=1e-4)
        self.test_timeout_s = tk.DoubleVar(value=30.0)
        self.paper_mode = tk.StringVar(value="quick")
        self.paper_complexity = tk.StringVar(value="high")

        self._figure_canvas = None
        self._tool_buttons: list[ttk.Button] = []
        self._build_ui()

    def _build_ui(self) -> None:
        root = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        root.pack(fill=tk.BOTH, expand=True)

        controls = ttk.Frame(root, padding=10)
        content = ttk.Frame(root, padding=10)
        root.add(controls, weight=1)
        root.add(content, weight=3)

        self._build_controls(controls)
        self._build_content(content)

    def _build_controls(self, parent: ttk.Frame) -> None:
        row = 0
        ttk.Label(parent, text="Data Source").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Radiobutton(
            parent, text="Tiny built-in instance", variable=self.instance_source, value="tiny"
        ).grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Radiobutton(
            parent, text="Custom map JSON", variable=self.instance_source, value="custom"
        ).grid(row=row, column=0, sticky="w")
        row += 1

        path_row = ttk.Frame(parent)
        path_row.grid(row=row, column=0, sticky="ew", pady=(2, 8))
        path_row.columnconfigure(0, weight=1)
        ttk.Entry(path_row, textvariable=self.instance_path).grid(row=0, column=0, sticky="ew")
        ttk.Button(path_row, text="Browse", command=self._choose_instance).grid(row=0, column=1, padx=(6, 0))
        row += 1

        ttk.Label(parent, text="Objective").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Combobox(
            parent,
            textvariable=self.objective,
            values=("max_sa", "max_equity", "min_cost"),
            state="readonly",
        ).grid(row=row, column=0, sticky="ew", pady=(0, 8))
        row += 1

        ttk.Label(parent, text="Seed (tiny instance)").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Spinbox(parent, from_=0, to=999999, textvariable=self.seed).grid(
            row=row, column=0, sticky="ew", pady=(0, 8)
        )
        row += 1

        ttk.Label(parent, text="K shortest paths").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Spinbox(parent, from_=1, to=10, textvariable=self.k_paths).grid(
            row=row, column=0, sticky="ew", pady=(0, 8)
        )
        row += 1

        ttk.Label(parent, text="SA decay lambda").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Spinbox(parent, from_=0.01, to=1.0, increment=0.01, textvariable=self.sa_lambda).grid(
            row=row, column=0, sticky="ew", pady=(0, 8)
        )
        row += 1

        ttk.Checkbutton(parent, text="Enable C5 (air capacity)", variable=self.enable_c5).grid(
            row=row, column=0, sticky="w"
        )
        row += 1
        ttk.Checkbutton(parent, text="Enable C6 (coupling)", variable=self.enable_c6).grid(
            row=row, column=0, sticky="w"
        )
        row += 1
        ttk.Checkbutton(parent, text="Ground mode", variable=self.enable_g).grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Checkbutton(parent, text="Air mode", variable=self.enable_a).grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Checkbutton(parent, text="Intermodal mode", variable=self.enable_i).grid(
            row=row, column=0, sticky="w", pady=(0, 8)
        )
        row += 1

        ttk.Label(parent, text="Time limit (s)").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Spinbox(parent, from_=1.0, to=36000.0, increment=1.0, textvariable=self.time_limit).grid(
            row=row, column=0, sticky="ew", pady=(0, 8)
        )
        row += 1

        ttk.Label(parent, text="Gap tolerance").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Spinbox(parent, from_=0.000001, to=0.1, increment=0.0001, textvariable=self.gap_tolerance).grid(
            row=row, column=0, sticky="ew", pady=(0, 8)
        )
        row += 1

        cfg_buttons = ttk.Frame(parent)
        cfg_buttons.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        cfg_buttons.columnconfigure(0, weight=1)
        cfg_buttons.columnconfigure(1, weight=1)
        ttk.Button(cfg_buttons, text="Load Config", command=self._load_config_file).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(cfg_buttons, text="Save Config", command=self._save_config_file).grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )
        row += 1

        self.solve_btn = ttk.Button(parent, text="Solve", command=self._start_solve)
        self.solve_btn.grid(row=row, column=0, sticky="ew", pady=(4, 6))
        row += 1

        ttk.Label(parent, text="Test timeout (s)").grid(row=row, column=0, sticky="w")
        row += 1
        ttk.Spinbox(parent, from_=5, to=300, textvariable=self.test_timeout_s).grid(
            row=row, column=0, sticky="ew", pady=(0, 8)
        )
        row += 1

        self.test_btn = ttk.Button(parent, text="Run Tests With Feedback", command=self._start_tests)
        self.test_btn.grid(row=row, column=0, sticky="ew")
        row += 1

        ttk.Separator(parent, orient="horizontal").grid(row=row, column=0, sticky="ew", pady=(10, 8))
        row += 1
        ttk.Label(parent, text="Frontend Tools").grid(row=row, column=0, sticky="w")
        row += 1

        tools = ttk.Frame(parent)
        tools.grid(row=row, column=0, sticky="ew")
        tools.columnconfigure(0, weight=1)
        tools.columnconfigure(1, weight=1)

        def add_tool(text: str, cmd):
            btn = ttk.Button(tools, text=text, command=cmd)
            self._tool_buttons.append(btn)
            return btn

        add_tool("Run Tiny Demo", self._start_run_tiny).grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=2)
        add_tool("Run Phase2 Demo", self._start_run_phase2).grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=2)
        add_tool("Run Phase3 Demo", self._start_run_phase3).grid(row=1, column=0, sticky="ew", padx=(0, 4), pady=2)
        add_tool("Generate HTML Report", self._start_run_with_report).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=2)
        add_tool("Run Custom Map", self._start_run_custom_map).grid(row=2, column=0, sticky="ew", padx=(0, 4), pady=2)
        add_tool("Run With Config", self._start_run_with_config).grid(row=2, column=1, sticky="ew", padx=(4, 0), pady=2)
        row += 1

        paper_row = ttk.Frame(parent)
        paper_row.grid(row=row, column=0, sticky="ew", pady=(6, 2))
        paper_row.columnconfigure(0, weight=1)
        paper_row.columnconfigure(1, weight=1)
        paper_row.columnconfigure(2, weight=1)
        ttk.Label(paper_row, text="Paper mode").grid(row=0, column=0, sticky="w")
        ttk.Combobox(
            paper_row,
            textvariable=self.paper_mode,
            values=("quick", "full"),
            state="readonly",
            width=8,
        ).grid(row=1, column=0, sticky="ew", padx=(0, 4))
        ttk.Label(paper_row, text="Complexity").grid(row=0, column=1, sticky="w")
        ttk.Combobox(
            paper_row,
            textvariable=self.paper_complexity,
            values=("high", "baseline"),
            state="readonly",
            width=10,
        ).grid(row=1, column=1, sticky="ew", padx=(4, 4))
        add_tool("Generate Paper Outputs", self._start_generate_paper_outputs).grid(
            row=1, column=2, sticky="ew", padx=(4, 0), pady=0
        )
        row += 1

        self.status_var = tk.StringVar(value="Ready")
        ttk.Label(parent, textvariable=self.status_var, foreground="#555").grid(
            row=row, column=0, sticky="w", pady=(12, 0)
        )

        parent.columnconfigure(0, weight=1)

    def _build_content(self, parent: ttk.Frame) -> None:
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True)

        tab_result = ttk.Frame(notebook)
        tab_log = ttk.Frame(notebook)
        tab_tests = ttk.Frame(notebook)
        notebook.add(tab_result, text="Result")
        notebook.add(tab_log, text="Solver Log")
        notebook.add(tab_tests, text="Test Feedback")

        top = ttk.Frame(tab_result)
        top.pack(fill=tk.BOTH, expand=True)
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=2)

        self.metrics_text = tk.Text(top, height=16, width=44)
        self.metrics_text.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.plot_frame = ttk.Frame(top)
        self.plot_frame.grid(row=0, column=1, sticky="nsew")

        self.log_text = tk.Text(tab_log)
        self.log_text.pack(fill=tk.BOTH, expand=True)

        self.test_text = tk.Text(tab_tests)
        self.test_text.pack(fill=tk.BOTH, expand=True)

    def _choose_instance(self) -> None:
        selected = filedialog.askopenfilename(
            title="Select custom map JSON",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
            initialdir=REPO_ROOT,
        )
        if selected:
            self.instance_path.set(selected)
            self.instance_source.set("custom")

    def _start_solve(self) -> None:
        self.solve_btn.configure(state=tk.DISABLED)
        self.status_var.set("Running solve...")
        thread = threading.Thread(target=self._solve_worker, daemon=True)
        thread.start()

    def _solve_worker(self) -> None:
        try:
            log_buffer = io.StringIO()
            uc = production_solve_instance(log_stream=log_buffer)
            run_cfg = self._build_run_config_from_ui()
            instance = self._load_instance(run_cfg)
            paths = precompute_paths(instance, k=run_cfg.k_paths)
            result = uc.run(instance, paths, run_cfg.to_solve_instance_config())
            self.after(0, self._render_result, instance, result, log_buffer.getvalue())
        except Exception as exc:
            self.after(0, self._show_error, "Solve failed", str(exc))
        finally:
            self.after(0, self._finish_solve)

    def _finish_solve(self) -> None:
        self.solve_btn.configure(state=tk.NORMAL)
        self.status_var.set("Ready")

    def _start_tests(self) -> None:
        self.test_btn.configure(state=tk.DISABLED)
        self.status_var.set("Running tests...")
        thread = threading.Thread(target=self._tests_worker, daemon=True)
        thread.start()

    def _tests_worker(self) -> None:
        try:
            report = run_unittest_modules(
                DEFAULT_MODULES,
                timeout_s=float(self.test_timeout_s.get()),
                cwd=REPO_ROOT,
            )
            text = render_text_report(report)
            for result in report.results:
                if result.status != "passed":
                    text += f"\n\n--- {result.module} raw output ---\n{result.output or '(no output)'}"
            self.after(0, self._render_test_feedback, text)
        except Exception as exc:
            self.after(0, self._show_error, "Test run failed", str(exc))
        finally:
            self.after(0, self._finish_tests)

    def _finish_tests(self) -> None:
        self.test_btn.configure(state=tk.NORMAL)
        self.status_var.set("Ready")

    def _render_test_feedback(self, text: str) -> None:
        self.test_text.delete("1.0", tk.END)
        self.test_text.insert("1.0", text)

    def _load_instance(self, cfg: SolveRunConfig):
        if cfg.instance_source == "tiny":
            return make_tiny_instance(seed=cfg.seed)
        return load_instance_from_json(cfg.instance_path or "")

    def _build_run_config_from_ui(self) -> SolveRunConfig:
        return SolveRunConfig(
            instance_source=self.instance_source.get(),
            instance_path=self.instance_path.get(),
            seed=int(self.seed.get()),
            k_paths=max(1, int(self.k_paths.get())),
            objective=self.objective.get(),
            sa_decay_lambda=float(self.sa_lambda.get()),
            enable_c5=bool(self.enable_c5.get()),
            enable_c6=bool(self.enable_c6.get()),
            enable_ground_mode=bool(self.enable_g.get()),
            enable_air_mode=bool(self.enable_a.get()),
            enable_intermodal_mode=bool(self.enable_i.get()),
            time_limit=float(self.time_limit.get()),
            gap_tolerance=float(self.gap_tolerance.get()),
        )

    def _apply_run_config_to_ui(self, cfg: SolveRunConfig) -> None:
        self.instance_source.set(cfg.instance_source)
        if cfg.instance_path is not None:
            self.instance_path.set(cfg.instance_path)
        self.seed.set(cfg.seed)
        self.k_paths.set(cfg.k_paths)
        self.objective.set(cfg.objective)
        self.sa_lambda.set(cfg.sa_decay_lambda)
        self.enable_c5.set(cfg.enable_c5)
        self.enable_c6.set(cfg.enable_c6)
        self.enable_g.set(cfg.enable_ground_mode)
        self.enable_a.set(cfg.enable_air_mode)
        self.enable_i.set(cfg.enable_intermodal_mode)
        self.time_limit.set(cfg.time_limit or 60.0)
        self.gap_tolerance.set(cfg.gap_tolerance)

    def _load_config_file(self) -> None:
        selected = filedialog.askopenfilename(
            title="Load run config JSON",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
            initialdir=REPO_ROOT,
        )
        if not selected:
            return
        try:
            cfg = load_run_config(selected)
            self._apply_run_config_to_ui(cfg)
            self.status_var.set(f"Loaded config: {os.path.basename(selected)}")
        except Exception as exc:
            self._show_error("Load config failed", str(exc))

    def _save_config_file(self) -> None:
        selected = filedialog.asksaveasfilename(
            title="Save run config JSON",
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
            initialdir=REPO_ROOT,
        )
        if not selected:
            return
        try:
            out = save_run_config(self._build_run_config_from_ui(), selected)
            self.status_var.set(f"Saved config: {os.path.basename(out)}")
        except Exception as exc:
            self._show_error("Save config failed", str(exc))

    def _render_result(self, instance, run_result, log_text: str) -> None:
        self.metrics_text.delete("1.0", tk.END)
        self.log_text.delete("1.0", tk.END)
        self.log_text.insert("1.0", log_text or "(empty)")

        sr = run_result.solver_result
        lines = [
            f"status: {sr.status.value}",
            f"incumbent: {sr.incumbent:.6f}",
            f"bound: {sr.bound:.6f}",
            f"gap: {sr.gap:.2e}",
            f"elapsed: {run_result.elapsed_seconds:.3f}s",
        ]
        if run_result.metrics is not None:
            m = run_result.metrics
            lines += [
                "",
                f"SA total (F1): {m.sa_total:.4f}",
                f"SA min (F2): {m.sa_min:.4f}",
                f"Cost (F3): {m.cost_total:.2f}",
                f"Golden Hour: {m.golden_hour_compliance:.1%}",
                f"CCP opened: {m.num_ccp_open}",
                f"LZ opened: {m.num_lz_open}",
                f"Mode split: {dict(m.mode_split)}",
            ]
        self.metrics_text.insert("1.0", "\n".join(lines))

        if self._figure_canvas is not None:
            self._figure_canvas.get_tk_widget().destroy()
            self._figure_canvas = None

        if run_result.solver_result.solution is None:
            return
        plotter = MatplotlibPlotter()
        fig = plotter.plot_network(instance=instance, solution=run_result.solver_result.solution)
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

        self._figure_canvas = FigureCanvasTkAgg(fig, master=self.plot_frame)
        self._figure_canvas.draw()
        self._figure_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def _show_error(self, title: str, message: str) -> None:
        messagebox.showerror(title, message)

    def _append_log(self, text: str) -> None:
        self.log_text.insert(tk.END, text)
        self.log_text.see(tk.END)

    def _set_tools_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        for btn in self._tool_buttons:
            btn.configure(state=state)

    def _start_tool(self, title: str, args: list[str], *, cwd: str = REPO_ROOT) -> None:
        self._set_tools_enabled(False)
        self.status_var.set(f"Running: {title} ...")
        self._append_log(f"\n\n=== {title} ===\n$ {' '.join(args)}\n")
        threading.Thread(target=self._tool_worker, args=(title, args, cwd), daemon=True).start()

    def _tool_worker(self, title: str, args: list[str], cwd: str) -> None:
        try:
            proc = subprocess.run(
                args,
                cwd=cwd,
                text=True,
                capture_output=True,
                check=False,
            )
            output = (proc.stdout or "") + (("\n" + proc.stderr) if proc.stderr else "")
            if not output.strip():
                output = "(no output)\n"
            output += f"\n[exit code] {proc.returncode}\n"
            self.after(0, self._append_log, output)
        except Exception as exc:
            self.after(0, self._append_log, f"Tool failed: {exc}\n")
            self.after(0, self._show_error, "Tool failed", str(exc))
        finally:
            self.after(0, self._finish_tool)

    def _finish_tool(self) -> None:
        self._set_tools_enabled(True)
        self.status_var.set("Ready")

    def _python_script_cmd(self, script_name: str, extra: list[str] | None = None) -> list[str]:
        script_path = os.path.join(REPO_ROOT, "examples", script_name)
        cmd = [sys.executable, script_path]
        if extra:
            cmd.extend(extra)
        return cmd

    def _start_run_tiny(self) -> None:
        self._start_tool("Run Tiny Demo", self._python_script_cmd("run_tiny.py"))

    def _start_run_phase2(self) -> None:
        self._start_tool("Run Phase2 Demo", self._python_script_cmd("run_phase2.py"))

    def _start_run_phase3(self) -> None:
        self._start_tool("Run Phase3 Demo", self._python_script_cmd("run_phase3.py"))

    def _start_run_with_report(self) -> None:
        self._start_tool("Generate HTML Report", self._python_script_cmd("run_with_report.py"))

    def _start_run_custom_map(self) -> None:
        instance_path = self.instance_path.get() or os.path.join(REPO_ROOT, "examples", "custom_map_template.json")
        self._start_tool(
            "Run Custom Map",
            self._python_script_cmd(
                "run_custom_map.py",
                ["--instance", instance_path, "--objective", self.objective.get(), "--k", str(max(1, int(self.k_paths.get())))],
            ),
        )

    def _start_run_with_config(self) -> None:
        try:
            cfg = self._build_run_config_from_ui()
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
                cfg_path = f.name
            save_run_config(cfg, cfg_path)
            report_path = os.path.join(REPO_ROOT, "output", "config_report.html")
            self._start_tool(
                "Run With Config",
                self._python_script_cmd("run_with_config.py", ["--config", cfg_path, "--report", report_path]),
            )
        except Exception as exc:
            self._show_error("Run With Config failed", str(exc))

    def _start_generate_paper_outputs(self) -> None:
        mode = self.paper_mode.get()
        complexity = self.paper_complexity.get()
        self._start_tool(
            f"Generate Paper Outputs ({mode}, {complexity})",
            self._python_script_cmd(
                "generate_paper_outputs.py",
                ["--mode", mode, "--complexity", complexity, "--out", "output/paper_assets"],
            ),
        )


def main() -> int:
    app = DesktopApp()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
