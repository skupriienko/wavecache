# thermo-wavelet-chronos-cache

[![CI](https://github.com/skupriienko/thermo-wavelet-chronos-cache/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/thermo-wavelet-chronos-cache/actions/workflows/ci.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

Zero-dependency thermodynamic KV eviction, Weibull-decay TTL memoizer, Haar wavelet compressor, and SNR prompt filter with Pure Safe Rust core.

## Why It Exists & Architecture

Long-context agent loops waste tokens and latency on stale CLI outputs, noisy prompts, and naive LRU caches. `thermo-wavelet-chronos-cache` combines Boltzmann free-energy eviction, Weibull hazard TTL decay, Haar discrete wavelet series compression, and Signal-to-Noise Ratio prompt filtering with a Pure Safe Rust core.

### Module Layout

- `thermo.py` — Boltzmann free-energy context/KV eviction policy.
- `chronos.py` — Proactive CLI-output TTL memoizer with Weibull hazard decay.
- `wavelet.py` — Haar discrete wavelet telemetry and context compressor.
- `snr.py` — Signal-to-Noise Ratio task and prompt filter.
- `rust_core/` — Pure Safe Rust worker with pure-Python fallback parity.

## Installation

```bash
pip install "git+https://github.com/skupriienko/thermo-wavelet-chronos-cache.git"
```

Optional Pure Safe Rust worker build (falls back to exact-parity pure Python automatically if not built):

```bash
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

### CLI

```bash
thermo-wavelet-chronos-cache thermo-evict --input entries.json
thermo-wavelet-chronos-cache wave-compress --input series.json
thermo-wavelet-chronos-cache pipeline-audit --input bundle.json
```

Available CLI subcommands: `thermo-evict`, `chronos-probe`, `wave-compress`, `snr-filter`, `pipeline-audit`.

### Python API

```python
from thermo_wavelet_chronos_cache.wavelet import compress_haar
from thermo_wavelet_chronos_cache.snr import filter_snr

print(compress_haar([1.0, 2.0, 3.0, 4.0]))
print(filter_snr("Error: timeout at line 42\n\n\n"))
```

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "thermo-wavelet-chronos-cache": {
      "command": "thermo-wavelet-chronos-cache-mcp",
      "args": []
    }
  }
}
```

Exposed MCP tools: `thermo_evict_cache`, `chronos_probe_ttl`, `wave_compress_series`, `snr_filter_prompt`, `cache_pipeline_audit`.

All MCP tools communicate over newline-delimited JSON-RPC 2.0 on `stdio` with deterministic outputs and zero external network calls.

## Development & Verification

```bash
pytest -q
cargo test --manifest-path rust/Cargo.toml -q
```

See [SECURITY.md](SECURITY.md) for vulnerability reporting.

## License

Licensed under **Apache-2.0**. See [LICENSE](LICENSE) for details.
