"""wavecache: Thermodynamic, Chronos, Haar Wavelet, and SNR toolkit."""
from __future__ import annotations

from .chronos import ChronosCache, ChronosEntry, ChronosProbeResult, chronos_probe
from .engine import parse_thermo_entries, run_pipeline_audit
from .snr import SnrFilterResult, SnrLineScore, snr_filter_lines, snr_filter_text, snr_score_line
from .thermo import ThermodynamicCache, ThermoEntry, ThermoEvictionResult, thermo_evict
from .wavelet import WaveletCompressed, wave_compress, wave_decompress

__all__ = [
    "ChronosCache",
    "ChronosEntry",
    "ChronosProbeResult",
    "SnrFilterResult",
    "SnrLineScore",
    "ThermoEntry",
    "ThermoEvictionResult",
    "ThermodynamicCache",
    "WaveletCompressed",
    "chronos_probe",
    "parse_thermo_entries",
    "run_pipeline_audit",
    "snr_filter_lines",
    "snr_filter_text",
    "snr_score_line",
    "thermo_evict",
    "wave_compress",
    "wave_decompress",
]

__version__ = "0.1.2"
