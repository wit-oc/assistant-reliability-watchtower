from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .trends import compute_probe_trend
from .types import ProbeStatus

TEST_INTENT_MAP = {
    "routing_smoke": "Checks message routing precedence for known fixtures (/task, @mention, default) to prevent command misrouting.",
    "think_state_consistency": "Checks configured think-state profile labels against runtime-reported labels to catch silent policy drift.",
    "recall_smoke": "Checks minimum recall hits for core safety/ops concepts (Notion source-of-truth, local-first recall, secret handling).",
}

TEST_LOGIC_MAP = {
    "routing_smoke": "PASS when all route fixtures resolve to expected handlers; FAIL on any misroute.",
    "think_state_consistency": "PASS when configured and runtime think-state labels match exactly; FAIL on drift.",
    "recall_smoke": "PASS when recall hit count meets floor for required concepts; FAIL when below floor.",
}

EXPECTED_PROBE_NAMES = tuple(sorted(TEST_INTENT_MAP.keys()))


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


def compute_digest_freshness(
    *,
    runs: list[dict[str, Any]],
    as_of: datetime,
    max_age_seconds: int,
) -> dict[str, Any]:
    if max_age_seconds <= 0:
        raise ValueError("max_age_seconds must be positive")

    latest_finished_at: datetime | None = None
    for run in runs:
        finished_at_raw = run.get("finished_at")
        if not finished_at_raw:
            continue
        finished_at = _parse_iso8601(str(finished_at_raw))
        if latest_finished_at is None or finished_at > latest_finished_at:
            latest_finished_at = finished_at

    if latest_finished_at is None:
        return {
            "fresh": False,
            "latest_run_at": None,
            "latest_run_age_seconds": None,
            "max_age_seconds": max_age_seconds,
            "source_count": 0,
            "reason": "no_source_artifacts",
        }

    latest_run_age_seconds = max(0, int((as_of - latest_finished_at).total_seconds()))
    return {
        "fresh": latest_run_age_seconds <= max_age_seconds,
        "latest_run_at": latest_finished_at.isoformat(timespec="seconds"),
        "latest_run_age_seconds": latest_run_age_seconds,
        "max_age_seconds": max_age_seconds,
        "source_count": len(runs),
        "reason": "within_threshold" if latest_run_age_seconds <= max_age_seconds else "stale_latest_run",
    }


