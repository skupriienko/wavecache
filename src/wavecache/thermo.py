"""Thermodynamic Boltzmann free-energy KV/context eviction policy (#188)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ThermoEntry:
    """Cache entry metadata for Boltzmann free-energy evaluation."""

    key: str
    size_bytes: int
    cost: float | None = None
    access_count: int = 0
    age_seconds: float = 0.0
    entropy: float = 0.5
    priority: float = 0.0

    def effective_cost(self) -> float:
        """Return explicit cost or default size-proportional cost (KiB)."""
        if self.cost is not None:
            return float(self.cost)
        return float(self.size_bytes) / 1024.0


@dataclass(frozen=True, slots=True)
class ThermoEvictionResult:
    """Result of Boltzmann free-energy cache eviction."""

    kept_keys: list[str]
    evicted_keys: list[str]
    kept_bytes: int
    evicted_bytes: int
    free_energies: list[tuple[str, float]]
    probabilities: list[tuple[str, float]]

    def to_dict(self) -> dict[str, object]:
        """Serialize eviction result to JSON-safe dictionary."""
        return {
            "kept_keys": self.kept_keys,
            "evicted_keys": self.evicted_keys,
            "kept_bytes": self.kept_bytes,
            "evicted_bytes": self.evicted_bytes,
            "free_energies": [[k, round(v, 9)] for k, v in self.free_energies],
            "probabilities": [[k, round(v, 9)] for k, v in self.probabilities],
        }


def thermo_evict(
    entries: list[ThermoEntry],
    capacity_bytes: int,
    temperature: float = 1.0,
    decay_rate: float = 0.001,
) -> ThermoEvictionResult:
    """Evict cache entries with highest free energy until within capacity_bytes."""
    if not entries:
        return ThermoEvictionResult(
            kept_keys=[],
            evicted_keys=[],
            kept_bytes=0,
            evicted_bytes=0,
            free_energies=[],
            probabilities=[],
        )

    temp = max(float(temperature), 1e-6)
    decay = max(float(decay_rate), 0.0)
    cap = max(int(capacity_bytes), 0)

    free_energies: list[tuple[str, float]] = []
    log_weights: list[float] = []

    for entry in entries:
        utility = (
            math.log(1.0 + max(entry.access_count, 0))
            - decay * max(entry.age_seconds, 0.0)
            + float(entry.priority)
        )
        free_energy = entry.effective_cost() - temp * (utility + float(entry.entropy))
        free_energies.append((entry.key, free_energy))
        log_weights.append(-free_energy / temp)

    max_lw = max(log_weights)
    exp_weights = [math.exp(lw - max_lw) for lw in log_weights]
    sum_exp = max(sum(exp_weights), 1e-18)

    probabilities = [(e.key, w / sum_exp) for e, w in zip(entries, exp_weights, strict=True)]

    ranked = sorted(
        ((idx, probabilities[idx][1], e.key) for idx, e in enumerate(entries)),
        key=lambda item: (item[1], item[2]),
    )

    total_bytes = sum(max(e.size_bytes, 0) for e in entries)
    evicted_indices: set[int] = set()
    evicted_keys: list[str] = []
    evicted_bytes = 0

    for idx, _prob, _key in ranked:
        if total_bytes <= cap:
            break
        sz = max(entries[idx].size_bytes, 0)
        total_bytes = max(total_bytes - sz, 0)
        evicted_bytes += sz
        evicted_indices.add(idx)
        evicted_keys.append(entries[idx].key)

    kept_keys: list[str] = []
    kept_bytes = 0
    for idx, entry in enumerate(entries):
        if idx not in evicted_indices:
            kept_keys.append(entry.key)
            kept_bytes += max(entry.size_bytes, 0)

    return ThermoEvictionResult(
        kept_keys=kept_keys,
        evicted_keys=evicted_keys,
        kept_bytes=kept_bytes,
        evicted_bytes=evicted_bytes,
        free_energies=free_energies,
        probabilities=probabilities,
    )


@dataclass
class _StoredItem:
    value: object
    size_bytes: int
    access_count: int = 1
    created_at: float = 0.0
    entropy: float = 0.5
    priority: float = 0.0


@dataclass
class ThermodynamicCache:
    """In-memory KV cache governed by Boltzmann free-energy eviction."""

    capacity_bytes: int
    temperature: float = 1.0
    decay_rate: float = 0.001
    _store: dict[str, _StoredItem] = field(default_factory=dict)

    def put(
        self,
        key: str,
        value: object,
        size_bytes: int,
        now: float = 0.0,
        entropy: float = 0.5,
        priority: float = 0.0,
    ) -> list[str]:
        """Insert or update an entry and return any evicted keys."""
        if key in self._store:
            existing = self._store[key]
            existing.value = value
            existing.size_bytes = max(size_bytes, 0)
            existing.access_count += 1
            existing.created_at = now
            existing.entropy = entropy
            existing.priority = priority
        else:
            self._store[key] = _StoredItem(
                value=value,
                size_bytes=max(size_bytes, 0),
                access_count=1,
                created_at=now,
                entropy=entropy,
                priority=priority,
            )

        entries = [
            ThermoEntry(
                key=k,
                size_bytes=item.size_bytes,
                access_count=item.access_count,
                age_seconds=max(now - item.created_at, 0.0),
                entropy=item.entropy,
                priority=item.priority,
            )
            for k, item in self._store.items()
        ]
        res = thermo_evict(
            entries,
            capacity_bytes=self.capacity_bytes,
            temperature=self.temperature,
            decay_rate=self.decay_rate,
        )
        for k in res.evicted_keys:
            self._store.pop(k, None)
        return res.evicted_keys

    def get(self, key: str) -> object | None:
        """Retrieve a cached value and increment its access count."""
        item = self._store.get(key)
        if item is None:
            return None
        item.access_count += 1
        return item.value

    def total_bytes(self) -> int:
        """Return total bytes currently stored."""
        return sum(item.size_bytes for item in self._store.values())

    def keys(self) -> list[str]:
        """Return currently stored keys."""
        return list(self._store.keys())
