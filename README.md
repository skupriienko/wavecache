# wavecache

> Long-running LLM agent loops burn context tokens and wall-clock time on stale CLI outputs, verbose logs, and naive LRU caches that evict high-value context blindly. `wavecache` replaces guesswork with Boltzmann free-energy eviction, Weibull hazard-decay TTL memoization, Haar discrete wavelet compression, and Signal-to-Noise Ratio prompt filtering backed by a Pure Safe Rust core.


![Version](https://img.shields.io/badge/version-0.1.1-blue.svg) [![CI](https://github.com/skupriienko/wavecache/actions/workflows/ci.yml/badge.svg)](https://github.com/skupriienko/wavecache/actions/workflows/ci.yml) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg) ![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg) ![Rust Core](https://img.shields.io/badge/rust-pure%20safe%20core-orange.svg)

## The Problem
Long-running LLM agent loops burn context tokens and wall-clock time on stale CLI outputs, verbose logs, and naive LRU caches that evict high-value context blindly. `wavecache` replaces guesswork with Boltzmann free-energy eviction, Weibull hazard-decay TTL memoization, Haar discrete wavelet compression, and Signal-to-Noise Ratio prompt filtering backed by a Pure Safe Rust core.

## Installation

```bash
pip install -e . --no-build-isolation --no-deps
```

Optional Pure Safe Rust core build (falls back to exact-parity pure Python automatically):

```bash
cargo build --manifest-path rust/Cargo.toml --release
```

## Quickstart

Overview of this section for `wavecache`.

### Python API (`examples/quickstart.py`)

```python
"""Quickstart example for wavecache."""

from wavecache import (
    ChronosCache,
    ThermoEntry,
    chronos_probe,
    snr_filter_text,
    thermo_evict,
    wave_compress,
    wave_decompress,
)


def main() -> None:
    entries = [
        ThermoEntry(
            key="hot", size_bytes=64, access_count=12, age_seconds=5.0, entropy=0.2, priority=1.0
        ),
        ThermoEntry(
            key="stale", size_bytes=64, access_count=1, age_seconds=500.0, entropy=0.9, priority=0.0
        ),
    ]
    evicted = thermo_evict(entries, capacity_bytes=64)
    assert "hot" in evicted.kept_keys

    probe = chronos_probe(ttl_seconds=60.0, age_seconds=45.0)
    assert probe.status in {"fresh", "refresh", "expired"}

    cache = ChronosCache()
    cache.put("git-status", "clean", now=0.0, ttl_seconds=30.0)
    val, status = cache.get("git-status", now=5.0)
    assert val == "clean" and status == "fresh"

    comp = wave_compress([1.0, 2.0, 3.0, 4.0], levels=1, threshold=0.0)
    restored = wave_decompress(comp)
    assert len(restored) == 4

    filtered = snr_filter_text(
        "Error: timeout at line 42\n\n\nDEBUG noise", query="timeout", min_snr=0.2
    )
    assert len(filtered.kept_lines) >= 1
    print("wavecache quickstart passed:", evicted.kept_keys, probe.status)


if __name__ == "__main__":
    main()
```

Run the verified example:

```bash
python examples/quickstart.py
```

### CLI

```bash
wavecache --help
```

Available subcommands: `thermo-evict`, `chronos-probe`, `wave-compress`, `snr-filter`, `pipeline-audit`

### MCP Server (Stdio JSON-RPC 2.0)

```json
{
  "mcpServers": {
    "wavecache": {
      "command": "wavecache-mcp",
      "args": []
    }
  }
}
```

## Technical Architecture & Specialist Reference

Full technical specification: [docs/spec.md](docs/spec.md)

- `thermo.py` — Boltzmann free-energy cache eviction (`thermo_evict`, `ThermodynamicCache`, `ThermoEntry`).
- `chronos.py` — Weibull hazard-decay TTL memoizer (`chronos_probe`, `ChronosCache`, `ChronosEntry`).
- `wavelet.py` — Haar discrete wavelet series compressor/decompressor (`wave_compress`, `wave_decompress`).
- `snr.py` — Signal-to-Noise Ratio prompt and log line filter (`snr_filter_text`, `snr_filter_lines`, `snr_score_line`).
- `engine.py` / `rust/` — Pure Safe Rust worker bridge with exact-parity Python fallback.

### Verification

```bash
pytest -q
cargo test --manifest-path rust/Cargo.toml -q
```

## Competitive Comparison Matrix

| Capability | `wavecache` (`v0.1.1`) | `vLLM` (APC) | `SGLang` (Radix) | `GPTCache` | `Letta` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Caching layer | **Pre-prompt CPU** | GPU KV tensors | GPU KV radix tree | Semantic response | Tiered agent RAM |
| Boltzmann eviction | **Yes** (`thermo_evict`) | LRU / refcount | LRU radix evict | LRU / FIFO | Agent tool calls |
| Weibull TTL probe | **Yes** (`ChronosCache`) | No | No | Static TTL | No |
| Runtime deps | **0 (Python + Safe Rust)** | CUDA / PyTorch | CUDA / PyTorch | Vector DB | Full runtime |
| Works w/ closed APIs | **Yes** | No (self-host) | No (self-host) | **Yes** | **Yes** |

## When NOT to Use

Do not use `wavecache` as a distributed multi-node cache (like Redis) or for exact lossless binary compression of arbitrary blobs.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

## License

Licensed under **Apache-2.0**. See [LICENSE](LICENSE) for details.
