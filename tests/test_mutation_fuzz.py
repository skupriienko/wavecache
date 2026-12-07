"""Mutation, boundary, and deterministic fuzz tests."""
from __future__ import annotations

import random

from thermo_wavelet_chronos_cache import (
    ThermoEntry,
    chronos_probe,
    snr_filter_lines,
    thermo_evict,
    wave_compress,
    wave_decompress,
)


def test_mutation_empty_inputs_are_safe() -> None:
    assert thermo_evict([], capacity_bytes=100).kept_keys == []
    comp = wave_compress([], levels=2, threshold=0.5)
    assert comp.original_len == 0
    assert wave_decompress(comp) == []
    snr = snr_filter_lines([], query="test")
    assert snr.kept_lines == []


def test_mutation_extreme_parameters() -> None:
    entries = [
        ThermoEntry(key="a", size_bytes=100, cost=1e6, priority=-1e3),
        ThermoEntry(key="b", size_bytes=100, cost=1.0, priority=10.0),
    ]
    res = thermo_evict(entries, capacity_bytes=100, temperature=0.0, decay_rate=-5.0)
    assert res.kept_keys == ["b"]

    probe = chronos_probe(ttl_seconds=0.0, age_seconds=-10.0, shape=0.5)
    assert probe.status == "fresh"
    assert probe.hazard_rate == float("inf")


def test_fuzz_wavelet_threshold_compression_ratio() -> None:
    rng = random.Random(12345)
    for _ in range(30):
        n = rng.randint(1, 33)
        sig = [rng.gauss(0.0, 10.0) for _ in range(n)]
        comp = wave_compress(sig, levels=rng.randint(1, 5), threshold=rng.uniform(0.0, 5.0))
        recon = wave_decompress(comp)
        assert len(recon) == n
        assert comp.compression_ratio >= 1.0
        assert 0.0 <= comp.energy_ratio <= 1.0 + 1e-9


def test_fuzz_snr_arbitrary_strings() -> None:
    rng = random.Random(777)
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789 _-.,:;!?\t"
    lines = [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 80)))
        for _ in range(50)
    ]
    res = snr_filter_lines(lines, query="cache telemetry", min_snr=0.4)
    assert len(res.kept_lines) + len(res.dropped_lines) == len(lines)
