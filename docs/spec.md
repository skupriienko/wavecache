# wavecache Technical Specification

**Package:** `wavecache` (`wavecache`) · **Version:** `0.1.1`

## Problem Statement

Long-running agent loops waste context tokens and wall-clock time on stale CLI outputs, noisy logs, and naive LRU caches.

## Architecture & Modules

- `thermo.py` — Boltzmann free-energy cache eviction (`thermo_evict`, `ThermodynamicCache`, `ThermoEntry`).
- `chronos.py` — Weibull hazard-decay TTL memoizer (`chronos_probe`, `ChronosCache`, `ChronosEntry`).
- `wavelet.py` — Haar discrete wavelet series compressor/decompressor (`wave_compress`, `wave_decompress`).
- `snr.py` — Signal-to-Noise Ratio prompt and log line filter (`snr_filter_text`, `snr_filter_lines`, `snr_score_line`).
- `engine.py` / `rust/` — Pure Safe Rust worker bridge with exact-parity Python fallback.

## Invariants & Verification

- Eviction never exceeds `capacity_bytes` for retained entries.
- Haar DWT reconstruction matches input length and preserves energy within threshold.
- All CLI and MCP stdio JSON-RPC 2.0 calls are deterministic with zero network I/O.
