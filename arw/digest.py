from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .types import ProbeStatus

TEST_INTENT_MAP = {
    "routing_smoke": "Checks message routing precedence for known fixtures (/task, @mention, default) to prevent command misrouting.",
    "think_state_consistency": "Checks configured think-state profile labels against runtime-reported labels to catch silent policy drift.",
    "recall_smoke": "Checks minimum recall hits for core safety/ops concepts (Notion source-of-truth, local-first recall, secret handling).",
}


@dataclass(frozen=True)
class DigestWindow:
    started_at: datetime
    finished_at: datetime


def _parse_iso8601(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _window(hours: int, now: datetime | None = None) -> DigestWindow:
    end = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    start = end - timedelta(hours=hours)
    return DigestWindow(started_at=start, finished_at=end)


def _iter_run_summaries(out_dir: Path) -> list[dict[str, Any]]:
    """Load only probe-run artifacts (skip digest/invalid artifacts safely)."""
    runs: list[dict[str, Any]] = []
    required_fields = {"suite", "counts", "finished_at"}

    for path in sorted(out_dir.glob("arw-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue

        # Skip non-run artifacts (e.g. prior daily digest JSONs)
        if payload.get("kind") == "daily_digest":
            continue

        if not required_fields.issubset(payload.keys()):
            continue

        payload["_artifact_path"] = str(path)
        runs.append(payload)

    return runs


def _status_key(raw: str) -> ProbeStatus:
    return ProbeStatus(raw)


def build_daily_digest(*, out_dir: Path, window_hours: int = 24) -> dict[str, Any]:
    window = _window(hours=window_hours)
    source_runs = _iter_run_summaries(out_dir)

    selected = []
    for run in source_runs:
        finished_at = _parse_iso8601(run["finished_at"])
        if window.started_at <= finished_at <= window.finished_at:
            selected.append(run)

    totals = {status.value: 0 for status in ProbeStatus}
    suite_breakdown: dict[str, dict[str, int]] = {}
    probe_breakdown: dict[str, dict[str, Any]] = {}

    for run in selected:
        suite = run.get("suite", "unknown")
        suite_counts = run.get("counts", {})
        suite_bucket = suite_breakdown.setdefault(
            suite,
            {status.value: 0 for status in ProbeStatus},
        )
        for raw_status in ("pass", "fail", "degraded"):
            count = int(suite_counts.get(raw_status, 0))
            totals[raw_status] += count
            suite_bucket[raw_status] += count

        probe_bucket = probe_breakdown.setdefault(
            suite,
            {
                "run_count": 0,
                "tests": {},
            },
        )
        probe_bucket["run_count"] += 1
        for result in run.get("results", []):
            probe_name = str(result.get("name", "unknown_test"))
            probe_status = str(result.get("status", "unknown"))
            test_bucket = probe_bucket["tests"].setdefault(
                probe_name,
                {
                    "pass": 0,
                    "degraded": 0,
                    "fail": 0,
                    "unknown": 0,
                },
            )
            if probe_status in test_bucket:
                test_bucket[probe_status] += 1
            else:
                test_bucket["unknown"] += 1

    severity = "severe" if totals["fail"] > 0 else ("warning" if totals["degraded"] > 0 else "healthy")

    return {
        "kind": "daily_digest",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "window": {
            "hours": window_hours,
            "started_at": window.started_at.isoformat(timespec="seconds"),
            "finished_at": window.finished_at.isoformat(timespec="seconds"),
        },
        "run_count": len(selected),
        "totals": totals,
        "severity": severity,
        "suite_breakdown": suite_breakdown,
        "probe_breakdown": probe_breakdown,
        "source_artifacts": [run["_artifact_path"] for run in selected],
    }


def render_digest_markdown(digest: dict[str, Any]) -> str:
    totals = digest["totals"]
    lines = [
        "# ARW Daily Digest",
        "",
        f"- Generated: {digest['generated_at']}",
        f"- Window: last {digest['window']['hours']}h",
        f"- Runs: {digest['run_count']}",
        f"- Severity: {digest['severity']}",
        "",
        "## Totals",
        f"- pass: {totals['pass']}",
        f"- degraded: {totals['degraded']}",
        f"- fail: {totals['fail']}",
        "",
        "## Suites",
    ]

    if not digest["suite_breakdown"]:
        lines.append("- no runs in window")
    else:
        for suite, counts in digest["suite_breakdown"].items():
            lines.append(
                f"- {suite}: pass={counts['pass']}, degraded={counts['degraded']}, fail={counts['fail']}"
            )

    lines.extend(["", "## Tests (by suite)"])
    probe_breakdown = digest.get("probe_breakdown", {})
    if not probe_breakdown:
        lines.append("- no test-level details in window")
    else:
        for suite, details in probe_breakdown.items():
            lines.append(f"- {suite} (runs={details.get('run_count', 0)}):")
            tests = details.get("tests", {})
            if not tests:
                lines.append("  - no test results recorded")
                continue
            for test_name in sorted(tests.keys()):
                status_counts = tests[test_name]
                lines.append(
                    "  - "
                    f"{test_name}: pass={status_counts.get('pass', 0)}, "
                    f"degraded={status_counts.get('degraded', 0)}, "
                    f"fail={status_counts.get('fail', 0)}"
                )

    lines.extend(["", "## Test intent (what + why)"])
    if not probe_breakdown:
        lines.append("- no tests observed in window")
    else:
        seen_tests: set[str] = set()
        for details in probe_breakdown.values():
            for test_name in details.get("tests", {}).keys():
                seen_tests.add(test_name)

        for test_name in sorted(seen_tests):
            intent = TEST_INTENT_MAP.get(test_name, "Intent summary not yet defined.")
            lines.append(f"- {test_name}: {intent}")

    return "\n".join(lines) + "\n"


def persist_daily_digest(digest: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    json_path = out_dir / f"arw-digest-{stamp}.json"
    json_path.write_text(json.dumps(digest, indent=2) + "\n", encoding="utf-8")

    md_path = out_dir / f"arw-digest-{stamp}.md"
    md_path.write_text(render_digest_markdown(digest), encoding="utf-8")

    return json_path, md_path
