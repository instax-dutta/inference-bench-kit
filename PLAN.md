# 5070 local inference engine benchmark plan

## Goal

Measure the engines from the video on the actual 5070 VM and decide which one to keep.
Secondary goal: put a real number on the video's `Qwen3.8-27B` head-to-head on hardware that can actually run all of it.

## Preflight results (2026-11-29)

| Check | Result | Consequence |
|---|---|---|
| GPU | RTX 5070, 12227 MiB, compute capability 12.0 | Blackwell, so Basalt is viable |
| Driver | 595.84 | Above the 580 floor for CUDA 13 packages |
| RAM | 31 GiB total, 24 GiB available, 8 GiB swap | Meets the floor, but little headroom for Flash-Next |
| CPU | 12 vCPU | Enough for CPU expert offload |
| Disk | 1.5 TiB free, NVMe | Large packs are fine |
| OS | Ubuntu 24.04, kernel 7.0 | Linux install paths |
| CUDA toolkit | `nvcc` absent | Use prebuilt engine archives, or install CUDA 13 |

Raw output is on the VM at `/workspace/5070-bench/preflight/` and in `vm.sh` in this directory. Use `./vm.sh <<'EOF' ... EOF` to run remote commands through the proxy.

## Scope

| Item | Status | Reason |
|---|---|---|
| Strata | Benchmark | RTX 50 series supported, 12 GB VRAM |
| PolyStrata (engine under Linger) | Benchmark | 12 GB VRAM tier supported |
| Basalt | Benchmark | sm_120 Blackwell confirmed, CUDA 13 driver confirmed |
| llama.cpp server | Baseline | Same GGUF reference; serves dense 27B |
| Linger desktop app | One overhead check only | Agent app on PolyStrata, not a separate engine |
| Infernix, ninfer, capy-flash | Exclude | Other Blackwell engines, out of scope |

## RAM constraint

Flash-Next Q2_0 is quoted as 37.6 GB combined RAM + VRAM and IQ2_XS as 39.2 GB. With 12 GB VRAM that leaves roughly 25 to 27 GB of RAM, against 24 GiB currently available. Start with the smaller models; treat Flash-Next as optional and use the Coder variant (about 23 GB of experts) if attempted. Do not fill swap.

## Test matrix

Keep the quant identical across engines wherever possible.

| ID | Model / quant | Strata | PolyStrata | Basalt | llama.cpp |
|---|---|---|---|---|---|
| M1 | Inkling-2-Mini UD-Q4_K_XL | yes | yes | no | yes |
| M2 | Qwen3.6-35B-A3B UD-Q4_K_XL | yes | yes | no | optional |
| M3 | Qwen3.8-Flash-Next Coder IQ1_M | optional, tight RAM | optional, tight RAM | yes | no |
| M4 | Qwen3.8-27B, Basalt NVFP4 pack / Q4_K_M GGUF | no | no | yes | yes |

M1 and M2 are the fair cross-engine comparisons. M4 is the video's claim: Basalt against a raw llama.cpp baseline on the same dense model.

Workloads, applied to every engine in the matrix:

| ID | Prompt | Output cap | Measures |
|---|---|---|---|
| W1 | short chat, ~128 tokens | 128 | decode speed |
| W2 | 4,096 tokens | 128 | prefill + time to first token |
| W3 | 16,384 tokens | 128 | prefill + TTFT at realistic length |
| W4 | 32,768 tokens | 128 | long context, skip if it does not fit |
| W5 | fixed question with known answer | 64 | correctness gate |

## One harness, not the built-in benchmarks

Each project's own benchmark measures something different: Strata's `strata bench run` uses thinking on and its own sampling, PolyStrata's `benchmark` uses a 24K prompt, Basalt's `basalt-bench` uses its own protocol, and `llama-bench` measures raw tokens. Their numbers cannot be compared directly.

Write one small Python harness that talks to each engine's OpenAI-compatible endpoint:

| Engine | Endpoint | Start command |
|---|---|---|
| Strata | `http://127.0.0.1:8080/v1` | `strata launch --family inkling-2-mini --model UD-Q4_K_XL --yes --no-tui` |
| PolyStrata | `http://127.0.0.1:8081/v1` | `./setup.sh --family inkling`, set port in `terminal/strata-<model>.json` |
| Basalt | `http://127.0.0.1:8082/v1` | `bin/basalt serve --config basalt_config.json` with `server.port: 8082` |
| llama.cpp | `http://127.0.0.1:8083/v1` | `llama-server -m <gguf> --port 8083 -ngl <max that fits>` |

