# runs/

## Purpose

Durable evidence for the 5070 engine benchmark: preflight snapshots, engine configs, run logs, raw per-request JSON, summaries and findings. This is the single source for later report generation.

## Ownership

`runs/` locally and `/workspace/5070-bench/runs/` on the VM. No other folder writes benchmark evidence.

## Local Contracts

- One folder per session: `runs/<date>-<gpu>-<ram>/`
- Fixed subfolders: `preflight/`, `configs/`, `logs/`, `results/raw/`
- Session files: `summary.csv`, `summary.md`, `FINDINGS.md`
- Every result records engine, model, quant, workload, run index and the exact request body
- Failures are data: record HTTP errors, OOM kills, load failures, clock or power anomalies in `FINDINGS.md` with timestamp and exact message
- Never write tokens, SSH keys or API keys into this tree
- Raw results are immutable; corrections go into `FINDINGS.md`, never by editing a raw JSON

## Work Guidance

- Mirror VM evidence locally before reporting any number
- Label any run that used swap, a fallback quant or non-standard sampling in its folder name and in `summary.md`
- Keep each engine's native benchmark output in a separate `native/` folder labelled non-comparable

## Verification

- `summary.md` states hardware, driver, RAM, quant, sampling, run count and every failure
- Every raw JSON parses and contains all required fields
- `FINDINGS.md` exists even when empty, with a line stating no anomalies observed

## Child DOX Index

None.
