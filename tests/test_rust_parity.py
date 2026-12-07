"""Rust core test and Python parity verification."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path

from thermo_wavelet_chronos_cache import (
    chronos_probe,
    snr_score_line,
    wave_compress,
    wave_decompress,
)


def test_rust_cargo_test_and_python_parity() -> None:
    cargo = shutil.which("cargo")
    if cargo is None:
        return

    repo_root = Path(__file__).resolve().parents[1]
    rust_dir = repo_root / "rust"

    test_proc = subprocess.run(
        [cargo, "test"],
        cwd=rust_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    assert test_proc.returncode == 0, test_proc.stderr

    run_proc = subprocess.run(
        [cargo, "run", "--quiet", "--", "self-test"],
        cwd=rust_dir,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_proc.returncode == 0, run_proc.stderr
    rust_out = json.loads(run_proc.stdout.strip())

    py_probe = chronos_probe(60.0, 30.0, 1.0, 0.35, 0.10)
    py_recon = wave_decompress(wave_compress([1.0, 3.0, 5.0, 7.0], levels=2, threshold=0.0))
    py_snr, py_db = snr_score_line("Haar wavelet telemetry compression active", "wavelet")

    assert rust_out["chronos_status"] == py_probe.status
    assert rust_out["wave_len"] == len(py_recon)
    assert math.isclose(rust_out["snr_score"], py_snr, abs_tol=1e-5)
    assert math.isclose(rust_out["snr_db"], py_db, abs_tol=1e-4)
