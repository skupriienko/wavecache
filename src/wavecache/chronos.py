"""Proactive CLI-output TTL memoizer with Weibull hazard decay (#251)."""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ChronosProbeResult:
    """Hazard-decay probe outcome for a TTL-governed cache entry."""

    status: str
    survival_probability: float
    hazard_rate: float
    remaining_ttl_seconds: float

    def to_dict(self) -> dict[str, object]:
        """Serialize probe outcome to JSON-safe dictionary."""
        hazard_val: float | str = (
            "inf" if math.isinf(self.hazard_rate) else round(self.hazard_rate, 9)
        )
        return {
            "status": self.status,
            "survival_probability": round(self.survival_probability, 9),
            "hazard_rate": hazard_val,
            "remaining_ttl_seconds": round(self.remaining_ttl_seconds, 6),
        }


def chronos_probe(
    ttl_seconds: float,
    age_seconds: float,
    shape: float = 1.0,
    refresh_threshold: float = 0.35,
    expire_threshold: float = 0.10,
) -> ChronosProbeResult:
    """Compute Weibull survival S(t) = exp(-(t/ttl)^k) and fresh/refresh/expired state."""
    ttl = max(float(ttl_seconds), 1e-6)
    age = max(float(age_seconds), 0.0)
    k = max(float(shape), 1e-6)
    lam = 1.0 / ttl
    u = lam * age

    survival = math.exp(-(u**k))
    if age == 0.0 and k < 1.0:
        hazard = math.inf
    elif abs(k - 1.0) < 1e-12:
        hazard = lam
    else:
        hazard = lam * k * (u ** (k - 1.0))

    if age >= ttl or survival < expire_threshold:
        status = "expired"
    elif survival < refresh_threshold:
        status = "refresh"
    else:
        status = "fresh"

    return ChronosProbeResult(
        status=status,
        survival_probability=survival,
        hazard_rate=hazard,
        remaining_ttl_seconds=max(ttl - age, 0.0),
    )


@dataclass(slots=True)
class ChronosEntry:
    """Memoized CLI output entry with TTL and Weibull shape parameter."""

    command_key: str
    output: str
    created_at: float
    ttl_seconds: float
    shape: float = 1.0
    hits: int = 0


@dataclass
class ChronosCache:
    """Proactive CLI-output TTL memoizer with hazard decay."""

    refresh_threshold: float = 0.35
    expire_threshold: float = 0.10
    _entries: dict[str, ChronosEntry] = field(default_factory=dict)
    _hits: int = 0
    _misses: int = 0
    _proactive_refreshes: int = 0

    @staticmethod
    def make_key(command: str, args: list[str] | None = None) -> str:
        """Create deterministic SHA-256 key for a CLI command and arguments."""
        payload = command if not args else f"{command}\0" + "\0".join(args)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]

    def put(
        self,
        command_key: str,
        output: str,
        now: float,
        ttl_seconds: float,
        shape: float = 1.0,
    ) -> None:
        """Store or refresh a memoized CLI output."""
        self._entries[command_key] = ChronosEntry(
            command_key=command_key,
            output=output,
            created_at=float(now),
            ttl_seconds=max(float(ttl_seconds), 1e-6),
            shape=max(float(shape), 1e-6),
        )

    def get(self, command_key: str, now: float) -> tuple[str | None, str]:
        """Fetch memoized output and return (output_or_none, status)."""
        entry = self._entries.get(command_key)
        if entry is None:
            self._misses += 1
            return None, "miss"

        age = max(float(now) - entry.created_at, 0.0)
        probe = chronos_probe(
            ttl_seconds=entry.ttl_seconds,
            age_seconds=age,
            shape=entry.shape,
            refresh_threshold=self.refresh_threshold,
            expire_threshold=self.expire_threshold,
        )
        if probe.status == "expired":
            self._entries.pop(command_key, None)
            self._misses += 1
            return None, "expired"

        entry.hits += 1
        self._hits += 1
        if probe.status == "refresh":
            self._proactive_refreshes += 1
        return entry.output, probe.status

    def evict_expired(self, now: float) -> list[str]:
        """Remove all expired entries and return their keys."""
        removed: list[str] = []
        for key in list(self._entries):
            entry = self._entries[key]
            age = max(float(now) - entry.created_at, 0.0)
            probe = chronos_probe(
                ttl_seconds=entry.ttl_seconds,
                age_seconds=age,
                shape=entry.shape,
                refresh_threshold=self.refresh_threshold,
                expire_threshold=self.expire_threshold,
            )
            if probe.status == "expired":
                self._entries.pop(key, None)
                removed.append(key)
        return removed

    def stats(self) -> dict[str, int]:
        """Return cache hit/miss/proactive-refresh counters."""
        return {
            "entries": len(self._entries),
            "hits": self._hits,
            "misses": self._misses,
            "proactive_refreshes": self._proactive_refreshes,
        }
