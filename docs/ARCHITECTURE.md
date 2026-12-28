# `wavecache` Architecture (`v0.1.1`)

`wavecache` is a zero-dependency **physics-inspired caching and prompt-compression engine** for long-running LLM agent loops, backed by a Pure Safe Rust core (`#![forbid(unsafe_code)]`) with exact pure-Python fallback. It unites four deterministic primitives: **Boltzmann free-energy eviction** (`thermo_evict`), **Weibull hazard-decay TTL memoization** (`ChronosCache`, `chronos_probe`), **Haar discrete wavelet compression** (`wave_compress`, `wave_decompress`), and **Signal-to-Noise Ratio (SNR) prompt filtering** (`snr_filter_text`).

## 1. Four-Primitive Caching & Filtering Pipeline

```text
  Agent Context Entries (CLI outputs, tool logs, intermediate traces)
        |
        +--> 1. thermo_evict(entries, capacity_bytes)
        |       Boltzmann free-energy eviction (size, access_count, age, entropy, priority)
        |
        +--> 2. ChronosCache / chronos_probe(ttl_seconds, age_seconds)
        |       Weibull hazard-decay TTL memoization (status: fresh | refresh | expired)
        |
        +--> 3. wave_compress() / wave_decompress()
        |       Haar discrete wavelet transform for compact signal preservation
        |
        +--> 4. snr_filter_text()
                Signal-to-Noise Ratio prompt filtering (drops low-information noise)
        |
        v
  Pure Safe Rust Core (rust/Cargo.toml)  <-->  Exact-Parity Pure Python Fallback
```

## 2. Core Components & Real API Surface

| Surface | Symbol / Class | Purpose | Invariant |
| :--- | :--- | :--- | :--- |
| **Entry Model** | `wavecache.ThermoEntry` | Captures `key`, `size_bytes`, `access_count`, `age_seconds`, `entropy`, `priority` | Typed deterministic input |
| **Eviction Engine** | `wavecache.thermo_evict(entries, capacity_bytes)` | Keeps highest free-energy entries within byte budget | `sum(kept) <= capacity_bytes` |
| **TTL Probe** | `wavecache.chronos_probe(ttl_seconds, age_seconds)` | Classifies entry freshness via Weibull hazard decay | `fresh \| refresh \| expired` |
| **Memo Cache** | `wavecache.ChronosCache` | `put(key, val, now, ttl_seconds)` / `get(key, now)` | Explicit clock `now` (deterministic) |
| **Wavelet Codec** | `wave_compress` / `wave_decompress` | Haar discrete wavelet compression & reconstruction | Bounded reconstruction error |
| **SNR Filter** | `wavecache.snr_filter_text()` | Filters noisy log/CLI text for prompt efficiency | Preserves high-signal lines |
| **Rust Core** | `rust/Cargo.toml` (`#![forbid(unsafe_code)]`) | Pure Safe Rust implementation | Exact-parity Python fallback |

## 3. Why Boltzmann Eviction Beats Naive LRU

Naive LRU caches evict entries strictly by recency—dropping a compact, high-priority, low-entropy invariant (`priority=1.0, entropy=0.2`) in favor of a massive, noisy, one-off stack trace that happened to run one second later. `thermo_evict()` scores every `ThermoEntry` jointly on `size_bytes`, `access_count`, `age_seconds`, `entropy`, and `priority`, preserving high-value working context within `capacity_bytes`.

## 4. AIAG-VDA FMEA Controls

| Failure Mode | Potential Effect | Severity | Detection / Control | Mitigation |
| :--- | :--- | :-: | :--- | :--- |
| Naive LRU evicts critical invariant | Agent forgets constraints mid-loop | High | `thermo_evict` priority/entropy scoring | Retain high-free-energy entries |
| Serving stale CLI output (`git-status`) | Agent acts on outdated repo state | High | `ChronosCache` + `chronos_probe()` | Enforce `fresh\|refresh\|expired` |
| Unbounded context byte growth | Context overflow / token spike | High | `capacity_bytes` hard budget | Deterministic eviction pass |
| Noisy log lines flooding prompt | Degraded reasoning accuracy | Medium | `snr_filter_text()` | Drop low-SNR filler lines |
| Non-deterministic clock flakiness | Unreproducible cache tests | Medium | Explicit `now` parameter on `put`/`get` | Inject deterministic clock |
| Missing Rust binary in bare env | Broken import/runtime | Low | Automatic Python fallback | Zero-dependency execution |
| Rust vs Python score divergence | Different `kept_keys` across platforms | High | Dual-kernel parity test suite | Identical IEEE-754 formulas |
| Zero/negative `ttl_seconds` | Invalid Weibull hazard rate | Medium | Bounds validation | Fail loudly on invalid TTL |