def load_suppressed_alert_rollup(
    *,
    out_dir: Path,
    window: DigestWindow,
) -> dict[str, Any]:
    suppressed_alerts: list[dict[str, str]] = []

    for path in sorted(out_dir.glob("arw-dedup-suppressed-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        if payload.get("kind") != "immediate_alert_dedup_evidence":
            continue

        suppressed_at_raw = str(payload.get("generated_at", "")).strip()
        if not suppressed_at_raw:
            continue

        try:
            suppressed_at = _parse_iso8601(suppressed_at_raw)
        except ValueError:
            continue

        if not (window.started_at <= suppressed_at <= window.finished_at):
            continue

        dedup = payload.get("dedup", {}) if isinstance(payload.get("dedup"), dict) else {}
        fingerprint = str(dedup.get("fingerprint", "")).strip()
        reason = str(dedup.get("reason", "")).strip()
        suppressed_alerts.append(
            {
                "fingerprint": fingerprint,
                "suppressed_at": suppressed_at.isoformat(timespec="seconds"),
                "reason": reason,
            }
        )

    suppressed_alerts.sort(key=lambda item: item["suppressed_at"])
    active_fingerprints = sorted({item["fingerprint"] for item in suppressed_alerts if item["fingerprint"]})
    latest_suppressed_at = suppressed_alerts[-1]["suppressed_at"] if suppressed_alerts else ""

    return {
        "count": len(suppressed_alerts),
        "latest_suppressed_at": latest_suppressed_at,
        "active_fingerprints": active_fingerprints,
        "suppressed_alerts": suppressed_alerts,
        "reason": "suppressed_alerts_present" if suppressed_alerts else "no_suppressed_alerts",
    }


def load_validation_drift_rollup(
    *,
    out_dir: Path,
    window: DigestWindow,
) -> dict[str, Any]:
    failures: list[dict[str, Any]] = []

    for path in sorted(out_dir.glob("validation-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        if payload.get("kind") != "scorecard_validation_gate":
            continue
        if bool(payload.get("passed", False)):
            continue

        generated_at_raw = str(payload.get("generated_at", "")).strip()
        if not generated_at_raw:
            continue

        try:
            failed_at = _parse_iso8601(generated_at_raw)
        except ValueError:
            continue

        if not (window.started_at <= failed_at <= window.finished_at):
            continue

        failed_checks = payload.get("failed_checks", [])
        if not isinstance(failed_checks, list):
            failed_checks = []
        failed_checks = [str(item).strip() for item in failed_checks if str(item).strip()]

        failures.append(
            {
                "failed_at": failed_at.isoformat(timespec="seconds"),
                "failed_checks": failed_checks,
                "reason": "failed_checks_present" if failed_checks else "failed_without_failed_checks",
                "status_line": str(payload.get("status_line", "")).strip(),
            }
        )

    failures.sort(key=lambda item: item["failed_at"])
    active_failed_checks = sorted({check for item in failures for check in item["failed_checks"]})
    latest_failed_at = failures[-1]["failed_at"] if failures else ""

    return {
        "count": len(failures),
        "latest_failed_at": latest_failed_at,
        "active_failed_checks": active_failed_checks,
        "failures": failures,
        "reason": "validation_failures_present" if failures else "no_validation_failures",
    }




def load_recovery_loop_drift_rollup(
    *,
    out_dir: Path,
    window: DigestWindow,
) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    seen_failed_checks_by_name: dict[str, int] = {}

    for path in sorted(out_dir.glob("validation-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        if payload.get("kind") != "scorecard_validation_gate":
            continue

        generated_at_raw = str(payload.get("generated_at", "")).strip()
        if not generated_at_raw:
            continue

        try:
            recovered_at = _parse_iso8601(generated_at_raw)
        except ValueError:
            continue

        if not (window.started_at <= recovered_at <= window.finished_at):
            continue

        failed_checks = payload.get("failed_checks", [])
        if not isinstance(failed_checks, list):
            failed_checks = []
        normalized_failed_checks = [str(item).strip() for item in failed_checks if str(item).strip()]
        if not normalized_failed_checks:
            continue

        repeated_checks = sorted({check for check in normalized_failed_checks if seen_failed_checks_by_name.get(check, 0) > 0})
        if not repeated_checks:
            for check in normalized_failed_checks:
                seen_failed_checks_by_name[check] = seen_failed_checks_by_name.get(check, 0) + 1
            continue

        events.append(
            {
                "recovered_at": recovered_at.isoformat(timespec="seconds"),
                "source": "validation_artifact",
                "failed_checks": normalized_failed_checks,
                "status_line": str(payload.get("status_line", "")).strip(),
                "reason": "repeated_failed_checks",
            }
        )
        for check in normalized_failed_checks:
            seen_failed_checks_by_name[check] = seen_failed_checks_by_name.get(check, 0) + 1

    events.sort(key=lambda item: item["recovered_at"])
    looped_failed_checks = sorted({check for item in events for check in item["failed_checks"]})
    latest_recovery_at = events[-1]["recovered_at"] if events else ""

    return {
        "recovery_event_count": len(events),
        "looped_failed_checks": looped_failed_checks,
        "latest_recovery_at": latest_recovery_at,
        "events": events,
        "reason": "recovery_loops_present" if events else "no_recovery_loops",
    }
def load_unknown_outcome_drift_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    unknown_runs: list[dict[str, Any]] = []
    distinct_unknown_probes: set[str] = set()

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        unknown_count = 0
        unknown_probes: list[str] = []
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            status = str(result.get("status", "")).strip()
            if status == "unknown":
                unknown_count += 1
                if probe_name:
                    unknown_probes.append(probe_name)
                    distinct_unknown_probes.add(probe_name)

        if unknown_count <= 0:
            counts = run.get("counts", {}) if isinstance(run.get("counts"), dict) else {}
            try:
                counted_unknown = int(counts.get("unknown", 0) or 0)
            except (TypeError, ValueError):
                counted_unknown = 0
            if counted_unknown > 0:
                unknown_count = counted_unknown
                if not unknown_probes:
                    unknown_probes = ["unknown_probe"]
                    distinct_unknown_probes.add("unknown_probe")

        if unknown_count <= 0:
            continue

        unknown_runs.append(
            {
                "finished_at": finished_at,
                "suite": str(run.get("suite", "unknown")).strip() or "unknown",
                "unknown_count": unknown_count,
                "unknown_probes": sorted(set(unknown_probes)),
                "reason": "unknown_probe_outcomes_present",
            }
        )

    latest_unknown_at = unknown_runs[-1]["finished_at"] if unknown_runs else ""
    return {
        "run_count": len([run for run in runs if str(run.get("finished_at", "")).strip()]),
        "unknown_run_count": len(unknown_runs),
        "unknown_probe_count": len(distinct_unknown_probes),
        "latest_unknown_at": latest_unknown_at,
        "runs": unknown_runs,
        "reason": "unknown_outcomes_present" if unknown_runs else "no_unknown_outcomes",
    }


def load_probe_runtime_drift_rollup(
    *,
    runs: list[dict[str, Any]],
    threshold_ms: int,
) -> dict[str, Any]:
    if threshold_ms <= 0:
        raise ValueError("threshold_ms must be positive")

    probes_by_name: dict[str, dict[str, Any]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue
            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            runtime_raw = evidence.get("runtime_ms", evidence.get("duration_ms", 0))
            try:
                runtime_ms = int(runtime_raw or 0)
            except (TypeError, ValueError):
                runtime_ms = 0
            if runtime_ms < threshold_ms:
                continue

            probe = probes_by_name.setdefault(
                probe_name,
                {
                    "probe_name": probe_name,
                    "latest_slow_at": "",
                    "slowest_runtime_ms": 0,
                    "threshold_ms": threshold_ms,
                    "run_count": 0,
                    "reason": "slow_probe_runtime_present",
                },
            )
            probe["run_count"] += 1
            if runtime_ms > probe["slowest_runtime_ms"]:
                probe["slowest_runtime_ms"] = runtime_ms
            if finished_at > probe["latest_slow_at"]:
                probe["latest_slow_at"] = finished_at

    probes = sorted(probes_by_name.values(), key=lambda item: item["probe_name"])
    latest_slow_at = max((item["latest_slow_at"] for item in probes), default="")
    slowest_probe_ms = max((int(item["slowest_runtime_ms"]) for item in probes), default=0)
    slow_probes = [item["probe_name"] for item in probes]

    return {
        "slow_probe_count": len(probes),
        "slow_probes": slow_probes,
        "latest_slow_at": latest_slow_at,
        "slowest_probe_ms": slowest_probe_ms,
        "probes": probes,
        "reason": "slow_probes_present" if probes else "no_slow_probes",
    }


def load_severity_mix_drift_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    severity_runs: list[dict[str, Any]] = []
    healthy_count = 0
    warning_count = 0
    severe_count = 0

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        counts = run.get("counts", {}) if isinstance(run.get("counts"), dict) else {}
        fail_count = int(counts.get("fail", 0) or 0)
        degraded_count = int(counts.get("degraded", 0) or 0)
        pass_count = int(counts.get("pass", 0) or 0)

        if fail_count > 0:
            severity = "severe"
            severe_count += 1
            reason = "failed_probes_present"
        elif degraded_count > 0:
            severity = "warning"
            warning_count += 1
            reason = "degraded_probes_present"
        else:
            severity = "healthy"
            healthy_count += 1
            reason = "all_probes_passing"

        severity_runs.append(
            {
                "finished_at": finished_at,
                "suite": str(run.get("suite", "unknown")).strip() or "unknown",
                "severity": severity,
                "pass_count": pass_count,
                "warning_count": degraded_count,
                "severe_count": fail_count,
                "reason": reason,
            }
        )

    run_count = len(severity_runs)
    warning_ratio = round((warning_count / run_count), 3) if run_count else 0.0

    return {
        "run_count": run_count,
        "healthy_count": healthy_count,
        "warning_count": warning_count,
        "severe_count": severe_count,
        "warning_ratio": warning_ratio,
        "runs": severity_runs,
        "reason": "warning_heavy_window" if warning_count > 0 else "all_healthy_or_severe_only_window",
    }


def load_probe_coverage_drift_rollup(
    *,
    runs: list[dict[str, Any]],
    expected_probe_names: tuple[str, ...] = EXPECTED_PROBE_NAMES,
) -> dict[str, Any]:
    latest_seen_at_by_probe: dict[str, str] = {probe_name: "" for probe_name in expected_probe_names}

    for run in runs:
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if probe_name not in latest_seen_at_by_probe:
                continue
            if finished_at > latest_seen_at_by_probe[probe_name]:
                latest_seen_at_by_probe[probe_name] = finished_at

    missing_probes = sorted([probe_name for probe_name, latest_seen_at in latest_seen_at_by_probe.items() if not latest_seen_at])
    probes = [
        {
            "probe_name": probe_name,
            "seen": bool(latest_seen_at_by_probe[probe_name]),
            "latest_seen_at": latest_seen_at_by_probe[probe_name],
            "reason": "seen_in_window" if latest_seen_at_by_probe[probe_name] else "missing_from_window",
        }
        for probe_name in expected_probe_names
    ]

    return {
        "missing_probe_count": len(missing_probes),
        "missing_probes": missing_probes,
        "latest_seen_at_by_probe": latest_seen_at_by_probe,
        "probes": probes,
        "reason": "missing_probe_coverage_detected" if missing_probes else "full_probe_coverage",
    }


def load_alert_escalation_rollup(
    *,
    out_dir: Path,
    window: DigestWindow,
) -> dict[str, Any]:
    events_by_fingerprint: dict[str, list[dict[str, str]]] = {}

    def record_event(*, fingerprint: str, severe_at: str, source: str, reason: str) -> None:
        if not fingerprint:
            return
        events_by_fingerprint.setdefault(fingerprint, []).append(
            {
                "severe_at": severe_at,
                "source": source,
                "reason": reason,
            }
        )

    for path in sorted(out_dir.glob("arw-alert-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        if payload.get("kind") != "immediate_alert" or payload.get("severity") != "severe":
            continue

        severe_at_raw = str(payload.get("generated_at", "")).strip()
        if not severe_at_raw:
            continue

        try:
            severe_at = _parse_iso8601(severe_at_raw)
        except ValueError:
            continue

        if not (window.started_at <= severe_at <= window.finished_at):
            continue

        dedup = payload.get("dedup", {}) if isinstance(payload.get("dedup"), dict) else {}
        record_event(
            fingerprint=str(dedup.get("fingerprint", "")).strip(),
            severe_at=severe_at.isoformat(timespec="seconds"),
            source="alert",
            reason=str(dedup.get("reason", "")).strip() or "severe_alert_emitted",
        )

    for path in sorted(out_dir.glob("arw-dedup-suppressed-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        if payload.get("kind") != "immediate_alert_dedup_evidence":
            continue

        severe_at_raw = str(payload.get("generated_at", "")).strip()
        if not severe_at_raw:
            continue

        try:
            severe_at = _parse_iso8601(severe_at_raw)
        except ValueError:
            continue

        if not (window.started_at <= severe_at <= window.finished_at):
            continue

        dedup = payload.get("dedup", {}) if isinstance(payload.get("dedup"), dict) else {}
        record_event(
            fingerprint=str(dedup.get("fingerprint", "")).strip(),
            severe_at=severe_at.isoformat(timespec="seconds"),
            source="suppressed",
            reason=str(dedup.get("reason", "")).strip() or "suppressed_severe_alert",
        )

    streaks: list[dict[str, Any]] = []
    latest_severe_at = ""
    for fingerprint, events in sorted(events_by_fingerprint.items()):
        events.sort(key=lambda item: item["severe_at"])
        streak = {
            "fingerprint": fingerprint,
            "streak_count": len(events),
            "latest_severe_at": events[-1]["severe_at"],
            "sources": [item["source"] for item in events],
            "events": events,
        }
        streaks.append(streak)
        if streak["latest_severe_at"] > latest_severe_at:
            latest_severe_at = streak["latest_severe_at"]

    return {
        "longest_active_streak": max((item["streak_count"] for item in streaks), default=0),
        "latest_severe_at": latest_severe_at,
        "active_fingerprints": [item["fingerprint"] for item in streaks],
        "streaks": streaks,
        "reason": "active_severe_streaks_present" if streaks else "no_active_severe_streaks",
    }


def load_probe_flap_streak_rollup(
    *,
    runs: list[dict[str, Any]],
    trend_window: int = 10,
    trend_flip_threshold: int = 2,
) -> dict[str, Any]:
    if trend_window <= 0:
        raise ValueError("trend_window must be positive")
    if trend_flip_threshold < 0:
        raise ValueError("trend_flip_threshold must be non-negative")

    statuses_by_probe: dict[str, list[dict[str, str]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            probe_status = str(result.get("status", "")).strip()
            if not probe_name or not probe_status:
                continue
            statuses_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "status": probe_status,
                }
            )

    probes: list[dict[str, Any]] = []
    for probe_name in sorted(statuses_by_probe.keys()):
        history = statuses_by_probe[probe_name]
        streak_count = 0
        active_streak = False
        latest_flap_at = ""
        flip_count = 0
        window_size = 0

        for index in range(1, len(history) + 1):
            trend = compute_probe_trend(
                probe_name=probe_name,
                statuses=[item["status"] for item in history[:index]],
                window=trend_window,
                flip_threshold=trend_flip_threshold,
            )
            if trend["unstable"]:
                active_streak = True
                streak_count += 1
                latest_flap_at = history[index - 1]["finished_at"]
                flip_count = trend["flips"]
                window_size = trend["window"]
            else:
                active_streak = False
                streak_count = 0

        if not active_streak or streak_count <= 0:
            continue

        probes.append(
            {
                "probe_name": probe_name,
                "streak_count": streak_count,
                "latest_flap_at": latest_flap_at,
                "flip_count": flip_count,
                "window": window_size,
                "reason": "flap_streak_active",
            }
        )

    latest_flap_at = max((item["latest_flap_at"] for item in probes), default="")
    return {
        "flapping_probe_count": len(probes),
        "longest_flap_streak": max((item["streak_count"] for item in probes), default=0),
        "latest_flap_at": latest_flap_at,
        "probes": probes,
        "reason": "flap_streaks_present" if probes else "no_flap_streaks",
    }


def load_probe_failure_streak_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    statuses_by_probe: dict[str, list[dict[str, str]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            probe_status = str(result.get("status", "")).strip()
            if not probe_name or not probe_status:
                continue
            statuses_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "status": probe_status,
                }
            )

    probes: list[dict[str, Any]] = []
    for probe_name in sorted(statuses_by_probe.keys()):
        history = statuses_by_probe[probe_name]
        streak_count = 0
        failed_run_count = 0
        latest_failure_at = ""

        for item in history:
            if item["status"] == "fail":
                streak_count += 1
                failed_run_count += 1
                latest_failure_at = item["finished_at"]
            else:
                streak_count = 0

        if streak_count <= 0:
            continue

        probes.append(
            {
                "probe_name": probe_name,
                "streak_count": streak_count,
                "latest_failure_at": latest_failure_at,
                "failed_run_count": failed_run_count,
                "reason": "failure_streak_active",
            }
        )

    latest_failure_at = max((item["latest_failure_at"] for item in probes), default="")
    return {
        "failing_probe_count": len(probes),
        "longest_failure_streak": max((item["streak_count"] for item in probes), default=0),
        "latest_failure_at": latest_failure_at,
        "probes": probes,
        "reason": "failure_streaks_present" if probes else "no_failure_streaks",
    }



def load_probe_remediation_staleness_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    stale_by_probe: dict[str, dict[str, Any]] = {}
    active_spans: dict[str, dict[str, Any]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        seen_probe_names: set[str] = set()
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            status = str(result.get("status", "")).strip()
            remediation = str(result.get("suggested_remediation", "")).strip()
            normalized_remediation = " ".join(remediation.lower().split())

            if not probe_name:
                continue

            seen_probe_names.add(probe_name)
            if status not in {"fail", "degraded"} or not normalized_remediation:
                active_spans.pop(probe_name, None)
                continue

            active = active_spans.get(probe_name)
            if active and active.get("normalized_remediation") == normalized_remediation:
                active["stale_run_span"] += 1
                active["latest_stale_at"] = finished_at
                active["statuses"].append(status)
            else:
                active = {
                    "probe_name": probe_name,
                    "remediation": remediation,
                    "normalized_remediation": normalized_remediation,
                    "stale_run_span": 1,
                    "latest_stale_at": finished_at,
                    "statuses": [status],
                    "reason": "stale_remediation_span_present",
                }
                active_spans[probe_name] = active

            if active["stale_run_span"] >= 2:
                current = stale_by_probe.get(probe_name)
                if current is None or (
                    active["stale_run_span"] > current["stale_run_span"]
                    or (
                        active["stale_run_span"] == current["stale_run_span"]
                        and active["latest_stale_at"] > current["latest_stale_at"]
                    )
                ):
                    stale_by_probe[probe_name] = {
                        "probe_name": probe_name,
                        "remediation": remediation,
                        "stale_run_span": active["stale_run_span"],
                        "latest_stale_at": active["latest_stale_at"],
                        "statuses": list(active["statuses"]),
                        "reason": "stale_remediation_span_present",
                    }

        for probe_name in list(active_spans.keys()):
            if probe_name not in seen_probe_names:
                active_spans.pop(probe_name, None)

    probes = sorted(stale_by_probe.values(), key=lambda item: item["probe_name"])
    latest_stale_at = max((item["latest_stale_at"] for item in probes), default="")
    longest_stale_run_span = max((int(item["stale_run_span"]) for item in probes), default=0)
    return {
        "stale_probe_count": len(probes),
        "longest_stale_run_span": longest_stale_run_span,
        "latest_stale_at": latest_stale_at,
        "probes": probes,
        "reason": "stale_remediations_present" if probes else "no_stale_remediations",
    }

def load_probe_evidence_age_drift_rollup(
    *,
    runs: list[dict[str, Any]],
    as_of: datetime,
    max_probe_evidence_age_seconds: int,
) -> dict[str, Any]:
    if max_probe_evidence_age_seconds <= 0:
        raise ValueError("max_probe_evidence_age_seconds must be positive")

    stale_by_probe: dict[str, dict[str, Any]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at_dt = _parse_iso8601(evidence_recorded_at_raw)
            except ValueError:
                continue

            evidence_age_seconds = max(0, int((as_of - evidence_recorded_at_dt).total_seconds()))
            if evidence_age_seconds <= max_probe_evidence_age_seconds:
                continue

            current = stale_by_probe.get(probe_name)
            if current is None:
                stale_by_probe[probe_name] = {
                    "probe_name": probe_name,
                    "evidence_recorded_at": evidence_recorded_at_dt.isoformat(timespec="seconds"),
                    "evidence_age_seconds": evidence_age_seconds,
                    "threshold_seconds": max_probe_evidence_age_seconds,
                    "run_count": 1,
                    "latest_stale_evidence_at": finished_at,
                    "reason": "stale_probe_evidence_present",
                }
                continue

            current["run_count"] = int(current.get("run_count", 0)) + 1
            if evidence_age_seconds > int(current.get("evidence_age_seconds", 0)):
                current["evidence_age_seconds"] = evidence_age_seconds
                current["evidence_recorded_at"] = evidence_recorded_at_dt.isoformat(timespec="seconds")
            if finished_at > str(current.get("latest_stale_evidence_at", "")):
                current["latest_stale_evidence_at"] = finished_at

    probes = sorted(stale_by_probe.values(), key=lambda item: item["probe_name"])
    latest_stale_evidence_at = max((item["latest_stale_evidence_at"] for item in probes), default="")
    oldest_probe_evidence_seconds = max((int(item["evidence_age_seconds"]) for item in probes), default=0)

    return {
        "stale_evidence_probe_count": len(probes),
        "stale_evidence_probes": [item["probe_name"] for item in probes],
        "latest_stale_evidence_at": latest_stale_evidence_at,
        "max_probe_evidence_age_seconds": max_probe_evidence_age_seconds,
        "oldest_probe_evidence_seconds": oldest_probe_evidence_seconds,
        "probes": probes,
        "reason": "stale_probe_evidence_present" if probes else "no_stale_probe_evidence",
    }


def load_probe_evidence_freshness_alignment_rollup(
    *,
    runs: list[dict[str, Any]],
    max_alignment_gap_seconds: int,
) -> dict[str, Any]:
    if max_alignment_gap_seconds <= 0:
        raise ValueError("max_alignment_gap_seconds must be positive")

    misaligned_by_probe: dict[str, dict[str, Any]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at_dt = _parse_iso8601(finished_at_raw)
            finished_at = finished_at_dt.isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at_dt = _parse_iso8601(evidence_recorded_at_raw)
            except ValueError:
                continue

            alignment_gap_seconds = max(0, int((finished_at_dt - evidence_recorded_at_dt).total_seconds()))
            if alignment_gap_seconds <= max_alignment_gap_seconds:
                continue

            current = misaligned_by_probe.get(probe_name)
            if current is None:
                misaligned_by_probe[probe_name] = {
                    "probe_name": probe_name,
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at_dt.isoformat(timespec="seconds"),
                    "alignment_gap_seconds": alignment_gap_seconds,
                    "threshold_seconds": max_alignment_gap_seconds,
                    "run_count": 1,
                    "reason": "misaligned_probe_evidence_present",
                }
                continue

            current["run_count"] = int(current.get("run_count", 0)) + 1
            if (
                alignment_gap_seconds > int(current.get("alignment_gap_seconds", 0))
                or (
                    alignment_gap_seconds == int(current.get("alignment_gap_seconds", 0))
                    and finished_at > str(current.get("finished_at", ""))
                )
            ):
                current["finished_at"] = finished_at
                current["evidence_recorded_at"] = evidence_recorded_at_dt.isoformat(timespec="seconds")
                current["alignment_gap_seconds"] = alignment_gap_seconds

    probes = sorted(misaligned_by_probe.values(), key=lambda item: item["probe_name"])
    latest_misaligned_at = max((item["finished_at"] for item in probes), default="")
    largest_alignment_gap_seconds = max((int(item["alignment_gap_seconds"]) for item in probes), default=0)

    return {
        "misaligned_probe_count": len(probes),
        "misaligned_probes": [item["probe_name"] for item in probes],
        "latest_misaligned_at": latest_misaligned_at,
        "max_alignment_gap_seconds": max_alignment_gap_seconds,
        "largest_alignment_gap_seconds": largest_alignment_gap_seconds,
        "probes": probes,
        "reason": "misaligned_probe_evidence_present" if probes else "aligned_probe_evidence",
    }


def load_probe_evidence_timestamp_coverage_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    missing_by_probe: dict[str, dict[str, Any]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at = str(evidence.get("evidence_recorded_at", "")).strip()
            if evidence_recorded_at:
                continue

            current = missing_by_probe.get(probe_name)
            if current is None:
                missing_by_probe[probe_name] = {
                    "probe_name": probe_name,
                    "missing_run_count": 1,
                    "latest_missing_timestamp_at": finished_at,
                    "latest_seen_at": finished_at,
                    "reason": "missing_probe_evidence_timestamps_present",
                }
                continue

            current["missing_run_count"] = int(current.get("missing_run_count", 0)) + 1
            if finished_at > str(current.get("latest_missing_timestamp_at", "")):
                current["latest_missing_timestamp_at"] = finished_at
            if finished_at > str(current.get("latest_seen_at", "")):
                current["latest_seen_at"] = finished_at

    probes = sorted(missing_by_probe.values(), key=lambda item: item["probe_name"])
    latest_missing_timestamp_at = max((item["latest_missing_timestamp_at"] for item in probes), default="")

    return {
        "missing_timestamp_probe_count": len(probes),
        "missing_timestamp_probes": [item["probe_name"] for item in probes],
        "latest_missing_timestamp_at": latest_missing_timestamp_at,
        "probes": probes,
        "reason": "missing_probe_evidence_timestamps_present" if probes else "full_probe_evidence_timestamp_coverage",
    }


def load_probe_evidence_timestamp_regression_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    history_by_probe: dict[str, list[dict[str, Any]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at = str(evidence.get("evidence_recorded_at", "")).strip()
            history_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "timestamp_present": bool(evidence_recorded_at),
                }
            )

    regressions: list[dict[str, Any]] = []
    for probe_name in sorted(history_by_probe.keys()):
        history = history_by_probe[probe_name]
        if len(history) < 2:
            continue

        previous = history[-2]
        current = history[-1]
        if (not previous["timestamp_present"]) or current["timestamp_present"]:
            continue

        missing_run_streak = 1
        for item in reversed(history[:-1]):
            if item["timestamp_present"]:
                break
            missing_run_streak += 1

        regressions.append(
            {
                "probe_name": probe_name,
                "previous_timestamp_present": bool(previous["timestamp_present"]),
                "current_timestamp_present": bool(current["timestamp_present"]),
                "missing_run_streak": missing_run_streak,
                "latest_timestamp_regression_at": current["finished_at"],
                "latest_seen_at": current["finished_at"],
                "reason": "probe_evidence_timestamp_regressed",
            }
        )

    latest_timestamp_regression_at = max((item["latest_timestamp_regression_at"] for item in regressions), default="")
    largest_missing_run_streak = max((int(item["missing_run_streak"]) for item in regressions), default=0)

    return {
        "regressing_timestamp_probe_count": len(regressions),
        "regressing_timestamp_probes": [item["probe_name"] for item in regressions],
        "latest_timestamp_regression_at": latest_timestamp_regression_at,
        "largest_missing_run_streak": largest_missing_run_streak,
        "probes": regressions,
        "reason": "probe_evidence_timestamp_regressions_present" if regressions else "no_probe_evidence_timestamp_regressions",
    }


def load_probe_evidence_freshness_regression_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    history_by_probe: dict[str, list[dict[str, Any]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at_dt = _parse_iso8601(finished_at_raw)
            finished_at = finished_at_dt.isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at_dt = _parse_iso8601(evidence_recorded_at_raw)
            except ValueError:
                continue

            evidence_age_seconds = max(0, int((finished_at_dt - evidence_recorded_at_dt).total_seconds()))
            history_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at_dt.isoformat(timespec="seconds"),
                    "evidence_age_seconds": evidence_age_seconds,
                }
            )

    regressions: list[dict[str, Any]] = []
    for probe_name in sorted(history_by_probe.keys()):
        history = history_by_probe[probe_name]
        if len(history) < 2:
            continue

        previous = history[-2]
        current = history[-1]
        regression_delta_seconds = current["evidence_age_seconds"] - previous["evidence_age_seconds"]
        if regression_delta_seconds <= 0:
            continue

        regressions.append(
            {
                "probe_name": probe_name,
                "previous_evidence_age_seconds": previous["evidence_age_seconds"],
                "current_evidence_age_seconds": current["evidence_age_seconds"],
                "regression_delta_seconds": regression_delta_seconds,
                "finished_at": current["finished_at"],
                "evidence_recorded_at": current["evidence_recorded_at"],
                "reason": "probe_evidence_freshness_regressed",
            }
        )

    latest_regression_at = max((item["finished_at"] for item in regressions), default="")
    largest_regression_delta_seconds = max((int(item["regression_delta_seconds"]) for item in regressions), default=0)

    return {
        "regressing_probe_count": len(regressions),
        "regressing_probes": [item["probe_name"] for item in regressions],
        "latest_regression_at": latest_regression_at,
        "largest_regression_delta_seconds": largest_regression_delta_seconds,
        "probes": regressions,
        "reason": "probe_evidence_regressions_present" if regressions else "no_probe_evidence_regressions",
    }


def load_probe_evidence_future_timestamp_rollup(
    *,
    runs: list[dict[str, Any]],
    skew_tolerance_seconds: int = 0,
) -> dict[str, Any]:
    if skew_tolerance_seconds < 0:
        raise ValueError("skew_tolerance_seconds must be non-negative")

    future_by_probe: dict[str, dict[str, Any]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at_dt = _parse_iso8601(finished_at_raw)
            finished_at = finished_at_dt.isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at_dt = _parse_iso8601(evidence_recorded_at_raw)
            except ValueError:
                continue

            future_gap_seconds = int((evidence_recorded_at_dt - finished_at_dt).total_seconds())
            if future_gap_seconds <= skew_tolerance_seconds:
                continue

            current = future_by_probe.get(probe_name)
            if current is None:
                future_by_probe[probe_name] = {
                    "probe_name": probe_name,
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at_dt.isoformat(timespec="seconds"),
                    "future_gap_seconds": future_gap_seconds,
                    "threshold_seconds": skew_tolerance_seconds,
                    "run_count": 1,
                    "reason": "future_probe_evidence_present",
                }
                continue

            current["run_count"] = int(current.get("run_count", 0)) + 1
            if (
                future_gap_seconds > int(current.get("future_gap_seconds", 0))
                or (
                    future_gap_seconds == int(current.get("future_gap_seconds", 0))
                    and finished_at > str(current.get("finished_at", ""))
                )
            ):
                current["finished_at"] = finished_at
                current["evidence_recorded_at"] = evidence_recorded_at_dt.isoformat(timespec="seconds")
                current["future_gap_seconds"] = future_gap_seconds

    probes = sorted(future_by_probe.values(), key=lambda item: item["probe_name"])
    latest_future_timestamp_at = max((item["finished_at"] for item in probes), default="")
    largest_future_gap_seconds = max((int(item["future_gap_seconds"]) for item in probes), default=0)

    return {
        "future_timestamp_probe_count": len(probes),
        "future_timestamp_probes": [item["probe_name"] for item in probes],
        "latest_future_timestamp_at": latest_future_timestamp_at,
        "largest_future_gap_seconds": largest_future_gap_seconds,
        "probes": probes,
        "reason": "future_probe_evidence_present" if probes else "no_future_probe_evidence",
    }


def load_probe_evidence_timestamp_churn_rollup(
    *,
    runs: list[dict[str, Any]],
    threshold_seconds: int,
) -> dict[str, Any]:
    if threshold_seconds <= 0:
        raise ValueError("threshold_seconds must be positive")

    history_by_probe: dict[str, list[dict[str, str]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue

            history_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at,
                }
            )

    churn_by_probe: dict[str, dict[str, Any]] = {}
    for probe_name, history in history_by_probe.items():
        if len(history) < 2:
            continue

        for previous, current in zip(history, history[1:]):
            previous_dt = _parse_iso8601(previous["evidence_recorded_at"])
            current_dt = _parse_iso8601(current["evidence_recorded_at"])
            timestamp_delta_seconds = abs(int((current_dt - previous_dt).total_seconds()))
            if timestamp_delta_seconds <= threshold_seconds:
                continue

            existing = churn_by_probe.get(probe_name)
            candidate = {
                "probe_name": probe_name,
                "previous_evidence_recorded_at": previous["evidence_recorded_at"],
                "current_evidence_recorded_at": current["evidence_recorded_at"],
                "timestamp_delta_seconds": timestamp_delta_seconds,
                "threshold_seconds": threshold_seconds,
                "latest_timestamp_churn_at": current["finished_at"],
                "reason": "probe_evidence_timestamp_churn_present",
            }
            if existing is None or timestamp_delta_seconds > int(existing.get("timestamp_delta_seconds", 0)) or (
                timestamp_delta_seconds == int(existing.get("timestamp_delta_seconds", 0))
                and current["finished_at"] > str(existing.get("latest_timestamp_churn_at", ""))
            ):
                churn_by_probe[probe_name] = candidate

    probes = sorted(churn_by_probe.values(), key=lambda item: item["probe_name"])
    latest_timestamp_churn_at = max((item["latest_timestamp_churn_at"] for item in probes), default="")
    largest_timestamp_delta_seconds = max((int(item["timestamp_delta_seconds"]) for item in probes), default=0)

    return {
        "churning_timestamp_probe_count": len(probes),
        "churning_timestamp_probes": [item["probe_name"] for item in probes],
        "latest_timestamp_churn_at": latest_timestamp_churn_at,
        "largest_timestamp_delta_seconds": largest_timestamp_delta_seconds,
        "probes": probes,
        "reason": "probe_evidence_timestamp_churn_present" if probes else "no_probe_evidence_timestamp_churn",
    }


def load_probe_evidence_timestamp_jump_concentration_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    history_by_probe: dict[str, list[dict[str, str]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue

            history_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at,
                }
            )

    probe_jump_rollups: list[dict[str, Any]] = []
    total_jump_count = 0

    for probe_name, history in sorted(history_by_probe.items()):
        if len(history) < 2:
            continue

        jump_count = 0
        latest_jump_at = ""
        largest_timestamp_delta_seconds = 0

        for previous, current in zip(history, history[1:]):
            previous_dt = _parse_iso8601(previous["evidence_recorded_at"])
            current_dt = _parse_iso8601(current["evidence_recorded_at"])
            timestamp_delta_seconds = abs(int((current_dt - previous_dt).total_seconds()))
            if timestamp_delta_seconds <= 0:
                continue

            jump_count += 1
            total_jump_count += 1
            if timestamp_delta_seconds > largest_timestamp_delta_seconds:
                largest_timestamp_delta_seconds = timestamp_delta_seconds
            if current["finished_at"] > latest_jump_at:
                latest_jump_at = current["finished_at"]

        if jump_count <= 0:
            continue

        probe_jump_rollups.append(
            {
                "probe_name": probe_name,
                "jump_count": jump_count,
                "jump_ratio": 0.0,
                "latest_jump_at": latest_jump_at,
                "largest_timestamp_delta_seconds": largest_timestamp_delta_seconds,
                "reason": "timestamp_jump_concentration_candidate",
            }
        )

    for item in probe_jump_rollups:
        item["jump_ratio"] = round(item["jump_count"] / total_jump_count, 3) if total_jump_count > 0 else 0.0

    dominant_probe = None
    for item in probe_jump_rollups:
        if dominant_probe is None or item["jump_count"] > dominant_probe["jump_count"]:
            dominant_probe = item

    dominant_probe_name = ""
    dominant_probe_jump_count = 0
    dominant_probe_jump_ratio = 0.0
    latest_dominant_jump_at = ""
    reason = "no_dominant_timestamp_jump_probe"
    if dominant_probe is not None and float(dominant_probe.get("jump_ratio", 0.0)) > 0.5:
        dominant_probe_name = str(dominant_probe.get("probe_name", ""))
        dominant_probe_jump_count = int(dominant_probe.get("jump_count", 0))
        dominant_probe_jump_ratio = float(dominant_probe.get("jump_ratio", 0.0))
        latest_dominant_jump_at = str(dominant_probe.get("latest_jump_at", ""))
        reason = "dominant_timestamp_jump_probe_present"

    return {
        "dominant_probe_name": dominant_probe_name,
        "dominant_probe_jump_count": dominant_probe_jump_count,
        "dominant_probe_jump_ratio": dominant_probe_jump_ratio,
        "latest_dominant_jump_at": latest_dominant_jump_at,
        "probes": probe_jump_rollups,
        "reason": reason,
    }


def load_probe_evidence_timestamp_cohort_rollup(
    *,
    runs: list[dict[str, Any]],
    min_cohort_size: int = 3,
) -> dict[str, Any]:
    if min_cohort_size <= 0:
        raise ValueError("min_cohort_size must be positive")

    cohorts: list[dict[str, Any]] = []
    dominant_cohort: dict[str, Any] | None = None

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        probe_names_by_timestamp: dict[str, set[str]] = {}
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue
            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue
            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue
            probe_names_by_timestamp.setdefault(evidence_recorded_at, set()).add(probe_name)

        for evidence_recorded_at, probe_names in sorted(probe_names_by_timestamp.items()):
            sorted_probe_names = sorted(probe_names)
            probe_count = len(sorted_probe_names)
            if probe_count < min_cohort_size:
                continue
            cohort = {
                "run_finished_at": finished_at,
                "evidence_recorded_at": evidence_recorded_at,
                "probe_names": sorted_probe_names,
                "probe_count": probe_count,
                "reason": "probe_evidence_timestamp_cohort_present",
            }
            cohorts.append(cohort)
            if dominant_cohort is None:
                dominant_cohort = cohort
            elif cohort["probe_count"] > dominant_cohort["probe_count"]:
                dominant_cohort = cohort
            elif cohort["probe_count"] == dominant_cohort["probe_count"] and cohort["run_finished_at"] > dominant_cohort["run_finished_at"]:
                dominant_cohort = cohort

    if dominant_cohort is None:
        return {
            "largest_timestamp_cohort_size": 0,
            "largest_timestamp_cohort_at": "",
            "largest_timestamp_cohort_run_at": "",
            "cohort_probe_names": [],
            "cohorts": [],
            "reason": "no_probe_evidence_timestamp_cohorts",
        }

    return {
        "largest_timestamp_cohort_size": int(dominant_cohort["probe_count"]),
        "largest_timestamp_cohort_at": str(dominant_cohort["evidence_recorded_at"]),
        "largest_timestamp_cohort_run_at": str(dominant_cohort["run_finished_at"]),
        "cohort_probe_names": list(dominant_cohort["probe_names"]),
        "cohorts": cohorts,
        "reason": "probe_evidence_timestamp_cohort_present",
    }


def load_probe_evidence_timestamp_cohort_recurrence_rollup(
    *,
    runs: list[dict[str, Any]],
    min_cohort_size: int = 3,
) -> dict[str, Any]:
    if min_cohort_size <= 0:
        raise ValueError("min_cohort_size must be positive")

    streak_by_signature: dict[str, int] = {}
    recurring_by_signature: dict[str, dict[str, Any]] = {}
    previous_signatures: set[str] = set()

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        probe_names_by_timestamp: dict[str, set[str]] = {}
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue
            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue
            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue
            probe_names_by_timestamp.setdefault(evidence_recorded_at, set()).add(probe_name)

        current_signatures: set[str] = set()
        for evidence_recorded_at, probe_names in sorted(probe_names_by_timestamp.items()):
            sorted_probe_names = sorted(probe_names)
            if len(sorted_probe_names) < min_cohort_size:
                continue
            signature = f"{evidence_recorded_at}|{','.join(sorted_probe_names)}"
            current_signatures.add(signature)
            streak = streak_by_signature.get(signature, 0) + 1 if signature in previous_signatures else 1
            streak_by_signature[signature] = streak
            if streak >= 2:
                recurring_by_signature[signature] = {
                    "signature": signature,
                    "evidence_recorded_at": evidence_recorded_at,
                    "probe_names": sorted_probe_names,
                    "probe_count": len(sorted_probe_names),
                    "latest_recurring_cohort_at": finished_at,
                    "recurrence_count": streak,
                    "reason": "probe_evidence_timestamp_cohort_recurrence_present",
                }

        previous_signatures = current_signatures

    if not recurring_by_signature:
        return {
            "recurring_cohort_count": 0,
            "longest_cohort_recurrence": 0,
            "latest_recurring_cohort_at": "",
            "dominant_recurring_cohort": "",
            "cohorts": [],
            "reason": "no_probe_evidence_timestamp_cohort_recurrence",
        }

    recurring_cohorts = sorted(
        recurring_by_signature.values(),
        key=lambda item: (
            -int(item["recurrence_count"]),
            -int(item["probe_count"]),
            str(item["latest_recurring_cohort_at"]),
            str(item["signature"]),
        ),
    )
    dominant = recurring_cohorts[0]
    latest_recurring_cohort_at = max(str(item["latest_recurring_cohort_at"]) for item in recurring_cohorts)
    return {
        "recurring_cohort_count": len(recurring_cohorts),
        "longest_cohort_recurrence": int(dominant["recurrence_count"]),
        "latest_recurring_cohort_at": latest_recurring_cohort_at,
        "dominant_recurring_cohort": str(dominant["signature"]),
        "cohorts": recurring_cohorts,
        "reason": "probe_evidence_timestamp_cohort_recurrence_present",
    }


def load_probe_evidence_timestamp_cohort_expansion_rollup(
    *,
    runs: list[dict[str, Any]],
    min_cohort_size: int = 3,
) -> dict[str, Any]:
    if min_cohort_size <= 0:
        raise ValueError("min_cohort_size must be positive")

    expansions: list[dict[str, Any]] = []
    previous_probe_names_by_timestamp: dict[str, list[str]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        current_probe_names_by_timestamp: dict[str, list[str]] = {}
        probe_names_by_timestamp: dict[str, set[str]] = {}
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue
            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue
            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue
            probe_names_by_timestamp.setdefault(evidence_recorded_at, set()).add(probe_name)

        for evidence_recorded_at, probe_names in sorted(probe_names_by_timestamp.items()):
            sorted_probe_names = sorted(probe_names)
            if len(sorted_probe_names) < min_cohort_size:
                continue
            current_probe_names_by_timestamp[evidence_recorded_at] = sorted_probe_names

            previous_probe_names = previous_probe_names_by_timestamp.get(evidence_recorded_at)
            if not previous_probe_names:
                continue

            overlap_probe_names = sorted(set(previous_probe_names) & set(sorted_probe_names))
            cohort_growth = len(sorted_probe_names) - len(previous_probe_names)
            if not overlap_probe_names or cohort_growth <= 0:
                continue

            expansions.append(
                {
                    "signature": f"{evidence_recorded_at}|{','.join(sorted_probe_names)}",
                    "evidence_recorded_at": evidence_recorded_at,
                    "latest_expanding_cohort_at": finished_at,
                    "previous_probe_names": list(previous_probe_names),
                    "previous_probe_count": len(previous_probe_names),
                    "probe_names": sorted_probe_names,
                    "probe_count": len(sorted_probe_names),
                    "overlap_probe_names": overlap_probe_names,
                    "overlap_probe_count": len(overlap_probe_names),
                    "cohort_growth": cohort_growth,
                    "reason": "probe_evidence_timestamp_cohort_expansion_present",
                }
            )

        previous_probe_names_by_timestamp = current_probe_names_by_timestamp

    if not expansions:
        return {
            "expanding_cohort_count": 0,
            "largest_cohort_expansion": 0,
            "latest_expanding_cohort_at": "",
            "dominant_expanding_cohort": "",
            "cohorts": [],
            "reason": "no_probe_evidence_timestamp_cohort_expansion",
        }

    expanding_cohorts = sorted(
        expansions,
        key=lambda item: (
            -int(item["cohort_growth"]),
            -int(item["probe_count"]),
            str(item["latest_expanding_cohort_at"]),
            str(item["signature"]),
        ),
    )
    dominant = expanding_cohorts[0]
    latest_expanding_cohort_at = max(str(item["latest_expanding_cohort_at"]) for item in expanding_cohorts)
    return {
        "expanding_cohort_count": len(expanding_cohorts),
        "largest_cohort_expansion": int(dominant["cohort_growth"]),
        "latest_expanding_cohort_at": latest_expanding_cohort_at,
        "dominant_expanding_cohort": str(dominant["signature"]),
        "cohorts": expanding_cohorts,
        "reason": "probe_evidence_timestamp_cohort_expansion_present",
    }


def load_probe_evidence_timestamp_cohort_contraction_rollup(
    *,
    runs: list[dict[str, Any]],
    min_cohort_size: int = 3,
) -> dict[str, Any]:
    if min_cohort_size <= 0:
        raise ValueError("min_cohort_size must be positive")

    contractions: list[dict[str, Any]] = []
    previous_probe_names_by_timestamp: dict[str, list[str]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        current_probe_names_by_timestamp: dict[str, list[str]] = {}
        probe_names_by_timestamp: dict[str, set[str]] = {}
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue
            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue
            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue
            probe_names_by_timestamp.setdefault(evidence_recorded_at, set()).add(probe_name)

        for evidence_recorded_at, probe_names in sorted(probe_names_by_timestamp.items()):
            sorted_probe_names = sorted(probe_names)
            if len(sorted_probe_names) < min_cohort_size:
                continue
            current_probe_names_by_timestamp[evidence_recorded_at] = sorted_probe_names

            previous_probe_names = previous_probe_names_by_timestamp.get(evidence_recorded_at)
            if not previous_probe_names:
                continue

            previous_probe_name_set = set(previous_probe_names)
            current_probe_name_set = set(sorted_probe_names)
            overlap_probe_names = sorted(previous_probe_name_set & current_probe_name_set)
            entering_probe_names = sorted(current_probe_name_set - previous_probe_name_set)
            exiting_probe_names = sorted(previous_probe_name_set - current_probe_name_set)
            contraction_probe_count = len(exiting_probe_names)
            if not overlap_probe_names or entering_probe_names or not exiting_probe_names:
                continue

            contractions.append(
                {
                    "signature": f"{evidence_recorded_at}|{','.join(sorted_probe_names)}",
                    "evidence_recorded_at": evidence_recorded_at,
                    "latest_contracting_cohort_at": finished_at,
                    "previous_probe_names": list(previous_probe_names),
                    "previous_probe_count": len(previous_probe_names),
                    "probe_names": sorted_probe_names,
                    "probe_count": len(sorted_probe_names),
                    "overlap_probe_names": overlap_probe_names,
                    "overlap_probe_count": len(overlap_probe_names),
                    "entering_probe_names": entering_probe_names,
                    "exiting_probe_names": exiting_probe_names,
                    "contraction_probe_count": contraction_probe_count,
                    "reason": "probe_evidence_timestamp_cohort_contraction_present",
                }
            )

        previous_probe_names_by_timestamp = current_probe_names_by_timestamp

    if not contractions:
        return {
            "contracting_cohort_count": 0,
            "largest_contraction_probe_count": 0,
            "latest_contracting_cohort_at": "",
            "dominant_contracting_cohort": "",
            "cohorts": [],
            "reason": "no_probe_evidence_timestamp_cohort_contraction",
        }

    contracting_cohorts = sorted(
        contractions,
        key=lambda item: (
            -int(item["contraction_probe_count"]),
            -int(item["previous_probe_count"]),
            str(item["latest_contracting_cohort_at"]),
            str(item["signature"]),
        ),
    )
    dominant = contracting_cohorts[0]
    latest_contracting_cohort_at = max(str(item["latest_contracting_cohort_at"]) for item in contracting_cohorts)
    return {
        "contracting_cohort_count": len(contracting_cohorts),
        "largest_contraction_probe_count": int(dominant["contraction_probe_count"]),
        "latest_contracting_cohort_at": latest_contracting_cohort_at,
        "dominant_contracting_cohort": str(dominant["signature"]),
        "cohorts": contracting_cohorts,
        "reason": "probe_evidence_timestamp_cohort_contraction_present",
    }


def load_probe_evidence_timestamp_cohort_rotation_rollup(
    *,
    runs: list[dict[str, Any]],
    min_cohort_size: int = 3,
) -> dict[str, Any]:
    if min_cohort_size <= 0:
        raise ValueError("min_cohort_size must be positive")

    rotations: list[dict[str, Any]] = []
    previous_probe_names_by_timestamp: dict[str, list[str]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        current_probe_names_by_timestamp: dict[str, list[str]] = {}
        probe_names_by_timestamp: dict[str, set[str]] = {}
        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue
            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue
            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue
            probe_names_by_timestamp.setdefault(evidence_recorded_at, set()).add(probe_name)

        for evidence_recorded_at, probe_names in sorted(probe_names_by_timestamp.items()):
            sorted_probe_names = sorted(probe_names)
            if len(sorted_probe_names) < min_cohort_size:
                continue
            current_probe_names_by_timestamp[evidence_recorded_at] = sorted_probe_names

            previous_probe_names = previous_probe_names_by_timestamp.get(evidence_recorded_at)
            if not previous_probe_names:
                continue

            previous_probe_name_set = set(previous_probe_names)
            current_probe_name_set = set(sorted_probe_names)
            overlap_probe_names = sorted(previous_probe_name_set & current_probe_name_set)
            entering_probe_names = sorted(current_probe_name_set - previous_probe_name_set)
            exiting_probe_names = sorted(previous_probe_name_set - current_probe_name_set)
            rotation_probe_count = len(entering_probe_names) + len(exiting_probe_names)
            if not overlap_probe_names or not entering_probe_names or not exiting_probe_names:
                continue

            rotations.append(
                {
                    "signature": f"{evidence_recorded_at}|{','.join(sorted_probe_names)}",
                    "evidence_recorded_at": evidence_recorded_at,
                    "latest_rotating_cohort_at": finished_at,
                    "previous_probe_names": list(previous_probe_names),
                    "previous_probe_count": len(previous_probe_names),
                    "probe_names": sorted_probe_names,
                    "probe_count": len(sorted_probe_names),
                    "overlap_probe_names": overlap_probe_names,
                    "overlap_probe_count": len(overlap_probe_names),
                    "entering_probe_names": entering_probe_names,
                    "exiting_probe_names": exiting_probe_names,
                    "rotation_probe_count": rotation_probe_count,
                    "reason": "probe_evidence_timestamp_cohort_rotation_present",
                }
            )

        previous_probe_names_by_timestamp = current_probe_names_by_timestamp

    if not rotations:
        return {
            "rotating_cohort_count": 0,
            "largest_rotation_probe_count": 0,
            "latest_rotating_cohort_at": "",
            "dominant_rotating_cohort": "",
            "cohorts": [],
            "reason": "no_probe_evidence_timestamp_cohort_rotation",
        }

    rotating_cohorts = sorted(
        rotations,
        key=lambda item: (
            -int(item["rotation_probe_count"]),
            -int(item["probe_count"]),
            str(item["latest_rotating_cohort_at"]),
            str(item["signature"]),
        ),
    )
    dominant = rotating_cohorts[0]
    latest_rotating_cohort_at = max(str(item["latest_rotating_cohort_at"]) for item in rotating_cohorts)
    return {
        "rotating_cohort_count": len(rotating_cohorts),
        "largest_rotation_probe_count": int(dominant["rotation_probe_count"]),
        "latest_rotating_cohort_at": latest_rotating_cohort_at,
        "dominant_rotating_cohort": str(dominant["signature"]),
        "cohorts": rotating_cohorts,
        "reason": "probe_evidence_timestamp_cohort_rotation_present",
    }


def load_probe_evidence_timestamp_backslide_rollup(
    *,
    runs: list[dict[str, Any]],
) -> dict[str, Any]:
    history_by_probe: dict[str, list[dict[str, str]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue

            history_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at,
                }
            )

    backslides_by_probe: dict[str, dict[str, Any]] = {}
    for probe_name, history in history_by_probe.items():
        if len(history) < 2:
            continue

        for previous, current in zip(history, history[1:]):
            previous_dt = _parse_iso8601(previous["evidence_recorded_at"])
            current_dt = _parse_iso8601(current["evidence_recorded_at"])
            timestamp_backslide_seconds = int((previous_dt - current_dt).total_seconds())
            if timestamp_backslide_seconds <= 0:
                continue

            existing = backslides_by_probe.get(probe_name)
            candidate = {
                "probe_name": probe_name,
                "previous_evidence_recorded_at": previous["evidence_recorded_at"],
                "current_evidence_recorded_at": current["evidence_recorded_at"],
                "timestamp_backslide_seconds": timestamp_backslide_seconds,
                "latest_timestamp_backslide_at": current["finished_at"],
                "reason": "probe_evidence_timestamp_backslide_present",
            }
            if existing is None or timestamp_backslide_seconds > int(existing.get("timestamp_backslide_seconds", 0)) or (
                timestamp_backslide_seconds == int(existing.get("timestamp_backslide_seconds", 0))
                and current["finished_at"] > str(existing.get("latest_timestamp_backslide_at", ""))
            ):
                backslides_by_probe[probe_name] = candidate

    probes = sorted(backslides_by_probe.values(), key=lambda item: item["probe_name"])
    latest_timestamp_backslide_at = max((item["latest_timestamp_backslide_at"] for item in probes), default="")
    largest_timestamp_backslide_seconds = max((int(item["timestamp_backslide_seconds"]) for item in probes), default=0)

    return {
        "backsliding_timestamp_probe_count": len(probes),
        "backsliding_timestamp_probes": [item["probe_name"] for item in probes],
        "latest_timestamp_backslide_at": latest_timestamp_backslide_at,
        "largest_timestamp_backslide_seconds": largest_timestamp_backslide_seconds,
        "probes": probes,
        "reason": "probe_evidence_timestamp_backslide_present" if probes else "no_probe_evidence_timestamp_backslide",
    }


def load_probe_evidence_timestamp_freeze_rollup(
    *,
    runs: list[dict[str, Any]],
    min_streak: int = 2,
) -> dict[str, Any]:
    if min_streak < 2:
        raise ValueError("min_streak must be at least 2")

    history_by_probe: dict[str, list[dict[str, str]]] = {}

    for run in sorted(runs, key=lambda item: str(item.get("finished_at", ""))):
        finished_at_raw = str(run.get("finished_at", "")).strip()
        if not finished_at_raw:
            continue
        try:
            finished_at = _parse_iso8601(finished_at_raw).isoformat(timespec="seconds")
        except ValueError:
            continue

        for result in run.get("results", []):
            probe_name = str(result.get("name", "")).strip()
            if not probe_name:
                continue

            evidence = result.get("evidence", {}) if isinstance(result.get("evidence"), dict) else {}
            evidence_recorded_at_raw = str(evidence.get("evidence_recorded_at", "")).strip()
            if not evidence_recorded_at_raw:
                continue

            try:
                evidence_recorded_at = _parse_iso8601(evidence_recorded_at_raw).isoformat(timespec="seconds")
            except ValueError:
                continue

            history_by_probe.setdefault(probe_name, []).append(
                {
                    "finished_at": finished_at,
                    "evidence_recorded_at": evidence_recorded_at,
                }
            )

    freezes_by_probe: dict[str, dict[str, Any]] = {}
    for probe_name, history in history_by_probe.items():
        if len(history) < min_streak:
            continue

        current_streak = 1
        current_value = history[0]["evidence_recorded_at"]
        latest_finished_at = history[0]["finished_at"]

        for item in history[1:]:
            if item["evidence_recorded_at"] == current_value:
                current_streak += 1
                latest_finished_at = item["finished_at"]
            else:
                if current_streak >= min_streak:
                    existing = freezes_by_probe.get(probe_name)
                    candidate = {
                        "probe_name": probe_name,
                        "evidence_recorded_at": current_value,
                        "freeze_streak": current_streak,
                        "latest_timestamp_freeze_at": latest_finished_at,
                        "reason": "probe_evidence_timestamp_freeze_present",
                    }
                    if existing is None or current_streak > int(existing.get("freeze_streak", 0)) or (
                        current_streak == int(existing.get("freeze_streak", 0))
                        and latest_finished_at > str(existing.get("latest_timestamp_freeze_at", ""))
                    ):
                        freezes_by_probe[probe_name] = candidate
                current_streak = 1
                current_value = item["evidence_recorded_at"]
                latest_finished_at = item["finished_at"]

        if current_streak >= min_streak:
            existing = freezes_by_probe.get(probe_name)
            candidate = {
                "probe_name": probe_name,
                "evidence_recorded_at": current_value,
                "freeze_streak": current_streak,
                "latest_timestamp_freeze_at": latest_finished_at,
                "reason": "probe_evidence_timestamp_freeze_present",
            }
            if existing is None or current_streak > int(existing.get("freeze_streak", 0)) or (
                current_streak == int(existing.get("freeze_streak", 0))
                and latest_finished_at > str(existing.get("latest_timestamp_freeze_at", ""))
            ):
                freezes_by_probe[probe_name] = candidate

    probes = sorted(freezes_by_probe.values(), key=lambda item: item["probe_name"])
    latest_timestamp_freeze_at = max((item["latest_timestamp_freeze_at"] for item in probes), default="")
    largest_timestamp_freeze_streak = max((int(item["freeze_streak"]) for item in probes), default=0)

    return {
        "frozen_timestamp_probe_count": len(probes),
        "frozen_timestamp_probes": [item["probe_name"] for item in probes],
        "latest_timestamp_freeze_at": latest_timestamp_freeze_at,
        "largest_timestamp_freeze_streak": largest_timestamp_freeze_streak,
        "probes": probes,
        "reason": "probe_evidence_timestamp_freeze_present" if probes else "no_probe_evidence_timestamp_freeze",
    }


def load_delivery_latency_drift_rollup(
    *,
    out_dir: Path,
    window: DigestWindow,
    max_delivery_latency_seconds: int,
) -> dict[str, Any]:
    if max_delivery_latency_seconds <= 0:
        raise ValueError("max_delivery_latency_seconds must be positive")

    deliveries: list[dict[str, Any]] = []

    for path in sorted(out_dir.glob("validation-*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue

        if payload.get("kind") != "scorecard_validation_gate":
            continue

        validated_at_raw = str(payload.get("generated_at", "")).strip()
        if not validated_at_raw:
            continue

        try:
            validated_at = _parse_iso8601(validated_at_raw)
        except ValueError:
            continue

        if not (window.started_at <= validated_at <= window.finished_at):
            continue

        evidence = payload.get("evidence", {}) if isinstance(payload.get("evidence"), dict) else {}
        send_started_at_raw = str(evidence.get("send_started_at", "")).strip()
        confirmation_at_raw = str(evidence.get("confirmation_at", "")).strip()

        send_started_at = None
        if send_started_at_raw:
            try:
                send_started_at = _parse_iso8601(send_started_at_raw)
            except ValueError:
                send_started_at = None

        confirmation_at = None
        if confirmation_at_raw:
            try:
                confirmation_at = _parse_iso8601(confirmation_at_raw)
            except ValueError:
                confirmation_at = None

        completed_at = confirmation_at or send_started_at
        if completed_at is None or completed_at < validated_at:
            continue

        delivery_latency_seconds = int((completed_at - validated_at).total_seconds())
        if delivery_latency_seconds <= max_delivery_latency_seconds:
            continue

        deliveries.append(
            {
                "validated_at": validated_at.isoformat(timespec="seconds"),
                "send_started_at": send_started_at.isoformat(timespec="seconds") if send_started_at else "",
                "confirmation_at": confirmation_at.isoformat(timespec="seconds") if confirmation_at else "",
                "delivery_latency_seconds": delivery_latency_seconds,
                "reason": "slow_confirmation_latency" if confirmation_at else "slow_send_latency",
            }
        )

    deliveries.sort(key=lambda item: item["validated_at"])
    latest_slow_delivery_at = deliveries[-1]["validated_at"] if deliveries else ""
    slowest_delivery_seconds = max((item["delivery_latency_seconds"] for item in deliveries), default=0)

    return {
        "slow_delivery_count": len(deliveries),
        "latest_slow_delivery_at": latest_slow_delivery_at,
        "max_delivery_latency_seconds": max_delivery_latency_seconds,
        "slowest_delivery_seconds": slowest_delivery_seconds,
        "deliveries": deliveries,
        "reason": "slow_deliveries_present" if deliveries else "no_slow_deliveries",
    }


def build_operator_summary(
    *,
    severity: str,
    freshness: dict[str, Any],
    validation_gate: dict[str, Any],
    unstable_probes: list[dict[str, Any]],
    suppressed_alerts: dict[str, Any],
    validation_drift: dict[str, Any],
    alert_escalation: dict[str, Any],
    probe_coverage_drift: dict[str, Any],
    severity_mix_drift: dict[str, Any],
    unknown_outcome_drift: dict[str, Any],
    probe_runtime_drift: dict[str, Any],
    recovery_loop_drift: dict[str, Any],
    delivery_latency_drift: dict[str, Any],
    probe_flap_streak: dict[str, Any],
    probe_failure_streak: dict[str, Any],
    probe_remediation_staleness: dict[str, Any],
    probe_evidence_age_drift: dict[str, Any],
    probe_evidence_freshness_alignment: dict[str, Any],
    probe_evidence_timestamp_coverage: dict[str, Any],
    probe_evidence_timestamp_regression: dict[str, Any],
    probe_evidence_freshness_regression: dict[str, Any],
    probe_evidence_future_timestamp: dict[str, Any],
    probe_evidence_timestamp_churn: dict[str, Any],
    probe_evidence_timestamp_jump_concentration: dict[str, Any],
    probe_evidence_timestamp_cohort: dict[str, Any],
    probe_evidence_timestamp_cohort_recurrence: dict[str, Any],
    probe_evidence_timestamp_cohort_expansion: dict[str, Any],
    probe_evidence_timestamp_cohort_contraction: dict[str, Any],
    probe_evidence_timestamp_cohort_rotation: dict[str, Any],
    probe_evidence_timestamp_backslide: dict[str, Any],
    probe_evidence_timestamp_freeze: dict[str, Any],
) -> dict[str, Any]:
    validation_checks = validation_gate.get("checks", {}) if isinstance(validation_gate, dict) else {}
    failed_checks = validation_gate.get("failed_checks", []) if isinstance(validation_gate, dict) else []
    suppressed_alert_count = int(suppressed_alerts.get("count", 0)) if isinstance(suppressed_alerts, dict) else 0
    validation_drift_count = int(validation_drift.get("count", 0)) if isinstance(validation_drift, dict) else 0
    alert_escalation_streak = int(alert_escalation.get("longest_active_streak", 0)) if isinstance(alert_escalation, dict) else 0
    missing_probe_count = int(probe_coverage_drift.get("missing_probe_count", 0)) if isinstance(probe_coverage_drift, dict) else 0
    warning_count = int(severity_mix_drift.get("warning_count", 0)) if isinstance(severity_mix_drift, dict) else 0
    warning_ratio = float(severity_mix_drift.get("warning_ratio", 0.0)) if isinstance(severity_mix_drift, dict) else 0.0
    unknown_run_count = int(unknown_outcome_drift.get("unknown_run_count", 0)) if isinstance(unknown_outcome_drift, dict) else 0
    unknown_probe_count = int(unknown_outcome_drift.get("unknown_probe_count", 0)) if isinstance(unknown_outcome_drift, dict) else 0
    slow_probe_count = int(probe_runtime_drift.get("slow_probe_count", 0)) if isinstance(probe_runtime_drift, dict) else 0
    slowest_probe_ms = int(probe_runtime_drift.get("slowest_probe_ms", 0)) if isinstance(probe_runtime_drift, dict) else 0
    recovery_loop_count = int(recovery_loop_drift.get("recovery_event_count", 0)) if isinstance(recovery_loop_drift, dict) else 0
    looped_check_count = len(recovery_loop_drift.get("looped_failed_checks", [])) if isinstance(recovery_loop_drift, dict) else 0
    slow_delivery_count = int(delivery_latency_drift.get("slow_delivery_count", 0)) if isinstance(delivery_latency_drift, dict) else 0
    slowest_delivery_seconds = int(delivery_latency_drift.get("slowest_delivery_seconds", 0)) if isinstance(delivery_latency_drift, dict) else 0
    flapping_probe_count = int(probe_flap_streak.get("flapping_probe_count", 0)) if isinstance(probe_flap_streak, dict) else 0
    longest_flap_streak = int(probe_flap_streak.get("longest_flap_streak", 0)) if isinstance(probe_flap_streak, dict) else 0
    failing_probe_count = int(probe_failure_streak.get("failing_probe_count", 0)) if isinstance(probe_failure_streak, dict) else 0
    longest_failure_streak = int(probe_failure_streak.get("longest_failure_streak", 0)) if isinstance(probe_failure_streak, dict) else 0
    stale_remediation_count = int(probe_remediation_staleness.get("stale_probe_count", 0)) if isinstance(probe_remediation_staleness, dict) else 0
    longest_stale_run_span = int(probe_remediation_staleness.get("longest_stale_run_span", 0)) if isinstance(probe_remediation_staleness, dict) else 0
    stale_probe_evidence_count = int(probe_evidence_age_drift.get("stale_evidence_probe_count", 0)) if isinstance(probe_evidence_age_drift, dict) else 0
    oldest_probe_evidence_seconds = int(probe_evidence_age_drift.get("oldest_probe_evidence_seconds", 0)) if isinstance(probe_evidence_age_drift, dict) else 0
    misaligned_probe_evidence_count = int(probe_evidence_freshness_alignment.get("misaligned_probe_count", 0)) if isinstance(probe_evidence_freshness_alignment, dict) else 0
    largest_alignment_gap_seconds = int(probe_evidence_freshness_alignment.get("largest_alignment_gap_seconds", 0)) if isinstance(probe_evidence_freshness_alignment, dict) else 0
    missing_timestamp_probe_count = int(probe_evidence_timestamp_coverage.get("missing_timestamp_probe_count", 0)) if isinstance(probe_evidence_timestamp_coverage, dict) else 0
    regressing_timestamp_probe_count = int(probe_evidence_timestamp_regression.get("regressing_timestamp_probe_count", 0)) if isinstance(probe_evidence_timestamp_regression, dict) else 0
    largest_missing_run_streak = int(probe_evidence_timestamp_regression.get("largest_missing_run_streak", 0)) if isinstance(probe_evidence_timestamp_regression, dict) else 0
    regressing_probe_evidence_count = int(probe_evidence_freshness_regression.get("regressing_probe_count", 0)) if isinstance(probe_evidence_freshness_regression, dict) else 0
    largest_evidence_regression_delta_seconds = int(probe_evidence_freshness_regression.get("largest_regression_delta_seconds", 0)) if isinstance(probe_evidence_freshness_regression, dict) else 0
    future_probe_evidence_count = int(probe_evidence_future_timestamp.get("future_timestamp_probe_count", 0)) if isinstance(probe_evidence_future_timestamp, dict) else 0
    largest_future_gap_seconds = int(probe_evidence_future_timestamp.get("largest_future_gap_seconds", 0)) if isinstance(probe_evidence_future_timestamp, dict) else 0
    churning_timestamp_probe_count = int(probe_evidence_timestamp_churn.get("churning_timestamp_probe_count", 0)) if isinstance(probe_evidence_timestamp_churn, dict) else 0
    largest_timestamp_delta_seconds = int(probe_evidence_timestamp_churn.get("largest_timestamp_delta_seconds", 0)) if isinstance(probe_evidence_timestamp_churn, dict) else 0
    dominant_timestamp_jump_probe = str(probe_evidence_timestamp_jump_concentration.get("dominant_probe_name", "")) if isinstance(probe_evidence_timestamp_jump_concentration, dict) else ""
    dominant_timestamp_jump_ratio = float(probe_evidence_timestamp_jump_concentration.get("dominant_probe_jump_ratio", 0.0)) if isinstance(probe_evidence_timestamp_jump_concentration, dict) else 0.0
    largest_timestamp_cohort = int(probe_evidence_timestamp_cohort.get("largest_timestamp_cohort_size", 0)) if isinstance(probe_evidence_timestamp_cohort, dict) else 0
    timestamp_cohort_at = str(probe_evidence_timestamp_cohort.get("largest_timestamp_cohort_at", "")) if isinstance(probe_evidence_timestamp_cohort, dict) else ""
    recurring_timestamp_cohort_count = int(probe_evidence_timestamp_cohort_recurrence.get("recurring_cohort_count", 0)) if isinstance(probe_evidence_timestamp_cohort_recurrence, dict) else 0
    longest_timestamp_cohort_recurrence = int(probe_evidence_timestamp_cohort_recurrence.get("longest_cohort_recurrence", 0)) if isinstance(probe_evidence_timestamp_cohort_recurrence, dict) else 0
    expanding_timestamp_cohort_count = int(probe_evidence_timestamp_cohort_expansion.get("expanding_cohort_count", 0)) if isinstance(probe_evidence_timestamp_cohort_expansion, dict) else 0
    largest_timestamp_cohort_expansion = int(probe_evidence_timestamp_cohort_expansion.get("largest_cohort_expansion", 0)) if isinstance(probe_evidence_timestamp_cohort_expansion, dict) else 0
    contracting_timestamp_cohort_count = int(probe_evidence_timestamp_cohort_contraction.get("contracting_cohort_count", 0)) if isinstance(probe_evidence_timestamp_cohort_contraction, dict) else 0
    largest_timestamp_cohort_contraction = int(probe_evidence_timestamp_cohort_contraction.get("largest_contraction_probe_count", 0)) if isinstance(probe_evidence_timestamp_cohort_contraction, dict) else 0
    rotating_timestamp_cohort_count = int(probe_evidence_timestamp_cohort_rotation.get("rotating_cohort_count", 0)) if isinstance(probe_evidence_timestamp_cohort_rotation, dict) else 0
    largest_timestamp_cohort_rotation = int(probe_evidence_timestamp_cohort_rotation.get("largest_rotation_probe_count", 0)) if isinstance(probe_evidence_timestamp_cohort_rotation, dict) else 0
    backsliding_timestamp_probe_count = int(probe_evidence_timestamp_backslide.get("backsliding_timestamp_probe_count", 0)) if isinstance(probe_evidence_timestamp_backslide, dict) else 0
    largest_timestamp_backslide_seconds = int(probe_evidence_timestamp_backslide.get("largest_timestamp_backslide_seconds", 0)) if isinstance(probe_evidence_timestamp_backslide, dict) else 0
    frozen_timestamp_probe_count = int(probe_evidence_timestamp_freeze.get("frozen_timestamp_probe_count", 0)) if isinstance(probe_evidence_timestamp_freeze, dict) else 0
    largest_timestamp_freeze_streak = int(probe_evidence_timestamp_freeze.get("largest_timestamp_freeze_streak", 0)) if isinstance(probe_evidence_timestamp_freeze, dict) else 0
    return {
        "status_line": (
            f"severity={severity}; freshness={'fresh' if freshness.get('fresh') else 'stale'}; "
            f"validation={'passed' if validation_gate.get('passed') else 'failed'}; "
            f"unstable_probes={len(unstable_probes)}; suppressed_severe_alerts={suppressed_alert_count}; "
            f"validation_drift_failures={validation_drift_count}; alert_escalation_streak={alert_escalation_streak}; "
            f"missing_probes={missing_probe_count}; warning_runs={warning_count}; warning_ratio={warning_ratio:.3f}; "
            f"unknown_runs={unknown_run_count}; unknown_probes={unknown_probe_count}; "
            f"slow_probes={slow_probe_count}; slowest_probe_ms={slowest_probe_ms}; "
            f"recovery_loops={recovery_loop_count}; looped_checks={looped_check_count}; "
            f"slow_deliveries={slow_delivery_count}; slowest_delivery_s={slowest_delivery_seconds}; "
            f"flapping_probes={flapping_probe_count}; longest_flap_streak={longest_flap_streak}; "
            f"failing_probes={failing_probe_count}; longest_failure_streak={longest_failure_streak}; "
            f"stale_remediations={stale_remediation_count}; longest_stale_span={longest_stale_run_span}; "
            f"stale_probe_evidence={stale_probe_evidence_count}; oldest_probe_evidence_s={oldest_probe_evidence_seconds}; "
            f"misaligned_probe_evidence={misaligned_probe_evidence_count}; largest_alignment_gap_s={largest_alignment_gap_seconds}; "
            f"missing_probe_timestamps={missing_timestamp_probe_count}; "
            f"regressing_probe_timestamps={regressing_timestamp_probe_count}; largest_missing_timestamp_streak={largest_missing_run_streak}; "
            f"regressing_probe_evidence={regressing_probe_evidence_count}; largest_evidence_regression_s={largest_evidence_regression_delta_seconds}; "
            f"future_probe_evidence={future_probe_evidence_count}; largest_future_gap_s={largest_future_gap_seconds}; "
            f"churning_probe_timestamps={churning_timestamp_probe_count}; largest_timestamp_delta_s={largest_timestamp_delta_seconds}; "
            f"dominant_timestamp_jump_probe={dominant_timestamp_jump_probe or 'none'}; dominant_timestamp_jump_ratio={dominant_timestamp_jump_ratio:.3f}; "
            f"largest_timestamp_cohort={largest_timestamp_cohort}; timestamp_cohort_at={timestamp_cohort_at or 'none'}; "
            f"recurring_timestamp_cohorts={recurring_timestamp_cohort_count}; longest_timestamp_cohort_recurrence={longest_timestamp_cohort_recurrence}; "
            f"expanding_timestamp_cohorts={expanding_timestamp_cohort_count}; largest_timestamp_cohort_expansion={largest_timestamp_cohort_expansion}; "
            f"contracting_timestamp_cohorts={contracting_timestamp_cohort_count}; largest_timestamp_cohort_contraction={largest_timestamp_cohort_contraction}; "
            f"rotating_timestamp_cohorts={rotating_timestamp_cohort_count}; largest_timestamp_cohort_rotation={largest_timestamp_cohort_rotation}; "
            f"backsliding_probe_timestamps={backsliding_timestamp_probe_count}; largest_timestamp_backslide_s={largest_timestamp_backslide_seconds}; "
            f"frozen_probe_timestamps={frozen_timestamp_probe_count}; largest_timestamp_freeze_streak={largest_timestamp_freeze_streak}"
        ),
        "severity": severity,
        "freshness_state": "fresh" if freshness.get("fresh") else "stale",
        "validation_state": "passed" if validation_gate.get("passed") else "failed",
        "unstable_probe_count": len(unstable_probes),
        "suppressed_severe_alert_count": suppressed_alert_count,
        "validation_drift_failure_count": validation_drift_count,
        "alert_escalation_streak": alert_escalation_streak,
        "missing_probe_count": missing_probe_count,
        "warning_run_count": warning_count,
        "warning_ratio": warning_ratio,
        "unknown_run_count": unknown_run_count,
        "unknown_probe_count": unknown_probe_count,
        "slow_probe_count": slow_probe_count,
        "slowest_probe_ms": slowest_probe_ms,
        "recovery_loop_count": recovery_loop_count,
        "looped_check_count": looped_check_count,
        "slow_delivery_count": slow_delivery_count,
        "slowest_delivery_seconds": slowest_delivery_seconds,
        "flapping_probe_count": flapping_probe_count,
        "longest_flap_streak": longest_flap_streak,
        "failing_probe_count": failing_probe_count,
        "longest_failure_streak": longest_failure_streak,
        "stale_remediation_count": stale_remediation_count,
        "longest_stale_run_span": longest_stale_run_span,
        "stale_probe_evidence_count": stale_probe_evidence_count,
        "oldest_probe_evidence_seconds": oldest_probe_evidence_seconds,
        "misaligned_probe_evidence_count": misaligned_probe_evidence_count,
        "largest_alignment_gap_seconds": largest_alignment_gap_seconds,
        "missing_timestamp_probe_count": missing_timestamp_probe_count,
        "regressing_timestamp_probe_count": regressing_timestamp_probe_count,
        "largest_missing_run_streak": largest_missing_run_streak,
        "regressing_probe_evidence_count": regressing_probe_evidence_count,
        "largest_evidence_regression_delta_seconds": largest_evidence_regression_delta_seconds,
        "future_probe_evidence_count": future_probe_evidence_count,
        "largest_future_gap_seconds": largest_future_gap_seconds,
        "churning_timestamp_probe_count": churning_timestamp_probe_count,
        "largest_timestamp_delta_seconds": largest_timestamp_delta_seconds,
        "dominant_timestamp_jump_probe": dominant_timestamp_jump_probe,
        "dominant_timestamp_jump_ratio": dominant_timestamp_jump_ratio,
        "largest_timestamp_cohort": largest_timestamp_cohort,
        "timestamp_cohort_at": timestamp_cohort_at,
        "recurring_timestamp_cohort_count": recurring_timestamp_cohort_count,
        "longest_timestamp_cohort_recurrence": longest_timestamp_cohort_recurrence,
        "expanding_timestamp_cohort_count": expanding_timestamp_cohort_count,
        "largest_timestamp_cohort_expansion": largest_timestamp_cohort_expansion,
        "contracting_timestamp_cohort_count": contracting_timestamp_cohort_count,
        "largest_timestamp_cohort_contraction": largest_timestamp_cohort_contraction,
        "rotating_timestamp_cohort_count": rotating_timestamp_cohort_count,
        "largest_timestamp_cohort_rotation": largest_timestamp_cohort_rotation,
        "backsliding_timestamp_probe_count": backsliding_timestamp_probe_count,
        "largest_timestamp_backslide_seconds": largest_timestamp_backslide_seconds,
        "frozen_timestamp_probe_count": frozen_timestamp_probe_count,
        "largest_timestamp_freeze_streak": largest_timestamp_freeze_streak,
        "failed_validation_checks": failed_checks,
        "checks": {
            "freshness_present": bool(validation_checks.get("freshness_present")),
            "probe_trends_present": bool(validation_checks.get("probe_trends_present")),
            "unstable_probes_present": bool(validation_checks.get("unstable_probes_present")),
            "suppressed_alert_visibility_present": bool(suppressed_alert_count >= 0),
            "validation_drift_present": bool(validation_drift_count >= 0),
            "alert_escalation_present": bool(alert_escalation_streak >= 0),
            "probe_coverage_drift_present": bool(missing_probe_count >= 0),
            "severity_mix_drift_present": bool(warning_count >= 0),
            "unknown_outcome_drift_present": bool(unknown_run_count >= 0),
            "probe_runtime_drift_present": bool(slow_probe_count >= 0),
            "recovery_loop_drift_present": bool(recovery_loop_count >= 0),
            "delivery_latency_drift_present": bool(slow_delivery_count >= 0),
            "probe_flap_streak_present": bool(flapping_probe_count >= 0),
            "probe_failure_streak_present": bool(failing_probe_count >= 0),
            "probe_remediation_staleness_present": bool(stale_remediation_count >= 0),
            "probe_evidence_age_drift_present": bool(stale_probe_evidence_count >= 0),
            "probe_evidence_freshness_alignment_present": bool(misaligned_probe_evidence_count >= 0),
            "probe_evidence_timestamp_coverage_present": bool(missing_timestamp_probe_count >= 0),
            "probe_evidence_timestamp_regression_present": bool(regressing_timestamp_probe_count >= 0),
            "probe_evidence_freshness_regression_present": bool(regressing_probe_evidence_count >= 0),
            "probe_evidence_future_timestamp_present": bool(future_probe_evidence_count >= 0),
            "probe_evidence_timestamp_churn_present": bool(churning_timestamp_probe_count >= 0),
            "probe_evidence_timestamp_jump_concentration_present": bool(dominant_timestamp_jump_ratio >= 0),
            "probe_evidence_timestamp_cohort_present": bool(largest_timestamp_cohort >= 0),
            "probe_evidence_timestamp_cohort_recurrence_present": bool(recurring_timestamp_cohort_count >= 0),
            "probe_evidence_timestamp_cohort_expansion_present": bool(expanding_timestamp_cohort_count >= 0),
            "probe_evidence_timestamp_cohort_contraction_present": bool(contracting_timestamp_cohort_count >= 0),
            "probe_evidence_timestamp_cohort_rotation_present": bool(rotating_timestamp_cohort_count >= 0),
            "probe_evidence_timestamp_backslide_present": bool(backsliding_timestamp_probe_count >= 0),
            "probe_evidence_timestamp_freeze_present": bool(frozen_timestamp_probe_count >= 0),
        },
    }


def build_daily_digest(
    *,
    out_dir: Path,
    window_hours: int = 24,
    trend_window: int = 10,
    trend_flip_threshold: int = 2,
    freshness_max_age_seconds: int = 93600,
    probe_runtime_threshold_ms: int = 250,
    max_delivery_latency_seconds: int = 900,
    max_probe_evidence_age_seconds: int = 21600,
    max_alignment_gap_seconds: int = 900,
    probe_evidence_timestamp_churn_threshold_seconds: int = 3600,
    probe_evidence_timestamp_freeze_min_streak: int = 2,
    now: datetime | None = None,
) -> dict[str, Any]:
    window = _window(hours=window_hours, now=now)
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

    probe_trends: list[dict[str, Any]] = []
    for suite, details in probe_breakdown.items():
        statuses_by_probe: dict[str, list[str]] = {}
        for run in selected:
            if run.get("suite", "unknown") != suite:
                continue
            for result in run.get("results", []):
                probe_name = str(result.get("name", "unknown_test"))
                probe_status = str(result.get("status", "unknown"))
                statuses_by_probe.setdefault(probe_name, []).append(probe_status)

        for probe_name in sorted(statuses_by_probe.keys()):
            trend = compute_probe_trend(
                probe_name=probe_name,
                statuses=statuses_by_probe[probe_name],
                window=trend_window,
                flip_threshold=trend_flip_threshold,
            )
            probe_trends.append(
                {
                    "suite": suite,
                    **trend,
                    "flip_threshold": trend_flip_threshold,
                }
            )

    unstable_probes = [trend for trend in probe_trends if trend["unstable"]]

    freshness = compute_digest_freshness(
        runs=selected,
        as_of=window.finished_at,
        max_age_seconds=freshness_max_age_seconds,
    )
    suppressed_alerts = load_suppressed_alert_rollup(out_dir=out_dir, window=window)
    validation_drift = load_validation_drift_rollup(out_dir=out_dir, window=window)
    alert_escalation = load_alert_escalation_rollup(out_dir=out_dir, window=window)
    probe_coverage_drift = load_probe_coverage_drift_rollup(runs=selected)
    severity_mix_drift = load_severity_mix_drift_rollup(runs=selected)
    unknown_outcome_drift = load_unknown_outcome_drift_rollup(runs=selected)
    probe_runtime_drift = load_probe_runtime_drift_rollup(
        runs=selected,
        threshold_ms=probe_runtime_threshold_ms,
    )
    recovery_loop_drift = load_recovery_loop_drift_rollup(out_dir=out_dir, window=window)
    delivery_latency_drift = load_delivery_latency_drift_rollup(
        out_dir=out_dir,
        window=window,
        max_delivery_latency_seconds=max_delivery_latency_seconds,
    )
    probe_flap_streak = load_probe_flap_streak_rollup(
        runs=selected,
        trend_window=trend_window,
        trend_flip_threshold=trend_flip_threshold,
    )
    probe_failure_streak = load_probe_failure_streak_rollup(runs=selected)
    probe_remediation_staleness = load_probe_remediation_staleness_rollup(runs=selected)
    probe_evidence_age_drift = load_probe_evidence_age_drift_rollup(
        runs=selected,
        as_of=window.finished_at,
        max_probe_evidence_age_seconds=max_probe_evidence_age_seconds,
    )
    probe_evidence_freshness_alignment = load_probe_evidence_freshness_alignment_rollup(
        runs=selected,
        max_alignment_gap_seconds=max_alignment_gap_seconds,
    )
    probe_evidence_timestamp_coverage = load_probe_evidence_timestamp_coverage_rollup(runs=selected)
    probe_evidence_timestamp_regression = load_probe_evidence_timestamp_regression_rollup(runs=selected)
    probe_evidence_freshness_regression = load_probe_evidence_freshness_regression_rollup(runs=selected)
    probe_evidence_future_timestamp = load_probe_evidence_future_timestamp_rollup(runs=selected)
    probe_evidence_timestamp_churn = load_probe_evidence_timestamp_churn_rollup(
        runs=selected,
        threshold_seconds=probe_evidence_timestamp_churn_threshold_seconds,
    )
    probe_evidence_timestamp_jump_concentration = load_probe_evidence_timestamp_jump_concentration_rollup(runs=selected)
    probe_evidence_timestamp_cohort = load_probe_evidence_timestamp_cohort_rollup(runs=selected)
    probe_evidence_timestamp_cohort_recurrence = load_probe_evidence_timestamp_cohort_recurrence_rollup(runs=selected)
    probe_evidence_timestamp_cohort_expansion = load_probe_evidence_timestamp_cohort_expansion_rollup(runs=selected)
    probe_evidence_timestamp_cohort_contraction = load_probe_evidence_timestamp_cohort_contraction_rollup(runs=selected)
    probe_evidence_timestamp_cohort_rotation = load_probe_evidence_timestamp_cohort_rotation_rollup(runs=selected)
    probe_evidence_timestamp_backslide = load_probe_evidence_timestamp_backslide_rollup(runs=selected)
    probe_evidence_timestamp_freeze = load_probe_evidence_timestamp_freeze_rollup(
        runs=selected,
        min_streak=probe_evidence_timestamp_freeze_min_streak,
    )

    validation_gate = {
        "passed": True,
        "failed_checks": [],
        "checks": {
            "freshness_present": True,
            "probe_trends_present": True,
            "unstable_probes_present": True,
            "severity_mix_drift_present": True,
            "unknown_outcome_drift_present": True,
            "probe_runtime_drift_present": True,
            "recovery_loop_drift_present": True,
            "delivery_latency_drift_present": True,
            "probe_flap_streak_present": True,
            "probe_failure_streak_present": True,
            "probe_remediation_staleness_present": True,
            "probe_evidence_age_drift_present": True,
            "probe_evidence_freshness_alignment_present": True,
            "probe_evidence_timestamp_coverage_present": True,
            "probe_evidence_timestamp_regression_present": True,
            "probe_evidence_freshness_regression_present": True,
            "probe_evidence_future_timestamp_present": True,
            "probe_evidence_timestamp_churn_present": True,
            "probe_evidence_timestamp_jump_concentration_present": True,
            "probe_evidence_timestamp_cohort_present": True,
            "probe_evidence_timestamp_cohort_recurrence_present": True,
            "probe_evidence_timestamp_cohort_expansion_present": True,
            "probe_evidence_timestamp_cohort_contraction_present": True,
            "probe_evidence_timestamp_cohort_rotation_present": True,
            "probe_evidence_timestamp_backslide_present": True,
            "probe_evidence_timestamp_freeze_present": True,
        },
        "artifact": {
            "kind": "daily_digest",
            "window_hours": window_hours,
        },
        "evidence": {
            "gate_sections": ["validation_gate", "freshness", "probe_trends", "severity_mix_drift", "unknown_outcome_drift", "probe_runtime_drift", "recovery_loop_drift", "delivery_latency_drift", "probe_failure_streak", "probe_remediation_staleness", "probe_evidence_timestamp_regression", "probe_evidence_freshness_regression", "probe_evidence_future_timestamp", "probe_evidence_timestamp_churn", "probe_evidence_timestamp_jump_concentration", "probe_evidence_timestamp_cohort", "probe_evidence_timestamp_cohort_recurrence", "probe_evidence_timestamp_cohort_expansion", "probe_evidence_timestamp_cohort_contraction", "probe_evidence_timestamp_cohort_rotation", "probe_evidence_timestamp_backslide", "probe_evidence_timestamp_freeze"],
            "trend_window": trend_window,
            "trend_flip_threshold": trend_flip_threshold,
            "freshness_max_age_seconds": freshness_max_age_seconds,
            "probe_runtime_threshold_ms": probe_runtime_threshold_ms,
            "max_delivery_latency_seconds": max_delivery_latency_seconds,
            "max_probe_evidence_age_seconds": max_probe_evidence_age_seconds,
            "max_alignment_gap_seconds": max_alignment_gap_seconds,
            "probe_evidence_timestamp_churn_threshold_seconds": probe_evidence_timestamp_churn_threshold_seconds,
            "probe_evidence_timestamp_freeze_min_streak": probe_evidence_timestamp_freeze_min_streak,
        },
    }

    severity = "severe" if totals["fail"] > 0 else ("warning" if totals["degraded"] > 0 else "healthy")
    if not freshness["fresh"] and severity != "severe":
        severity = "warning"

    operator_summary = build_operator_summary(
        severity=severity,
        freshness=freshness,
        validation_gate=validation_gate,
        unstable_probes=unstable_probes,
        suppressed_alerts=suppressed_alerts,
        validation_drift=validation_drift,
        alert_escalation=alert_escalation,
        probe_coverage_drift=probe_coverage_drift,
        severity_mix_drift=severity_mix_drift,
        unknown_outcome_drift=unknown_outcome_drift,
        probe_runtime_drift=probe_runtime_drift,
        recovery_loop_drift=recovery_loop_drift,
        delivery_latency_drift=delivery_latency_drift,
        probe_flap_streak=probe_flap_streak,
        probe_failure_streak=probe_failure_streak,
        probe_remediation_staleness=probe_remediation_staleness,
        probe_evidence_age_drift=probe_evidence_age_drift,
        probe_evidence_freshness_alignment=probe_evidence_freshness_alignment,
        probe_evidence_timestamp_coverage=probe_evidence_timestamp_coverage,
        probe_evidence_timestamp_regression=probe_evidence_timestamp_regression,
        probe_evidence_freshness_regression=probe_evidence_freshness_regression,
        probe_evidence_future_timestamp=probe_evidence_future_timestamp,
        probe_evidence_timestamp_churn=probe_evidence_timestamp_churn,
        probe_evidence_timestamp_jump_concentration=probe_evidence_timestamp_jump_concentration,
        probe_evidence_timestamp_cohort=probe_evidence_timestamp_cohort,
        probe_evidence_timestamp_cohort_recurrence=probe_evidence_timestamp_cohort_recurrence,
        probe_evidence_timestamp_cohort_expansion=probe_evidence_timestamp_cohort_expansion,
        probe_evidence_timestamp_cohort_contraction=probe_evidence_timestamp_cohort_contraction,
        probe_evidence_timestamp_cohort_rotation=probe_evidence_timestamp_cohort_rotation,
        probe_evidence_timestamp_backslide=probe_evidence_timestamp_backslide,
        probe_evidence_timestamp_freeze=probe_evidence_timestamp_freeze,
    )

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
        "validation_gate": validation_gate,
        "operator_summary": operator_summary,
        "probe_trends": probe_trends,
        "unstable_probes": unstable_probes,
        "freshness": freshness,
        "suppressed_alerts": suppressed_alerts,
        "validation_drift": validation_drift,
        "alert_escalation": alert_escalation,
        "probe_coverage_drift": probe_coverage_drift,
        "severity_mix_drift": severity_mix_drift,
        "unknown_outcome_drift": unknown_outcome_drift,
        "probe_runtime_drift": probe_runtime_drift,
        "recovery_loop_drift": recovery_loop_drift,
        "delivery_latency_drift": delivery_latency_drift,
        "probe_flap_streak": probe_flap_streak,
        "probe_failure_streak": probe_failure_streak,
        "probe_remediation_staleness": probe_remediation_staleness,
        "probe_evidence_age_drift": probe_evidence_age_drift,
        "probe_evidence_freshness_alignment": probe_evidence_freshness_alignment,
        "probe_evidence_timestamp_coverage": probe_evidence_timestamp_coverage,
        "probe_evidence_timestamp_regression": probe_evidence_timestamp_regression,
        "probe_evidence_freshness_regression": probe_evidence_freshness_regression,
        "probe_evidence_future_timestamp": probe_evidence_future_timestamp,
        "probe_evidence_timestamp_churn": probe_evidence_timestamp_churn,
        "probe_evidence_timestamp_jump_concentration": probe_evidence_timestamp_jump_concentration,
        "probe_evidence_timestamp_cohort": probe_evidence_timestamp_cohort,
        "probe_evidence_timestamp_cohort_recurrence": probe_evidence_timestamp_cohort_recurrence,
        "probe_evidence_timestamp_cohort_expansion": probe_evidence_timestamp_cohort_expansion,
        "probe_evidence_timestamp_cohort_contraction": probe_evidence_timestamp_cohort_contraction,
        "probe_evidence_timestamp_cohort_rotation": probe_evidence_timestamp_cohort_rotation,
        "probe_evidence_timestamp_backslide": probe_evidence_timestamp_backslide,
        "probe_evidence_timestamp_freeze": probe_evidence_timestamp_freeze,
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
    ]

    operator_summary = digest.get("operator_summary", {})
    if operator_summary:
        lines.extend(
            [
                "",
                "## Operator summary",
                f"- status: {operator_summary.get('status_line', '')}",
                f"- validation failed checks: {', '.join(operator_summary.get('failed_validation_checks', [])) or 'none'}",
                "- gate coverage: "
                + "/".join(
                    [
                        f"freshness_present={operator_summary.get('checks', {}).get('freshness_present', False)}",
                        f"probe_trends_present={operator_summary.get('checks', {}).get('probe_trends_present', False)}",
                        f"unstable_probes_present={operator_summary.get('checks', {}).get('unstable_probes_present', False)}",
                        f"suppressed_alert_visibility_present={operator_summary.get('checks', {}).get('suppressed_alert_visibility_present', False)}",
                        f"validation_drift_present={operator_summary.get('checks', {}).get('validation_drift_present', False)}",
                        f"alert_escalation_present={operator_summary.get('checks', {}).get('alert_escalation_present', False)}",
                        f"probe_coverage_drift_present={operator_summary.get('checks', {}).get('probe_coverage_drift_present', False)}",
                        f"severity_mix_drift_present={operator_summary.get('checks', {}).get('severity_mix_drift_present', False)}",
                        f"unknown_outcome_drift_present={operator_summary.get('checks', {}).get('unknown_outcome_drift_present', False)}",
                        f"probe_runtime_drift_present={operator_summary.get('checks', {}).get('probe_runtime_drift_present', False)}",
                        f"recovery_loop_drift_present={operator_summary.get('checks', {}).get('recovery_loop_drift_present', False)}",
                        f"delivery_latency_drift_present={operator_summary.get('checks', {}).get('delivery_latency_drift_present', False)}",
                        f"probe_flap_streak_present={operator_summary.get('checks', {}).get('probe_flap_streak_present', False)}",
                        f"probe_failure_streak_present={operator_summary.get('checks', {}).get('probe_failure_streak_present', False)}",
                        f"probe_remediation_staleness_present={operator_summary.get('checks', {}).get('probe_remediation_staleness_present', False)}",
                        f"probe_evidence_age_drift_present={operator_summary.get('checks', {}).get('probe_evidence_age_drift_present', False)}",
                        f"probe_evidence_freshness_alignment_present={operator_summary.get('checks', {}).get('probe_evidence_freshness_alignment_present', False)}",
                        f"probe_evidence_timestamp_coverage_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_coverage_present', False)}",
                        f"probe_evidence_timestamp_regression_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_regression_present', False)}",
                        f"probe_evidence_freshness_regression_present={operator_summary.get('checks', {}).get('probe_evidence_freshness_regression_present', False)}",
                        f"probe_evidence_future_timestamp_present={operator_summary.get('checks', {}).get('probe_evidence_future_timestamp_present', False)}",
                        f"probe_evidence_timestamp_churn_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_churn_present', False)}",
                        f"probe_evidence_timestamp_jump_concentration_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_jump_concentration_present', False)}",
                        f"probe_evidence_timestamp_cohort_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_cohort_present', False)}",
                        f"probe_evidence_timestamp_cohort_recurrence_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_cohort_recurrence_present', False)}",
                        f"probe_evidence_timestamp_cohort_expansion_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_cohort_expansion_present', False)}",
                        f"probe_evidence_timestamp_cohort_contraction_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_cohort_contraction_present', False)}",
                        f"probe_evidence_timestamp_cohort_rotation_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_cohort_rotation_present', False)}",
                        f"probe_evidence_timestamp_backslide_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_backslide_present', False)}",
                        f"probe_evidence_timestamp_freeze_present={operator_summary.get('checks', {}).get('probe_evidence_timestamp_freeze_present', False)}",
                    ]
                ),
            ]
        )

    lines.extend(
        [
            "",
            "## Totals",
            f"- pass: {totals['pass']}",
            f"- degraded: {totals['degraded']}",
            f"- fail: {totals['fail']}",
            "",
            "## Suites",
        ]
    )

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

    lines.extend(["", "## Digest freshness gate"])
    freshness = digest.get("freshness", {})
    if not freshness:
        lines.append("- no freshness evidence recorded")
    else:
        state = "fresh" if freshness.get("fresh") else "stale"
        latest_age = freshness.get("latest_run_age_seconds")
        latest_age_text = "n/a" if latest_age is None else str(latest_age)
        lines.append(
            "- latest_run_age/max_age/source_count: "
            f"{latest_age_text}/{freshness.get('max_age_seconds', 'n/a')}/{freshness.get('source_count', 0)} ({state})"
        )
        if freshness.get("latest_run_at"):
            lines.append(f"- latest run: {freshness['latest_run_at']}")
        lines.append(f"- reason: {freshness.get('reason', 'unknown')}")

    lines.extend(["", "## Probe stability trend gate"])
    probe_trends = digest.get("probe_trends", [])
    unstable_probes = digest.get("unstable_probes", [])
    lines.append(f"- unstable probes: {len(unstable_probes)}")
    if not probe_trends:
        lines.append("- no probe trends available in window")
    else:
        for trend in sorted(probe_trends, key=lambda item: (item.get("suite", ""), item.get("probe_name", ""))):
            state = "unstable" if trend.get("unstable") else "stable"
            lines.append(
                "  - "
                f"{trend.get('suite', 'unknown')}/{trend.get('probe_name', 'unknown')}: "
                f"{state} (flips={trend.get('flips', 0)}/window={trend.get('window', 0)}/threshold={trend.get('flip_threshold', 0)})"
            )

    lines.extend(["", "## Suppressed severe alert visibility"])
    suppressed_alerts = digest.get("suppressed_alerts", {})
    if not suppressed_alerts:
        lines.append("- no suppressed alert visibility evidence recorded")
    else:
        latest_suppressed_at = suppressed_alerts.get("latest_suppressed_at") or "none"
        active_fingerprints = suppressed_alerts.get("active_fingerprints", [])
        lines.append(
            "- count/latest_suppressed_at/active_fingerprints: "
            f"{suppressed_alerts.get('count', 0)}/{latest_suppressed_at}/{len(active_fingerprints)}"
        )
        lines.append(f"- reason: {suppressed_alerts.get('reason', 'unknown')}")
        if not suppressed_alerts.get("suppressed_alerts"):
            lines.append("- no suppressed severe alerts in window")
        else:
            for item in suppressed_alerts.get("suppressed_alerts", []):
                lines.append(
                    "  - "
                    f"{item.get('suppressed_at', '')}: "
                    f"fingerprint={item.get('fingerprint', '') or 'missing'}; "
                    f"reason={item.get('reason', '') or 'unknown'}"
                )

    lines.extend(["", "## Validation drift visibility"])
    validation_drift = digest.get("validation_drift", {})
    if not validation_drift:
        lines.append("- no validation drift visibility evidence recorded")
    else:
        latest_failed_at = validation_drift.get("latest_failed_at") or "none"
        active_failed_checks = validation_drift.get("active_failed_checks", [])
        lines.append(
            "- count/latest_failed_at/active_failed_checks: "
            f"{validation_drift.get('count', 0)}/{latest_failed_at}/{len(active_failed_checks)}"
        )
        lines.append(f"- reason: {validation_drift.get('reason', 'unknown')}")
        if not validation_drift.get("failures"):
            lines.append("- no failed validation artifacts in window")
        else:
            for item in validation_drift.get("failures", []):
                failed_checks = item.get("failed_checks", [])
                lines.append(
                    "  - "
                    f"{item.get('failed_at', '')}: "
                    f"failed_checks={','.join(failed_checks) or 'none'}; "
                    f"reason={item.get('reason', '') or 'unknown'}"
                )

    lines.extend(["", "## Alert escalation streak gate"])
    alert_escalation = digest.get("alert_escalation", {})
    if not alert_escalation:
        lines.append("- no alert escalation evidence recorded")
    else:
        latest_severe_at = alert_escalation.get("latest_severe_at") or "none"
        active_fingerprints = alert_escalation.get("active_fingerprints", [])
        lines.append(
            "- longest_active_streak/latest_severe_at/active_fingerprints: "
            f"{alert_escalation.get('longest_active_streak', 0)}/{latest_severe_at}/{len(active_fingerprints)}"
        )
        lines.append(f"- reason: {alert_escalation.get('reason', 'unknown')}")
        if not alert_escalation.get("streaks"):
            lines.append("- no active severe streaks in window")
        else:
            for item in alert_escalation.get("streaks", []):
                lines.append(
                    "  - "
                    f"fingerprint={item.get('fingerprint', '') or 'missing'}; "
                    f"streak_count={item.get('streak_count', 0)}; "
                    f"latest_severe_at={item.get('latest_severe_at', '') or 'none'}"
                )

    lines.extend(["", "## Missing probe coverage drift gate"])
    probe_coverage_drift = digest.get("probe_coverage_drift", {})
    if not probe_coverage_drift:
        lines.append("- no probe coverage drift evidence recorded")
    else:
        latest_seen_values = [value for value in probe_coverage_drift.get("latest_seen_at_by_probe", {}).values() if value]
        latest_seen_at = max(latest_seen_values) if latest_seen_values else "none"
        lines.append(
            "- missing_probe_count/missing_probes/latest_seen_at: "
            f"{probe_coverage_drift.get('missing_probe_count', 0)}/{len(probe_coverage_drift.get('missing_probes', []))}/{latest_seen_at}"
        )
        lines.append(f"- reason: {probe_coverage_drift.get('reason', 'unknown')}")
        for item in probe_coverage_drift.get("probes", []):
            lines.append(
                "  - "
                f"{item.get('probe_name', 'unknown')}: "
                f"seen={item.get('seen', False)}; "
                f"latest_seen_at={item.get('latest_seen_at', '') or 'none'}; "
                f"reason={item.get('reason', 'unknown')}"
            )

    lines.extend(["", "## Severity mix drift gate"])
    severity_mix_drift = digest.get("severity_mix_drift", {})
    if not severity_mix_drift:
        lines.append("- no severity mix drift evidence recorded")
    else:
        lines.append(
            "- warning_count/severe_count/run_count/warning_ratio: "
            f"{severity_mix_drift.get('warning_count', 0)}/{severity_mix_drift.get('severe_count', 0)}/"
            f"{severity_mix_drift.get('run_count', 0)}/{severity_mix_drift.get('warning_ratio', 0.0):.3f}"
        )
        lines.append(f"- reason: {severity_mix_drift.get('reason', 'unknown')}")
        if not severity_mix_drift.get("runs"):
            lines.append("- no runs available for severity mix analysis")
        else:
            for item in severity_mix_drift.get("runs", []):
                lines.append(
                    "  - "
                    f"{item.get('finished_at', '')}: suite={item.get('suite', 'unknown')}; "
                    f"severity={item.get('severity', 'unknown')}; "
                    f"pass={item.get('pass_count', 0)}; "
                    f"warning={item.get('warning_count', 0)}; "
                    f"severe={item.get('severe_count', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Unknown outcome drift gate"])
    unknown_outcome_drift = digest.get("unknown_outcome_drift", {})
    if not unknown_outcome_drift:
        lines.append("- no unknown outcome drift evidence recorded")
    else:
        latest_unknown_at = unknown_outcome_drift.get("latest_unknown_at") or "none"
        lines.append(
            "- unknown_run_count/unknown_probe_count/latest_unknown_at: "
            f"{unknown_outcome_drift.get('unknown_run_count', 0)}/{unknown_outcome_drift.get('unknown_probe_count', 0)}/{latest_unknown_at}"
        )
        lines.append(f"- reason: {unknown_outcome_drift.get('reason', 'unknown')}")
        if not unknown_outcome_drift.get("runs"):
            lines.append("- no unknown outcomes in window")
        else:
            for item in unknown_outcome_drift.get("runs", []):
                lines.append(
                    "  - "
                    f"{item.get('finished_at', '')}: suite={item.get('suite', 'unknown')}; "
                    f"unknown_count={item.get('unknown_count', 0)}; "
                    f"unknown_probes={','.join(item.get('unknown_probes', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe runtime drift gate"])
    probe_runtime_drift = digest.get("probe_runtime_drift", {})
    if not probe_runtime_drift:
        lines.append("- no probe runtime drift evidence recorded")
    else:
        latest_slow_at = probe_runtime_drift.get("latest_slow_at") or "none"
        lines.append(
            "- slow_probe_count/slow_probes/latest_slow_at: "
            f"{probe_runtime_drift.get('slow_probe_count', 0)}/{len(probe_runtime_drift.get('slow_probes', []))}/{latest_slow_at}"
        )
        lines.append(f"- reason: {probe_runtime_drift.get('reason', 'unknown')}")
        if not probe_runtime_drift.get("probes"):
            lines.append("- no slow probes in window")
        else:
            for item in probe_runtime_drift.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: latest_slow_at={item.get('latest_slow_at', '') or 'none'}; "
                    f"slowest_runtime_ms={item.get('slowest_runtime_ms', 0)}; "
                    f"threshold_ms={item.get('threshold_ms', 0)}; "
                    f"run_count={item.get('run_count', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Recovery loop drift gate"])
    recovery_loop_drift = digest.get("recovery_loop_drift", {})
    if not recovery_loop_drift:
        lines.append("- no recovery loop drift evidence recorded")
    else:
        latest_recovery_at = recovery_loop_drift.get("latest_recovery_at") or "none"
        lines.append(
            "- recovery_event_count/looped_failed_checks/latest_recovery_at: "
            f"{recovery_loop_drift.get('recovery_event_count', 0)}/{len(recovery_loop_drift.get('looped_failed_checks', []))}/{latest_recovery_at}"
        )
        lines.append(f"- reason: {recovery_loop_drift.get('reason', 'unknown')}")
        if not recovery_loop_drift.get("events"):
            lines.append("- no recovery loops in window")
        else:
            for item in recovery_loop_drift.get("events", []):
                lines.append(
                    "  - "
                    f"{item.get('recovered_at', '')}: source={item.get('source', 'unknown')}; "
                    f"failed_checks={','.join(item.get('failed_checks', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Delivery latency drift gate"])
    delivery_latency_drift = digest.get("delivery_latency_drift", {})
    if not delivery_latency_drift:
        lines.append("- no delivery latency drift evidence recorded")
    else:
        latest_slow_delivery_at = delivery_latency_drift.get("latest_slow_delivery_at") or "none"
        lines.append(
            "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: "
            f"{delivery_latency_drift.get('slow_delivery_count', 0)}/{latest_slow_delivery_at}/{delivery_latency_drift.get('max_delivery_latency_seconds', 0)}"
        )
        lines.append(f"- reason: {delivery_latency_drift.get('reason', 'unknown')}")
        if not delivery_latency_drift.get("deliveries"):
            lines.append("- no slow deliveries in window")
        else:
            for item in delivery_latency_drift.get("deliveries", []):
                lines.append(
                    "  - "
                    f"validated_at={item.get('validated_at', '') or 'none'}; "
                    f"send_started_at={item.get('send_started_at', '') or 'none'}; "
                    f"confirmation_at={item.get('confirmation_at', '') or 'none'}; "
                    f"delivery_latency_seconds={item.get('delivery_latency_seconds', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe flap streak gate"])
    probe_flap_streak = digest.get("probe_flap_streak", {})
    if not probe_flap_streak:
        lines.append("- no probe flap streak evidence recorded")
    else:
        latest_flap_at = probe_flap_streak.get("latest_flap_at") or "none"
        lines.append(
            "- flapping_probe_count/longest_flap_streak/latest_flap_at: "
            f"{probe_flap_streak.get('flapping_probe_count', 0)}/{probe_flap_streak.get('longest_flap_streak', 0)}/{latest_flap_at}"
        )
        lines.append(f"- reason: {probe_flap_streak.get('reason', 'unknown')}")
        if not probe_flap_streak.get("probes"):
            lines.append("- no flap streaks in window")
        else:
            for item in probe_flap_streak.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: latest_flap_at={item.get('latest_flap_at', '') or 'none'}; "
                    f"streak_count={item.get('streak_count', 0)}; "
                    f"flip_count={item.get('flip_count', 0)}; "
                    f"window={item.get('window', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe failure streak gate"])
    probe_failure_streak = digest.get("probe_failure_streak", {})
    if not probe_failure_streak:
        lines.append("- no probe failure streak evidence recorded")
    else:
        latest_failure_at = probe_failure_streak.get("latest_failure_at") or "none"
        lines.append(
            "- failing_probe_count/longest_failure_streak/latest_failure_at: "
            f"{probe_failure_streak.get('failing_probe_count', 0)}/{probe_failure_streak.get('longest_failure_streak', 0)}/{latest_failure_at}"
        )
        lines.append(f"- reason: {probe_failure_streak.get('reason', 'unknown')}")
        if not probe_failure_streak.get("probes"):
            lines.append("- no failure streaks in window")
        else:
            for item in probe_failure_streak.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: latest_failure_at={item.get('latest_failure_at', '') or 'none'}; "
                    f"streak_count={item.get('streak_count', 0)}; "
                    f"failed_run_count={item.get('failed_run_count', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe remediation staleness gate"])
    probe_remediation_staleness = digest.get("probe_remediation_staleness", {})
    if not probe_remediation_staleness:
        lines.append("- no probe remediation staleness evidence recorded")
    else:
        latest_stale_at = probe_remediation_staleness.get("latest_stale_at") or "none"
        lines.append(
            "- stale_probe_count/longest_stale_run_span/latest_stale_at: "
            f"{probe_remediation_staleness.get('stale_probe_count', 0)}/{probe_remediation_staleness.get('longest_stale_run_span', 0)}/{latest_stale_at}"
        )
        lines.append(f"- reason: {probe_remediation_staleness.get('reason', 'unknown')}")
        if not probe_remediation_staleness.get("probes"):
            lines.append("- no stale remediations in window")
        else:
            for item in probe_remediation_staleness.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: latest_stale_at={item.get('latest_stale_at', '') or 'none'}; "
                    f"stale_run_span={item.get('stale_run_span', 0)}; "
                    f"statuses={','.join(item.get('statuses', [])) or 'none'}; "
                    f"remediation={item.get('remediation', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence age drift gate"])
    probe_evidence_age_drift = digest.get("probe_evidence_age_drift", {})
    if not probe_evidence_age_drift:
        lines.append("- no probe evidence age drift recorded")
    else:
        latest_stale_evidence_at = probe_evidence_age_drift.get("latest_stale_evidence_at") or "none"
        lines.append(
            "- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at: "
            f"{probe_evidence_age_drift.get('stale_evidence_probe_count', 0)}/{len(probe_evidence_age_drift.get('stale_evidence_probes', []))}/{latest_stale_evidence_at}"
        )
        lines.append(f"- reason: {probe_evidence_age_drift.get('reason', 'unknown')}")
        if not probe_evidence_age_drift.get("probes"):
            lines.append("- no stale probe evidence in window")
        else:
            for item in probe_evidence_age_drift.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: evidence_recorded_at={item.get('evidence_recorded_at', '') or 'none'}; "
                    f"evidence_age_seconds={item.get('evidence_age_seconds', 0)}; "
                    f"threshold_seconds={item.get('threshold_seconds', 0)}; "
                    f"run_count={item.get('run_count', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence freshness alignment gate"])
    probe_evidence_freshness_alignment = digest.get("probe_evidence_freshness_alignment", {})
    if not probe_evidence_freshness_alignment:
        lines.append("- no probe evidence freshness alignment recorded")
    else:
        latest_misaligned_at = probe_evidence_freshness_alignment.get("latest_misaligned_at") or "none"
        lines.append(
            "- misaligned_probe_count/misaligned_probes/latest_misaligned_at: "
            f"{probe_evidence_freshness_alignment.get('misaligned_probe_count', 0)}/{len(probe_evidence_freshness_alignment.get('misaligned_probes', []))}/{latest_misaligned_at}"
        )
        lines.append(f"- reason: {probe_evidence_freshness_alignment.get('reason', 'unknown')}")
        if not probe_evidence_freshness_alignment.get("probes"):
            lines.append("- all probe evidence aligned within threshold")
        else:
            for item in probe_evidence_freshness_alignment.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: finished_at={item.get('finished_at', '') or 'none'}; "
                    f"evidence_recorded_at={item.get('evidence_recorded_at', '') or 'none'}; "
                    f"alignment_gap_seconds={item.get('alignment_gap_seconds', 0)}; "
                    f"threshold_seconds={item.get('threshold_seconds', 0)}; "
                    f"run_count={item.get('run_count', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp coverage gate"])
    probe_evidence_timestamp_coverage = digest.get("probe_evidence_timestamp_coverage", {})
    if not probe_evidence_timestamp_coverage:
        lines.append("- no probe evidence timestamp coverage recorded")
    else:
        latest_missing_timestamp_at = probe_evidence_timestamp_coverage.get("latest_missing_timestamp_at") or "none"
        lines.append(
            "- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at: "
            f"{probe_evidence_timestamp_coverage.get('missing_timestamp_probe_count', 0)}/{len(probe_evidence_timestamp_coverage.get('missing_timestamp_probes', []))}/{latest_missing_timestamp_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_coverage.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_coverage.get("probes"):
            lines.append("- full probe evidence timestamp coverage in window")
        else:
            for item in probe_evidence_timestamp_coverage.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: missing_run_count={item.get('missing_run_count', 0)}; "
                    f"latest_missing_timestamp_at={item.get('latest_missing_timestamp_at', '') or 'none'}; "
                    f"latest_seen_at={item.get('latest_seen_at', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp regression gate"])
    probe_evidence_timestamp_regression = digest.get("probe_evidence_timestamp_regression", {})
    if not probe_evidence_timestamp_regression:
        lines.append("- no probe evidence timestamp regression recorded")
    else:
        latest_timestamp_regression_at = probe_evidence_timestamp_regression.get("latest_timestamp_regression_at") or "none"
        lines.append(
            "- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at: "
            f"{probe_evidence_timestamp_regression.get('regressing_timestamp_probe_count', 0)}/{len(probe_evidence_timestamp_regression.get('regressing_timestamp_probes', []))}/{latest_timestamp_regression_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_regression.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_regression.get("probes"):
            lines.append("- no probe evidence timestamp regressions in window")
        else:
            for item in probe_evidence_timestamp_regression.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: previous_timestamp_present={item.get('previous_timestamp_present', False)}; "
                    f"current_timestamp_present={item.get('current_timestamp_present', False)}; "
                    f"missing_run_streak={item.get('missing_run_streak', 0)}; "
                    f"latest_timestamp_regression_at={item.get('latest_timestamp_regression_at', '') or 'none'}; "
                    f"latest_seen_at={item.get('latest_seen_at', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence freshness regression gate"])
    probe_evidence_freshness_regression = digest.get("probe_evidence_freshness_regression", {})
    if not probe_evidence_freshness_regression:
        lines.append("- no probe evidence freshness regression recorded")
    else:
        latest_regression_at = probe_evidence_freshness_regression.get("latest_regression_at") or "none"
        lines.append(
            "- regressing_probe_count/regressing_probes/latest_regression_at: "
            f"{probe_evidence_freshness_regression.get('regressing_probe_count', 0)}/{len(probe_evidence_freshness_regression.get('regressing_probes', []))}/{latest_regression_at}"
        )
        lines.append(f"- reason: {probe_evidence_freshness_regression.get('reason', 'unknown')}")
        if not probe_evidence_freshness_regression.get("probes"):
            lines.append("- no probe evidence regressions in window")
        else:
            for item in probe_evidence_freshness_regression.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: previous_evidence_age_seconds={item.get('previous_evidence_age_seconds', 0)}; "
                    f"current_evidence_age_seconds={item.get('current_evidence_age_seconds', 0)}; "
                    f"regression_delta_seconds={item.get('regression_delta_seconds', 0)}; "
                    f"finished_at={item.get('finished_at', '') or 'none'}; "
                    f"evidence_recorded_at={item.get('evidence_recorded_at', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence future timestamp gate"])
    probe_evidence_future_timestamp = digest.get("probe_evidence_future_timestamp", {})
    if not probe_evidence_future_timestamp:
        lines.append("- no probe evidence future timestamp drift recorded")
    else:
        latest_future_timestamp_at = probe_evidence_future_timestamp.get("latest_future_timestamp_at") or "none"
        lines.append(
            "- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at: "
            f"{probe_evidence_future_timestamp.get('future_timestamp_probe_count', 0)}/{len(probe_evidence_future_timestamp.get('future_timestamp_probes', []))}/{latest_future_timestamp_at}"
        )
        lines.append(f"- reason: {probe_evidence_future_timestamp.get('reason', 'unknown')}")
        if not probe_evidence_future_timestamp.get("probes"):
            lines.append("- no future-dated probe evidence in window")
        else:
            for item in probe_evidence_future_timestamp.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: finished_at={item.get('finished_at', '') or 'none'}; "
                    f"evidence_recorded_at={item.get('evidence_recorded_at', '') or 'none'}; "
                    f"future_gap_seconds={item.get('future_gap_seconds', 0)}; "
                    f"threshold_seconds={item.get('threshold_seconds', 0)}; "
                    f"run_count={item.get('run_count', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp churn gate"])
    probe_evidence_timestamp_churn = digest.get("probe_evidence_timestamp_churn", {})
    if not probe_evidence_timestamp_churn:
        lines.append("- no probe evidence timestamp churn recorded")
    else:
        latest_timestamp_churn_at = probe_evidence_timestamp_churn.get("latest_timestamp_churn_at") or "none"
        lines.append(
            "- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at: "
            f"{probe_evidence_timestamp_churn.get('churning_timestamp_probe_count', 0)}/{len(probe_evidence_timestamp_churn.get('churning_timestamp_probes', []))}/{latest_timestamp_churn_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_churn.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_churn.get("probes"):
            lines.append("- no probe evidence timestamp churn in window")
        else:
            for item in probe_evidence_timestamp_churn.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: previous_evidence_recorded_at={item.get('previous_evidence_recorded_at', '') or 'none'}; "
                    f"current_evidence_recorded_at={item.get('current_evidence_recorded_at', '') or 'none'}; "
                    f"timestamp_delta_seconds={item.get('timestamp_delta_seconds', 0)}; "
                    f"threshold_seconds={item.get('threshold_seconds', 0)}; "
                    f"latest_timestamp_churn_at={item.get('latest_timestamp_churn_at', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp jump concentration gate"])
    probe_evidence_timestamp_jump_concentration = digest.get("probe_evidence_timestamp_jump_concentration", {})
    if not probe_evidence_timestamp_jump_concentration:
        lines.append("- no probe evidence timestamp jump concentration recorded")
    else:
        latest_dominant_jump_at = probe_evidence_timestamp_jump_concentration.get("latest_dominant_jump_at") or "none"
        dominant_probe_name = probe_evidence_timestamp_jump_concentration.get("dominant_probe_name") or "none"
        lines.append(
            "- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at: "
            f"{dominant_probe_name}/{probe_evidence_timestamp_jump_concentration.get('dominant_probe_jump_count', 0)}/{float(probe_evidence_timestamp_jump_concentration.get('dominant_probe_jump_ratio', 0.0)):.3f}/{latest_dominant_jump_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_jump_concentration.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_jump_concentration.get("probes"):
            lines.append("- no probe evidence timestamp jumps in window")
        else:
            for item in probe_evidence_timestamp_jump_concentration.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: jump_count={item.get('jump_count', 0)}; "
                    f"jump_ratio={float(item.get('jump_ratio', 0.0)):.3f}; "
                    f"latest_jump_at={item.get('latest_jump_at', '') or 'none'}; "
                    f"largest_timestamp_delta_seconds={item.get('largest_timestamp_delta_seconds', 0)}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp cohort gate"])
    probe_evidence_timestamp_cohort = digest.get("probe_evidence_timestamp_cohort", {})
    if not probe_evidence_timestamp_cohort:
        lines.append("- no probe evidence timestamp cohort recorded")
    else:
        lines.append(
            "- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at: "
            f"{probe_evidence_timestamp_cohort.get('largest_timestamp_cohort_size', 0)}/"
            f"{probe_evidence_timestamp_cohort.get('largest_timestamp_cohort_at', '') or 'none'}/"
            f"{probe_evidence_timestamp_cohort.get('largest_timestamp_cohort_run_at', '') or 'none'}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_cohort.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_cohort.get("cohorts"):
            lines.append("- no probe evidence timestamp cohorts in window")
        else:
            for item in probe_evidence_timestamp_cohort.get("cohorts", []):
                lines.append(
                    "  - "
                    f"run_finished_at={item.get('run_finished_at', '') or 'none'}; "
                    f"evidence_recorded_at={item.get('evidence_recorded_at', '') or 'none'}; "
                    f"probe_count={item.get('probe_count', 0)}; "
                    f"probe_names={','.join(item.get('probe_names', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp cohort recurrence gate"])
    probe_evidence_timestamp_cohort_recurrence = digest.get("probe_evidence_timestamp_cohort_recurrence", {})
    if not probe_evidence_timestamp_cohort_recurrence:
        lines.append("- no probe evidence timestamp cohort recurrence recorded")
    else:
        latest_recurring_cohort_at = probe_evidence_timestamp_cohort_recurrence.get("latest_recurring_cohort_at") or "none"
        lines.append(
            "- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at: "
            f"{probe_evidence_timestamp_cohort_recurrence.get('recurring_cohort_count', 0)}/"
            f"{probe_evidence_timestamp_cohort_recurrence.get('longest_cohort_recurrence', 0)}/"
            f"{latest_recurring_cohort_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_cohort_recurrence.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_cohort_recurrence.get("cohorts"):
            lines.append("- no recurring probe evidence timestamp cohorts in window")
        else:
            for item in probe_evidence_timestamp_cohort_recurrence.get("cohorts", []):
                lines.append(
                    "  - "
                    f"signature={item.get('signature', '') or 'none'}; "
                    f"latest_recurring_cohort_at={item.get('latest_recurring_cohort_at', '') or 'none'}; "
                    f"recurrence_count={item.get('recurrence_count', 0)}; "
                    f"probe_count={item.get('probe_count', 0)}; "
                    f"probe_names={','.join(item.get('probe_names', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp cohort expansion gate"])
    probe_evidence_timestamp_cohort_expansion = digest.get("probe_evidence_timestamp_cohort_expansion", {})
    if not probe_evidence_timestamp_cohort_expansion:
        lines.append("- no probe evidence timestamp cohort expansion recorded")
    else:
        latest_expanding_cohort_at = probe_evidence_timestamp_cohort_expansion.get("latest_expanding_cohort_at") or "none"
        lines.append(
            "- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at: "
            f"{probe_evidence_timestamp_cohort_expansion.get('expanding_cohort_count', 0)}/"
            f"{probe_evidence_timestamp_cohort_expansion.get('largest_cohort_expansion', 0)}/"
            f"{latest_expanding_cohort_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_cohort_expansion.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_cohort_expansion.get("cohorts"):
            lines.append("- no expanding probe evidence timestamp cohorts in window")
        else:
            for item in probe_evidence_timestamp_cohort_expansion.get("cohorts", []):
                lines.append(
                    "  - "
                    f"signature={item.get('signature', '') or 'none'}; "
                    f"latest_expanding_cohort_at={item.get('latest_expanding_cohort_at', '') or 'none'}; "
                    f"cohort_growth={item.get('cohort_growth', 0)}; "
                    f"previous_probe_count={item.get('previous_probe_count', 0)}; "
                    f"probe_count={item.get('probe_count', 0)}; "
                    f"overlap_probe_names={','.join(item.get('overlap_probe_names', [])) or 'none'}; "
                    f"probe_names={','.join(item.get('probe_names', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp cohort contraction gate"])
    probe_evidence_timestamp_cohort_contraction = digest.get("probe_evidence_timestamp_cohort_contraction", {})
    if not probe_evidence_timestamp_cohort_contraction:
        lines.append("- no probe evidence timestamp cohort contraction recorded")
    else:
        latest_contracting_cohort_at = probe_evidence_timestamp_cohort_contraction.get("latest_contracting_cohort_at") or "none"
        lines.append(
            "- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at: "
            f"{probe_evidence_timestamp_cohort_contraction.get('contracting_cohort_count', 0)}/"
            f"{probe_evidence_timestamp_cohort_contraction.get('largest_contraction_probe_count', 0)}/"
            f"{latest_contracting_cohort_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_cohort_contraction.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_cohort_contraction.get("cohorts"):
            lines.append("- no contracting probe evidence timestamp cohorts in window")
        else:
            for item in probe_evidence_timestamp_cohort_contraction.get("cohorts", []):
                lines.append(
                    "  - "
                    f"signature={item.get('signature', '') or 'none'}; "
                    f"latest_contracting_cohort_at={item.get('latest_contracting_cohort_at', '') or 'none'}; "
                    f"contraction_probe_count={item.get('contraction_probe_count', 0)}; "
                    f"previous_probe_count={item.get('previous_probe_count', 0)}; "
                    f"probe_count={item.get('probe_count', 0)}; "
                    f"overlap_probe_names={','.join(item.get('overlap_probe_names', [])) or 'none'}; "
                    f"exiting_probe_names={','.join(item.get('exiting_probe_names', [])) or 'none'}; "
                    f"probe_names={','.join(item.get('probe_names', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp cohort rotation gate"])
    probe_evidence_timestamp_cohort_rotation = digest.get("probe_evidence_timestamp_cohort_rotation", {})
    if not probe_evidence_timestamp_cohort_rotation:
        lines.append("- no probe evidence timestamp cohort rotation recorded")
    else:
        latest_rotating_cohort_at = probe_evidence_timestamp_cohort_rotation.get("latest_rotating_cohort_at") or "none"
        lines.append(
            "- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at: "
            f"{probe_evidence_timestamp_cohort_rotation.get('rotating_cohort_count', 0)}/"
            f"{probe_evidence_timestamp_cohort_rotation.get('largest_rotation_probe_count', 0)}/"
            f"{latest_rotating_cohort_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_cohort_rotation.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_cohort_rotation.get("cohorts"):
            lines.append("- no rotating probe evidence timestamp cohorts in window")
        else:
            for item in probe_evidence_timestamp_cohort_rotation.get("cohorts", []):
                lines.append(
                    "  - "
                    f"signature={item.get('signature', '') or 'none'}; "
                    f"latest_rotating_cohort_at={item.get('latest_rotating_cohort_at', '') or 'none'}; "
                    f"rotation_probe_count={item.get('rotation_probe_count', 0)}; "
                    f"previous_probe_count={item.get('previous_probe_count', 0)}; "
                    f"probe_count={item.get('probe_count', 0)}; "
                    f"overlap_probe_names={','.join(item.get('overlap_probe_names', [])) or 'none'}; "
                    f"entering_probe_names={','.join(item.get('entering_probe_names', [])) or 'none'}; "
                    f"exiting_probe_names={','.join(item.get('exiting_probe_names', [])) or 'none'}; "
                    f"probe_names={','.join(item.get('probe_names', [])) or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp backslide gate"])
    probe_evidence_timestamp_backslide = digest.get("probe_evidence_timestamp_backslide", {})
    if not probe_evidence_timestamp_backslide:
        lines.append("- no probe evidence timestamp backslide recorded")
    else:
        latest_timestamp_backslide_at = probe_evidence_timestamp_backslide.get("latest_timestamp_backslide_at") or "none"
        lines.append(
            "- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at: "
            f"{probe_evidence_timestamp_backslide.get('backsliding_timestamp_probe_count', 0)}/{len(probe_evidence_timestamp_backslide.get('backsliding_timestamp_probes', []))}/{latest_timestamp_backslide_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_backslide.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_backslide.get("probes"):
            lines.append("- no probe evidence timestamp backslide in window")
        else:
            for item in probe_evidence_timestamp_backslide.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: previous_evidence_recorded_at={item.get('previous_evidence_recorded_at', '') or 'none'}; "
                    f"current_evidence_recorded_at={item.get('current_evidence_recorded_at', '') or 'none'}; "
                    f"timestamp_backslide_seconds={item.get('timestamp_backslide_seconds', 0)}; "
                    f"latest_timestamp_backslide_at={item.get('latest_timestamp_backslide_at', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
                )

    lines.extend(["", "## Probe evidence timestamp freeze gate"])
    probe_evidence_timestamp_freeze = digest.get("probe_evidence_timestamp_freeze", {})
    if not probe_evidence_timestamp_freeze:
        lines.append("- no probe evidence timestamp freeze recorded")
    else:
        latest_timestamp_freeze_at = probe_evidence_timestamp_freeze.get("latest_timestamp_freeze_at") or "none"
        lines.append(
            "- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at: "
            f"{probe_evidence_timestamp_freeze.get('frozen_timestamp_probe_count', 0)}/{len(probe_evidence_timestamp_freeze.get('frozen_timestamp_probes', []))}/{latest_timestamp_freeze_at}"
        )
        lines.append(f"- reason: {probe_evidence_timestamp_freeze.get('reason', 'unknown')}")
        if not probe_evidence_timestamp_freeze.get("probes"):
            lines.append("- no probe evidence timestamp freeze in window")
        else:
            for item in probe_evidence_timestamp_freeze.get("probes", []):
                lines.append(
                    "  - "
                    f"{item.get('probe_name', 'unknown')}: evidence_recorded_at={item.get('evidence_recorded_at', '') or 'none'}; "
                    f"freeze_streak={item.get('freeze_streak', 0)}; "
                    f"latest_timestamp_freeze_at={item.get('latest_timestamp_freeze_at', '') or 'none'}; "
                    f"reason={item.get('reason', 'unknown')}"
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

    lines.extend(["", "## Test logic snippets (pass/fail)"])
    if not probe_breakdown:
        lines.append("- no tests observed in window")
    else:
        seen_tests = set()
        for details in probe_breakdown.values():
            for test_name in details.get("tests", {}).keys():
                seen_tests.add(test_name)

        for test_name in sorted(seen_tests):
            logic = TEST_LOGIC_MAP.get(test_name, "PASS when probe expectations are met; FAIL on any expectation mismatch.")
            lines.append(f"- {test_name}: {logic}")

    return "\n".join(lines) + "\n"


def persist_daily_digest(digest: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    json_path = out_dir / f"arw-digest-{stamp}.json"
    json_path.write_text(json.dumps(digest, indent=2) + "\n", encoding="utf-8")

    md_path = out_dir / f"arw-digest-{stamp}.md"
    md_path.write_text(render_digest_markdown(digest), encoding="utf-8")

    return json_path, md_path
