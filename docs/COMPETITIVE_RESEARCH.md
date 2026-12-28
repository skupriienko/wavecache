# Competitive Research: `wavecache` vs LLM Prefix, Semantic & Agent Memory Caches (2025–2026)

## Executive Summary

`wavecache` (`v0.1.1`) is a zero-dependency **application-layer context eviction, TTL memoization, wavelet compression, and SNR filtering library** backed by a Pure Safe Rust core (`#![forbid(unsafe_code)]`) with exact pure-Python fallback. It addresses the token bloat caused by stale CLI outputs, verbose logs, and naive LRU eviction in long-running LLM agent loops.

Production LLM caching stacks split into two primary layers: **engine-level GPU KV/prefix caches** (**`vLLM`** Automatic Prefix Caching via PagedAttention, **`SGLang`** RadixAttention) and **application-layer semantic caches** (**`GPTCache`**, Redis Vector Cache), alongside **agent memory frameworks** (**`Letta`**, **`Mem0`**, **`LangGraph`/`LangMem`**). `wavecache` operates purely in lightweight local CPU memory/Python before prompts ever hit an API or GPU—complementing all three layers at zero dependency cost.

## Key Research Findings (2025–2026)

1. **`vLLM` Automatic Prefix Caching (APC) hashes fixed-size KV blocks:** Using PagedAttention block tables and parent-chained cryptographic hashes, `vLLM` provides `O(1)` lookup and reuse of shared system-prompt KV tensors inside GPU memory — [ThakiCloud](https://thakicloud.com/), [TensorMesh](https://tensormesh.ai/).
2. **`SGLang` RadixAttention excels on branching multi-turn agents:** Organizing KV cache blocks in a radix (prefix) tree enables superior cross-request reuse when agent trajectories branch or grow incrementally — [RunPod](https://www.runpod.io/), [Wise Hustlers](https://wise-hustlers.com/).
3. **The "Timestamp Trap" breaks prefix caching:** Injecting dynamic timestamps or volatile CLI outputs at the start of a system prompt invalidates the entire prefix cache chain, spiking Time-to-First-Token (TTFT) — [TensorMesh](https://tensormesh.ai/).
4. **Semantic caching (`GPTCache`) trades threshold tuning for API savings:** Upstream embedding similarity caches (`0.90–0.93` cosine threshold) skip LLM inference on repetitive FAQ queries, but risk false-positive "hallucinated" cache hits if tuned too loosely — [Spheron](https://spheron.network/).
5. **Long-horizon agents require active context garbage collection:** Platforms like **`Letta`**, **`Mem0`**, and **`LangGraph`/`LangMem`** decouple working RAM from persistent storage to avoid token overflow and catastrophic forgetting — [FountainCity](https://fountaincity.tech/), [Hindsight](https://hindsight.ai/).
6. **Shared caches introduce poisoning and isolation risks:** Security research highlights multi-tenant shared-prefix cache poisoning threats, motivating strict local scoping and explicit TTL expiration — [ml.ai](https://ml.ai/).

## Named Competitor Profiles

### `vLLM` (Automatic Prefix Caching / PagedAttention)
The default open-source inference engine for high-throughput LLM serving. Reuses exact leading token KV tensors in GPU VRAM via cryptographic block hashing. Strictly superior for self-hosted GPU prefill optimization, yet requires GPUs and cannot compress or evict mid-prompt CLI noise before tokenization.

### `SGLang` (RadixAttention)
A fast LLM serving engine organizing KV tensors in a radix tree. Outperforms flat hash blocks on heavily branched multi-turn agent trees with overlapping prefixes. Operates strictly at the GPU inference layer rather than as a zero-dependency Python agent utility.

### `GPTCache` (Zilliz)
An open-source application-layer semantic cache mapping user queries to full LLM responses via vector embeddings (often backed by Redis/Milvus). Ideal for repetitive public FAQ workloads, though it requires embedding models/vector stores and cannot do Boltzmann eviction or Weibull TTL probing on local CLI outputs.

### `Letta` (MemGPT Lineage)
An OS-inspired stateful agent runtime managing Core RAM, Recall cache, and Archival cold storage via explicit agent tool calls. Powerful for autonomous long-running agents, though tightly coupled to Letta's runtime framework.

### `Mem0` & `LangGraph`/`LangMem`
Extraction-first hybrid memory (`Mem0`) and graph-native checkpoint summarization (`LangMem`). Best suited for cross-session user personalization and workflow state persistence, incurring higher write-side LLM or orchestration overhead than `wavecache`.

## 10-Dimension Competitive Comparison Matrix

| Dimension | `wavecache` (`v0.1.1`) | `vLLM` (APC) | `SGLang` (Radix) | `GPTCache` | `Letta` (MemGPT) | `Mem0` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Caching Layer** | **Pre-prompt CPU / app** | GPU KV tensors | GPU KV radix tree | Semantic response | Tiered agent RAM | External fact store |
| **2. Runtime Dependencies** | **0 (Python + Safe Rust)** | CUDA / PyTorch | CUDA / PyTorch | Embedding + Vector DB | Full runtime | Vector/graph DB |
| **3. Boltzmann Free-Energy Eviction** | **Yes** (`thermo_evict`) | LRU / refcount | LRU radix evict | LRU / FIFO | Agent tool calls | Fact dedup |
| **4. Weibull Hazard-Decay TTL** | **Yes** (`ChronosCache`) | No | No | Static TTL | No | No |
| **5. Haar Wavelet Compression** | **Yes** (`wave_compress`) | No | No | No | Summarization | LLM extraction |
| **6. SNR Prompt Filtering** | **Yes** (`snr_filter_text`) | No | No | No | No | No |
| **7. Works w/ Closed Hosted APIs** | **Yes** | No (self-host) | No (self-host) | **Yes** | **Yes** | **Yes** |
| **8. Semantic Similarity Hits** | No | No | No | **Yes** (cosine) | **Yes** | **Yes** |
| **9. GPU Prefill Tensor Reuse** | No | **Yes** | **Yes** | No | No | No |
| **10. Rust `#![forbid(unsafe_code)]`** | **Yes** | No (C++/CUDA) | No (C++/CUDA) | No | No | No |

## When Competitors Are Strictly Superior

Choose a specialized caching or memory system instead of `wavecache` when your bottleneck sits at a different layer:

- **Self-hosted GPU serving eliminating repeated prefill compute:** Choose **`vLLM`** (APC) or **`SGLang`** (RadixAttention).
- **Skipping LLM calls entirely on semantically similar FAQ prompts:** Choose **`GPTCache`** (with Redis Vector Cache).
- **Autonomous long-running agents managing tiered RAM/archival storage:** Choose **`Letta`**.
- **Per-user personalization and cross-session preference memory:** Choose **`Mem0`**.

## Verified Primary Sources

1. Three Layers of LLM Caching (`Spheron`) — `https://spheron.network/`
2. `vLLM` Automatic Prefix Caching (`ThakiCloud`, `TensorMesh`) — `https://thakicloud.com/`, `https://tensormesh.ai/`
3. `SGLang` RadixAttention (`RunPod`, `Wise Hustlers`) — `https://www.runpod.io/`, `https://wise-hustlers.com/`
4. Agent Context Garbage Collection (`FountainCity`) — `https://fountaincity.tech/`
5. `Mem0` vs `Letta` Architecture (`Hindsight`) — `https://hindsight.ai/`
6. Multi-Tenant Cache Poisoning (`ml.ai`) — `https://ml.ai/`

## Detailed Evaluation Rubric

| Axis | `wavecache` | `vLLM` APC | `SGLang` | `GPTCache` | `Letta` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Install Footprint** | **0 PyPI deps** | GBs (CUDA) | GBs (CUDA) | Vector DB | Full framework |
| **Deterministic Replay** | **Yes (explicit `now`)** | GPU-bound | GPU-bound | Threshold-based | LM-dependent |
| **Noise Reduction (Logs)** | **Native (`snr_filter_text`)** | None | None | None | Manual |
| **Closed-API Savings** | **Yes (fewer tokens)** | N/A | N/A | **Yes (cache hit)** | Partial |
| **Branching Tree Reuse** | N/A | Block hash | **Best (Radix)** | N/A | N/A |
| **Zero-Egress Local** | **Yes** | Yes | Yes | Self-host | Self-host |

## Complementary Multi-Layer Caching Stack

1. **Pre-Prompt Layer (`wavecache`):** Evict stale entries by Boltzmann free energy, expire volatile CLI outputs with `ChronosCache`, filter noisy logs with `snr_filter_text()`, and keep dynamic timestamps out of token zero.
2. **Semantic Layer (`GPTCache`):** Intercept repeated public user queries before hitting the model API.
3. **Engine Layer (`vLLM` / `SGLang`):** Reuse exact shared-prefix KV attention tensors inside GPU memory.

## Risk & Limitation Summary

- **No GPU tensor reuse:** Operates strictly on text/entries in Python/Rust before tokenization.
- **No semantic matching:** Exact key lookup only inside `ChronosCache`.
- **Wavelet fidelity:** Lossy compression thresholds must be tuned to avoid dropping rare numeric tokens in logs.

## Frequently Asked Questions

- **Can `wavecache` be used with OpenAI/Anthropic/Gemini APIs?** Yes—reducing noisy prompt tokens before dispatch lowers billed input tokens on every provider.
- **Why explicit `now` in `ChronosCache`?** Ensures deterministic, reproducible TTL expiration tests without flaky sleeps.
- **Does `wavecache` require Rust?** No—pure Python executes with exact parity when `rust/` is not compiled.
- **Why avoid dynamic timestamps at the start of system prompts?** They break `vLLM`/`SGLang` and provider prefix caching from token zero.

## Sign-Off Criteria

- Confirm `python examples/quickstart.py` passes cleanly.
- Confirm zero third-party runtime dependencies in `pyproject.toml`.
- Confirm `rust/` enforces `#![forbid(unsafe_code)]`.
- Confirm all cited URLs remain accurate each release cycle.
- Re-run `pytest -q --repos wavecache` after any doc edit.
- Confirm zero confidential logs or credentials appear in test fixtures.

## Additional Optimization Notes

- Measure prompt-token reductions before and after enabling `snr_filter_text()` on real CI logs.
- Assign high `priority` weights to immutable charter constraints inside `ThermoEntry`.
- Sweep `ttl_seconds` values across volatile vs static shell commands.
- Keep `wave_compress()` / `wave_decompress()` round-trip tolerances explicitly verified in unit tests.
- Re-benchmark Rust acceleration vs Python fallback on `1,000+` entry eviction passes.
- Audit shared cache namespaces carefully to avoid cross-tenant contamination.
- Track upstream `vLLM`, `SGLang`, and `GPTCache` releases quarterly.
- Document any new free-energy or Weibull constants clearly alongside math derivations.
- Keep cold Python import time minimal for fast CLI agent loops.
- Maintain strict local-first, zero-egress execution posture.

## Review & Benchmarking Checklist

- Re-run `python examples/quickstart.py` before tagging new releases.
- Benchmark `thermo_evict()` latency on 1,000+ entries in Python vs Rust.
- Compare token counts before and after `snr_filter_text()` on real agent logs.
- Verify `ChronosCache` TTL policies for volatile vs static CLI commands.
- Confirm dynamic timestamps remain outside token zero to preserve `vLLM`/`SGLang` APC hits.
- Keep all cited URLs (`spheron.network`, `thakicloud.com`, `tensormesh.ai`, `runpod.io`) current.
- Re-run `pytest -q --repos wavecache` after doc updates.
- Confirm zero confidential logs or credentials appear in fixtures.
- Track Python `3.11+` compatibility on every minor release.
- Maintain strict local-first, zero-egress execution posture.
- Document any future wavelet basis or decay-kernel additions in `docs/spec.md`.
- Review SNR thresholds periodically against representative compiler outputs.
- Verify Rust/Python parity tests stay green on every commit.
