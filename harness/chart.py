#!/usr/bin/env python3
"""Render multi-series XY line charts with markers from summary.csv.

Pure stdlib, outputs SVG plus an HTML index. No plotting dependency.
Usage: python3 chart.py <session-dir>
"""

import csv
import html
import math
import sys
from collections import defaultdict
from pathlib import Path

X_TOKENS = {"W0": 512, "W1": 128, "W2": 4096, "W6": 8192, "W3": 16384, "W4": 32768}
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#17becf", "#e377c2"]
W, H = 900, 520
LEFT, RIGHT, TOP, BOTTOM = 90, 30, 60, 80
PLOT_W, PLOT_H = W - LEFT - RIGHT, H - TOP - BOTTOM


def load(session):
    path = session / "results" / "summary.csv"
    rows = list(csv.DictReader(path.open()))
    series = defaultdict(dict)
    for row in rows:
        if row["workload"] not in X_TOKENS:
            continue
        if row["failures"] not in ("", "0"):
            continue
        if not row["median_decode_tok_s"] or row["median_decode_tok_s"] == "-":
            continue
        key = f"{row['engine']} / {row['model']}"
        series[key][X_TOKENS[row["workload"]]] = row
    return {k: v for k, v in series.items() if len(v) >= 3}


def ticks_logx(xs):
    return [(x, str(x)) for x in sorted(xs)]


def chart(series, field, title, ylabel, out):
    points = {k: v for k, v in series.items() if any(r.get(field) not in (None, "", "-") for r in v.values())}
    all_x = sorted({x for v in points.values() for x in v})
    if not all_x:
        return None
    vals = [float(r[field]) for v in points.values() for r in v.values() if r.get(field) not in (None, "", "-")]
    ymin, ymax = min(vals), max(vals)
    if ymin == ymax:
        ymin -= 1
        ymax += 1
    pad = (ymax - ymin) * 0.08
    ymin, ymax = max(0, ymin - pad), ymax + pad
    lx = lambda x: LEFT + (math.log2(x) - math.log2(min(all_x))) / (math.log2(max(all_x)) - math.log2(min(all_x)) or 1) * PLOT_W
    ly = lambda y: TOP + PLOT_H - (y - ymin) / (ymax - ymin) * PLOT_H

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         f'<text x="{W/2}" y="28" text-anchor="middle" font-family="sans-serif" font-size="18" font-weight="bold">{html.escape(title)}</text>']
    for i in range(5):
        y = ymin + (ymax - ymin) * i / 4
        py = ly(y)
        s.append(f'<line x1="{LEFT}" y1="{py:.1f}" x2="{W-RIGHT}" y2="{py:.1f}" stroke="#e8e8e8"/>')
        s.append(f'<text x="{LEFT-8}" y="{py+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="11">{y:.0f}</text>')
    for x, label in ticks_logx(all_x):
        px = lx(x)
        s.append(f'<line x1="{px:.1f}" y1="{TOP}" x2="{px:.1f}" y2="{TOP+PLOT_H}" stroke="#f0f0f0"/>')
        if label:
            s.append(f'<text x="{px:.1f}" y="{TOP+PLOT_H+20}" text-anchor="middle" font-family="sans-serif" font-size="11">{x}</text>')
    s.append(f'<line x1="{LEFT}" y1="{TOP+PLOT_H}" x2="{W-RIGHT}" y2="{TOP+PLOT_H}" stroke="#333"/>')
    s.append(f'<line x1="{LEFT}" y1="{TOP}" x2="{LEFT}" y2="{TOP+PLOT_H}" stroke="#333"/>')
    s.append(f'<text x="{W/2}" y="{H-18}" text-anchor="middle" font-family="sans-serif" font-size="13">Prompt tokens (log2 x axis)</text>')
    s.append(f'<text x="16" y="{TOP+PLOT_H/2}" transform="rotate(-90 16 {TOP+PLOT_H/2})" text-anchor="middle" font-family="sans-serif" font-size="13">{html.escape(ylabel)}</text>')

    legend_y = TOP + 8
    for ci, (name, vals) in enumerate(sorted(points.items())):
        color = COLORS[ci % len(COLORS)]
        pts = sorted((x, float(r[field])) for x, r in vals.items() if r.get(field) not in (None, "", "-"))
        if not pts:
            continue
        path = " ".join(f"{lx(x):.1f},{ly(y):.1f}" for x, y in pts)
        s.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for x, y in pts:
            s.append(f'<circle cx="{lx(x):.1f}" cy="{ly(y):.1f}" r="5" fill="{color}" stroke="#fff" stroke-width="1.2"/>')
        s.append(f'<rect x="{W-RIGHT-230}" y="{legend_y}" width="12" height="12" fill="{color}"/>')
        s.append(f'<text x="{W-RIGHT-212}" y="{legend_y+11}" font-family="sans-serif" font-size="12">{html.escape(name)}</text>')
        legend_y += 20
    s.append("</svg>")
    out.write_text("\n".join(s) + "\n")
    return len(points)


def main():
    session = Path(sys.argv[1])
    series = load(session)
    out_dir = session / "results"
    charts = [
        ("chart-decode.svg", "median_decode_tok_s", "Decode speed vs prompt length", "tok/s"),
        ("chart-ttft.svg", "median_ttft_s", "Time to first token vs prompt length", "seconds"),
        ("chart-prefill.svg", "median_prefill_tok_s", "Prefill speed vs prompt length", "tok/s"),
    ]
    pages = []
    for fname, field, title, ylabel in charts:
        n = chart(series, field, title, ylabel, out_dir / fname)
        if n:
            pages.append(f'<h2>{html.escape(title)}</h2><img src="{fname}" alt="{html.escape(title)}" style="max-width:100%">')
    (out_dir / "charts.html").write_text(
        "<html><head><meta charset='utf-8'><title>Engine comparison charts</title></head><body>"
        "<h1>Engine comparison</h1>" + "".join(pages) + "</body></html>\n"
    )
    print(f"wrote {len(pages)} charts from {len(series)} series")


if __name__ == "__main__":
    main()
