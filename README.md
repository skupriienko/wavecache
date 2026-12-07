# thermo-wavelet-chronos-cache

Zero-dependency OSS Apache-2.0 toolkit consolidating four context and telemetry optimization engines with a Pure Safe Rust core (`#![forbid(unsafe_code)]`) and full Python fallback parity:

1. **Thermodynamic Cache (#188)** — Boltzmann free-energy KV/context eviction policy (`F = E - T * S`) with numerically stable log-sum-exp weights.
2. **Chronos Cache (#251)** — Proactive CLI-output TTL memoizer with Weibull/exponential hazard decay (`S(t) = exp(-(t / ttl)^k)`) and fresh/refresh/expired states.
3. **Wave Compressor (#187)** — Multi-level 1D Haar discrete wavelet transform (DWT/IDWT) with hard/soft coefficient thresholding for telemetry and context compression.
4. **SNR Filter (#155)** — Signal-to-Noise Ratio task/prompt filter combining Shannon entropy, lexical density, boilerplate suppression, and task relevance.

## Quick Start

```bash
# Run CLI subcommands without installation via PYTHONPATH=src
PYTHONPATH=src python -m thermo_wavelet_chronos_cache.cli thermo-evict --capacity 1024 --input entries.json
PYTHONPATH=src python -m thermo_wavelet_chronos_cache.cli chronos-probe --ttl 60 --age 45 --shape 1.5
PYTHONPATH=src python -m thermo_wavelet_chronos_cache.cli wave-compress --threshold 0.2 --input signal.json
PYTHONPATH=src python -m thermo_wavelet_chronos_cache.cli snr-filter --min-snr 0.35 --query "cache eviction" --input prompt.txt

# Start Stdio MCP Server (protocolVersion 2026-07-28)
PYTHONPATH=src python -m thermo_wavelet_chronos_cache.mcp_server
```

## Rust Core

```bash
cd rust && cargo test
```

All Rust modules enforce `#![forbid(unsafe_code)]` with zero external crate dependencies.

## Development & Verification

```bash
PYTHONPATH=src pytest -W error
ruff check .
mypy --strict src
```
