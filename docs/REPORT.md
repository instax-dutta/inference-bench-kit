# RTX 5070 local inference benchmark report

Evidence: `runs/2026-11-29-5070-31G/`. Detailed recipes: [BEST-CONFIGS.md](BEST-CONFIGS.md). Gotchas: [FINDINGS.md](../runs/2026-11-29-5070-31G/FINDINGS.md).

## Verdict

PolyStrata with **Qwen3.6-35B-A3B UD-Q4_K_XL** at 32K context is the throughput winner: **213.0 tok/s** decode at 32K with **6.9s** TTFT. Peak decode across the matrix is **217.3 tok/s** at 16K.

## Decode throughput vs prompt length

![Decode chart](chart-decode.png)

## Time to first token vs prompt length

![TTFT chart](chart-ttft.png)

## Prefill throughput vs prompt length

![Prefill chart](chart-prefill.png)

## Decode matrix, median tok/s (TTFT in seconds)

| Engine / model | W1 128t | W2 4K | W3 16K | W4 32K |
|---|---:|---:|---:|---:|
| ollama / inkling-bench | - | 29.0 (32.39528939104639s) | - | - |
| polystrata / inkling-ud-q4 | 107.4 (0.4707804520148784s) | 98.4 (1.8124618669971824s) | 83.1 (6.36473897495307s) | 70.7 (12.499362095957622s) |
| polystrata / qwen36-ud-q4 | 161.3 (0.28747048787772655s) | 211.6 (1.3160011579748243s) | 217.3 (3.6792834419757128s) | 213.0 (6.865644927835092s) |
| strata / qwen36-ud-q4 | 71.9 (0.7706332358065993s) | 58.3 (1.50860769697465s) | 46.7 (5.229391533881426s) | 35.1 (9.852399070048705s) |
| strata-rerun / inkling-ud-q4 | 50.6 (1.5898134978488088s) | 62.5 (11.619291489943862s) | 43.3 (67.8902805710677s) | 25.1 (318.3862019840162s) |

## Method

- One OpenAI-compatible harness, streaming, temperature 0, 128-token cap, thinking off, unique prompt tag.
- Fresh process per run, first request after load, 3 runs per cell, median and range.
- Correctness gate `17*23 = 391` before every cell.
- X axis on charts is prompt tokens, log2 scale, markers at each workload.

## Blocked or unreliable

- Basalt: glibc 2.38 required, VM has 2.35. Flash-Next pack downloaded fully and was attempted last, then closed.
- llama.cpp: prebuilt needs glibc 2.38.
- Ollama: OOM at 32K, empty responses at 8K; one clean W2 cell only.
