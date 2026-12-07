"""Unit tests for thermo, chronos, wavelet, and snr modules."""
from __future__ import annotations

import math

from thermo_wavelet_chronos_cache import (
    ChronosCache,
    ThermodynamicCache,
    ThermoEntry,
    chronos_probe,
    snr_filter_text,
    thermo_evict,
    wave_compress,
    wave_decompress,
)


def test_thermo_evict_prefers_high_utility_low_free_energy() -> None:
    entries = [
        ThermoEntry(
            key="hot",
            size_bytes=500,
            access_count=50,
            age_seconds=5.0,
            entropy=0.8,
            priority=1.0,
        ),
        ThermoEntry(
            key="cold",
            size_bytes=600,
            access_count=0,
            age_seconds=500.0,
            entropy=0.1,
            priority=0.0,
        ),
    ]
    res = thermo_evict(entries, capacity_bytes=700, temperature=1.0, decay_rate=0.001)
    assert res.kept_keys == ["hot"]
    assert res.evicted_keys == ["cold"]
    assert res.kept_bytes == 500
    assert res.evicted_bytes == 600


def test_thermodynamic_cache_put_and_get() -> None:
    cache = ThermodynamicCache(capacity_bytes=100, temperature=1.0)
    assert cache.put("a", "val_a", size_bytes=60, now=1.0, priority=2.0) == []
    assert cache.get("a") == "val_a"
    evicted = cache.put("b", "val_b", size_bytes=60, now=2.0, priority=-1.0)
    assert evicted == ["b"]
    assert cache.total_bytes() <= 100
    assert cache.keys() == ["a"]


def test_chronos_probe_fresh_refresh_expired() -> None:
    fresh = chronos_probe(ttl_seconds=100.0, age_seconds=10.0, shape=1.0)
    refresh = chronos_probe(ttl_seconds=100.0, age_seconds=80.0, shape=1.0, refresh_threshold=0.50)
    expired = chronos_probe(ttl_seconds=100.0, age_seconds=105.0, shape=1.0)
    assert fresh.status == "fresh"
    assert refresh.status == "refresh"
    assert expired.status == "expired"
    assert math.isclose(fresh.remaining_ttl_seconds, 90.0, rel_tol=1e-9)


def test_chronos_cache_lifecycle() -> None:
    cache = ChronosCache(refresh_threshold=0.50, expire_threshold=0.10)
    key = cache.make_key("git", ["status"])
    cache.put(key, "clean", now=100.0, ttl_seconds=100.0, shape=1.0)
    val1, status1 = cache.get(key, now=110.0)
    assert val1 == "clean"
    assert status1 == "fresh"
    val2, status2 = cache.get(key, now=180.0)
    assert val2 == "clean"
    assert status2 == "refresh"
    val3, status3 = cache.get(key, now=210.0)
    assert val3 is None
    assert status3 == "expired"
    assert cache.stats()["proactive_refreshes"] == 1


def test_wave_compress_lossless_roundtrip() -> None:
    signal = [1.0, 2.0, 4.0, 8.0, 3.0, 5.0]
    comp = wave_compress(signal, levels=2, threshold=0.0)
    recon = wave_decompress(comp)
    assert len(recon) == len(signal)
    for orig, rec in zip(signal, recon, strict=True):
        assert math.isclose(orig, rec, abs_tol=1e-9)


def test_snr_filter_text_drops_noise() -> None:
    text = "\n".join(
        [
            "---",
            "loading...",
            "ok",
            "Boltzmann cache eviction reduced KV pressure by 42%",
        ]
    )
    res = snr_filter_text(text, query="cache eviction", min_snr=0.35)
    assert res.kept_lines == ["Boltzmann cache eviction reduced KV pressure by 42%"]
    assert len(res.dropped_lines) == 3
    assert res.reduction_ratio > 0.2
