# Best configurations on the RTX 5070 12 GB VM

Evidence: `runs/2026-11-29-5070-31G/`. All numbers are medians of three runs with harness v1, temperature 0, 128-token output cap, thinking off, unique prompt tag per request.

## Machine

| Item | Value |
|---|---|
| GPU | NVIDIA RTX 5070, 12227 MiB, compute capability 12.0 (Blackwell) |
| Driver | 595.84 |
| RAM | 31 GiB total, roughly 24 GiB available |
| CPU / disk | 12 vCPU, NVMe with 1.5 TiB free |
| OS | Ubuntu 24.04, glibc 2.35 |

## Overall throughput winner

**PolyStrata with Qwen3.6-35B-A3B UD-Q4_K_XL, 32K context.**

| Workload | Prompt tokens | Decode median | Prefill median | TTFT median |
|---|---:|---:|---:|---:|
| W1 | 128 | 161.3 tok/s | 487.0 tok/s | 0.3 s |
| W2 | 4,096 | 211.6 tok/s | 2560.8 tok/s | 1.3 s |
| W3 | 16,384 | 217.3 tok/s | 3632.2 tok/s | 3.7 s |
| W4 | 32,768 | 213.0 tok/s | 3734.4 tok/s | 6.9 s |

Peak VRAM about 11.6 GiB; minimum available RAM during a 32K run about 11.4 GiB. All three correctness gates passed.

Model file: `unsloth/Qwen3.6-35B-A3B-MTP-GGUF`, `Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`, 22.85 GB. The model is a 35B-parameter MoE with about 3B active parameters per token, which explains the much higher throughput than the dense/other models here.

Setup used on the VM:

```sh
cd /workspace/5070-bench/PolyStrata
./setup.sh --custom-gguf /workspace/5070-bench/models/qwen36/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf \
  --port 8081 --context 32768 --yes --no-start
cd terminal
./run-qwen36-qwen3.6-35b-a3b-ud-q4_k_xl.sh
```

API: `http://127.0.0.1:8081/v1`. Request body for reproducibility: `{"chat_template_kwargs":{"enable_thinking":false}}`.

## Best config for Inkling-2-Mini

Same engine, different model. Use this when a smaller model is preferred.

| Workload | Decode median | Prefill median | TTFT median |
|---|---:|---:|---:|
| W1 | 107.4 tok/s | 318.6 tok/s | 0.5 s |
| W2 | 98.4 tok/s | 2088.9 tok/s | 1.8 s |
| W3 | 83.1 tok/s | 2361.3 tok/s | 6.4 s |
| W4 | 70.7 tok/s | 2307.2 tok/s | 12.5 s |

```sh
cd /workspace/5070-bench/PolyStrata
./setup.sh --family inkling --model UD-Q4_K_XL \
  --custom-gguf /workspace/5070-bench/models/inkling/Inkling-2-Mini-UD-Q4_K_XL.gguf \
  --port 8081 --context 32768 --yes --no-start
./setup.sh
```

Request body: `{"reasoning_effort":0}`. Model file: `unsloth/Inkling-2-Mini-GGUF`, `Inkling-2-Mini-UD-Q4_K_XL.gguf`, 17.63 GB.

## Strata comparison configs

Strata works on this card but is slower, especially at long prompts. These are the recipes used for the comparison series; they are not the throughput recommendation.

Qwen3.6-35B-A3B, median decode 71.9 / 58.3 / 46.7 / 35.1 tok/s at W1-W4:

```sh
/root/.local/bin/strata launch \
  --model-path /workspace/5070-bench/models/qwen36/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf \
  --custom-label qwen36-ud-q4 --context 32768 --vision off --yes --no-tui
```

Inkling-2-Mini, median decode 50.6 / 62.5 / 43.3 / 25.1 tok/s at W1-W4. TTFT reaches 318.4 s at 32K, which is the worst result in the matrix:

```sh
/root/.local/bin/strata launch \
  --model-path /workspace/5070-bench/models/inkling/Inkling-2-Mini-UD-Q4_K_XL.gguf \
  --custom-label inkling-ud-q4 --context 32768 --vision off --yes --no-tui
```

API: `http://127.0.0.1:8080/v1`. Wait for the server to report ready before sending requests; the first failed batch in this session was caused by launching the harness during model load.

## Engines attempted but not usable here

| Engine | Status | Reason |
|---|---|---|
| Basalt | Blocked | Prebuilt v0.6.0 needs glibc 2.38 / GLIBCXX 3.4.32; VM has glibc 2.35. Attempted with both the 27B and the full 131.68 GB Flash-Next pack. |
| llama.cpp | Blocked | Prebuilt b12843 needs glibc 2.38. |
| Ollama | Unreliable | 32K context OOMs on a 12.6 GB CUDA compute buffer; 8K context gives empty responses except one clean W2 cell at 29.0 tok/s. |

## What "best" means here

These are throughput results only. No quality, instruction-following or benchmark-score comparison was run. Qwen3.6-35B-A3B wins on speed and long-context stability on this hardware; that is not a claim that it answers better than Inkling-2-Mini.
