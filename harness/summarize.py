#!/usr/bin/env python3
"""Turn raw harness JSON into summary.csv and summary.md.

Run from anywhere: python3 summarize.py <session-dir>
"""

import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

FIELDS = [
    "ttft_s", "decode_s", "prefill_tok_s", "decode_tok_s",
    "peak_vram_mib", "min_available_ram_mib",
]


def med(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def rng(vals):
    vals = [v for v in vals if v is not None]
    return (min(vals), max(vals)) if vals else (None, None)


def main():
    session = Path(sys.argv[1])
    raw = session / "results" / "raw"
    rows = [json.loads(p.read_text()) for p in sorted(raw.glob("*.json"))]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["engine"], r["model"], r["workload"])].append(r)

    summary = session / "results" / "summary.csv"
    with summary.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["engine", "model", "workload", "runs", "failures",
                    "median_decode_tok_s", "decode_min", "decode_max",
                    "median_prefill_tok_s", "median_ttft_s",
                    "median_peak_vram_mib", "median_min_available_ram_mib"])
        for key, rs in sorted(groups.items()):
            good = [r for r in rs if not r.get("error") and r.get("workload") != "W5"]
            fails = sum(1 for r in rs if r.get("error"))
            d = [r.get("decode_tok_s") for r in good]
            lo, hi = rng(d)
            w.writerow([key[0], key[1], key[2], len(rs), fails,
                        med(d), lo, hi,
                        med([r.get("prefill_tok_s") for r in good]),
                        med([r.get("ttft_s") for r in good]),
                        med([r.get("peak_vram_mib") for r in rs]),
                        med([r.get("min_available_ram_mib") for r in rs])])

    lines = [
        "# Benchmark summary",
        "",
        "Generated from raw harness JSON. Every cell is 3 runs unless noted.",
        "A cell with failures is shown but must not be treated as a clean result.",
        "",
        "| Engine | Model | Workload | Runs | Failures | Decode median tok/s | Decode range | Prefill median tok/s | TTFT median s | Peak VRAM MiB | Min RAM avail MiB |",
        "|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for key, rs in sorted(groups.items()):
        good = [r for r in rs if not r.get("error") and r.get("workload") != "W5"]
        fails = sum(1 for r in rs if r.get("error"))
        d = [r.get("decode_tok_s") for r in good]
        lo, hi = rng(d)
        fmt = lambda v: "-" if v is None else (f"{v:.1f}" if isinstance(v, float) else str(v))
        lines.append(
            f"| {key[0]} | {key[1]} | {key[2]} | {len(rs)} | {fails} | "
            f"{fmt(med(d))} | {fmt(lo)}-{fmt(hi)} | "
            f"{fmt(med([r.get('prefill_tok_s') for r in good]))} | "
            f"{fmt(med([r.get('ttft_s') for r in good]))} | "
            f"{fmt(med([r.get('peak_vram_mib') for r in rs]))} | "
            f"{fmt(med([r.get('min_available_ram_mib') for r in rs]))} |"
        )
    lines += ["", "## Correctness gates", ""]
    for key, rs in sorted(groups.items()):
        if key[2] != "W5":
            continue
        gates = ["PASS" if "391" in (r.get("answer") or "") else "FAIL" for r in rs]
        lines.append(f"- {key[0]} / {key[1]}: {', '.join(gates)}")
    lines += ["", "## Harness version", ""]
    versions = sorted({r.get("harness_version") for r in rows})
    lines.append(f"- Versions present: {', '.join(str(v) for v in versions)}")
    (session / "results" / "summary.md").write_text("\n".join(lines) + "\n")
    print(f"wrote {summary} and {session / 'results' / 'summary.md'}")


if __name__ == "__main__":
    main()
