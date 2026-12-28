"""Signal-to-Noise Ratio (SNR) task and prompt filter (#155)."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_FILLER_LINES = frozenset(
    {
        "ok",
        "done",
        "loading...",
        "loading",
        "please wait",
        "acknowledging",
        "ready",
        "hello",
        "hi",
        "thanks",
        "thank you",
    }
)


def _tokenize_ascii(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass(frozen=True, slots=True)
class SnrLineScore:
    """SNR evaluation for a single text line or chunk."""

    line: str
    snr_score: float
    snr_db: float
    kept: bool

    def to_dict(self) -> dict[str, object]:
        """Serialize line score to JSON-safe dictionary."""
        return {
            "line": self.line,
            "snr_score": round(self.snr_score, 6),
            "snr_db": round(self.snr_db, 4),
            "kept": self.kept,
        }


@dataclass(frozen=True, slots=True)
class SnrFilterResult:
    """Aggregate SNR filtering report for a prompt or log stream."""

    kept_lines: list[str]
    dropped_lines: list[str]
    scores: list[SnrLineScore]
    mean_snr_db: float
    reduction_ratio: float

    def to_dict(self) -> dict[str, object]:
        """Serialize filter result to JSON-safe dictionary."""
        return {
            "kept_lines": self.kept_lines,
            "dropped_lines": self.dropped_lines,
            "kept_count": len(self.kept_lines),
            "dropped_count": len(self.dropped_lines),
            "mean_snr_db": round(self.mean_snr_db, 4),
            "reduction_ratio": round(self.reduction_ratio, 6),
            "scores": [s.to_dict() for s in self.scores],
        }


def snr_score_line(line: str, query: str = "") -> tuple[float, float]:
    """Compute (snr_score, snr_db) for a single line with optional task query boost."""
    trimmed = line.strip()
    tokens = _tokenize_ascii(trimmed)
    if not tokens:
        return 0.0, -60.0

    non_ws = [ch for ch in trimmed if not ch.isspace()]
    if not non_ws:
        return 0.0, -60.0

    counts = Counter(non_ws)
    total_chars = float(len(non_ws))
    entropy = -sum((c / total_chars) * math.log2(c / total_chars) for c in counts.values())
    norm_entropy = min(entropy / 4.5, 1.0)

    unique_tokens = set(tokens)
    lexical_density = float(len(unique_tokens)) / float(len(tokens))
    len_factor = 1.0 if len(tokens) >= 3 else float(len(tokens)) / 3.0

    base = 0.45 * norm_entropy + 0.35 * lexical_density + 0.20 * len_factor

    query_tokens = set(_tokenize_ascii(query))
    if not query_tokens:
        combined = base
    else:
        overlap = float(len(query_tokens & unique_tokens)) / float(len(query_tokens))
        combined = 0.70 * base + 0.30 * overlap

    filler_mult = 0.15 if trimmed.lower() in _FILLER_LINES else 1.0
    score = min(max(combined * filler_mult, 0.0), 0.9999)
    snr_db = 10.0 * math.log10(score / max(1.0 - score, 1e-6))
    return score, snr_db


def snr_filter_lines(
    lines: list[str],
    query: str = "",
    min_snr: float = 0.35,
) -> SnrFilterResult:
    """Filter lines below min_snr threshold and compute aggregate metrics."""
    scores: list[SnrLineScore] = []
    kept_lines: list[str] = []
    dropped_lines: list[str] = []

    for line in lines:
        snr_score, snr_db = snr_score_line(line, query)
        kept = snr_score >= min_snr
        scores.append(SnrLineScore(line=line, snr_score=snr_score, snr_db=snr_db, kept=kept))
        if kept:
            kept_lines.append(line)
        else:
            dropped_lines.append(line)

    mean_snr_db = sum(s.snr_db for s in scores) / float(len(scores)) if scores else -60.0
    total_chars = sum(len(line) for line in lines)
    kept_chars = sum(len(line) for line in kept_lines)
    reduction_ratio = 1.0 - (float(kept_chars) / float(total_chars)) if total_chars > 0 else 0.0

    return SnrFilterResult(
        kept_lines=kept_lines,
        dropped_lines=dropped_lines,
        scores=scores,
        mean_snr_db=mean_snr_db,
        reduction_ratio=reduction_ratio,
    )


def snr_filter_text(text: str, query: str = "", min_snr: float = 0.35) -> SnrFilterResult:
    """Split multi-line text and filter low-SNR lines."""
    return snr_filter_lines(text.splitlines(), query=query, min_snr=min_snr)
