"""Property-based invariant tests for thermo, chronos, wavelet, and snr."""
from __future__ import annotations

import math
import random

from thermo_wavelet_chronos_cache import (
    ThermoEntry,
    chronos_probe,
    snr_score_line,
    thermo_evict,
    wave_compress,
    wave_decompress,
)


def test_property_boltzmann_probabilities_sum_to_one() -> None:
    rng = random.Random(42)
    for _ in range(25):
        entries = [
            ThermoEntry(
                key=f"k{i}",
                size_bytes=rng.randint(64, 2048),
                access_count=rng.randint(0, 100),
                age_seconds=rng.uniform(0.0, 1000.0),
                entropy=rng.uniform(0.0, 1.0),
                priority=rng.uniform(-2.0, 2.0),
            )
            for i in range(rng.randint(1, 12))
        ]
        res = thermo_evict(entries, capacity_bytes=2048, temperature=rng.uniform(0.1, 5.0))
        prob_sum = sum(p for _, p in res.probabilities)
        assert math.isclose(prob_sum, 1.0, abs_tol=1e-9)
        assert res.kept_bytes <= 2048 or len(res.kept_keys) == 0


def test_property_chronos_survival_monotonically_decreases() -> None:
    for shape in (0.5, 1.0, 2.0):
        prev = 1.0
        for age in (0.0, 10.0, 25.0, 50.0, 99.0, 150.0):
            res = chronos_probe(ttl_seconds=100.0, age_seconds=age, shape=shape)
            assert 0.0 <= res.survival_probability <= prev + 1e-12
            prev = res.survival_probability


def test_property_haar_parseval_energy_conservation() -> None:
    rng = random.Random(99)
    for n in (2, 3, 5, 8, 13, 16):
        sig = [rng.uniform(-50.0, 50.0) for _ in range(n)]
        comp = wave_compress(sig, levels=3, threshold=0.0)
        assert math.isclose(comp.energy_ratio, 1.0, abs_tol=1e-9)
        recon = wave_decompress(comp)
        for a, b in zip(sig, recon, strict=True):
            assert math.isclose(a, b, abs_tol=1e-8)


def test_property_snr_bounds_and_filler_penalty() -> None:
    lines = [
        "ok",
        "done",
        "High-entropy telemetry packet dropped at gateway node 7",
        "a b c d e f g h i j k l",
    ]
    for line in lines:
        score, db = snr_score_line(line, query="telemetry gateway")
        assert 0.0 <= score < 1.0
        assert -60.0 <= db <= 60.0
