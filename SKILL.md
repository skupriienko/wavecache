---
name: thermo-wavelet-chronos-cache
description: OSS Apache-2.0 Thermodynamic Boltzmann Cache, Chronos Hazard-Decay TTL Memoizer, Haar Wavelet Telemetry Compressor, and SNR Prompt Filter with Pure Safe Rust core.
---

# thermo-wavelet-chronos-cache

Optimize agent context budgets, memoize CLI outputs with proactive hazard-decay refresh, compress numeric telemetry via Haar wavelets, and filter noisy prompts/logs by Signal-to-Noise Ratio with zero runtime dependencies.

## CLI Usage

```bash
# Boltzmann free-energy cache eviction
thermo-wavelet-chronos-cache thermo-evict --capacity 1024 --temperature 1.0 --input entries.json

# Chronos TTL hazard-decay probe
thermo-wavelet-chronos-cache chronos-probe --ttl 120 --age 90 --shape 1.5

# Haar DWT telemetry compression & reconstruction
thermo-wavelet-chronos-cache wave-compress --levels 2 --threshold 0.15 --input series.json

# SNR task/prompt noise filter
thermo-wavelet-chronos-cache snr-filter --min-snr 0.3 --query "eviction policy" --input prompt.txt

# Start MCP stdio JSON-RPC 2.0 server (protocol 2026-07-28)
thermo-wavelet-chronos-cache-mcp
```

## Consolidated Capabilities

1. `THERMO-188`: Boltzmann free-energy KV/context eviction (`F = cost - T * (utility + entropy)`).
2. `CHRONOS-251`: Proactive CLI-output TTL memoizer with Weibull hazard decay & survival probing.
3. `WAVE-187`: Multi-level 1D Haar DWT/IDWT telemetry & context compressor with thresholding.
4. `SNR-155`: Signal-to-Noise task/prompt filter using entropy, density, and task relevance.

## MCP Tools (`2026-07-28`)

- `thermo_evict_cache`: Compute Boltzmann weights and select kept/evicted entries within budget.
- `chronos_probe_ttl`: Evaluate Weibull survival probability and fresh/refresh/expired status.
- `wave_compress_series`: Compress and reconstruct numeric telemetry with Haar DWT.
- `snr_filter_prompt`: Filter prompt/log lines by Signal-to-Noise Ratio and task relevance.
- `cache_pipeline_audit`: Run end-to-end SNR filtering, wavelet compression, and thermodynamic eviction.
