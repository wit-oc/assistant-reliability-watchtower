from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .types import ProbeStatus, RunSummary


def _severity_from_summary(summary: RunSummary) -> str:
    counts = summary.to_dict()["counts"]
    if counts["fail"] > 0:
        return "severe"
    if counts["degraded"] > 0:
        return "warning"
    return "healthy"


def _normalize_probe_names(failed_probes: list[dict[str, Any]]) -> list[str]:
    names = [str(probe.get("name", "")).strip() for probe in failed_probes]
    return sorted(name for name in names if name)


def _stable_alert_fingerprint_payload(alert: dict[str, Any]) -> dict[str, Any]:
    failed_probe_names = _normalize_probe_names(alert.get("failed_probes", []))
    return {
        "suite": alert.get("suite", ""),
        "severity": alert.get("severity", ""),
        "failed_probe_names": failed_probe_names,
        "what_changed": alert.get("what_changed", ""),
        "best_next_action": alert.get("best_next_action", ""),
    }


def compute_alert_dedup(
    candidate_alert: dict[str, Any],
    *,
    last_alert_at: str = "",
    last_fingerprint: str = "",
    cooldown_seconds: int = 10800,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return deterministic dedup state for a candidate severe alert.

    Fail-closed behavior: missing/unparseable prior metadata never suppresses the candidate.
    """
    fingerprint_payload = _stable_alert_fingerprint_payload(candidate_alert)
    fingerprint = hashlib.sha256(
        json.dumps(fingerprint_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    dedup = {
        "fingerprint": fingerprint,
        "duplicate": False,
        "cooldown_seconds": cooldown_seconds,
        "last_alert_at": last_alert_at or "",
        "suppressed": False,
        "reason": "first_severe_alert",
    }

    if not last_alert_at and not last_fingerprint:
        return dedup

    if not last_alert_at or not last_fingerprint:
        dedup["reason"] = "metadata_unavailable"
        return dedup

    try:
        prior_at = datetime.fromisoformat(last_alert_at)
    except ValueError:
        dedup["reason"] = "metadata_unavailable"
        return dedup

    if prior_at.tzinfo is None:
        dedup["reason"] = "metadata_unavailable"
        return dedup

    duplicate = last_fingerprint == fingerprint
    dedup["duplicate"] = duplicate
    if not duplicate:
        dedup["reason"] = "changed_fingerprint"
        return dedup

    current_time = now if now is not None else datetime.now(timezone.utc)
    elapsed_seconds = max(0, int((current_time - prior_at).total_seconds()))
    if elapsed_seconds <= cooldown_seconds:
        dedup["suppressed"] = True
        dedup["reason"] = "within_cooldown_duplicate"
        return dedup

    dedup["reason"] = "outside_cooldown"
    return dedup


def build_immediate_alert(
    summary: RunSummary,
    *,
    last_alert_at: str = "",
    last_fingerprint: str = "",
    cooldown_seconds: int = 10800,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    """Return severe-regression alert payload, or None when no severe regression."""
    severity = _severity_from_summary(summary)
    if severity != "severe":
        return None

    failed = [r for r in summary.results if r.status is ProbeStatus.FAIL]
    top = failed[0]

    alert = {
        "kind": "immediate_alert",
        "severity": "severe",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "suite": summary.suite,
        "source_run": {
            "started_at": summary.started_at,
            "finished_at": summary.finished_at,
        },
        "what_changed": f"Probe `{top.name}` regressed to fail state.",
        "user_visible_impact": top.impact,
        "confidence": top.confidence,
        "repro_steps": [
            f"Run: python3 -m arw.run --suite {summary.suite} --out-dir artifacts/arw",
            f"Inspect failed probe: {top.name}",
            "Review probe evidence payload for mismatch details",
        ],
        "best_next_action": top.suggested_remediation,
        "failed_probes": [
            {
                "name": r.name,
                "impact": r.impact,
                "confidence": r.confidence,
                "suggested_remediation": r.suggested_remediation,
                "evidence": r.evidence,
            }
            for r in failed
        ],
    }
    alert["dedup"] = compute_alert_dedup(
        alert,
        last_alert_at=last_alert_at,
        last_fingerprint=last_fingerprint,
        cooldown_seconds=cooldown_seconds,
        now=now,
    )
    return alert


def render_immediate_alert_markdown(alert: dict[str, Any]) -> str:
    lines = [
        "# ARW Immediate Alert",
        "",
        f"- Severity: {alert['severity']}",
        f"- Generated: {alert['generated_at']}",
        f"- Suite: {alert['suite']}",
        "",
        "## What changed",
        f"- {alert['what_changed']}",
        "",
        "## User-visible impact",
        f"- {alert['user_visible_impact']}",
        "",
        "## Confidence",
        f"- {alert['confidence']}",
        "",
        "## Repro steps",
    ]
    for step in alert["repro_steps"]:
        lines.append(f"- {step}")

    dedup = alert.get("dedup", {})
    lines.extend(
        [
            "",
            "## Best next action",
            f"- {alert['best_next_action']}",
            "",
            "## Deduplication gate",
            "- fingerprint/cooldown/last_alert_at/reason: "
            + "/".join(
                [
                    str(dedup.get("fingerprint", "")),
                    str(dedup.get("cooldown_seconds", "")),
                    str(dedup.get("last_alert_at", "")),
                    str(dedup.get("reason", "")),
                ]
            ),
        ]
    )

    return "\n".join(lines) + "\n"


def _load_latest_severe_alert_payload(out_dir: Path) -> tuple[Path | None, dict[str, Any] | None]:
    latest_path: Path | None = None
    latest_payload: dict[str, Any] | None = None
    latest_generated_at = ""

    for candidate in sorted(out_dir.glob("arw-alert-*.json")):
        try:
            payload = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if payload.get("kind") != "immediate_alert" or payload.get("severity") != "severe":
            continue
        generated_at = str(payload.get("generated_at", ""))
        if generated_at >= latest_generated_at:
            latest_generated_at = generated_at
            latest_path = candidate
            latest_payload = payload if isinstance(payload, dict) else None

    return latest_path, latest_payload


def load_latest_severe_alert_metadata(out_dir: Path) -> dict[str, str]:
    latest_path, latest_payload = _load_latest_severe_alert_payload(out_dir)
    if latest_path is None or latest_payload is None:
        return {"last_alert_at": "", "last_fingerprint": ""}

    dedup = latest_payload.get("dedup", {})
    return {
        "last_alert_at": str(latest_payload.get("generated_at", "")),
        "last_fingerprint": str(dedup.get("fingerprint", "")),
    }


def load_latest_severe_alert_artifacts(out_dir: Path) -> dict[str, str]:
    latest_path, latest_payload = _load_latest_severe_alert_payload(out_dir)
    if latest_path is None or latest_payload is None:
        return {"json_path": "", "markdown_path": ""}

    md_path = latest_path.with_suffix(".md")
    if not md_path.is_file():
        return {"json_path": "", "markdown_path": ""}

    return {
        "json_path": str(latest_path),
        "markdown_path": str(md_path),
    }


def persist_suppressed_alert_evidence(alert: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    evidence_path = out_dir / f"arw-dedup-suppressed-{stamp}.json"
    evidence = {
        "kind": "immediate_alert_dedup_evidence",
        "generated_at": alert.get("generated_at", ""),
        "suite": alert.get("suite", ""),
        "severity": alert.get("severity", ""),
        "source_run": alert.get("source_run", {}),
        "dedup": alert.get("dedup", {}),
        "failed_probe_names": _normalize_probe_names(alert.get("failed_probes", [])),
    }
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    return evidence_path


def persist_immediate_alert(alert: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    json_path = out_dir / f"arw-alert-{stamp}.json"
    json_path.write_text(json.dumps(alert, indent=2) + "\n", encoding="utf-8")

    md_path = out_dir / f"arw-alert-{stamp}.md"
    md_path.write_text(render_immediate_alert_markdown(alert), encoding="utf-8")

    return json_path, md_path
