# Inference benchmark kit

A reusable harness for comparing local inference engines on any GPU and any model. The repository holds the harness, the report format and one worked example on an RTX 5070. Use the same request body, workload set and metric definitions every time, so results from different machines can be compared.

The worked example tests Basalt, Strata and Linger from a November 2026 video. The full analysis is in [docs/COMPARATIVE-ANALYSIS.md](docs/COMPARATIVE-ANALYSIS.md).

## Quickstart

Start the engine you want to test and note its OpenAI-compatible address. Each engine runs one at a time on the GPU.

```sh
python3 harness/bench.py \
  --engine my-engine \
  --url http://127.0.0.1:8080/v1 \
  --model my-model \
  --workload W1 \
  --runs 3 \
  --out runs/$(date +%F)-<gpu-tag> \
  --extra '{}'
```

`--extra` carries engine-specific flags, such as `{"chat_template_kwargs":{"enable_thinking":false}}`. The harness saves the full request body with each result, so the exact settings stay with the data.

For a whole cell, use the shell helper:

```sh
harness/run_cell.sh my-engine http://127.0.0.1:8080/v1 my-model '{}' \
  runs/$(date +%F)-<gpu-tag> "W1 W2 W3 W4"
```

Environment variables `BENCH_RUNS`, `BENCH_SESSION` and `BENCH_HARNESS_VERSION` override the defaults.

After collecting results, rebuild the tables and charts:

```sh
python3 harness/summarize.py runs/<session>
python3 harness/chart.py runs/<session>
```

## Workloads

| ID | Prompt tokens | Purpose |
|---|---:|---|
| W0 | 512 | Optional extra point |
| W1 | 128 | Short decode |
| W2 | 4,096 | Moderate prompt |
| W6 | 8,192 | Optional extra point |
| W3 | 16,384 | Long prompt |
| W4 | 32,768 | Maximum context used here |
| W5 | 32 | Correctness gate, expects `391` for `17*23` |

Every recorded cell includes decode tokens per second, prefill tokens per second, time to first token, peak VRAM and minimum available RAM. Failed requests are kept as data. The summarizer counts them in a separate column.

## Layout

- `harness/` contains the request harness, cell runner, summarizer and chart generator.
- `runs/` holds one folder per session with preflight data, configs, logs, raw JSON and summary files.
- `docs/` holds the report-facing conclusions and the worked example.
- `AGENTS.md` is the DOX tree root. Read it before editing files in this repository.

Engine configs under `harness/` are examples from the 5070 run. Replace them for your own engine and keep the new config in the session folder.

## Worked example

The RTX 5070 run used a 12 GB Blackwell card with 31 GiB RAM and driver 595.84. PolyStrata with Qwen3.6-35B-A3B UD-Q4_K_XL was the throughput winner, holding 213.0 tokens per second at 32K prompt length. Strata with the same weights reached 35.1 tokens per second. Basalt and llama.cpp were attempted but blocked by the image's glibc version, and Ollama was unreliable at long context. Full numbers, chart images and source citations are in [docs/COMPARATIVE-ANALYSIS.md](docs/COMPARATIVE-ANALYSIS.md) and [docs/BEST-CONFIGS.md](docs/BEST-CONFIGS.md).

## Related work

[instax-dutta/T4-Bench](https://github.com/instax-dutta/T4-Bench) measures image, video, LLM, agent and fine-tuning workloads on Kaggle 2x Tesla T4 GPUs, with a lightweight visual site. Use it as the companion reference for older NVIDIA hardware and for workload categories this kit does not cover.

## Scope

This kit measures throughput and resource use. It does not score answer quality. Keep that separation when writing reports from new runs.
