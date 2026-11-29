#!/usr/bin/env python3
"""One OpenAI-compatible harness for every local inference engine.

Python stdlib only. Writes one JSON per request plus a CSV row.
"""

import argparse
import csv
import json
import re
import statistics
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

PARAGRAPH = (
    "The local inference engine keeps the most frequently used experts on the "
    "graphics card and computes the remaining ones on the processor at the same "
    "time. Long prompts are read in chunks while the next layer streams into "
    "memory. Speculative drafting proposes several tokens that the target model "
    "verifies in one pass, and the accepted tokens are emitted together. "
)


def build_prompt(target_tokens, tag):
    words = (PARAGRAPH + " ") * 400
    approx = max(1, int(target_tokens * 0.75))
    body = " ".join(words.split()[:approx])
    return f"TAG {tag}. {body}\n\nQuestion: Summarise the paragraph in one sentence.\n"


def nvidia_sample():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True,
            timeout=2,
        )
        return int(out.strip().splitlines()[0])
    except Exception:
        return None


def mem_sample():
    try:
        info = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, v = line.split(":", 1)
            info[k] = int(v.strip().split()[0])
        return info.get("MemAvailable", 0) // 1024
    except Exception:
        return None


class Sampler(threading.Thread):
    def __init__(self, interval=0.5):
        super().__init__(daemon=True)
        self.interval = interval
        self.stop = threading.Event()
        self.peak_vram = 0
        self.min_avail = None

    def run(self):
        while not self.stop.is_set():
            v = nvidia_sample()
            if v is not None:
                self.peak_vram = max(self.peak_vram, v)
            m = mem_sample()
            if m is not None:
                self.min_avail = m if self.min_avail is None else min(self.min_avail, m)
            self.stop.wait(self.interval)


def one_request(url, model, prompt, extra, output_cap):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": output_cap,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    body.update(extra)
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        url.rstrip("/") + "/chat/completions",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    sampler = Sampler()
    sampler.start()
    t0 = time.perf_counter()
    first = None
    last = None
    pieces = []
    usage = None
    error = None
    try:
        with urllib.request.urlopen(req, timeout=1800) as resp:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    chunk = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                if "usage" in chunk and chunk["usage"]:
                    usage = chunk["usage"]
                delta = ""
                choices = chunk.get("choices") or []
                if choices:
                    delta = (choices[0].get("delta") or {}).get("content") or ""
                if delta:
                    now = time.perf_counter()
                    if first is None:
                        first = now
                    last = now
                    pieces.append(delta)
    except urllib.error.HTTPError as exc:
        error = f"HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:400]}"
    except Exception as exc:
        error = f"{type(exc).__name__}: {str(exc)[:400]}"
    finally:
        sampler.stop.set()
        sampler.join(timeout=2)

    total = time.perf_counter() - t0
    text = "".join(pieces)
    completion = None
    if usage:
        completion = usage.get("completion_tokens")
    estimated = False
    if completion is None and text:
        completion = max(1, len(text.split()))
        estimated = True
    prompt_tokens = (usage or {}).get("prompt_tokens")
    ttft = first - t0 if first else None
    decode = (last - first) if (first and last and last > first) else None
    return {
        "ttft_s": ttft,
        "decode_s": decode,
        "total_s": total,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion,
        "token_estimate": estimated,
        "prefill_tok_s": (prompt_tokens / ttft) if (prompt_tokens and ttft) else None,
        "decode_tok_s": ((completion - 1) / decode) if (completion and decode) else None,
        "peak_vram_mib": sampler.peak_vram,
        "min_available_ram_mib": sampler.min_avail,
        "error": error,
        "answer": text[:500],
        "request_body": body,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--engine", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--workload", required=True, choices=["W0", "W1", "W2", "W6", "W3", "W4", "W5"])
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--out", required=True)
    p.add_argument("--extra", default="{}", help="JSON merged into request body")
    p.add_argument("--harness-version", default="1")
    a = p.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = out / "results" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    csv_path = out / "results" / "summary.csv"
    tokens = {"W0": 512, "W1": 128, "W2": 4096, "W6": 8192, "W3": 16384, "W4": 32768, "W5": 32}[a.workload]
    cap = 16 if a.workload == "W5" else 128
    extra = json.loads(a.extra)

    for i in range(1, a.runs + 1):
        prompt = (
            "What is 17*23? Answer with only the number."
            if a.workload == "W5"
            else build_prompt(tokens, uuid.uuid4().hex[:12])
        )
        result = one_request(a.url, a.model, prompt, extra, cap)
        record = {
            "harness_version": a.harness_version,
            "engine": a.engine,
            "model": a.model,
            "workload": a.workload,
            "run": i,
            **result,
        }
        (raw / f"{a.engine}-{a.model}-{a.workload}-{i}.json").write_text(
            json.dumps(record, indent=2)
        )
        with csv_path.open("a", newline="") as fh:
            w = csv.writer(fh)
            if fh.tell() == 0:
                w.writerow(
                    ["engine", "model", "workload", "run", "ttft_s", "decode_s",
                     "prefill_tok_s", "decode_tok_s", "peak_vram_mib",
                     "min_available_ram_mib", "error"]
                )
            w.writerow(
                [a.engine, a.model, a.workload, i, result["ttft_s"], result["decode_s"],
                 result["prefill_tok_s"], result["decode_tok_s"],
                 result["peak_vram_mib"], result["min_available_ram_mib"], result["error"]]
            )
        if a.workload == "W5":
            ok = "391" in result["answer"]
            print(f"W5 gate: {'PASS' if ok else 'FAIL'} answer={result['answer'][:80]!r}")
        else:
            ds = result["decode_tok_s"]
            print(
                f"{a.engine} {a.model} {a.workload} run {i}: "
                f"decode={ds:.1f} tok/s" if ds else
                f"{a.engine} {a.model} {a.workload} run {i}: FAILED {result['error']}"
            )


if __name__ == "__main__":
    main()
