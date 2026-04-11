from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


_REQUIRED_DIGEST_JSON_FIELDS = {
    "validation_gate": ["passed", "failed_checks", "checks", "artifact", "evidence"],
    "operator_summary": [
        "status_line",
        "severity",
        "freshness_state",
        "validation_state",
        "unstable_probe_count",
        "suppressed_severe_alert_count",
        "validation_drift_failure_count",
        "alert_escalation_streak",
        "missing_probe_count",
        "warning_run_count",
        "warning_ratio",
        "unknown_run_count",
        "unknown_probe_count",
        "slow_probe_count",
        "slowest_probe_ms",
        "recovery_loop_count",
        "looped_check_count",
        "slow_delivery_count",
        "slowest_delivery_seconds",
        "flapping_probe_count",
        "longest_flap_streak",
        "failing_probe_count",
        "longest_failure_streak",
        "stale_remediation_count",
        "longest_stale_run_span",
        "stale_probe_evidence_count",
        "oldest_probe_evidence_seconds",
        "misaligned_probe_evidence_count",
        "largest_alignment_gap_seconds",
        "missing_timestamp_probe_count",
        "regressing_timestamp_probe_count",
        "largest_missing_run_streak",
        "regressing_probe_evidence_count",
        "largest_evidence_regression_delta_seconds",
        "future_probe_evidence_count",
        "largest_future_gap_seconds",
        "churning_timestamp_probe_count",
        "largest_timestamp_delta_seconds",
        "dominant_timestamp_jump_probe",
        "dominant_timestamp_jump_ratio",
        "largest_timestamp_cohort",
        "timestamp_cohort_at",
        "recurring_timestamp_cohort_count",
        "longest_timestamp_cohort_recurrence",
        "expanding_timestamp_cohort_count",
        "largest_timestamp_cohort_expansion",
        "contracting_timestamp_cohort_count",
        "largest_timestamp_cohort_contraction",
        "rotating_timestamp_cohort_count",
        "largest_timestamp_cohort_rotation",
        "backsliding_timestamp_probe_count",
        "largest_timestamp_backslide_seconds",
        "frozen_timestamp_probe_count",
        "largest_timestamp_freeze_streak",
        "failed_validation_checks",
        "checks",
    ],
    "freshness": ["fresh", "latest_run_age_seconds", "max_age_seconds", "source_count", "reason"],
    "suppressed_alerts": ["count", "latest_suppressed_at", "active_fingerprints", "suppressed_alerts", "reason"],
    "validation_drift": ["count", "latest_failed_at", "active_failed_checks", "failures", "reason"],
    "alert_escalation": ["longest_active_streak", "latest_severe_at", "active_fingerprints", "streaks", "reason"],
    "probe_coverage_drift": [
        "missing_probe_count",
        "missing_probes",
        "latest_seen_at_by_probe",
        "probes",
        "reason",
    ],
    "severity_mix_drift": [
        "run_count",
        "healthy_count",
        "warning_count",
        "severe_count",
        "warning_ratio",
        "runs",
        "reason",
    ],
    "unknown_outcome_drift": [
        "run_count",
        "unknown_run_count",
        "unknown_probe_count",
        "latest_unknown_at",
        "runs",
        "reason",
    ],
    "probe_runtime_drift": [
        "slow_probe_count",
        "slow_probes",
        "latest_slow_at",
        "slowest_probe_ms",
        "probes",
        "reason",
    ],
    "recovery_loop_drift": [
        "recovery_event_count",
        "looped_failed_checks",
        "latest_recovery_at",
        "events",
        "reason",
    ],
    "delivery_latency_drift": [
        "slow_delivery_count",
        "latest_slow_delivery_at",
        "max_delivery_latency_seconds",
        "slowest_delivery_seconds",
        "deliveries",
        "reason",
    ],
    "probe_flap_streak": [
        "flapping_probe_count",
        "longest_flap_streak",
        "latest_flap_at",
        "probes",
        "reason",
    ],
    "probe_failure_streak": [
        "failing_probe_count",
        "longest_failure_streak",
        "latest_failure_at",
        "probes",
        "reason",
    ],
    "probe_remediation_staleness": [
        "stale_probe_count",
        "longest_stale_run_span",
        "latest_stale_at",
        "probes",
        "reason",
    ],
    "probe_evidence_age_drift": [
        "stale_evidence_probe_count",
        "stale_evidence_probes",
        "latest_stale_evidence_at",
        "max_probe_evidence_age_seconds",
        "oldest_probe_evidence_seconds",
        "probes",
        "reason",
    ],
    "probe_evidence_freshness_alignment": [
        "misaligned_probe_count",
        "misaligned_probes",
        "latest_misaligned_at",
        "max_alignment_gap_seconds",
        "largest_alignment_gap_seconds",
        "probes",
        "reason",
    ],
    "probe_evidence_timestamp_coverage": [
        "missing_timestamp_probe_count",
        "missing_timestamp_probes",
        "latest_missing_timestamp_at",
        "probes",
        "reason",
    ],
    "probe_evidence_timestamp_regression": [
        "regressing_timestamp_probe_count",
        "regressing_timestamp_probes",
        "latest_timestamp_regression_at",
        "largest_missing_run_streak",
        "probes",
        "reason",
    ],
    "probe_evidence_freshness_regression": [
        "regressing_probe_count",
        "regressing_probes",
        "latest_regression_at",
        "largest_regression_delta_seconds",
        "probes",
        "reason",
    ],
    "probe_evidence_future_timestamp": [
        "future_timestamp_probe_count",
        "future_timestamp_probes",
        "latest_future_timestamp_at",
        "largest_future_gap_seconds",
        "probes",
        "reason",
    ],
    "probe_evidence_timestamp_churn": [
        "churning_timestamp_probe_count",
        "churning_timestamp_probes",
        "latest_timestamp_churn_at",
        "largest_timestamp_delta_seconds",
        "probes",
        "reason",
    ],
    "probe_evidence_timestamp_jump_concentration": [
        "dominant_probe_name",
        "dominant_probe_jump_count",
        "dominant_probe_jump_ratio",
        "latest_dominant_jump_at",
        "probes",
        "reason",
    ],
    "probe_evidence_timestamp_cohort": [
        "largest_timestamp_cohort_size",
        "largest_timestamp_cohort_at",
        "largest_timestamp_cohort_run_at",
        "cohort_probe_names",
        "cohorts",
        "reason",
    ],
    "probe_evidence_timestamp_cohort_recurrence": [
        "recurring_cohort_count",
        "longest_cohort_recurrence",
        "latest_recurring_cohort_at",
        "dominant_recurring_cohort",
        "cohorts",
        "reason",
    ],
    "probe_evidence_timestamp_cohort_expansion": [
        "expanding_cohort_count",
        "largest_cohort_expansion",
        "latest_expanding_cohort_at",
        "dominant_expanding_cohort",
        "cohorts",
        "reason",
    ],
    "probe_evidence_timestamp_cohort_contraction": [
        "contracting_cohort_count",
        "largest_contraction_probe_count",
        "latest_contracting_cohort_at",
        "dominant_contracting_cohort",
        "cohorts",
        "reason",
    ],
    "probe_evidence_timestamp_cohort_rotation": [
        "rotating_cohort_count",
        "largest_rotation_probe_count",
        "latest_rotating_cohort_at",
        "dominant_rotating_cohort",
        "cohorts",
        "reason",
    ],
    "probe_evidence_timestamp_backslide": [
        "backsliding_timestamp_probe_count",
        "backsliding_timestamp_probes",
        "latest_timestamp_backslide_at",
        "largest_timestamp_backslide_seconds",
        "probes",
        "reason",
    ],
    "probe_evidence_timestamp_freeze": [
        "frozen_timestamp_probe_count",
        "frozen_timestamp_probes",
        "latest_timestamp_freeze_at",
        "largest_timestamp_freeze_streak",
        "probes",
        "reason",
    ],
}