Run one engine at a time, distinct ports, verify nothing is left listening before the next engine starts.

Harness requirements (stdlib `urllib.request`, `time`, `json`, `statistics`; no new dependency):

- POST `/v1/chat/completions` with `stream: true`, `temperature: 0`, `max_tokens: 128`.
- Thinking off everywhere: `chat_template_kwargs: {"enable_thinking": false}` on Qwen-family models, `reasoning_effort: 0` on Inkling. Log the exact request body in each result file.
- Unique tag at the start of every prompt so conversation and expert caches cannot help a repeat run.
- Bootstrap prompts from a fixed repeated paragraph so prompt token counts are identical across engines.
- HTTP errors are recorded as failures, not dropped.
- Poll `nvidia-smi --query-gpu=memory.used` every 0.5 s from a background thread for peak VRAM; sample engine process RSS with `ps`.

Per request record: `engine`, `model`, `workload`, `run`, `prompt_tokens`, `completion_tokens`, `ttft_s`, `decode_s`, `total_s`, `prefill_tok_s`, `decode_tok_s`, `peak_vram_mib`, `peak_rss_mib`, `error`, `request`.

Formulas: `prefill_tok_s = prompt_tokens / ttft_s`, `decode_tok_s = (completion_tokens - 1) / decode_s`, where TTFT is the first non-empty SSE delta and decode time is last delta minus first delta.

## Protocol

1. Fresh engine process per measured run. First request after load is the measurement; no warm-up.
2. Five runs per cell if time allows, three minimum. Report median and range, never a single number.
3. Seeded shuffle of cell order, interleaving engines, to limit thermal and clock drift.
4. Close other GPU-using processes. Record driver, clocks and power limit at start and end of each cell. If the provider locks clocks, say so.
5. Correctness gate W5 before each cell: expect `391` for `17*23`. A cell that fails is discarded and counted as a failure.
6. Do not compare token-for-token output across engines. Different kernels change later tokens even at temperature 0.
7. Run each project's native benchmark once in a separate folder, labelled non-comparable, as a sanity check.

## Install and smoke test

```sh
# Strata
curl -fsSL --connect-timeout 15 --max-time 120 \
  https://github.com/Niko1221/Strata/releases/latest/download/install.sh -o install.sh && sh install.sh
strata launch --family inkling-2-mini --model UD-Q4_K_XL --plan
strata launch --family inkling-2-mini --model UD-Q4_K_XL --yes --no-tui

# PolyStrata
git clone https://github.com/simplexai-labs/PolyStrata.git
cd PolyStrata && ./setup.sh --family inkling

# Basalt: prefer the prebuilt Linux archive from the releases page (no nvcc here).
# Otherwise install CUDA 13, then:
git clone https://github.com/jesdga95/basalt && cd basalt
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBASALT_MODELS=all
cmake --build build -j
hf download jesdga/Qwen3.8-27B-Basalt Qwen3.8-27B-QUASAR-NVFP4.basalt --local-dir models

# llama.cpp: prebuilt CUDA binary, serve the same UD-Q4_K_XL GGUF
```

Smoke test each with W5 before adding it to the matrix. If a model will not load, record the exact error and drop that cell.

## Output layout

```
/workspace/5070-bench/
  preflight/          gpu.txt ram.txt cpu.txt disk.txt storage.txt os.txt cuda.txt
  configs/            exact engine configs and launch commands
  logs/               one engine log per run
  results/raw/        one JSON per request
  results/summary.csv
  results/summary.md  tables + methodology + failures
```

Mirror this folder locally into `/Users/saiduttaabhishekdash/5070-bench/runs/` and commit it. Results belong in the repo, not just on the VM.

## Decision rule

Pick the engine with the highest median decode tok/s on W1 and W2 among cells with zero failures and peak memory inside physical memory. Report prefill and TTFT separately; do not collapse them into one "speed" score. W3/W4 are tie-breakers. For M4, compare Basalt directly against the llama.cpp baseline on the same weights, and keep the comparison scoped to this 5070.

## Not doing

No cloud or API models. No video numbers copied into the results. No engine installation or benchmark execution until the matrix is confirmed.
