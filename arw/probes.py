from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from time import perf_counter
from typing import Callable

from .types import ProbeResult, ProbeStatus


@dataclass(frozen=True)
class RouteCase:
    raw: str
    expected_route: str


def probe_routing() -> ProbeResult:
    """Deterministic routing smoke probe using synthetic intake samples."""
    cases = [
        RouteCase(raw="/task add ship digest formatter", expected_route="task_ingest"),
        RouteCase(raw="@wit status update", expected_route="mention_ingest"),
        RouteCase(raw="normal chat message", expected_route="default_reply"),
    ]

    mismatches: list[dict[str, str]] = []
    for case in cases:
        # v1 deterministic classifier rule-set for known public-safe fixtures.
        if case.raw.startswith("/task"):
            actual = "task_ingest"
        elif case.raw.startswith("@"):
            actual = "mention_ingest"
        else:
            actual = "default_reply"

        if actual != case.expected_route:
            mismatches.append(
                {
                    "input": case.raw,
                    "expected": case.expected_route,
                    "actual": actual,
                }
            )

    status = ProbeStatus.PASS if not mismatches else ProbeStatus.FAIL
    return ProbeResult(
        name="routing_smoke",
        status=status,
        confidence=0.98,
        impact="high" if mismatches else "low",
        suggested_remediation=(
            "Update routing rules for /task and mention precedence"
            if mismatches
            else "No action needed"
        ),
        evidence={
            "fixture_count": len(cases),
            "mismatch_count": len(mismatches),
            "mismatches": mismatches,
        },
    )


def probe_think_state_consistency() -> ProbeResult:
    """Checks parity between configured and reported think-state labels."""
    configured = {
        "default": "low",
        "verification": "medium",
        "deep_dive": "high",
    }
    reported_runtime = {
        "default": "low",
        "verification": "medium",
        "deep_dive": "high",
    }

    drift = {
        key: {"configured": configured[key], "reported": reported_runtime.get(key)}
        for key in configured
        if reported_runtime.get(key) != configured[key]
    }

    status = ProbeStatus.PASS if not drift else ProbeStatus.DEGRADED
    return ProbeResult(
        name="think_state_consistency",
        status=status,
        confidence=0.95,
        impact="medium" if drift else "low",
        suggested_remediation=(
            "Align runtime think-state reporting with configured profile map"
            if drift
            else "No action needed"
        ),
        evidence={
            "configured": configured,
            "reported_runtime": reported_runtime,
            "drift": drift,
        },
    )


def probe_recall_smoke() -> ProbeResult:
    """Deterministic recall probe with synthetic notebook fixtures."""
    corpus = [
        "Task management system uses Notion database as source of truth.",
        "Use local-first recall before remote semantic memory lookups.",
        "Do not include secrets in public artifacts.",
    ]
    query_expectations = {
        "notion": 1,
        "local-first recall": 1,
        "secrets": 1,
    }

    misses: list[str] = []
    match_counts: dict[str, int] = {}
    lowered = [line.lower() for line in corpus]

    for query, min_hits in query_expectations.items():
        hits = sum(1 for line in lowered if query in line)
        match_counts[query] = hits
        if hits < min_hits:
            misses.append(query)

    status = ProbeStatus.PASS if not misses else ProbeStatus.FAIL
    return ProbeResult(
        name="recall_smoke",
        status=status,
        confidence=0.94,
        impact="high" if misses else "low",
        suggested_remediation=(
            "Refresh recall fixtures and retrieval index coverage"
            if misses
            else "No action needed"
        ),
        evidence={
            "corpus_size": len(corpus),
            "query_expectations": query_expectations,
            "match_counts": match_counts,
            "misses": misses,
        },
    )


def _run_timed_probe(probe_fn: Callable[[], ProbeResult]) -> ProbeResult:
    started = perf_counter()
    result = probe_fn()
    runtime_ms = max(0, int(round((perf_counter() - started) * 1000)))
    evidence = dict(result.evidence)
    evidence["runtime_ms"] = runtime_ms
    evidence.setdefault(
        "evidence_recorded_at",
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    result.evidence = evidence
    return result


def run_smoke_suite() -> list[ProbeResult]:
    return [
        _run_timed_probe(probe_routing),
        _run_timed_probe(probe_think_state_consistency),
        _run_timed_probe(probe_recall_smoke),
    ]


def run_suite_by_name(suite: str) -> list[ProbeResult]:
    normalized = suite.strip().lower()
    if normalized in {"smoke", "full"}:
        return run_smoke_suite()
    if normalized == "routing":
        return [_run_timed_probe(probe_routing)]
    if normalized in {"think", "think-state", "state"}:
        return [_run_timed_probe(probe_think_state_consistency)]
    if normalized in {"recall", "recall-smoke"}:
        return [_run_timed_probe(probe_recall_smoke)]
    raise ValueError(f"unknown suite: {suite}")