_REQUIRED_ALERT_JSON_FIELDS = {
    "dedup": ["fingerprint", "duplicate", "cooldown_seconds", "last_alert_at", "suppressed", "reason"],
}

_REQUIRED_DIGEST_MARKDOWN_HEADINGS = {
    "operator_summary": "## Operator summary",
    "freshness": "## Digest freshness gate",
    "probe_trends": "## Probe stability trend gate",
    "suppressed_alerts": "## Suppressed severe alert visibility",
    "validation_drift": "## Validation drift visibility",
    "alert_escalation": "## Alert escalation streak gate",
    "probe_coverage_drift": "## Missing probe coverage drift gate",
    "severity_mix_drift": "## Severity mix drift gate",
    "unknown_outcome_drift": "## Unknown outcome drift gate",
    "probe_runtime_drift": "## Probe runtime drift gate",
    "recovery_loop_drift": "## Recovery loop drift gate",
    "delivery_latency_drift": "## Delivery latency drift gate",
    "probe_flap_streak": "## Probe flap streak gate",
    "probe_failure_streak": "## Probe failure streak gate",
    "probe_remediation_staleness": "## Probe remediation staleness gate",
    "probe_evidence_age_drift": "## Probe evidence age drift gate",
    "probe_evidence_freshness_alignment": "## Probe evidence freshness alignment gate",
    "probe_evidence_timestamp_coverage": "## Probe evidence timestamp coverage gate",
    "probe_evidence_timestamp_regression": "## Probe evidence timestamp regression gate",
    "probe_evidence_freshness_regression": "## Probe evidence freshness regression gate",
    "probe_evidence_future_timestamp": "## Probe evidence future timestamp gate",
    "probe_evidence_timestamp_churn": "## Probe evidence timestamp churn gate",
    "probe_evidence_timestamp_jump_concentration": "## Probe evidence timestamp jump concentration gate",
    "probe_evidence_timestamp_cohort": "## Probe evidence timestamp cohort gate",
    "probe_evidence_timestamp_cohort_recurrence": "## Probe evidence timestamp cohort recurrence gate",
    "probe_evidence_timestamp_cohort_expansion": "## Probe evidence timestamp cohort expansion gate",
    "probe_evidence_timestamp_cohort_contraction": "## Probe evidence timestamp cohort contraction gate",
    "probe_evidence_timestamp_cohort_rotation": "## Probe evidence timestamp cohort rotation gate",
    "probe_evidence_timestamp_backslide": "## Probe evidence timestamp backslide gate",
    "probe_evidence_timestamp_freeze": "## Probe evidence timestamp freeze gate",
}

_REQUIRED_DIGEST_MARKDOWN_RATIONALES = {
    "operator_summary": "- status:",
    "freshness": "- latest_run_age/max_age/source_count:",
    "probe_trends": "- unstable probes:",
    "suppressed_alerts": "- count/latest_suppressed_at/active_fingerprints:",
    "validation_drift": "- count/latest_failed_at/active_failed_checks:",
    "alert_escalation": "- longest_active_streak/latest_severe_at/active_fingerprints:",
    "probe_coverage_drift": "- missing_probe_count/missing_probes/latest_seen_at:",
    "severity_mix_drift": "- warning_count/severe_count/run_count/warning_ratio:",
    "unknown_outcome_drift": "- unknown_run_count/unknown_probe_count/latest_unknown_at:",
    "probe_runtime_drift": "- slow_probe_count/slow_probes/latest_slow_at:",
    "recovery_loop_drift": "- recovery_event_count/looped_failed_checks/latest_recovery_at:",
    "delivery_latency_drift": "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:",
    "probe_flap_streak": "- flapping_probe_count/longest_flap_streak/latest_flap_at:",
    "probe_failure_streak": "- failing_probe_count/longest_failure_streak/latest_failure_at:",
    "probe_remediation_staleness": "- stale_probe_count/longest_stale_run_span/latest_stale_at:",
    "probe_evidence_age_drift": "- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:",
    "probe_evidence_freshness_alignment": "- misaligned_probe_count/misaligned_probes/latest_misaligned_at:",
    "probe_evidence_timestamp_coverage": "- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:",
    "probe_evidence_timestamp_regression": "- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:",
    "probe_evidence_freshness_regression": "- regressing_probe_count/regressing_probes/latest_regression_at:",
    "probe_evidence_future_timestamp": "- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at:",
    "probe_evidence_timestamp_churn": "- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:",
    "probe_evidence_timestamp_jump_concentration": "- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:",
    "probe_evidence_timestamp_cohort": "- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:",
    "probe_evidence_timestamp_cohort_recurrence": "- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:",
    "probe_evidence_timestamp_cohort_expansion": "- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:",
    "probe_evidence_timestamp_cohort_contraction": "- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at:",
    "probe_evidence_timestamp_cohort_rotation": "- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:",
    "probe_evidence_timestamp_backslide": "- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:",
    "probe_evidence_timestamp_freeze": "- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:",
}

