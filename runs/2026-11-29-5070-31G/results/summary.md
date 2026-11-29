# Benchmark summary

Generated from raw harness JSON. Every cell is 3 runs unless noted.
A cell with failures is shown but must not be treated as a clean result.

| Engine | Model | Workload | Runs | Failures | Decode median tok/s | Decode range | Prefill median tok/s | TTFT median s | Peak VRAM MiB | Min RAM avail MiB |
|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| ollama | inkling-bench | W1 | 3 | 0 | - | --- | - | - | 9830 | 23074 |
| ollama | inkling-bench | W2 | 3 | 0 | 29.0 | 29.0-29.0 | 116.9 | 32.4 | 9922 | 22285 |
| ollama | inkling-bench | W3 | 3 | 3 | - | --- | - | - | 632 | 25277 |
| ollama | inkling-bench | W4 | 3 | 3 | - | --- | - | - | 632 | 25229 |
| ollama | inkling-bench | W5 | 3 | 0 | - | --- | - | - | 9828 | 23881 |
| polystrata | inkling-ud-q4 | W1 | 3 | 0 | 107.4 | 91.7-108.3 | 318.6 | 0.5 | 11630 | 17017 |
| polystrata | inkling-ud-q4 | W2 | 3 | 0 | 98.4 | 98.4-99.2 | 2088.9 | 1.8 | 11634 | 16263 |
| polystrata | inkling-ud-q4 | W3 | 3 | 0 | 83.1 | 82.9-83.7 | 2361.3 | 6.4 | 11624 | 12501 |
| polystrata | inkling-ud-q4 | W4 | 3 | 0 | 70.7 | 70.7-71.0 | 2307.2 | 12.5 | 11672 | 11350 |
| polystrata | inkling-ud-q4 | W5 | 3 | 0 | - | --- | - | - | 11584 | 17207 |
| polystrata | qwen36-ud-q4 | W1 | 3 | 0 | 161.3 | 97.5-194.8 | 487.0 | 0.3 | 11668 | 14897 |
| polystrata | qwen36-ud-q4 | W2 | 3 | 0 | 211.6 | 200.4-236.7 | 2560.8 | 1.3 | 11668 | 14503 |
| polystrata | qwen36-ud-q4 | W3 | 3 | 0 | 217.3 | 211.0-220.7 | 3632.2 | 3.7 | 11672 | 13158 |
| polystrata | qwen36-ud-q4 | W4 | 3 | 0 | 213.0 | 197.7-220.4 | 3734.4 | 6.9 | 11622 | 11427 |
| polystrata | qwen36-ud-q4 | W5 | 3 | 0 | - | --- | - | - | 11584 | 15084 |
| strata | inkling-ud-q4 | W1 | 3 | 3 | - | --- | - | - | 10040 | 14261 |
| strata | inkling-ud-q4 | W2 | 3 | 3 | - | --- | - | - | 10040 | 14189 |
| strata | inkling-ud-q4 | W3 | 3 | 3 | - | --- | - | - | 10040 | 14239 |
| strata | inkling-ud-q4 | W4 | 3 | 3 | - | --- | - | - | 10040 | 14209 |
| strata | inkling-ud-q4 | W5 | 3 | 3 | - | --- | - | - | 10040 | 14211 |
| strata | qwen36-ud-q4 | W1 | 3 | 0 | 71.9 | 59.9-77.7 | 180.4 | 0.8 | 11152 | 9016 |
| strata | qwen36-ud-q4 | W2 | 3 | 0 | 58.3 | 56.5-59.1 | 2232.5 | 1.5 | 11152 | 8858 |
| strata | qwen36-ud-q4 | W3 | 3 | 0 | 46.7 | 46.0-46.9 | 2555.7 | 5.2 | 11152 | 8575 |
| strata | qwen36-ud-q4 | W4 | 3 | 0 | 35.1 | 35.1-37.2 | 2602.2 | 9.9 | 11152 | 8358 |
| strata | qwen36-ud-q4 | W5 | 3 | 0 | - | --- | - | - | 11152 | 8959 |
| strata-rerun | inkling-ud-q4 | W1 | 3 | 0 | 50.6 | 29.2-57.4 | 95.6 | 1.6 | 11498 | 11010 |
| strata-rerun | inkling-ud-q4 | W2 | 3 | 0 | 62.5 | 60.4-65.3 | 325.9 | 11.6 | 11498 | 10445 |
| strata-rerun | inkling-ud-q4 | W3 | 3 | 0 | 43.3 | 42.8-43.5 | 221.4 | 67.9 | 11498 | 10009 |
| strata-rerun | inkling-ud-q4 | W4 | 3 | 0 | 25.1 | 25.1-25.2 | 90.6 | 318.4 | 11667 | 9902 |
| strata-rerun | inkling-ud-q4 | W5 | 3 | 0 | - | --- | - | - | 11498 | 11546 |

## Correctness gates

- ollama / inkling-bench: FAIL, FAIL, FAIL
- polystrata / inkling-ud-q4: PASS, PASS, PASS
- polystrata / qwen36-ud-q4: PASS, PASS, PASS
- strata / inkling-ud-q4: FAIL, FAIL, FAIL
- strata / qwen36-ud-q4: PASS, PASS, PASS
- strata-rerun / inkling-ud-q4: PASS, PASS, PASS

## Harness version

- Versions present: 1
