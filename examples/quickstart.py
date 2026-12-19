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
        ),  # noqa: E501
        ThermoEntry(
            key="stale", size_bytes=64, access_count=1, age_seconds=500.0, entropy=0.9, priority=0.0
        ),  # noqa: E501
    ]
    evicted = thermo_evict(entries, capacity_bytes=64)
    assert "hot" in evicted.kept_keys  # noqa: S101

    probe = chronos_probe(ttl_seconds=60.0, age_seconds=45.0)
    assert probe.status in {"fresh", "refresh", "expired"}  # noqa: S101

    cache = ChronosCache()
    cache.put("git-status", "clean", now=0.0, ttl_seconds=30.0)
    val, status = cache.get("git-status", now=5.0)
    assert val == "clean" and status == "fresh"  # noqa: S101

    comp = wave_compress([1.0, 2.0, 3.0, 4.0], levels=1, threshold=0.0)
    restored = wave_decompress(comp)
    assert len(restored) == 4  # noqa: S101

    filtered = snr_filter_text(
        "Error: timeout at line 42\n\n\nDEBUG noise", query="timeout", min_snr=0.2
    )  # noqa: E501
    assert len(filtered.kept_lines) >= 1  # noqa: S101
    print("wavecache quickstart passed:", evicted.kept_keys, probe.status)


if __name__ == "__main__":
    main()
