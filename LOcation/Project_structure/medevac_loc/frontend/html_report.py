"""Static HTML report generator -- the stdlib-only front-end.

Produces a single self-contained HTML file with:
  * run summary
  * inline metrics table
  * embedded SVG/PNG of the solution network
  * structured event log

Renders without Streamlit so it runs anywhere Python 3 runs. The Streamlit
app in `frontend/streamlit_app.py` is the richer Phase-3 alternative.

Usage:
    from frontend.html_report import write_report
    write_report(run_result, instance, solution, "output/report.html")
"""

from __future__ import annotations

import base64
import io
import os
from html import escape

from medevac_loc.adapters import MatplotlibPlotter
from medevac_loc.domain import Instance, RunResult, Solution


def write_report(run: RunResult, instance: Instance, solution: Solution,
                 out_path: str, log_text: str = "") -> str:
    """Write a self-contained HTML report. Returns the absolute path."""
    plotter = MatplotlibPlotter()
    fig = plotter.plot_network(instance=instance, solution=solution)
    img_b64 = _fig_to_png_b64(fig)

    metrics_html = _metrics_table(run)
    cfg_html = _kv_table(run.config_summary, "Config summary")
    solver_html = _solver_table(run)

    html = _TEMPLATE.format(
        title=f"Run report -- {run.instance_hash}",
        instance_hash=escape(run.instance_hash),
        run_key=escape(run.key),
        metrics_table=metrics_html,
        config_table=cfg_html,
        solver_table=solver_html,
        network_png=img_b64,
        log_text=escape(log_text),
    )
    out_abs = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
    with open(out_abs, "w", encoding="utf-8") as f:
        f.write(html)
    return out_abs


def _fig_to_png_b64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=120)
    import matplotlib.pyplot as plt
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _metrics_table(run: RunResult) -> str:
    if run.metrics is None:
        return "<p><em>No metrics available (no primal solution).</em></p>"
    m = run.metrics
    rows = [
        ("SA total (F1)", f"{m.sa_total:.4f}"),
        ("SA min (F2 -- maximin)", f"{m.sa_min:.4f}"),
        ("Cost (F3 -- open facilities)", f"{m.cost_total:.2f}"),
        ("Golden Hour compliance", f"{m.golden_hour_compliance:.2%}"),
        ("CCPs opened", str(m.num_ccp_open)),
        ("LZs opened", str(m.num_lz_open)),
        ("Mode split (G | A | I)",
         f"{m.mode_split['G']:.2f} | {m.mode_split['A']:.2f} | "
         f"{m.mode_split['I']:.2f}"),
    ]
    return _kv_html(rows, "Metrics")


def _kv_table(d, title) -> str:
    return _kv_html([(k, str(v)) for k, v in dict(d).items()], title)


def _solver_table(run: RunResult) -> str:
    sr = run.solver_result
    rows = [
        ("Status", sr.status.value),
        ("Incumbent", f"{sr.incumbent:.6f}"),
        ("Bound", f"{sr.bound:.6f}"),
        ("Gap", f"{sr.gap:.2e}"),
        ("Iterations", str(sr.iters)),
        ("Wall time", f"{sr.wall_time*1000:.1f} ms"),
        ("End-to-end elapsed", f"{run.elapsed_seconds*1000:.1f} ms"),
    ]
    return _kv_html(rows, "Solver result")


def _kv_html(rows, title) -> str:
    body = "\n".join(
        f"<tr><th>{escape(k)}</th><td>{escape(v)}</td></tr>" for k, v in rows
    )
    return f"<h2>{escape(title)}</h2><table class='kv'>{body}</table>"


_TEMPLATE = """<!doctype html>
<html><head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body  {{ font-family: -apple-system, system-ui, "Segoe UI", Helvetica, Arial,
           sans-serif; max-width: 980px; margin: 2em auto; padding: 0 1.5em;
           color: #222; line-height: 1.55; }}
  h1    {{ font-weight: 500; border-bottom: 1px solid #ddd; padding-bottom: .3em; }}
  h2    {{ font-weight: 500; margin-top: 1.6em; color: #444; }}
  table.kv {{ border-collapse: collapse; margin-top: .5em; }}
  table.kv th {{ text-align: left; padding: .35em .8em; background: #f6f6f4;
                 font-weight: 500; color: #555; }}
  table.kv td {{ padding: .35em .8em; font-family: ui-monospace, Menlo, Consolas, monospace; }}
  table.kv tr {{ border-bottom: 1px solid #eee; }}
  pre   {{ background: #f6f6f4; padding: 1em; overflow-x: auto;
           border-radius: 4px; font-size: 12px; }}
  .meta {{ color: #888; font-size: 13px; margin-top: -.3em; }}
  img.net {{ max-width: 100%; border: 1px solid #eee; padding: 8px;
             background: #fafafa; }}
</style>
</head><body>
<h1>Run report</h1>
<p class="meta">Instance hash <code>{instance_hash}</code> &middot;
 Run key <code>{run_key}</code></p>

{metrics_table}

{solver_table}

{config_table}

<h2>Solution network</h2>
<img class="net" alt="Network" src="data:image/png;base64,{network_png}">

<h2>Structured event log</h2>
<pre>{log_text}</pre>
</body></html>
"""


__all__ = ["write_report"]
