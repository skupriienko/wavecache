"""Haar discrete wavelet telemetry and context compressor (#187)."""
from __future__ import annotations

import math
from dataclasses import dataclass

_INV_SQRT2 = 1.0 / math.sqrt(2.0)


def _next_power_of_two(n: int) -> int:
    if n <= 1:
        return 1
    return 1 << (n - 1).bit_length()


@dataclass(frozen=True, slots=True)
class WaveletCompressed:
    """Sparse 1D Haar DWT representation."""

    original_len: int
    padded_len: int
    levels: int
    approx: list[float]
    nonzero_details: list[tuple[int, float]]
    compression_ratio: float
    energy_ratio: float

    def to_dict(self) -> dict[str, object]:
        """Serialize compressed wavelet representation to JSON-safe dictionary."""
        return {
            "original_len": self.original_len,
            "padded_len": self.padded_len,
            "levels": self.levels,
            "approx": [round(x, 9) for x in self.approx],
            "nonzero_details": [[idx, round(val, 9)] for idx, val in self.nonzero_details],
            "compression_ratio": round(self.compression_ratio, 6),
            "energy_ratio": round(self.energy_ratio, 9),
        }


def wave_compress(
    signal: list[float],
    levels: int = 1,
    threshold: float = 0.0,
) -> WaveletCompressed:
    """Compress a 1D numeric series using multi-level Haar DWT with hard thresholding."""
    if not signal:
        return WaveletCompressed(
            original_len=0,
            padded_len=0,
            levels=0,
            approx=[],
            nonzero_details=[],
            compression_ratio=1.0,
            energy_ratio=1.0,
        )

    orig_len = len(signal)
    padded_len = max(_next_power_of_two(orig_len), 2)
    max_levels = (padded_len & -padded_len).bit_length() - 1
    eff_levels = max(1, min(int(levels), max_levels))

    buf = [float(x) for x in signal]
    last_val = buf[-1]
    while len(buf) < padded_len:
        buf.append(last_val)

    energy_original = sum(x * x for x in buf)

    level_details: list[list[float]] = []
    cur_len = padded_len

    for _ in range(eff_levels):
        half = cur_len // 2
        approx: list[float] = []
        detail: list[float] = []
        for i in range(half):
            a = buf[2 * i]
            b = buf[2 * i + 1]
            approx.append((a + b) * _INV_SQRT2)
            detail.append((a - b) * _INV_SQRT2)
        buf[:half] = approx
        level_details.append(detail)
        cur_len = half

    approx_final = buf[:cur_len]
    flat_details: list[float] = []
    for detail in reversed(level_details):
        flat_details.extend(detail)

    thr = max(float(threshold), 0.0)
    nonzero_details = [
        (idx, val) for idx, val in enumerate(flat_details) if abs(val) >= thr and val != 0.0
    ]

    retained = len(approx_final) + len(nonzero_details)
    compression_ratio = float(padded_len) / float(max(retained, 1))
    energy_retained = sum(x * x for x in approx_final) + sum(d * d for _, d in nonzero_details)
    energy_ratio = energy_retained / energy_original if energy_original > 0.0 else 1.0

    return WaveletCompressed(
        original_len=orig_len,
        padded_len=padded_len,
        levels=eff_levels,
        approx=approx_final,
        nonzero_details=nonzero_details,
        compression_ratio=compression_ratio,
        energy_ratio=energy_ratio,
    )


def wave_decompress(comp: WaveletCompressed) -> list[float]:
    """Reconstruct a 1D signal from its sparse Haar DWT representation."""
    if comp.original_len == 0 or comp.padded_len == 0:
        return []

    approx_len = len(comp.approx)
    detail_len = max(comp.padded_len - approx_len, 0)
    flat_details = [0.0] * detail_len
    for idx, val in comp.nonzero_details:
        if 0 <= idx < detail_len:
            flat_details[idx] = val

    buf = list(comp.approx)
    detail_offset = 0
    cur_len = approx_len

    for _ in range(comp.levels):
        next_buf: list[float] = []
        detail = flat_details[detail_offset : detail_offset + cur_len]
        for i in range(cur_len):
            a = buf[i]
            d = detail[i]
            next_buf.append((a + d) * _INV_SQRT2)
            next_buf.append((a - d) * _INV_SQRT2)
        buf = next_buf
        detail_offset += cur_len
        cur_len *= 2

    return buf[: comp.original_len]
