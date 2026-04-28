"""Regenerate Figure 8 from an existing Table6.csv benchmark summary.

This standalone script uses PIL so Figure 8 can be refreshed even when the
local Matplotlib stack is unavailable.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


MODE_COLORS = {
    "G": "#3f6f91",
    "A": "#c07a31",
    "I": "#9a3436",
}


def parse_args() -> argparse.Namespace:
    repo_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--table",
        default=str(repo_root / "out" / "paper_assets" / "tables" / "Table6.csv"),
        help="Path to Table6.csv",
    )
    parser.add_argument(
        "--out",
        default=str(repo_root / "out" / "paper_assets" / "figures" / "Figure8.png"),
        help="Output path for Figure8.png",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    table_path = Path(args.table)
    out_path = Path(args.out)
    rows = list(csv.DictReader(table_path.open("r", encoding="utf-8")))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    make_figure8(out_path, rows)
    print(f"Saved {out_path}")
    return 0


def _font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = [
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "Arial Bold.ttf" if bold else "Arial.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _text_center(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, font, fill: str) -> None:
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((xy[0] - (box[2] - box[0]) / 2, xy[1] - (box[3] - box[1]) / 2), text, font=font, fill=fill)


def _draw_axis_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    title: str,
    ylabel: str,
    labels: list[str],
    values: list[float],
    color: str,
    value_fmt: str,
    *,
    tag_best: bool = False,
) -> None:
    left, top, right, bottom = box
    title_font = _font(32, bold=True)
    label_font = _font(24)
    small_font = _font(22)
    value_font = _font(23, bold=True)
    plot_left, plot_top = left + 92, top + 96
    plot_right, plot_bottom = right - 22, bottom - 72
    width = plot_right - plot_left
    height = plot_bottom - plot_top
    ymax = max(values) * 1.18 if values else 1.0

    draw.rounded_rectangle(box, radius=14, fill="#ffffff", outline="#d0d0d0", width=2)
    _text_center(draw, ((left + right) / 2, top + 30), title, title_font, "#202020")
    draw.text((left + 18, top + 54), ylabel, font=_font(21), fill="#333333")

    for i in range(5):
        y = plot_bottom - height * i / 4
        draw.line((plot_left, y, plot_right, y), fill="#e6e6e6", width=1)
        tick = ymax * i / 4
        draw.text((plot_left - 72, y - 12), value_fmt.format(tick), font=small_font, fill="#666666")
    draw.line((plot_left, plot_bottom, plot_right, plot_bottom), fill="#555555", width=2)
    draw.line((plot_left, plot_top, plot_left, plot_bottom), fill="#555555", width=2)

    n = max(len(values), 1)
    slot = width / n
    bar_w = slot * 0.48
    best_idx = values.index(min(values)) if tag_best and values else -1
    for idx, value in enumerate(values):
        cx = plot_left + slot * (idx + 0.5)
        bar_h = height * value / ymax if ymax else 0
        x0, x1 = cx - bar_w / 2, cx + bar_w / 2
        y0 = plot_bottom - bar_h
        fill = "#8f5a1c" if idx == best_idx else color
        draw.rectangle((x0, y0, x1, plot_bottom), fill=fill)
        _text_center(draw, (cx, y0 - 18), value_fmt.format(value), value_font, "#303030")
        if idx == best_idx:
            _text_center(draw, (cx, y0 + bar_h * 0.52), "best", _font(21, bold=True), "#ffffff")
        _text_center(draw, (cx, plot_bottom + 30), labels[idx].replace(" ", "\n", 1), small_font, "#252525")


def _draw_mode_panel(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    labels: list[str],
    mode_g: list[float],
    mode_a: list[float],
    mode_i: list[float],
) -> None:
    left, top, right, bottom = box
    title_font = _font(32, bold=True)
    label_font = _font(24)
    small_font = _font(22)
    plot_left, plot_top = left + 92, top + 104
    plot_right, plot_bottom = right - 22, bottom - 70
    width = plot_right - plot_left
    height = plot_bottom - plot_top

    draw.rounded_rectangle(box, radius=14, fill="#ffffff", outline="#d0d0d0", width=2)
    _text_center(draw, ((left + right) / 2, top + 30), "Mode split", title_font, "#202020")
    draw.text((left + 18, top + 54), "Share", font=_font(21), fill="#333333")

    for i in range(6):
        y = plot_bottom - height * i / 5
        draw.line((plot_left, y, plot_right, y), fill="#e6e6e6", width=1)
        draw.text((plot_left - 58, y - 12), f"{i * 20}%", font=small_font, fill="#666666")
    draw.line((plot_left, plot_bottom, plot_right, plot_bottom), fill="#555555", width=2)
    draw.line((plot_left, plot_top, plot_left, plot_bottom), fill="#555555", width=2)

    n = max(len(labels), 1)
    slot = width / n
    bar_w = slot * 0.48
    for idx, (g, a, i) in enumerate(zip(mode_g, mode_a, mode_i)):
        cx = plot_left + slot * (idx + 0.5)
        x0, x1 = cx - bar_w / 2, cx + bar_w / 2
        y = plot_bottom
        for share, color in [(g, MODE_COLORS["G"]), (a, MODE_COLORS["A"]), (i, MODE_COLORS["I"])]:
            h = height * share
            draw.rectangle((x0, y - h, x1, y), fill=color)
            if share >= 0.08:
                _text_center(draw, (cx, y - h / 2), f"{share:.0%}", _font(21, bold=True), "#ffffff")
            y -= h
        _text_center(draw, (cx, plot_bottom + 30), labels[idx].replace(" ", "\n", 1), small_font, "#252525")

    legend_y = top + 68
    legend_x = left + 320
    for text, color in [("Ground", MODE_COLORS["G"]), ("Air", MODE_COLORS["A"]), ("Intermodal", MODE_COLORS["I"])]:
        draw.rectangle((legend_x, legend_y - 8, legend_x + 22, legend_y + 8), fill=color)
        draw.text((legend_x + 30, legend_y - 16), text, font=small_font, fill="#333333")
        legend_x += 132


def make_figure8(path: Path, rows: list[dict[str, str]]) -> None:
    labels = [row["benchmark"] for row in rows]
    sa_total = [float(row["sa_total"]) for row in rows]
    avg_time = [float(row["avg_evac_time"]) for row in rows]
    cost_total = [float(row["cost_total"]) for row in rows]
    mode_g = [float(row["mode_G"]) for row in rows]
    mode_a = [float(row["mode_A"]) for row in rows]
    mode_i = [float(row["mode_I"]) for row in rows]
    gh = [float(row["gh_compliance"]) for row in rows]

    img = Image.new("RGB", (1680, 1160), "#f7f7f7")
    draw = ImageDraw.Draw(img)

    boxes = [
        (44, 36, 810, 560),
        (870, 36, 1636, 560),
        (44, 602, 810, 1138),
        (870, 602, 1636, 1138),
    ]
    _draw_axis_panel(draw, boxes[0], "Service accessibility", "SA total", labels, sa_total, "#2f6f9f", "{:.1f}")
    _draw_axis_panel(draw, boxes[1], "Average evacuation time", "Minutes", labels, avg_time, "#c57b2a", "{:.1f}", tag_best=True)
    _draw_axis_panel(draw, boxes[2], "Facility and corridor cost", "Cost units", labels, cost_total, "#707070", "{:.0f}")
    _draw_mode_panel(draw, boxes[3], labels, mode_g, mode_a, mode_i)

    img.save(path)


if __name__ == "__main__":
    raise SystemExit(main())
