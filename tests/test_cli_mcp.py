"""Integration tests for CLI subcommands and MCP 2026-07-28 stdio server."""
from __future__ import annotations

import io
import json
from pathlib import Path

from thermo_wavelet_chronos_cache.cli import main as cli_main
from thermo_wavelet_chronos_cache.mcp_server import (
    MAX_STDIN_LINE_BYTES,
    PROTOCOL_VERSION,
    serve_stdio,
)


def test_cli_all_subcommands(tmp_path: Path, capsys: object) -> None:
    entries_file = tmp_path / "entries.json"
    entries_file.write_text(
        json.dumps(
            [
                {"key": "a", "size_bytes": 400, "access_count": 10},
                {"key": "b", "size_bytes": 400, "access_count": 0},
            ]
        ),
        encoding="utf-8",
    )
    assert cli_main(["thermo-evict", "--capacity", "500", "--input", str(entries_file)]) == 0

    assert cli_main(["chronos-probe", "--ttl", "60", "--age", "10"]) == 0

    sig_file = tmp_path / "sig.json"
    sig_file.write_text(json.dumps([1.0, 2.0, 3.0, 4.0]), encoding="utf-8")
    rc = cli_main(["wave-compress", "--levels", "2", "--reconstruct", "--input", str(sig_file)])
    assert rc == 0

    txt_file = tmp_path / "prompt.txt"
    txt_file.write_text("---\nloading...\nHaar wavelet compression active\n", encoding="utf-8")
    assert cli_main(["snr-filter", "--min-snr", "0.3", "--input", str(txt_file)]) == 0

    bundle_file = tmp_path / "bundle.json"
    bundle_file.write_text(
        json.dumps(
            {
                "lines": ["ok", "Boltzmann cache eviction active"],
                "signal": [1.0, 2.0, 3.0, 4.0],
                "entries": [{"key": "k1", "size_bytes": 128}],
                "capacity_bytes": 256,
            }
        ),
        encoding="utf-8",
    )
    assert cli_main(["pipeline-audit", "--input", str(bundle_file)]) == 0


def test_mcp_protocol_and_tools() -> None:
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "thermo_evict_cache",
                "arguments": {"entries": [{"key": "x", "size_bytes": 10}], "capacity_bytes": 100},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "chronos_probe_ttl",
                "arguments": {"ttl_seconds": 60, "age_seconds": 5},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "wave_compress_series",
                "arguments": {"signal": [1.0, 3.0, 5.0, 7.0], "levels": 2, "reconstruct": True},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {
                "name": "snr_filter_prompt",
                "arguments": {"lines": ["ok", "Weibull hazard decay active"], "min_snr": 0.35},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 8,
            "method": "tools/call",
            "params": {
                "name": "cache_pipeline_audit",
                "arguments": {"bundle": {"lines": ["signal line"], "signal": [1.0, 2.0]}},
            },
        },
        {"jsonrpc": "2.0", "id": 9, "method": "unknown/method"},
    ]
    stdin_buf = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout_buf = io.StringIO()
    assert serve_stdio(stdin=stdin_buf, stdout=stdout_buf) == 0

    responses = [json.loads(line) for line in stdout_buf.getvalue().splitlines() if line.strip()]
    assert len(responses) == 9
    assert responses[0]["result"]["protocolVersion"] == PROTOCOL_VERSION
    assert len(responses[2]["result"]["tools"]) == 5
    for idx in range(3, 8):
        assert responses[idx]["result"]["isError"] is False
    assert responses[8]["error"]["code"] == -32601


def test_mcp_4mib_line_guard() -> None:
    oversized = "x" * (MAX_STDIN_LINE_BYTES + 10) + "\n"
    stdin_buf = io.StringIO(oversized)
    stdout_buf = io.StringIO()
    assert serve_stdio(stdin=stdin_buf, stdout=stdout_buf) == 0
    resp = json.loads(stdout_buf.getvalue().strip())
    assert resp["error"]["code"] == -32600