_REQUIRED_ALERT_MARKDOWN_HEADINGS = {
    "dedup": "## Deduplication gate",
}

_REQUIRED_ALERT_MARKDOWN_RATIONALES = {
    "dedup": "- fingerprint/cooldown/last_alert_at/reason:",
}


def inspect_validation_evidence(
    *,
    digest_payload: dict[str, Any] | None = None,
    digest_markdown: str = "",
    alert_payload: dict[str, Any] | None = None,
    alert_markdown: str = "",
) -> dict[str, Any]:
    missing_evidence: list[dict[str, Any]] = []

    if digest_payload is not None:
        for gate_name in ("validation_gate", "operator_summary"):
            if not isinstance(digest_payload.get(gate_name), dict):
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": gate_name,
                        "missing_fields": [gate_name],
                        "reason": "missing_block",
                    }
                )
            else:
                missing_fields = [
                    field for field in _REQUIRED_DIGEST_JSON_FIELDS[gate_name] if field not in digest_payload[gate_name]
                ]
                if missing_fields:
                    missing_evidence.append(
                        {
                            "artifact": "digest_json",
                            "gate": gate_name,
                            "missing_fields": missing_fields,
                            "reason": "missing_fields",
                        }
                    )

        if not isinstance(digest_payload.get("freshness"), dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "freshness",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["freshness"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [field for field in _REQUIRED_DIGEST_JSON_FIELDS["freshness"] if field not in digest_payload["freshness"]]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "freshness",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_trends = digest_payload.get("probe_trends")
        unstable_probes = digest_payload.get("unstable_probes")
        trend_missing: list[str] = []
        if not isinstance(probe_trends, list):
            trend_missing.append("probe_trends")
        if not isinstance(unstable_probes, list):
            trend_missing.append("unstable_probes")
        if trend_missing:
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_trends",
                    "missing_fields": trend_missing,
                    "reason": "missing_fields",
                }
            )

        suppressed_alerts = digest_payload.get("suppressed_alerts")
        if not isinstance(suppressed_alerts, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "suppressed_alerts",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["suppressed_alerts"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["suppressed_alerts"] if field not in suppressed_alerts
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "suppressed_alerts",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        validation_drift = digest_payload.get("validation_drift")
        if not isinstance(validation_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "validation_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["validation_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["validation_drift"] if field not in validation_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "validation_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        alert_escalation = digest_payload.get("alert_escalation")
        if not isinstance(alert_escalation, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "alert_escalation",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["alert_escalation"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["alert_escalation"] if field not in alert_escalation
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "alert_escalation",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_coverage_drift = digest_payload.get("probe_coverage_drift")
        if not isinstance(probe_coverage_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_coverage_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_coverage_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_coverage_drift"]
                if field not in probe_coverage_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_coverage_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        severity_mix_drift = digest_payload.get("severity_mix_drift")
        if not isinstance(severity_mix_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "severity_mix_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["severity_mix_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["severity_mix_drift"] if field not in severity_mix_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "severity_mix_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        unknown_outcome_drift = digest_payload.get("unknown_outcome_drift")
        if not isinstance(unknown_outcome_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "unknown_outcome_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["unknown_outcome_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["unknown_outcome_drift"] if field not in unknown_outcome_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "unknown_outcome_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_runtime_drift = digest_payload.get("probe_runtime_drift")
        if not isinstance(probe_runtime_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_runtime_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_runtime_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_runtime_drift"] if field not in probe_runtime_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_runtime_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        recovery_loop_drift = digest_payload.get("recovery_loop_drift")
        if not isinstance(recovery_loop_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "recovery_loop_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["recovery_loop_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["recovery_loop_drift"] if field not in recovery_loop_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "recovery_loop_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        delivery_latency_drift = digest_payload.get("delivery_latency_drift")
        if not isinstance(delivery_latency_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "delivery_latency_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["delivery_latency_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["delivery_latency_drift"] if field not in delivery_latency_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "delivery_latency_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_flap_streak = digest_payload.get("probe_flap_streak")
        if not isinstance(probe_flap_streak, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_flap_streak",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_flap_streak"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_flap_streak"] if field not in probe_flap_streak
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_flap_streak",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_failure_streak = digest_payload.get("probe_failure_streak")
        if not isinstance(probe_failure_streak, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_failure_streak",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_failure_streak"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_failure_streak"] if field not in probe_failure_streak
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_failure_streak",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_remediation_staleness = digest_payload.get("probe_remediation_staleness")
        if not isinstance(probe_remediation_staleness, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_remediation_staleness",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_remediation_staleness"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_remediation_staleness"] if field not in probe_remediation_staleness
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_remediation_staleness",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )


        probe_evidence_age_drift = digest_payload.get("probe_evidence_age_drift")
        if not isinstance(probe_evidence_age_drift, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_age_drift",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_age_drift"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_age_drift"] if field not in probe_evidence_age_drift
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_age_drift",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_freshness_alignment = digest_payload.get("probe_evidence_freshness_alignment")
        if not isinstance(probe_evidence_freshness_alignment, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_freshness_alignment",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_freshness_alignment"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_freshness_alignment"]
                if field not in probe_evidence_freshness_alignment
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_freshness_alignment",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_coverage = digest_payload.get("probe_evidence_timestamp_coverage")
        if not isinstance(probe_evidence_timestamp_coverage, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_coverage",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_coverage"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_coverage"]
                if field not in probe_evidence_timestamp_coverage
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_coverage",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_regression = digest_payload.get("probe_evidence_timestamp_regression")
        if not isinstance(probe_evidence_timestamp_regression, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_regression",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_regression"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_regression"]
                if field not in probe_evidence_timestamp_regression
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_regression",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_freshness_regression = digest_payload.get("probe_evidence_freshness_regression")
        if not isinstance(probe_evidence_freshness_regression, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_freshness_regression",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_freshness_regression"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_freshness_regression"]
                if field not in probe_evidence_freshness_regression
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_freshness_regression",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_future_timestamp = digest_payload.get("probe_evidence_future_timestamp")
        if not isinstance(probe_evidence_future_timestamp, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_future_timestamp",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_future_timestamp"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_future_timestamp"]
                if field not in probe_evidence_future_timestamp
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_future_timestamp",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_churn = digest_payload.get("probe_evidence_timestamp_churn")
        if not isinstance(probe_evidence_timestamp_churn, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_churn",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_churn"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_churn"]
                if field not in probe_evidence_timestamp_churn
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_churn",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_jump_concentration = digest_payload.get("probe_evidence_timestamp_jump_concentration")
        if not isinstance(probe_evidence_timestamp_jump_concentration, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_jump_concentration",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_jump_concentration"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_jump_concentration"]
                if field not in probe_evidence_timestamp_jump_concentration
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_jump_concentration",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_cohort = digest_payload.get("probe_evidence_timestamp_cohort")
        if not isinstance(probe_evidence_timestamp_cohort, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_cohort",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort"]
                if field not in probe_evidence_timestamp_cohort
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_cohort",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_cohort_recurrence = digest_payload.get("probe_evidence_timestamp_cohort_recurrence")
        if not isinstance(probe_evidence_timestamp_cohort_recurrence, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_cohort_recurrence",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_recurrence"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_recurrence"]
                if field not in probe_evidence_timestamp_cohort_recurrence
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_cohort_recurrence",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_cohort_expansion = digest_payload.get("probe_evidence_timestamp_cohort_expansion")
        if not isinstance(probe_evidence_timestamp_cohort_expansion, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_cohort_expansion",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_expansion"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_expansion"]
                if field not in probe_evidence_timestamp_cohort_expansion
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_cohort_expansion",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_cohort_contraction = digest_payload.get("probe_evidence_timestamp_cohort_contraction")
        if not isinstance(probe_evidence_timestamp_cohort_contraction, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_cohort_contraction",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_contraction"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_contraction"]
                if field not in probe_evidence_timestamp_cohort_contraction
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_cohort_contraction",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_cohort_rotation = digest_payload.get("probe_evidence_timestamp_cohort_rotation")
        if not isinstance(probe_evidence_timestamp_cohort_rotation, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_cohort_rotation",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_rotation"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_cohort_rotation"]
                if field not in probe_evidence_timestamp_cohort_rotation
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_cohort_rotation",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_backslide = digest_payload.get("probe_evidence_timestamp_backslide")
        if not isinstance(probe_evidence_timestamp_backslide, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_backslide",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_backslide"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_backslide"]
                if field not in probe_evidence_timestamp_backslide
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_backslide",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

        probe_evidence_timestamp_freeze = digest_payload.get("probe_evidence_timestamp_freeze")
        if not isinstance(probe_evidence_timestamp_freeze, dict):
            missing_evidence.append(
                {
                    "artifact": "digest_json",
                    "gate": "probe_evidence_timestamp_freeze",
                    "missing_fields": list(_REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_freeze"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [
                field
                for field in _REQUIRED_DIGEST_JSON_FIELDS["probe_evidence_timestamp_freeze"]
                if field not in probe_evidence_timestamp_freeze
            ]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "digest_json",
                        "gate": "probe_evidence_timestamp_freeze",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

    if digest_markdown:
        for gate, heading in _REQUIRED_DIGEST_MARKDOWN_HEADINGS.items():
            if heading not in digest_markdown:
                missing_evidence.append(
                    {
                        "artifact": "digest_markdown",
                        "gate": gate,
                        "missing_fields": [heading],
                        "reason": "missing_heading",
                    }
                )
        for gate, rationale_prefix in _REQUIRED_DIGEST_MARKDOWN_RATIONALES.items():
            if rationale_prefix not in digest_markdown:
                missing_evidence.append(
                    {
                        "artifact": "digest_markdown",
                        "gate": gate,
                        "missing_fields": [rationale_prefix],
                        "reason": "missing_rationale",
                    }
                )

    if alert_payload is not None:
        dedup = alert_payload.get("dedup")
        if not isinstance(dedup, dict):
            missing_evidence.append(
                {
                    "artifact": "alert_json",
                    "gate": "dedup",
                    "missing_fields": list(_REQUIRED_ALERT_JSON_FIELDS["dedup"]),
                    "reason": "missing_block",
                }
            )
        else:
            missing_fields = [field for field in _REQUIRED_ALERT_JSON_FIELDS["dedup"] if field not in dedup]
            if missing_fields:
                missing_evidence.append(
                    {
                        "artifact": "alert_json",
                        "gate": "dedup",
                        "missing_fields": missing_fields,
                        "reason": "missing_fields",
                    }
                )

    if alert_markdown:
        for gate, heading in _REQUIRED_ALERT_MARKDOWN_HEADINGS.items():
            if heading not in alert_markdown:
                missing_evidence.append(
                    {
                        "artifact": "alert_markdown",
                        "gate": gate,
                        "missing_fields": [heading],
                        "reason": "missing_heading",
                    }
                )
        for gate, rationale_prefix in _REQUIRED_ALERT_MARKDOWN_RATIONALES.items():
            if rationale_prefix not in alert_markdown:
                missing_evidence.append(
                    {
                        "artifact": "alert_markdown",
                        "gate": gate,
                        "missing_fields": [rationale_prefix],
                        "reason": "missing_rationale",
                    }
                )

    return {
        "ok": len(missing_evidence) == 0,
        "missing_evidence": missing_evidence,
    }


def _read_json_if_present(path: str) -> dict[str, Any] | None:
    if not path or not Path(path).is_file():
        return None
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _read_text_if_present(path: str) -> str:
    if not path or not Path(path).is_file():
        return ""
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return ""


def _operator_summary_evidence(digest_payload: dict[str, Any] | None) -> dict[str, Any]:
    summary = digest_payload.get("operator_summary") if isinstance(digest_payload, dict) else None
    if not isinstance(summary, dict):
        freshness = digest_payload.get("freshness") if isinstance(digest_payload, dict) else {}
        suppressed_alerts = digest_payload.get("suppressed_alerts") if isinstance(digest_payload, dict) else {}
        validation_drift = digest_payload.get("validation_drift") if isinstance(digest_payload, dict) else {}
        alert_escalation = digest_payload.get("alert_escalation") if isinstance(digest_payload, dict) else {}
        probe_coverage_drift = digest_payload.get("probe_coverage_drift") if isinstance(digest_payload, dict) else {}
        severity_mix_drift = digest_payload.get("severity_mix_drift") if isinstance(digest_payload, dict) else {}
        unknown_outcome_drift = digest_payload.get("unknown_outcome_drift") if isinstance(digest_payload, dict) else {}
        probe_runtime_drift = digest_payload.get("probe_runtime_drift") if isinstance(digest_payload, dict) else {}
        delivery_latency_drift = digest_payload.get("delivery_latency_drift") if isinstance(digest_payload, dict) else {}
        probe_flap_streak = digest_payload.get("probe_flap_streak") if isinstance(digest_payload, dict) else {}
        return {
            "present": False,
            "status_line": "",
            "severity": str(digest_payload.get("severity", "")) if isinstance(digest_payload, dict) else "",
            "freshness_state": (
                "fresh" if isinstance(freshness, dict) and freshness.get("fresh") else "stale"
            )
            if isinstance(freshness, dict) and "fresh" in freshness
            else "",
            "validation_state": "",
            "unstable_probe_count": (
                len(digest_payload.get("unstable_probes", []))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("unstable_probes"), list)
                else None
            ),
            "suppressed_severe_alert_count": (
                int(suppressed_alerts.get("count", 0)) if isinstance(suppressed_alerts, dict) else 0
            ),
            "validation_drift_failure_count": (
                int(validation_drift.get("count", 0)) if isinstance(validation_drift, dict) else 0
            ),
            "alert_escalation_streak": (
                int(alert_escalation.get("longest_active_streak", 0)) if isinstance(alert_escalation, dict) else 0
            ),
            "missing_probe_count": (
                int(probe_coverage_drift.get("missing_probe_count", 0)) if isinstance(probe_coverage_drift, dict) else 0
            ),
            "warning_run_count": (
                int(severity_mix_drift.get("warning_count", 0)) if isinstance(severity_mix_drift, dict) else 0
            ),
            "warning_ratio": (
                float(severity_mix_drift.get("warning_ratio", 0.0)) if isinstance(severity_mix_drift, dict) else 0.0
            ),
            "unknown_run_count": (
                int(unknown_outcome_drift.get("unknown_run_count", 0)) if isinstance(unknown_outcome_drift, dict) else 0
            ),
            "unknown_probe_count": (
                int(unknown_outcome_drift.get("unknown_probe_count", 0)) if isinstance(unknown_outcome_drift, dict) else 0
            ),
            "slow_probe_count": (
                int(probe_runtime_drift.get("slow_probe_count", 0)) if isinstance(probe_runtime_drift, dict) else 0
            ),
            "slowest_probe_ms": (
                int(probe_runtime_drift.get("slowest_probe_ms", 0)) if isinstance(probe_runtime_drift, dict) else 0
            ),
            "recovery_loop_count": (
                int(digest_payload.get("recovery_loop_drift", {}).get("recovery_event_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("recovery_loop_drift"), dict)
                else 0
            ),
            "looped_check_count": (
                len(digest_payload.get("recovery_loop_drift", {}).get("looped_failed_checks", []))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("recovery_loop_drift"), dict)
                else 0
            ),
            "slow_delivery_count": (
                int(delivery_latency_drift.get("slow_delivery_count", 0)) if isinstance(delivery_latency_drift, dict) else 0
            ),
            "slowest_delivery_seconds": (
                int(delivery_latency_drift.get("slowest_delivery_seconds", 0)) if isinstance(delivery_latency_drift, dict) else 0
            ),
            "flapping_probe_count": (
                int(probe_flap_streak.get("flapping_probe_count", 0)) if isinstance(probe_flap_streak, dict) else 0
            ),
            "longest_flap_streak": (
                int(probe_flap_streak.get("longest_flap_streak", 0)) if isinstance(probe_flap_streak, dict) else 0
            ),
            "failing_probe_count": (
                int(digest_payload.get("probe_failure_streak", {}).get("failing_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_failure_streak"), dict)
                else 0
            ),
            "longest_failure_streak": (
                int(digest_payload.get("probe_failure_streak", {}).get("longest_failure_streak", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_failure_streak"), dict)
                else 0
            ),
            "stale_remediation_count": (
                int(digest_payload.get("probe_remediation_staleness", {}).get("stale_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_remediation_staleness"), dict)
                else 0
            ),
            "longest_stale_run_span": (
                int(digest_payload.get("probe_remediation_staleness", {}).get("longest_stale_run_span", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_remediation_staleness"), dict)
                else 0
            ),
            "stale_probe_evidence_count": (
                int(digest_payload.get("probe_evidence_age_drift", {}).get("stale_evidence_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_age_drift"), dict)
                else 0
            ),
            "oldest_probe_evidence_seconds": (
                int(digest_payload.get("probe_evidence_age_drift", {}).get("oldest_probe_evidence_seconds", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_age_drift"), dict)
                else 0
            ),
            "misaligned_probe_evidence_count": (
                int(digest_payload.get("probe_evidence_freshness_alignment", {}).get("misaligned_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_freshness_alignment"), dict)
                else 0
            ),
            "largest_alignment_gap_seconds": (
                int(digest_payload.get("probe_evidence_freshness_alignment", {}).get("largest_alignment_gap_seconds", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_freshness_alignment"), dict)
                else 0
            ),
            "missing_timestamp_probe_count": (
                int(digest_payload.get("probe_evidence_timestamp_coverage", {}).get("missing_timestamp_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_coverage"), dict)
                else 0
            ),
            "regressing_timestamp_probe_count": (
                int(digest_payload.get("probe_evidence_timestamp_regression", {}).get("regressing_timestamp_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_regression"), dict)
                else 0
            ),
            "largest_missing_run_streak": (
                int(digest_payload.get("probe_evidence_timestamp_regression", {}).get("largest_missing_run_streak", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_regression"), dict)
                else 0
            ),
            "regressing_probe_evidence_count": (
                int(digest_payload.get("probe_evidence_freshness_regression", {}).get("regressing_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_freshness_regression"), dict)
                else 0
            ),
            "largest_evidence_regression_delta_seconds": (
                int(digest_payload.get("probe_evidence_freshness_regression", {}).get("largest_regression_delta_seconds", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_freshness_regression"), dict)
                else 0
            ),
            "future_probe_evidence_count": (
                int(digest_payload.get("probe_evidence_future_timestamp", {}).get("future_timestamp_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_future_timestamp"), dict)
                else 0
            ),
            "largest_future_gap_seconds": (
                int(digest_payload.get("probe_evidence_future_timestamp", {}).get("largest_future_gap_seconds", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_future_timestamp"), dict)
                else 0
            ),
            "churning_timestamp_probe_count": (
                int(digest_payload.get("probe_evidence_timestamp_churn", {}).get("churning_timestamp_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_churn"), dict)
                else 0
            ),
            "largest_timestamp_delta_seconds": (
                int(digest_payload.get("probe_evidence_timestamp_churn", {}).get("largest_timestamp_delta_seconds", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_churn"), dict)
                else 0
            ),
            "dominant_timestamp_jump_probe": (
                str(digest_payload.get("probe_evidence_timestamp_jump_concentration", {}).get("dominant_probe_name", ""))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_jump_concentration"), dict)
                else ""
            ),
            "dominant_timestamp_jump_ratio": (
                float(digest_payload.get("probe_evidence_timestamp_jump_concentration", {}).get("dominant_probe_jump_ratio", 0.0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_jump_concentration"), dict)
                else 0.0
            ),
            "largest_timestamp_cohort": (
                int(digest_payload.get("probe_evidence_timestamp_cohort", {}).get("largest_timestamp_cohort_size", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort"), dict)
                else 0
            ),
            "timestamp_cohort_at": (
                str(digest_payload.get("probe_evidence_timestamp_cohort", {}).get("largest_timestamp_cohort_at", ""))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort"), dict)
                else ""
            ),
            "recurring_timestamp_cohort_count": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_recurrence", {}).get("recurring_cohort_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_recurrence"), dict)
                else 0
            ),
            "longest_timestamp_cohort_recurrence": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_recurrence", {}).get("longest_cohort_recurrence", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_recurrence"), dict)
                else 0
            ),
            "expanding_timestamp_cohort_count": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_expansion", {}).get("expanding_cohort_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_expansion"), dict)
                else 0
            ),
            "largest_timestamp_cohort_expansion": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_expansion", {}).get("largest_cohort_expansion", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_expansion"), dict)
                else 0
            ),
            "contracting_timestamp_cohort_count": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_contraction", {}).get("contracting_cohort_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_contraction"), dict)
                else 0
            ),
            "largest_timestamp_cohort_contraction": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_contraction", {}).get("largest_contraction_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_contraction"), dict)
                else 0
            ),
            "rotating_timestamp_cohort_count": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_rotation", {}).get("rotating_cohort_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_rotation"), dict)
                else 0
            ),
            "largest_timestamp_cohort_rotation": (
                int(digest_payload.get("probe_evidence_timestamp_cohort_rotation", {}).get("largest_rotation_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_cohort_rotation"), dict)
                else 0
            ),
            "backsliding_timestamp_probe_count": (
                int(digest_payload.get("probe_evidence_timestamp_backslide", {}).get("backsliding_timestamp_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_backslide"), dict)
                else 0
            ),
            "largest_timestamp_backslide_seconds": (
                int(digest_payload.get("probe_evidence_timestamp_backslide", {}).get("largest_timestamp_backslide_seconds", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_backslide"), dict)
                else 0
            ),
            "frozen_timestamp_probe_count": (
                int(digest_payload.get("probe_evidence_timestamp_freeze", {}).get("frozen_timestamp_probe_count", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_freeze"), dict)
                else 0
            ),
            "largest_timestamp_freeze_streak": (
                int(digest_payload.get("probe_evidence_timestamp_freeze", {}).get("largest_timestamp_freeze_streak", 0))
                if isinstance(digest_payload, dict) and isinstance(digest_payload.get("probe_evidence_timestamp_freeze"), dict)
                else 0
            ),
            "failed_validation_checks": [],
        }

    return {
        "present": True,
        "status_line": str(summary.get("status_line", "")),
        "severity": str(summary.get("severity", "")),
        "freshness_state": str(summary.get("freshness_state", "")),
        "validation_state": str(summary.get("validation_state", "")),
        "unstable_probe_count": summary.get("unstable_probe_count"),
        "suppressed_severe_alert_count": int(summary.get("suppressed_severe_alert_count", 0) or 0),
        "validation_drift_failure_count": int(summary.get("validation_drift_failure_count", 0) or 0),
        "alert_escalation_streak": int(summary.get("alert_escalation_streak", 0) or 0),
        "missing_probe_count": int(summary.get("missing_probe_count", 0) or 0),
        "warning_run_count": int(summary.get("warning_run_count", 0) or 0),
        "warning_ratio": float(summary.get("warning_ratio", 0.0) or 0.0),
        "unknown_run_count": int(summary.get("unknown_run_count", 0) or 0),
        "unknown_probe_count": int(summary.get("unknown_probe_count", 0) or 0),
        "slow_probe_count": int(summary.get("slow_probe_count", 0) or 0),
        "slowest_probe_ms": int(summary.get("slowest_probe_ms", 0) or 0),
        "recovery_loop_count": int(summary.get("recovery_loop_count", 0) or 0),
        "looped_check_count": int(summary.get("looped_check_count", 0) or 0),
        "slow_delivery_count": int(summary.get("slow_delivery_count", 0) or 0),
        "slowest_delivery_seconds": int(summary.get("slowest_delivery_seconds", 0) or 0),
        "flapping_probe_count": int(summary.get("flapping_probe_count", 0) or 0),
        "longest_flap_streak": int(summary.get("longest_flap_streak", 0) or 0),
        "failing_probe_count": int(summary.get("failing_probe_count", 0) or 0),
        "longest_failure_streak": int(summary.get("longest_failure_streak", 0) or 0),
        "stale_remediation_count": int(summary.get("stale_remediation_count", 0) or 0),
        "longest_stale_run_span": int(summary.get("longest_stale_run_span", 0) or 0),
        "stale_probe_evidence_count": int(summary.get("stale_probe_evidence_count", 0) or 0),
        "oldest_probe_evidence_seconds": int(summary.get("oldest_probe_evidence_seconds", 0) or 0),
        "misaligned_probe_evidence_count": int(summary.get("misaligned_probe_evidence_count", 0) or 0),
        "largest_alignment_gap_seconds": int(summary.get("largest_alignment_gap_seconds", 0) or 0),
        "missing_timestamp_probe_count": int(summary.get("missing_timestamp_probe_count", 0) or 0),
        "regressing_timestamp_probe_count": int(summary.get("regressing_timestamp_probe_count", 0) or 0),
        "largest_missing_run_streak": int(summary.get("largest_missing_run_streak", 0) or 0),
        "regressing_probe_evidence_count": int(summary.get("regressing_probe_evidence_count", 0) or 0),
        "largest_evidence_regression_delta_seconds": int(summary.get("largest_evidence_regression_delta_seconds", 0) or 0),
        "future_probe_evidence_count": int(summary.get("future_probe_evidence_count", 0) or 0),
        "largest_future_gap_seconds": int(summary.get("largest_future_gap_seconds", 0) or 0),
        "churning_timestamp_probe_count": int(summary.get("churning_timestamp_probe_count", 0) or 0),
        "largest_timestamp_delta_seconds": int(summary.get("largest_timestamp_delta_seconds", 0) or 0),
        "dominant_timestamp_jump_probe": str(summary.get("dominant_timestamp_jump_probe", "") or ""),
        "dominant_timestamp_jump_ratio": float(summary.get("dominant_timestamp_jump_ratio", 0.0) or 0.0),
        "largest_timestamp_cohort": int(summary.get("largest_timestamp_cohort", 0) or 0),
        "timestamp_cohort_at": str(summary.get("timestamp_cohort_at", "") or ""),
        "recurring_timestamp_cohort_count": int(summary.get("recurring_timestamp_cohort_count", 0) or 0),
        "longest_timestamp_cohort_recurrence": int(summary.get("longest_timestamp_cohort_recurrence", 0) or 0),
        "expanding_timestamp_cohort_count": int(summary.get("expanding_timestamp_cohort_count", 0) or 0),
        "largest_timestamp_cohort_expansion": int(summary.get("largest_timestamp_cohort_expansion", 0) or 0),
        "contracting_timestamp_cohort_count": int(summary.get("contracting_timestamp_cohort_count", 0) or 0),
        "largest_timestamp_cohort_contraction": int(summary.get("largest_timestamp_cohort_contraction", 0) or 0),
        "rotating_timestamp_cohort_count": int(summary.get("rotating_timestamp_cohort_count", 0) or 0),
        "largest_timestamp_cohort_rotation": int(summary.get("largest_timestamp_cohort_rotation", 0) or 0),
        "backsliding_timestamp_probe_count": int(summary.get("backsliding_timestamp_probe_count", 0) or 0),
        "largest_timestamp_backslide_seconds": int(summary.get("largest_timestamp_backslide_seconds", 0) or 0),
        "frozen_timestamp_probe_count": int(summary.get("frozen_timestamp_probe_count", 0) or 0),
        "largest_timestamp_freeze_streak": int(summary.get("largest_timestamp_freeze_streak", 0) or 0),
        "failed_validation_checks": list(summary.get("failed_validation_checks", [])),

    }


def _validation_artifact_status_line(
    *,
    passed: bool,
    operator_summary: dict[str, Any],
    failed_checks: list[str] | None = None,
) -> str:
    if not any(
        operator_summary.get(field) not in ("", None)
        for field in ("severity", "freshness_state", "unstable_probe_count")
    ):
        return ""

    resolved_failed_checks = list(failed_checks or [])
    failed_checks_text = ",".join(str(item) for item in resolved_failed_checks) if resolved_failed_checks else "none"
    unstable_probe_count = operator_summary.get("unstable_probe_count")
    unstable_probe_text = "" if unstable_probe_count is None else str(unstable_probe_count)
    suppressed_alert_count = int(operator_summary.get("suppressed_severe_alert_count", 0) or 0)
    suppressed_alert_text = (
        f"; suppressed_severe_alerts={suppressed_alert_count}"
        if suppressed_alert_count > 0
        else ""
    )
    regressing_timestamp_probe_count = int(operator_summary.get("regressing_timestamp_probe_count", 0) or 0)
    largest_missing_run_streak = int(operator_summary.get("largest_missing_run_streak", 0) or 0)
    timestamp_regression_text = (
        f"; regressing_probe_timestamps={regressing_timestamp_probe_count}; "
        f"largest_missing_timestamp_streak={largest_missing_run_streak}"
        if regressing_timestamp_probe_count > 0 or largest_missing_run_streak > 0
        else ""
    )
    churning_timestamp_probe_count = int(operator_summary.get("churning_timestamp_probe_count", 0) or 0)
    largest_timestamp_delta_seconds = int(operator_summary.get("largest_timestamp_delta_seconds", 0) or 0)
    timestamp_churn_text = (
        f"; churning_probe_timestamps={churning_timestamp_probe_count}; "
        f"largest_timestamp_delta_s={largest_timestamp_delta_seconds}"
        if churning_timestamp_probe_count > 0 or largest_timestamp_delta_seconds > 0
        else ""
    )
    dominant_timestamp_jump_probe = str(operator_summary.get("dominant_timestamp_jump_probe", "") or "")
    dominant_timestamp_jump_ratio = float(operator_summary.get("dominant_timestamp_jump_ratio", 0.0) or 0.0)
    timestamp_jump_concentration_text = (
        f"; dominant_timestamp_jump_probe={dominant_timestamp_jump_probe or 'none'}; "
        f"dominant_timestamp_jump_ratio={dominant_timestamp_jump_ratio:.3f}"
        if dominant_timestamp_jump_probe or dominant_timestamp_jump_ratio > 0
        else ""
    )
    largest_timestamp_cohort = int(operator_summary.get("largest_timestamp_cohort", 0) or 0)
    timestamp_cohort_at = str(operator_summary.get("timestamp_cohort_at", "") or "")
    timestamp_cohort_text = (
        f"; largest_timestamp_cohort={largest_timestamp_cohort}; "
        f"timestamp_cohort_at={timestamp_cohort_at or 'none'}"
        if largest_timestamp_cohort > 0 or timestamp_cohort_at
        else ""
    )
    recurring_timestamp_cohort_count = int(operator_summary.get("recurring_timestamp_cohort_count", 0) or 0)
    longest_timestamp_cohort_recurrence = int(operator_summary.get("longest_timestamp_cohort_recurrence", 0) or 0)
    timestamp_cohort_recurrence_text = (
        f"; recurring_timestamp_cohorts={recurring_timestamp_cohort_count}; "
        f"longest_timestamp_cohort_recurrence={longest_timestamp_cohort_recurrence}"
        if recurring_timestamp_cohort_count > 0 or longest_timestamp_cohort_recurrence > 0
        else ""
    )
    expanding_timestamp_cohort_count = int(operator_summary.get("expanding_timestamp_cohort_count", 0) or 0)
    largest_timestamp_cohort_expansion = int(operator_summary.get("largest_timestamp_cohort_expansion", 0) or 0)
    timestamp_cohort_expansion_text = (
        f"; expanding_timestamp_cohorts={expanding_timestamp_cohort_count}; "
        f"largest_timestamp_cohort_expansion={largest_timestamp_cohort_expansion}"
        if expanding_timestamp_cohort_count > 0 or largest_timestamp_cohort_expansion > 0
        else ""
    )
    contracting_timestamp_cohort_count = int(operator_summary.get("contracting_timestamp_cohort_count", 0) or 0)
    largest_timestamp_cohort_contraction = int(operator_summary.get("largest_timestamp_cohort_contraction", 0) or 0)
    timestamp_cohort_contraction_text = (
        f"; contracting_timestamp_cohorts={contracting_timestamp_cohort_count}; "
        f"largest_timestamp_cohort_contraction={largest_timestamp_cohort_contraction}"
        if contracting_timestamp_cohort_count > 0 or largest_timestamp_cohort_contraction > 0
        else ""
    )
    rotating_timestamp_cohort_count = int(operator_summary.get("rotating_timestamp_cohort_count", 0) or 0)
    largest_timestamp_cohort_rotation = int(operator_summary.get("largest_timestamp_cohort_rotation", 0) or 0)
    timestamp_cohort_rotation_text = (
        f"; rotating_timestamp_cohorts={rotating_timestamp_cohort_count}; "
        f"largest_timestamp_cohort_rotation={largest_timestamp_cohort_rotation}"
        if rotating_timestamp_cohort_count > 0 or largest_timestamp_cohort_rotation > 0
        else ""
    )
    backsliding_timestamp_probe_count = int(operator_summary.get("backsliding_timestamp_probe_count", 0) or 0)
    largest_timestamp_backslide_seconds = int(operator_summary.get("largest_timestamp_backslide_seconds", 0) or 0)
    timestamp_backslide_text = (
        f"; backsliding_probe_timestamps={backsliding_timestamp_probe_count}; "
        f"largest_timestamp_backslide_s={largest_timestamp_backslide_seconds}"
        if backsliding_timestamp_probe_count > 0 or largest_timestamp_backslide_seconds > 0
        else ""
    )
    frozen_timestamp_probe_count = int(operator_summary.get("frozen_timestamp_probe_count", 0) or 0)
    largest_timestamp_freeze_streak = int(operator_summary.get("largest_timestamp_freeze_streak", 0) or 0)
    timestamp_freeze_text = (
        f"; frozen_probe_timestamps={frozen_timestamp_probe_count}; "
        f"largest_timestamp_freeze_streak={largest_timestamp_freeze_streak}"
        if frozen_timestamp_probe_count > 0 or largest_timestamp_freeze_streak > 0
        else ""
    )
    return (
        f"gate={'passed' if passed else 'failed'}; "
        f"severity={operator_summary.get('severity', '')}; "
        f"freshness={operator_summary.get('freshness_state', '')}; "
        f"validation={'passed' if passed else 'failed'}; "
        f"unstable_probes={unstable_probe_text}"
        f"{suppressed_alert_text}"
        f"{timestamp_regression_text}"
        f"{timestamp_churn_text}"
        f"{timestamp_jump_concentration_text}"
        f"{timestamp_cohort_text}"
        f"{timestamp_cohort_recurrence_text}"
        f"{timestamp_cohort_expansion_text}"
        f"{timestamp_cohort_contraction_text}"
        f"{timestamp_cohort_rotation_text}"
        f"{timestamp_backslide_text}"
        f"{timestamp_freeze_text}; "
        f"failed_checks={failed_checks_text}"
    )


def render_validation_delivery_preamble(validation_payload: dict[str, Any] | None) -> str:
    if not isinstance(validation_payload, dict):
        return ""

    status_line = str(validation_payload.get("status_line", "")).strip()
    if not status_line:
        return ""

    artifact = validation_payload.get("artifact", {}) if isinstance(validation_payload.get("artifact"), dict) else {}
    digest_json_name = Path(str(artifact.get("json_path", ""))).name
    digest_md_name = Path(str(artifact.get("markdown_path", ""))).name
    artifact_bits = [name for name in (digest_json_name, digest_md_name) if name]
    artifact_text = f" | artifacts={','.join(artifact_bits)}" if artifact_bits else ""
    return f"ARW scorecard: {status_line}{artifact_text}"


def build_scorecard_validation_gate(
    *,
    artifact_json_path: str,
    artifact_markdown_path: str,
    expected_recipient: str,
    actual_recipient: str,
    send_ref: str | None,
    confirmation_ref: str | None,
    send_started_at: str = "",
    confirmation_at: str = "",
    alert_json_path: str = "",
    alert_markdown_path: str = "",
) -> dict[str, Any]:
    artifact_present = Path(artifact_json_path).is_file() and Path(artifact_markdown_path).is_file()
    digest_payload = _read_json_if_present(artifact_json_path)
    digest_markdown = _read_text_if_present(artifact_markdown_path)
    alert_payload = _read_json_if_present(alert_json_path)
    alert_markdown = _read_text_if_present(alert_markdown_path)

    if alert_json_path:
        alert_payload_for_validation = alert_payload if alert_payload is not None else {}
    else:
        alert_payload_for_validation = None

    evidence_inspection = inspect_validation_evidence(
        digest_payload=digest_payload,
        digest_markdown=digest_markdown,
        alert_payload=alert_payload_for_validation,
        alert_markdown=alert_markdown,
    )
    operator_summary = _operator_summary_evidence(digest_payload)

    checks = {
        "artifact_present": artifact_present,
        "recipient_verified": actual_recipient == expected_recipient,
        "send_evidence_present": bool((send_ref or "").strip()),
        "channel_confirmation_present": bool((confirmation_ref or "").strip()),
        "validation_evidence_present": evidence_inspection["ok"],
    }
    failed_checks = [name for name, passed in checks.items() if not passed]
    passed = len(failed_checks) == 0
    status_line = _validation_artifact_status_line(
        passed=passed,
        operator_summary=operator_summary,
        failed_checks=failed_checks,
    )

    return {
        "kind": "scorecard_validation_gate",
        "version": "1.2",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "passed": passed,
        "status_line": status_line,
        "checks": checks,
        "artifact": {
            "json_path": artifact_json_path,
            "markdown_path": artifact_markdown_path,
            "alert_json_path": alert_json_path,
            "alert_markdown_path": alert_markdown_path,
        },
        "evidence": {
            "recipient": actual_recipient,
            "send_ref": send_ref or "",
            "send_started_at": send_started_at,
            "confirmation_ref": confirmation_ref or "",
            "confirmation_at": confirmation_at,
            "operator_summary": operator_summary,
            "missing_evidence": evidence_inspection["missing_evidence"],
        },
        "failed_checks": failed_checks,
    }


def persist_scorecard_validation_gate(gate: dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = out_dir / f"validation-{stamp}.json"
    out_path.write_text(json.dumps(gate, indent=2) + "\n", encoding="utf-8")
    return out_path
