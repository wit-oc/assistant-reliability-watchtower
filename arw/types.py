from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class ProbeStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    DEGRADED = "degraded"


@dataclass
class ProbeResult:
    name: str
    status: ProbeStatus
    confidence: float
    impact: str
    suggested_remediation: str
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        out = asdict(self)
        out["status"] = self.status.value
        return out


@dataclass
class RunSummary:
    suite: str
    started_at: str
    finished_at: str
    results: list[ProbeResult]

    def to_dict(self) -> dict[str, Any]:
        return {
            "suite": self.suite,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "results": [r.to_dict() for r in self.results],
            "counts": {
                "pass": sum(1 for r in self.results if r.status is ProbeStatus.PASS),
                "fail": sum(1 for r in self.results if r.status is ProbeStatus.FAIL),
                "degraded": sum(1 for r in self.results if r.status is ProbeStatus.DEGRADED),
            },
        }
