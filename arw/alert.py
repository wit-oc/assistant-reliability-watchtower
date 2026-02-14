from __future__ import annotations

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


def build_immediate_alert(summary: RunSummary) -> dict[str, Any] | None:
    """Return severe-regression alert payload, or None when no severe regression."""
    severity = _severity_from_summary(summary)
    if severity != "severe":
        return None

    failed = [r for r in summary.results if r.status is ProbeStatus.FAIL]
    top = failed[0]

    return {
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

    lines.extend(
        [
            "",
            "## Best next action",
            f"- {alert['best_next_action']}",
        ]
    )

    return "\n".join(lines) + "\n"


def persist_immediate_alert(alert: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    json_path = out_dir / f"arw-alert-{stamp}.json"
    json_path.write_text(json.dumps(alert, indent=2) + "\n", encoding="utf-8")

    md_path = out_dir / f"arw-alert-{stamp}.md"
    md_path.write_text(render_immediate_alert_markdown(alert), encoding="utf-8")

    return json_path, md_path
