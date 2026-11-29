# Findings - 2026-11-29, RTX 5070 12 GB, 31 GiB RAM

Durable setup and benchmark anomalies. Append only; never edit an earlier entry.

## Setup gotchas

- The Nosana SSH gateway refuses direct `exec` requests (`exec request failed on channel 0`). Only an interactive PTY shell works. Use `vm.sh` locally, which sends commands over the PTY and strips ANSI codes.
- The VM image had no `git`, `curl`, `gcc` or `nvcc`. Installed `git`, `curl`, `build-essential` via apt; `nvcc` remains absent, so prebuilt engine archives are used instead of source builds.
- The local HF token is a single-line 870-byte fine-grained token. It was copied to the VM with echo disabled, stored mode 600 at `/workspace/5070-bench/secrets/hf_token`, and verified by SHA-256 against the local copy. Its value never appeared in command output or logs. DOX root forbids printing or committing it.
- `huggingface_hub` 2.5.0 pulls `httpx2` 2.16.2, whose decoder raises `TypeError: process() takes no keyword arguments` on any download. Downgraded to `huggingface_hub==0.36.0`; `hf_xet` 1.8.0 remains installed and downloads work.
- Two overlapping `curl` processes wrote to the same `basalt.tar.gz` and `llama.tar.gz`, producing truncated gzip archives (`tar: Unexpected EOF`). Killed the duplicates and restarted with `curl -fL --retry 5`.
- The first PolyStrata `git clone` (full history, 10k commits) stalled. Restarted as `git clone --depth 1`.
- GPU is Blackwell sm_120, so Basalt is in scope. Driver 595.84 clears the CUDA 13 floor. RAM is the limiting resource: 31 GiB total, 24 GiB available.

- The Basalt Flash-Next NVFP4 pack is 131.68 GB, far above the 24 GiB available RAM. Its download was stopped at ~1 GB of partial data and is DEFERRED, not dropped. Per user instruction it is attempted last, after the core matrix, using the remaining time or an extension. The partial file is kept so `hf download` can resume it.

## Benchmark anomalies

- Basalt v0.6.0 prebuilt Linux binary requires `GLIBC_2.38` and `GLIBCXX_3.4.32`; this VM is Ubuntu 22.04 with glibc 2.35. It cannot start even with CUDA 13 libraries supplied from PolyStrata's venv. No Docker/Podman available. Basalt is blocked on this image, not on the GPU. Recorded as blocked, not as a slow result.
- llama.cpp b12843 prebuilt CPU/CUDA binaries also require glibc 2.38. Baseline will be gathered with an alternative runtime if time allows.
- PolyStrata completed W5-W4 on Inkling UD-Q4_K_XL with three runs each; all gates passed.
- The first Strata cell batch was launched before the model finished loading. All 15 raw JSON files are connection-refused failures and are retained. The clean rerun uses engine label `strata-rerun`.
- Strata on Inkling shows a large long-prompt cost: median TTFT 11.6 s at W2, 67.9 s at W3 and 318.4 s at W4, versus PolyStrata 1.8 s, 6.4 s and 12.5 s. Decode also drops to 25.1 tok/s at W4 for Strata versus 70.7 for PolyStrata. This is the clearest engine difference so far and must appear in the report.
- PolyStrata Qwen3.6-35B-A3B UD-Q4_K_XL reaches ~211-217 tok/s decode at W2-W4, far above Inkling on the same engine, consistent with its 3B-active-parameter MoE design.
- Xet was not the bottleneck. Once `huggingface_hub` was pinned to 0.36.0, the 62 GB of core GGUF/.basalt files downloaded in minutes. The slow transfers were GitHub tarballs and `git clone` at roughly 0.7 MB/s, plus a period of duplicate `curl` writers.
- Ollama baseline is unreliable on this image. With 32K context it OOMs trying to reserve a 12.6 GB CUDA compute buffer; with 8K context it returns empty responses except one clean W2 cell at 29.0 tok/s. W3/W4 are recorded as failures. It is not used as a clean comparison series.
- Flash-Next Basalt pack download completed at 131,681,979,197 bytes (full file). It was attempted last as requested. Basalt still cannot start: `GLIBC_2.38` and `GLIBCXX_3.4.32` are missing on this Ubuntu 22.04 image. The exact failure is in `/workspace/5070-bench/logs/basalt-flashnext-attempt.log`. The pack is a complete asset but produced no measurement.
- Flash-Next work is now closed per user instruction. No container, custom sysroot or source build was attempted: those are not minimal tweaks and cannot be universalized. The blocking condition is the VM image's glibc, not the GPU or the model file.
