"""Zero-dependency Stdio JSON-RPC 2.0 MCP Server (protocolVersion 2026-07-28)."""
from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .chronos import chronos_probe
from .engine import parse_thermo_entries, run_pipeline_audit
from .snr import snr_filter_lines
from .thermo import thermo_evict
from .wavelet import wave_compress, wave_decompress

SERVER_NAME = "thermo-wavelet-chronos-cache-mcp"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2026-07-28"
MAX_STDIN_LINE_BYTES = 4_194_304

TOOLS: list[dict[str, Any]] = [
    {
        "name": "thermo_evict_cache",
        "description": (
            "Compute Boltzmann free-energy weights and evict lowest-probability "
            "entries to fit within capacity_bytes."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["entries", "capacity_bytes"],
            "properties": {
                "entries": {"type": "array"},
                "capacity_bytes": {"type": "integer"},
                "temperature": {"type": "number"},
                "decay_rate": {"type": "number"},
            },
        },
    },
    {
        "name": "chronos_probe_ttl",
        "description": (
            "Evaluate Weibull survival probability, hazard rate, and "
            "fresh/refresh/expired status for a TTL-governed CLI output."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["ttl_seconds", "age_seconds"],
            "properties": {
                "ttl_seconds": {"type": "number"},
                "age_seconds": {"type": "number"},
                "shape": {"type": "number"},
                "refresh_threshold": {"type": "number"},
                "expire_threshold": {"type": "number"},
            },
        },
    },
    {
        "name": "wave_compress_series",
        "description": (
            "Compress and optionally reconstruct a 1D numeric telemetry series "
            "using multi-level Haar DWT."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["signal"],
            "properties": {
                "signal": {"type": "array"},
                "levels": {"type": "integer"},
                "threshold": {"type": "number"},
                "reconstruct": {"type": "boolean"},
            },
        },
    },
    {
        "name": "snr_filter_prompt",
        "description": (
            "Filter prompt or log lines by Signal-to-Noise Ratio (SNR) and "
            "optional task relevance query."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["lines"],
            "properties": {
                "lines": {"type": "array"},
                "query": {"type": "string"},
                "min_snr": {"type": "number"},
            },
        },
    },
    {
        "name": "cache_pipeline_audit",
        "description": (
            "Run integrated SNR filtering, Haar wavelet compression, Chronos TTL "
            "probe, and Boltzmann cache eviction over a bundle."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["bundle"],
            "properties": {"bundle": {"type": "object"}},
        },
    },
]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "thermo_evict_cache":
        entries = parse_thermo_entries(list(args["entries"]))
        res = thermo_evict(
            entries,
            capacity_bytes=int(args["capacity_bytes"]),
            temperature=float(args.get("temperature", 1.0)),
            decay_rate=float(args.get("decay_rate", 0.001)),
        )
        return res.to_dict()

    if name == "chronos_probe_ttl":
        probe = chronos_probe(
            ttl_seconds=float(args["ttl_seconds"]),
            age_seconds=float(args["age_seconds"]),
            shape=float(args.get("shape", 1.0)),
            refresh_threshold=float(args.get("refresh_threshold", 0.35)),
            expire_threshold=float(args.get("expire_threshold", 0.10)),
        )
        return probe.to_dict()

    if name == "wave_compress_series":
        signal = [float(x) for x in args["signal"]]
        comp = wave_compress(
            signal,
            levels=int(args.get("levels", 1)),
            threshold=float(args.get("threshold", 0.0)),
        )
        out = comp.to_dict()
        if bool(args.get("reconstruct", False)):
            out["reconstructed"] = [round(x, 9) for x in wave_decompress(comp)]
        return out

    if name == "snr_filter_prompt":
        lines = [str(x) for x in args["lines"]]
        snr_res = snr_filter_lines(
            lines,
            query=str(args.get("query", "")),
            min_snr=float(args.get("min_snr", 0.35)),
        )
        return snr_res.to_dict()

    if name == "cache_pipeline_audit":
        return run_pipeline_audit(dict(args["bundle"]))

    raise ValueError(f"Unknown tool: {name}")


def handle_request(request: dict[str, Any]) -> dict[str, Any] | None:
    """Dispatch a single JSON-RPC 2.0 request and return response or None for notifications."""
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name", ""))
        tool_args = dict(params.get("arguments") or {})
        try:
            payload = _call_tool(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload)}],
                    "isError": False,
                },
            }
        except (KeyError, TypeError, ValueError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Tool error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio(stdin: TextIO | None = None, stdout: TextIO | None = None) -> int:
    """Run blocking stdio JSON-RPC 2.0 loop with 4 MiB line guard."""
    in_stream = stdin if stdin is not None else sys.stdin
    out_stream = stdout if stdout is not None else sys.stdout

    while True:
        raw_line = in_stream.readline(MAX_STDIN_LINE_BYTES + 1)
        if not raw_line:
            break
        if len(raw_line.encode("utf-8")) > MAX_STDIN_LINE_BYTES:
            while raw_line and not raw_line.endswith("\n"):
                raw_line = in_stream.readline(MAX_STDIN_LINE_BYTES)
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Request exceeds 4 MiB line limit"},
            }
            out_stream.write(json.dumps(err_resp) + "\n")
            out_stream.flush()
            continue

        stripped = raw_line.strip()
        if not stripped:
            continue

        try:
            req = json.loads(stripped)
        except json.JSONDecodeError as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            out_stream.write(json.dumps(err_resp) + "\n")
            out_stream.flush()
            continue

        if not isinstance(req, dict):
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid Request: expected JSON object"},
            }
            out_stream.write(json.dumps(err_resp) + "\n")
            out_stream.flush()
            continue

        resp = handle_request(req)
        if resp is not None:
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()

    return 0


def main() -> int:
    """Entrypoint for thermo-wavelet-chronos-cache-mcp."""
    return serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
