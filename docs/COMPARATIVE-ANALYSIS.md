# Investigative technical report: local inference engine claims on an RTX 5070

## Purpose and scope

A November 2026 video compares Basalt, Strata and Linger as tools for running Qwen3.8-27B locally and reports a head-to-head speed test on consumer hardware [10]. The creator's pinned comment asks viewers to allow for AI-generated material, and a viewer comment disputes the premise that all three run the dense 27B model [10]. Upstream documentation gives a reason to check that premise. Strata and PolyStrata list MoE families such as Qwen3.8-Flash-Next, Qwen3.6, Ornith and Inkling [4][8]. Basalt packages Qwen3.8-27B as a dense NVFP4 file [6].

This report does two things. It establishes what each project is from its own source files, then it measures the configurations that could run on the available RTX 5070 VM. Configurations that could not run are recorded as failed or blocked, with the exact reason. No claim in this report rests on the video alone.

## System under test

Every number in this report comes from one VM. The specs below were captured before any engine was installed and are preserved as text files in `runs/2026-11-29-5070-31G/preflight/`.

| Component | Measured value |
|---|---|
| GPU | NVIDIA GeForce RTX 5070, 12227 MiB VRAM, compute capability 12.0, driver 595.84 |
| Architecture | Blackwell, so Basalt's sm_120 requirement is met at the hardware level |
| RAM | 31 GiB total, 24 GiB available at preflight, 8 GiB swap |
| CPU | 12 vCPUs |
| Storage | NVMe backed overlay with 1.5 TiB free, root on fuse-overlayfs |
| Operating system | Ubuntu 24.04, kernel 7.0.0-42-generic, glibc 2.35 |
| Base toolchain | Python 3.11, CMake 4.0.2. The image had no `nvcc`, `git`, `curl` or `gcc` until they were installed; git, curl and build-essential came from apt |
| CUDA runtime | No system CUDA toolkit. PolyStrata's environment installed CUDA runtime 13.0.96 and cuBLAS 13.0.2.14 under `terminal/.venv` |

The glibc version matters later in the report. Basalt and llama.cpp prebuilts require glibc 2.38. The VM has 2.35, so those attempts failed before inference began. The GPU itself was not the reason.

## Evidence chain

| Item | Role in the investigation | Source |
|---|---|---|
| Strata | Inference engine, cross-platform, MIT | repository and HOW_IT_WORKS [4][5] |
| PolyStrata | MoE inference engine built on Strata, MIT | repository README [8] |
| Linger | Personal agent app that uses PolyStrata | repository README [9] |
| Basalt | Blackwell-only fork of Strata, MIT | repository README and site [6][7] |
| Benchmark data | One harness, three runs per cell, correctness gate | `runs/2026-11-29-5070-31G/results/` |
| Failure evidence | Engine logs and preflight snapshots | `runs/2026-11-29-5070-31G/logs/` |

The harness used `/v1/chat/completions` with streaming, temperature 0, a 128-token output cap and a unique tag in every prompt. Thinking was disabled through each engine's own flag and the flag was saved in the request body. The first request after a fresh process load was the measurement. A correctness gate asked for `17*23` before every cell and expected `391`. Workloads were 128, 4,096, 16,384 and 32,768 prompt tokens.

## Finding 1: the video conflates three different layers

Linger describes itself as an open-source personal agent with memory, wiki files, proactive rules and browser control. It states that inference runs on PolyStrata [9]. PolyStrata states that it is built on Strata [8]. Basalt credits Strata as the project it forks [6]. The three names therefore sit at different layers. Two are inference engines, one is an agent app, and Basalt is a fork aimed at one GPU family. Treating them as interchangeable runners for the same dense model is not supported by their own documentation.

## Finding 2: only two engines produced clean measurements

Basalt's prebuilt binary requires `GLIBC_2.38` and `GLIBCXX_3.4.32`. The VM runs Ubuntu 22.04 with glibc 2.35. The attempt failed before any model was loaded, both with the 27B pack and with the full 131.68 GB Flash-Next pack. The exact error is preserved in `logs/basalt-flashnext-attempt.log`. The GPU is Blackwell, so the blocker is the image, not compute capability or VRAM. llama.cpp b12843 failed on the same glibc requirement. Ollama loaded with 32K context only after reducing offload, then OOMed on a 12.6 GB CUDA buffer. At 8K context it returned empty answers except for one clean W2 cell at 29.0 tokens per second.

Those attempts are recorded as failures or blocked. They are not treated as slow configurations. The clean series are Strata and PolyStrata on Inkling-2-Mini and Qwen3.6-35B.

## Finding 3: PolyStrata leads at every measured prompt length

| Engine / model | W1 128t | W2 4K | W3 16K | W4 32K |
|---|---:|---:|---:|---:|
| PolyStrata / Qwen3.6-35B | 161.3 (0.3s) | 211.6 (1.3s) | 217.3 (3.7s) | 213.0 (6.9s) |
| PolyStrata / Inkling-2-Mini | 107.4 (0.5s) | 98.4 (1.8s) | 83.1 (6.4s) | 70.7 (12.5s) |
| Strata / Qwen3.6-35B | 71.9 (0.8s) | 58.3 (1.5s) | 46.7 (5.2s) | 35.1 (9.9s) |
| Strata / Inkling-2-Mini | 50.6 (1.6s) | 62.5 (11.6s) | 43.3 (67.9s) | 25.1 (318.4s) |

