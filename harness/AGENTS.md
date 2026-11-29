# harness/

## Purpose

The single OpenAI-compatible benchmark harness used against every inference engine, so results are comparable.

## Ownership

`bench.py`, `summarize.py`, `chart.py`, `run_cell.sh` and their helper files. Engine-specific launch configs live in `runs/`, not here.

## Local Contracts

- Speaks only `/v1/chat/completions` with streaming; no engine-specific SDK
- One workload produces one identical request body across all engines
- Thinking off, `temperature: 0`, `max_tokens: 128`, unique prompt tag per request
- Measures TTFT, decode tok/s, prefill tok/s, peak VRAM and peak process RSS
- Writes one JSON per request into `runs/<session>/results/raw/`
- `summarize.py` produces `results/summary.csv` and `summary.md` from raw JSON
- `chart.py` produces multi-series XY line charts with markers for decode, TTFT and prefill; x axis is prompt tokens on a log2 scale
- Python stdlib only, no added dependency

## Work Guidance

- If an engine needs a different flag to disable thinking, record that flag in the saved request body
- Do not change harness behaviour between engines inside one matrix; add a version field and rerun the whole matrix instead

## Verification

- Correctness gate W5 must answer `391` before any cell is accepted
- A failed gate is recorded as a failure, not silently retried

## Child DOX Index

None.
