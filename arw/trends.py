from __future__ import annotations

from typing import Sequence, TypedDict

from .types import ProbeStatus


class ProbeTrend(TypedDict):
    probe_name: str
    flips: int
    window: int
    unstable: bool


def compute_probe_trend(
    *,
    probe_name: str,
    statuses: Sequence[str | ProbeStatus],
    window: int = 10,
    flip_threshold: int = 2,
) -> ProbeTrend:
    """Return deterministic probe trend stats for short-window instability checks."""
    if window <= 0:
        raise ValueError("window must be > 0")
    if flip_threshold < 0:
        raise ValueError("flip_threshold must be >= 0")

    normalized: list[ProbeStatus] = [
        s if isinstance(s, ProbeStatus) else ProbeStatus(str(s)) for s in statuses
    ]
    recent = normalized[-window:]

    flips = 0
    for idx in range(1, len(recent)):
        if recent[idx] != recent[idx - 1]:
            flips += 1

    return {
        "probe_name": probe_name,
        "flips": flips,
        "window": len(recent),
        "unstable": flips > flip_threshold,
    }