Values are median decode tokens per second. The number in parentheses is median time to first token in seconds. Ranges and memory figures are in `results/summary.csv`.

![Decode chart](chart-decode.png)

The Strata Inkling W1 cell ranged from 29.2 to 57.4 tokens per second because the cold first request was included. The median is still below PolyStrata on the same weights. The clean Strata series is labelled `strata-rerun` in the raw data. An earlier batch was launched while the model was still loading, so its 15 connection-refused files are kept as failures and excluded from the comparison.

## Finding 4: prompt length changes the ranking

PolyStrata with Qwen3.6 stays between 211.6 and 217.3 tokens per second from 4K to 32K. Strata with the same weights falls from 58.3 to 35.1. With Inkling-2-Mini the divergence is larger. PolyStrata holds 70.7 tokens per second at 32K, while Strata drops to 25.1 and takes 318.4 seconds to start the answer.

![TTFT chart](chart-ttft.png)

Strata's own documentation describes MTP drafting, prompt lookup and expert tiers across GPU, RAM and SSD [5]. PolyStrata documents a second engine that treats long prompts as chunked work around expert placement [8]. The measured pattern is consistent with those designs. The data does not prove a single cause, because the harness did not isolate drafting or KV placement.

![Prefill chart](chart-prefill.png)

## Finding 5: model architecture explains part of the gap

Qwen3.6-35B-A3B is faster than Inkling-2-Mini on both engines. Its documentation lists 35B total parameters with about 3B active per token [5]. The dense Qwen3.8-27B model runs all 27B parameters for every token [1][2]. That difference fits the observed decode rates. Speed is not the same as answer quality, and this project did not run a quality benchmark. The ranking here is a throughput ranking only.

## Finding 6: the video's headline numbers are weakly supported

The video says Basalt exceeds 200 words per second. A word is roughly three quarters of a token, so that figure implies about 267 tokens per second. Basalt's own site reports 201.4 tokens per second for Qwen3.8-27B on an RTX 5090 using NVFP4 [7]. That is closer to 150 words per second, and it is an upstream measurement on a different card. The video also presents a 27B comparison across all three engines, but Strata and PolyStrata do not list the dense 27B in their model catalogs [4][8]. The creator's own comment and the viewer dispute reinforce the need to treat the video as a prompt for testing, not as evidence [10].

## Operational conclusion

For throughput on this VM, the measured configuration to run is PolyStrata with Qwen3.6-35B-A3B UD-Q4_K_XL at 32K context.

```sh
cd /workspace/5070-bench/PolyStrata
./setup.sh --custom-gguf /workspace/5070-bench/models/qwen36/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf \
  --port 8081 --context 32768 --yes --no-start
cd terminal
./run-qwen36-qwen3.6-35b-a3b-ud-q4_k_xl.sh
```

Requests should go to `http://127.0.0.1:8081/v1` with `{"chat_template_kwargs":{"enable_thinking":false}}` to match the measurement. Strata remains documented as the cross-platform option, but its 32K cost makes it a poor default for long prompts on this card. Basalt is recorded as blocked on this image, not as a slower engine.

## Limits

The measurements come from one GPU, one driver and three runs per cell. No quality scoring was performed. Basalt and llama.cpp produced no numbers because of the glibc mismatch. Ollama was excluded from the charts after it produced only one clean cell. Upstream speed figures from Basalt and other projects were not reproduced here, so they are cited only as claims.

## Sources

1. Qwen team, Qwen3.8-27B model card, https://huggingface.co/Qwen/Qwen3.8-27B
2. Alibaba Cloud Model Studio, qwen3.8-27b documentation, https://help.aliyun.com/en/model-studio/qwen3-8-27b
3. Artificial Analysis, Qwen3.8 27B model profile, https://artificialanalysis.ai/models/qwen3-8-27b
4. Strata repository and documentation, https://github.com/Niko1221/Strata
5. Strata, HOW_IT_WORKS, https://github.com/Niko1221/Strata/blob/main/docs/HOW_IT_WORKS.md
6. Basalt repository README, https://github.com/jesdga95/basalt
7. Basalt project site, https://basalt.jgulfo.com
8. PolyStrata repository README, https://github.com/simplexai-labs/PolyStrata
9. Linger repository README, https://github.com/simplexai-labs/linger
10. Vassity AI, Basalt vs Strata vs Linger video, https://www.youtube.com/watch?v=hGe57EN7YwM
11. Tom's Hardware, Qwen 3.8 27B benchmark on RTX 5090, https://www.tomshardware.com/tech-industry/artificial-intelligence/benchmarking-qwen-3-8-27b-on-rtx-5090-and-beyond-vram-capacity-alone-cant-overcome-severe-software-and-inference-engine-bottlenecks

## Reproduction

Raw request files, summary tables, logs, preflight snapshots and the gotcha log are in `runs/2026-11-29-5070-31G/`. The harness and chart generator are in `harness/`. Run `python3 harness/summarize.py runs/2026-11-29-5070-31G` to rebuild the tables and `python3 harness/chart.py runs/2026-11-29-5070-31G` to rebuild the charts.
