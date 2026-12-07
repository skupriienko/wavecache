"""Unified pipeline engine combining Thermo, Chronos, Wavelet, and SNR."""
from __future__ import annotations

from typing import Any

from .chronos import chronos_probe
from .snr import snr_filter_lines
from .thermo import ThermoEntry, thermo_evict
from .wavelet import wave_compress, wave_decompress


def parse_thermo_entries(raw_entries: list[dict[str, Any]]) -> list[ThermoEntry]:
    """Convert JSON-like dicts into validated ThermoEntry instances."""
    entries: list[ThermoEntry] = []
    for item in raw_entries:
        raw_cost = item.get("cost")
        entries.append(
            ThermoEntry(
                key=str(item["key"]),
                size_bytes=int(item.get("size_bytes", 0)),
                cost=float(raw_cost) if raw_cost is not None else None,
                access_count=int(item.get("access_count", 0)),
                age_seconds=float(item.get("age_seconds", 0.0)),
                entropy=float(item.get("entropy", 0.5)),
                priority=float(item.get("priority", 0.0)),
            )
        )
    return entries


def run_pipeline_audit(bundle: dict[str, Any]) -> dict[str, Any]:
    """Run integrated SNR filtering, wavelet compression, Chronos probe, and Thermo eviction."""
    raw_lines = [str(x) for x in bundle.get("lines", [])]
    query = str(bundle.get("query", ""))
    min_snr = float(bundle.get("min_snr", 0.35))
    snr_res = snr_filter_lines(raw_lines, query=query, min_snr=min_snr)

    raw_signal = [float(x) for x in bundle.get("signal", [])]
    levels = int(bundle.get("levels", 1))
    threshold = float(bundle.get("threshold", 0.0))
    wave_comp = wave_compress(raw_signal, levels=levels, threshold=threshold)
    wave_recon = wave_decompress(wave_comp)

    ttl_seconds = float(bundle.get("ttl_seconds", 60.0))
    age_seconds = float(bundle.get("age_seconds", 0.0))
    shape = float(bundle.get("shape", 1.0))
    chronos_res = chronos_probe(
        ttl_seconds=ttl_seconds,
        age_seconds=age_seconds,
        shape=shape,
    )

    raw_entries = list(bundle.get("entries", []))
    capacity_bytes = int(bundle.get("capacity_bytes", 1024))
    temperature = float(bundle.get("temperature", 1.0))
    thermo_entries = parse_thermo_entries(raw_entries)
    thermo_res = thermo_evict(
        thermo_entries,
        capacity_bytes=capacity_bytes,
        temperature=temperature,
    )

    return {
        "snr": snr_res.to_dict(),
        "wavelet": {
            **wave_comp.to_dict(),
            "reconstructed": [round(x, 9) for x in wave_recon],
        },
        "chronos": chronos_res.to_dict(),
        "thermo": thermo_res.to_dict(),
    }
