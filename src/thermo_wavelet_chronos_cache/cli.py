"""CLI entrypoint for thermo-wavelet-chronos-cache."""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .chronos import chronos_probe
from .engine import parse_thermo_entries, run_pipeline_audit
from .snr import snr_filter_text
from .thermo import thermo_evict
from .wavelet import wave_compress, wave_decompress


def _read_json_input(path: str) -> Any:
    text = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8")
    return json.loads(text)


def _read_text_input(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    """Build argument parser for CLI subcommands."""
    parser = argparse.ArgumentParser(
        prog="thermo-wavelet-chronos-cache",
        description=(
            "Thermodynamic Boltzmann Cache, Chronos Hazard-Decay TTL, "
            "Haar Wavelet Compressor, and SNR Prompt Filter."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_thermo = sub.add_parser("thermo-evict", help="Run Boltzmann free-energy cache eviction.")
    p_thermo.add_argument("--capacity", type=int, required=True, help="Capacity budget in bytes.")
    p_thermo.add_argument("--temperature", type=float, default=1.0, help="Boltzmann temperature.")
    p_thermo.add_argument("--decay-rate", type=float, default=0.001, help="Age decay rate.")
    p_thermo.add_argument("--input", required=True, help="JSON file of entries or '-' for stdin.")

    p_chronos = sub.add_parser("chronos-probe", help="Probe Weibull TTL survival and hazard rate.")
    p_chronos.add_argument("--ttl", type=float, required=True, help="Base TTL in seconds.")
    p_chronos.add_argument("--age", type=float, required=True, help="Entry age in seconds.")
    p_chronos.add_argument("--shape", type=float, default=1.0, help="Weibull shape k.")
    p_chronos.add_argument("--refresh-threshold", type=float, default=0.35)
    p_chronos.add_argument("--expire-threshold", type=float, default=0.10)

    p_wave = sub.add_parser("wave-compress", help="Compress numeric series using Haar DWT.")
    p_wave.add_argument("--levels", type=int, default=1, help="Decomposition levels.")
    p_wave.add_argument("--threshold", type=float, default=0.0, help="Hard detail threshold.")
    p_wave.add_argument("--reconstruct", action="store_true", help="Include IDWT reconstruction.")
    p_wave.add_argument("--input", required=True, help="JSON array of numbers or '-' for stdin.")

    p_snr = sub.add_parser("snr-filter", help="Filter prompt or log lines by SNR.")
    p_snr.add_argument("--min-snr", type=float, default=0.35, help="Minimum SNR score [0, 1].")
    p_snr.add_argument("--query", default="", help="Optional task relevance query.")
    p_snr.add_argument("--input", required=True, help="Text file path or '-' for stdin.")

    p_audit = sub.add_parser("pipeline-audit", help="Run full integrated pipeline audit.")
    p_audit.add_argument("--input", required=True, help="JSON bundle path or '-' for stdin.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning exit status code."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "thermo-evict":
        raw = _read_json_input(args.input)
        entries = parse_thermo_entries(list(raw))
        res = thermo_evict(
            entries,
            capacity_bytes=args.capacity,
            temperature=args.temperature,
            decay_rate=args.decay_rate,
        )
        print(json.dumps(res.to_dict(), indent=2))
        return 0

    if args.command == "chronos-probe":
        probe = chronos_probe(
            ttl_seconds=args.ttl,
            age_seconds=args.age,
            shape=args.shape,
            refresh_threshold=args.refresh_threshold,
            expire_threshold=args.expire_threshold,
        )
        print(json.dumps(probe.to_dict(), indent=2))
        return 0

    if args.command == "wave-compress":
        raw_sig = [float(x) for x in _read_json_input(args.input)]
        comp = wave_compress(raw_sig, levels=args.levels, threshold=args.threshold)
        out = comp.to_dict()
        if args.reconstruct:
            out["reconstructed"] = [round(x, 9) for x in wave_decompress(comp)]
        print(json.dumps(out, indent=2))
        return 0

    if args.command == "snr-filter":
        text = _read_text_input(args.input)
        snr_res = snr_filter_text(text, query=args.query, min_snr=args.min_snr)
        print(json.dumps(snr_res.to_dict(), indent=2))
        return 0

    if args.command == "pipeline-audit":
        bundle = dict(_read_json_input(args.input))
        print(json.dumps(run_pipeline_audit(bundle), indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