## 5. Design Trade-Offs

- **Why application-layer eviction + compression alongside GPU KV prefix caching?** Inference engines (**`vLLM`**, **`SGLang`**) cache exact token-prefix KV tensors in GPU VRAM, whereas `wavecache` optimizes *what text enters the prompt* before tokenization—saving API cost even on closed hosted LLMs.
- **Why explicit `now` in `ChronosCache`?** Eliminates flaky `time.sleep()` unit tests and enables exact deterministic replay.
- **Why zero external dependencies?** Drops into any Python `3.11+` agent harness without Redis, vector DBs, or GPU libraries.

## 6. Operational Checklist

- Build `rust/Cargo.toml` in `--release` mode for maximum throughput on high-frequency agent loops.
- Pass explicit `priority` weights for immutable system constraints inside `ThermoEntry`.
- Tune `ttl_seconds` in `ChronosCache` per command volatility (short for `git-status`, longer for static docs).
- Run `python examples/quickstart.py` as a smoke test after upgrades.
- Pair `wavecache` with static prefix ordering (keep timestamps out of token zero) for maximum `vLLM`/`SGLang` APC hits.
- Never cache sensitive secrets or credentials inside shared multi-tenant agent caches.
- Re-verify Rust/Python parity tests whenever tuning free-energy or Weibull constants.
- Keep `capacity_bytes` aligned with your target harness hook/context ceiling.

## 7. Packaging & Verification Layout

- `pyproject.toml`: Python `>= 3.11` package configuration (`dependencies = []`).
- `rust/Cargo.toml`: Optional `#![forbid(unsafe_code)]` Pure Safe Rust core crate.
- `examples/quickstart.py`: Runnable end-to-end example covering all four primitives.
- `tests/`: Automated unit, integration, and Rust/Python parity tests.

## 8. Related Documentation

- [README.md](../README.md) — Quickstart, Python API, and installation.
- [COMPETITIVE_RESEARCH.md](COMPETITIVE_RESEARCH.md) — Comparison vs `vLLM` APC, `SGLang` RadixAttention, `GPTCache`, `Letta`, and `Mem0`.

## 9. Extension Boundaries

- Do **not** expand `wavecache` into a GPU tensor KV-cache manager; use **`vLLM`** or **`SGLang`** at the inference engine layer.
- Do **not** expand `wavecache` into a vector-embedding semantic response cache; use **`GPTCache`** or Redis Vector Cache for FAQ-style semantic hits.
- Preserve zero third-party runtime dependencies in `pyproject.toml`.
- Keep `rust/` strictly `#![forbid(unsafe_code)]`.
- Maintain deterministic behavior across `thermo_evict`, `chronos_probe`, `wave_compress`, and `snr_filter_text`.
- Keep cold startup fast for synchronous agent loops.
- Document any new eviction parameters clearly alongside unit tests.
- Never add hidden network calls or telemetry.
- Re-verify `examples/quickstart.py` on every minor release.
- Treat `capacity_bytes` strictly as an upper bound across all kept entries.
- Ensure `wave_decompress(wave_compress(x))` remains bounded and well-tested.
- Keep cache keys free of personal paths or unredacted tokens.
- Verify Python `3.11+` compatibility across Linux, WSL2, and macOS.
- Review SNR thresholds periodically against representative compiler and test logs.

## Additional Verification Notes

- Verify `thermo_evict()` never exceeds `capacity_bytes` across mixed-size entries.
- Verify `chronos_probe()` transitions monotonically from `fresh` -> `refresh` -> `expired`.
- Verify `ChronosCache.get()` returns deterministic statuses for identical `now` clocks.
- Verify `wave_decompress(wave_compress(x))` preserves signal shape within bounds.
- Verify `snr_filter_text()` retains high-entropy diagnostic lines while dropping filler.
- Confirm zero external crates in `rust/Cargo.toml` and zero PyPI runtime deps.
- Run `cargo test` inside `rust/` after modifying numerical constants.
- Confirm bit-identical parity between Python fallback and Rust core.
- Keep `examples/quickstart.py` passing on Python `3.11+`.
- Confirm zero telemetry or network sockets are opened at runtime.
- Preserve strict Apache-2.0 licensing across source and documentation.
- Keep cache keys sanitized and free of secrets or credentials.
