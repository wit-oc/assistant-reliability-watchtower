from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from arw.validation import (
    build_scorecard_validation_gate,
    inspect_validation_evidence,
    persist_scorecard_validation_gate,
    render_validation_delivery_preamble,
)


class ValidationGateTests(unittest.TestCase):
    def _digest_payload(self) -> dict:
        return {
            "validation_gate": {
                "passed": True,
                "failed_checks": [],
                "checks": {},
                "artifact": {},
                "evidence": {},
            },
            "operator_summary": {
                "status_line": "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=0; slowest_delivery_s=0; flapping_probes=0; longest_flap_streak=0; failing_probes=0; longest_failure_streak=0; missing_probe_timestamps=0; regressing_probe_timestamps=0; largest_missing_timestamp_streak=0; regressing_probe_evidence=0; largest_evidence_regression_s=0; future_probe_evidence=0; largest_future_gap_s=0; churning_probe_timestamps=0; largest_timestamp_delta_s=0; dominant_timestamp_jump_probe=none; dominant_timestamp_jump_ratio=0.000; largest_timestamp_cohort=0; timestamp_cohort_at=none; recurring_timestamp_cohorts=0; longest_timestamp_cohort_recurrence=0; expanding_timestamp_cohorts=0; largest_timestamp_cohort_expansion=0; contracting_timestamp_cohorts=0; largest_timestamp_cohort_contraction=0; rotating_timestamp_cohorts=0; largest_timestamp_cohort_rotation=0; backsliding_probe_timestamps=0; largest_timestamp_backslide_s=0; frozen_probe_timestamps=0; largest_timestamp_freeze_streak=0",
                "severity": "healthy",
                "freshness_state": "fresh",
                "validation_state": "passed",
                "unstable_probe_count": 0,
                "suppressed_severe_alert_count": 0,
                "validation_drift_failure_count": 0,
                "alert_escalation_streak": 0,
                "missing_probe_count": 0,
                "warning_run_count": 0,
                "warning_ratio": 0.0,
                "unknown_run_count": 0,
                "unknown_probe_count": 0,
                "slow_probe_count": 0,
                "slowest_probe_ms": 0,
                "recovery_loop_count": 0,
                "looped_check_count": 0,
                "slow_delivery_count": 0,
                "slowest_delivery_seconds": 0,
                "flapping_probe_count": 0,
                "longest_flap_streak": 0,
                "failing_probe_count": 0,
                "longest_failure_streak": 0,
                "stale_remediation_count": 0,
                "longest_stale_run_span": 0,
                "stale_probe_evidence_count": 0,
                "oldest_probe_evidence_seconds": 0,
                "misaligned_probe_evidence_count": 0,
                "largest_alignment_gap_seconds": 0,
                "missing_timestamp_probe_count": 0,
                "regressing_timestamp_probe_count": 0,
                "largest_missing_run_streak": 0,
                "regressing_probe_evidence_count": 0,
                "largest_evidence_regression_delta_seconds": 0,
                "future_probe_evidence_count": 0,
                "largest_future_gap_seconds": 0,
                "churning_timestamp_probe_count": 0,
                "largest_timestamp_delta_seconds": 0,
                "dominant_timestamp_jump_probe": "",
                "dominant_timestamp_jump_ratio": 0.0,
                "largest_timestamp_cohort": 0,
                "timestamp_cohort_at": "",
                "recurring_timestamp_cohort_count": 0,
                "longest_timestamp_cohort_recurrence": 0,
                "expanding_timestamp_cohort_count": 0,
                "largest_timestamp_cohort_expansion": 0,
                "contracting_timestamp_cohort_count": 0,
                "largest_timestamp_cohort_contraction": 0,
                "rotating_timestamp_cohort_count": 0,
                "largest_timestamp_cohort_rotation": 0,
                "backsliding_timestamp_probe_count": 0,
                "largest_timestamp_backslide_seconds": 0,
                "frozen_timestamp_probe_count": 0,
                "largest_timestamp_freeze_streak": 0,
                "failed_validation_checks": [],
                "checks": {},
            },
            "freshness": {
                "fresh": True,
                "latest_run_age_seconds": 10,
                "max_age_seconds": 93600,
                "source_count": 1,
                "reason": "within_threshold",
            },
            "probe_trends": [],
            "unstable_probes": [],
            "suppressed_alerts": {
                "count": 0,
                "latest_suppressed_at": "",
                "active_fingerprints": [],
                "suppressed_alerts": [],
                "reason": "no_suppressed_alerts",
            },
            "validation_drift": {
                "count": 0,
                "latest_failed_at": "",
                "active_failed_checks": [],
                "failures": [],
                "reason": "no_validation_failures",
            },
            "alert_escalation": {
                "longest_active_streak": 0,
                "latest_severe_at": "",
                "active_fingerprints": [],
                "streaks": [],
                "reason": "no_active_severe_streaks",
            },
            "probe_coverage_drift": {
                "missing_probe_count": 0,
                "missing_probes": [],
                "latest_seen_at_by_probe": {},
                "probes": [],
                "reason": "full_probe_coverage",
            },
            "severity_mix_drift": {
                "run_count": 1,
                "healthy_count": 1,
                "warning_count": 0,
                "severe_count": 0,
                "warning_ratio": 0.0,
                "runs": [],
                "reason": "all_healthy_or_severe_only_window",
            },
            "unknown_outcome_drift": {
                "run_count": 1,
                "unknown_run_count": 0,
                "unknown_probe_count": 0,
                "latest_unknown_at": "",
                "runs": [],
                "reason": "no_unknown_outcomes",
            },
            "probe_runtime_drift": {
                "slow_probe_count": 0,
                "slow_probes": [],
                "latest_slow_at": "",
                "slowest_probe_ms": 0,
                "probes": [],
                "reason": "no_slow_probes",
            },
            "recovery_loop_drift": {
                "recovery_event_count": 0,
                "looped_failed_checks": [],
                "latest_recovery_at": "",
                "events": [],
                "reason": "no_recovery_loops",
            },
            "delivery_latency_drift": {
                "slow_delivery_count": 0,
                "latest_slow_delivery_at": "",
                "max_delivery_latency_seconds": 900,
                "slowest_delivery_seconds": 0,
                "deliveries": [],
                "reason": "no_slow_deliveries",
            },
            "probe_flap_streak": {
                "flapping_probe_count": 0,
                "longest_flap_streak": 0,
                "latest_flap_at": "",
                "probes": [],
                "reason": "no_flap_streaks",
            },
            "probe_failure_streak": {
                "failing_probe_count": 0,
                "longest_failure_streak": 0,
                "latest_failure_at": "",
                "probes": [],
                "reason": "no_failure_streaks",
            },
            "probe_remediation_staleness": {
                "stale_probe_count": 0,
                "longest_stale_run_span": 0,
                "latest_stale_at": "",
                "probes": [],
                "reason": "no_stale_remediations",
            },
            "probe_evidence_age_drift": {
                "stale_evidence_probe_count": 0,
                "stale_evidence_probes": [],
                "latest_stale_evidence_at": "",
                "max_probe_evidence_age_seconds": 21600,
                "oldest_probe_evidence_seconds": 0,
                "probes": [],
                "reason": "no_stale_probe_evidence",
            },
            "probe_evidence_freshness_alignment": {
                "misaligned_probe_count": 0,
                "misaligned_probes": [],
                "latest_misaligned_at": "",
                "max_alignment_gap_seconds": 900,
                "largest_alignment_gap_seconds": 0,
                "probes": [],
                "reason": "aligned_probe_evidence",
            },
            "probe_evidence_timestamp_coverage": {
                "missing_timestamp_probe_count": 0,
                "missing_timestamp_probes": [],
                "latest_missing_timestamp_at": "",
                "probes": [],
                "reason": "full_probe_evidence_timestamp_coverage",
            },
            "probe_evidence_timestamp_regression": {
                "regressing_timestamp_probe_count": 0,
                "regressing_timestamp_probes": [],
                "latest_timestamp_regression_at": "",
                "largest_missing_run_streak": 0,
                "probes": [],
                "reason": "no_probe_evidence_timestamp_regressions",
            },
            "probe_evidence_freshness_regression": {
                "regressing_probe_count": 0,
                "regressing_probes": [],
                "latest_regression_at": "",
                "largest_regression_delta_seconds": 0,
                "probes": [],
                "reason": "no_probe_evidence_regressions",
            },
            "probe_evidence_future_timestamp": {
                "future_timestamp_probe_count": 0,
                "future_timestamp_probes": [],
                "latest_future_timestamp_at": "",
                "largest_future_gap_seconds": 0,
                "probes": [],
                "reason": "no_future_probe_evidence",
            },
            "probe_evidence_timestamp_churn": {
                "churning_timestamp_probe_count": 0,
                "churning_timestamp_probes": [],
                "latest_timestamp_churn_at": "",
                "largest_timestamp_delta_seconds": 0,
                "probes": [],
                "reason": "no_probe_evidence_timestamp_churn",
            },
            "probe_evidence_timestamp_jump_concentration": {
                "dominant_probe_name": "",
                "dominant_probe_jump_count": 0,
                "dominant_probe_jump_ratio": 0.0,
                "latest_dominant_jump_at": "",
                "probes": [],
                "reason": "no_dominant_timestamp_jump_probe",
            },
            "probe_evidence_timestamp_cohort": {
                "largest_timestamp_cohort_size": 0,
                "largest_timestamp_cohort_at": "",
                "largest_timestamp_cohort_run_at": "",
                "cohort_probe_names": [],
                "cohorts": [],
                "reason": "no_probe_evidence_timestamp_cohorts",
            },
            "probe_evidence_timestamp_cohort_recurrence": {
                "recurring_cohort_count": 0,
                "longest_cohort_recurrence": 0,
                "latest_recurring_cohort_at": "",
                "dominant_recurring_cohort": "",
                "cohorts": [],
                "reason": "no_probe_evidence_timestamp_cohort_recurrence",
            },
            "probe_evidence_timestamp_cohort_expansion": {
                "expanding_cohort_count": 0,
                "largest_cohort_expansion": 0,
                "latest_expanding_cohort_at": "",
                "dominant_expanding_cohort": "",
                "cohorts": [],
                "reason": "no_probe_evidence_timestamp_cohort_expansion",
            },
            "probe_evidence_timestamp_cohort_contraction": {
                "contracting_cohort_count": 0,
                "largest_contraction_probe_count": 0,
                "latest_contracting_cohort_at": "",
                "dominant_contracting_cohort": "",
                "cohorts": [],
                "reason": "no_probe_evidence_timestamp_cohort_contraction",
            },
            "probe_evidence_timestamp_cohort_rotation": {
                "rotating_cohort_count": 0,
                "largest_rotation_probe_count": 0,
                "latest_rotating_cohort_at": "",
                "dominant_rotating_cohort": "",
                "cohorts": [],
                "reason": "no_probe_evidence_timestamp_cohort_rotation",
            },
            "probe_evidence_timestamp_backslide": {
                "backsliding_timestamp_probe_count": 0,
                "backsliding_timestamp_probes": [],
                "latest_timestamp_backslide_at": "",
                "largest_timestamp_backslide_seconds": 0,
                "probes": [],
                "reason": "no_probe_evidence_timestamp_backslide",
            },
            "probe_evidence_timestamp_freeze": {
                "frozen_timestamp_probe_count": 0,
                "frozen_timestamp_probes": [],
                "latest_timestamp_freeze_at": "",
                "largest_timestamp_freeze_streak": 0,
                "probes": [],
                "reason": "no_probe_evidence_timestamp_freeze",
            },
        }

    def _digest_markdown(self) -> str:
        return "\n".join(
            [
                "# ARW Daily Digest",
                "## Operator summary",
                "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                "## Digest freshness gate",
                "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                "## Probe stability trend gate",
                "- unstable probes: 0",
                "## Suppressed severe alert visibility",
                "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                "## Validation drift visibility",
                "- count/latest_failed_at/active_failed_checks: 0/none/0",
                "## Alert escalation streak gate",
                "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                "## Missing probe coverage drift gate",
                "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                "## Severity mix drift gate",
                "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                "## Unknown outcome drift gate",
                "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                "## Probe runtime drift gate",
                "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                "## Recovery loop drift gate",
                "- recovery_event_count/looped_failed_checks/latest_recovery_at: 0/0/none",
                "## Delivery latency drift gate",
                "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 0/none/900",
                "## Probe flap streak gate",
                "- flapping_probe_count/longest_flap_streak/latest_flap_at: 0/0/none",
                "## Probe failure streak gate",
                "- failing_probe_count/longest_failure_streak/latest_failure_at: 0/0/none",
                "## Probe remediation staleness gate",
                "- stale_probe_count/longest_stale_run_span/latest_stale_at: 0/0/none",
                "## Probe evidence age drift gate",
                "- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at: 0/0/none",
                "## Probe evidence freshness alignment gate",
                "- misaligned_probe_count/misaligned_probes/latest_misaligned_at: 0/0/none",
                "## Probe evidence timestamp coverage gate",
                "- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at: 0/0/none",
                "## Probe evidence timestamp regression gate",
                "- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at: 0/0/none",
                "## Probe evidence freshness regression gate",
                "- regressing_probe_count/regressing_probes/latest_regression_at: 0/0/none",
                "## Probe evidence future timestamp gate",
                "- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at: 0/0/none",
                "## Probe evidence timestamp churn gate",
                "- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at: 0/0/none",
                "## Probe evidence timestamp jump concentration gate",
                "- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at: none/0/0.000/none",
                "## Probe evidence timestamp cohort gate",
                "- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at: 0/none/none",
                "## Probe evidence timestamp cohort recurrence gate",
                "- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at: 0/0/none",
                "## Probe evidence timestamp cohort expansion gate",
                "- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at: 0/0/none",
                "## Probe evidence timestamp cohort contraction gate",
                "- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at: 0/0/none",
                "## Probe evidence timestamp cohort rotation gate",
                "- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at: 0/0/none",
                "## Probe evidence timestamp backslide gate",
                "- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at: 0/0/none",
                "## Probe evidence timestamp freeze gate",
                "- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at: 0/0/none",
            ]
        )

    def test_inspect_validation_evidence_passes_when_all_required_blocks_exist(self) -> None:
        alert_payload = {
            "dedup": {
                "fingerprint": "abc",
                "duplicate": False,
                "cooldown_seconds": 10800,
                "last_alert_at": "",
                "suppressed": False,
                "reason": "first_severe_alert",
            }
        }
        alert_markdown = "# ARW Immediate Alert\n\n## Deduplication gate\n- fingerprint/cooldown/last_alert_at/reason: abc/10800//first_severe_alert\n"

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown(),
            alert_payload=alert_payload,
            alert_markdown=alert_markdown,
        )

        self.assertTrue(result["ok"])
        self.assertEqual(result["missing_evidence"], [])

    def test_inspect_validation_evidence_flags_missing_freshness_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("freshness")
        payload["operator_summary"]["freshness_state"] = "stale"
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown="# ARW Daily Digest\n\n## Operator summary\n- status: severity=healthy; freshness=stale; validation=passed; unstable_probes=0\n\n## Probe stability trend gate\n- unstable probes: 0\n",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "freshness",
                "missing_fields": [
                    "fresh",
                    "latest_run_age_seconds",
                    "max_age_seconds",
                    "source_count",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_operator_summary_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("operator_summary")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown="# ARW Daily Digest\n\n## Digest freshness gate\n- latest_run_age/max_age/source_count: 10/93600/1 (fresh)\n## Probe stability trend gate\n- unstable probes: 0\n",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "operator_summary",
                "missing_fields": ["operator_summary"],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "operator_summary",
                "missing_fields": ["## Operator summary"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_trend_fields(self) -> None:
        payload = self._digest_payload()
        payload["probe_trends"] = "not-a-list"
        payload.pop("unstable_probes")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_trends",
                "missing_fields": ["probe_trends", "unstable_probes"],
                "reason": "missing_fields",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_delivery_latency_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("delivery_latency_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "delivery_latency_drift",
                "missing_fields": [
                    "slow_delivery_count",
                    "latest_slow_delivery_at",
                    "max_delivery_latency_seconds",
                    "slowest_delivery_seconds",
                    "deliveries",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_flap_streak_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_flap_streak")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_flap_streak",
                "missing_fields": [
                    "flapping_probe_count",
                    "longest_flap_streak",
                    "latest_flap_at",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_suppressed_alerts_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("suppressed_alerts")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "suppressed_alerts",
                "missing_fields": [
                    "count",
                    "latest_suppressed_at",
                    "active_fingerprints",
                    "suppressed_alerts",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_validation_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("validation_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "validation_drift",
                "missing_fields": [
                    "count",
                    "latest_failed_at",
                    "active_failed_checks",
                    "failures",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_alert_escalation_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("alert_escalation")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "alert_escalation",
                "missing_fields": [
                    "longest_active_streak",
                    "latest_severe_at",
                    "active_fingerprints",
                    "streaks",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_coverage_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_coverage_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_coverage_drift",
                "missing_fields": [
                    "missing_probe_count",
                    "missing_probes",
                    "latest_seen_at_by_probe",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_severity_mix_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("severity_mix_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "severity_mix_drift",
                "missing_fields": [
                    "run_count",
                    "healthy_count",
                    "warning_count",
                    "severe_count",
                    "warning_ratio",
                    "runs",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_unknown_outcome_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("unknown_outcome_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "unknown_outcome_drift",
                "missing_fields": [
                    "run_count",
                    "unknown_run_count",
                    "unknown_probe_count",
                    "latest_unknown_at",
                    "runs",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_runtime_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_runtime_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_runtime_drift",
                "missing_fields": [
                    "slow_probe_count",
                    "slow_probes",
                    "latest_slow_at",
                    "slowest_probe_ms",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_recovery_loop_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("recovery_loop_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "recovery_loop_drift",
                "missing_fields": [
                    "recovery_event_count",
                    "looped_failed_checks",
                    "latest_recovery_at",
                    "events",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_malformed_dedup_block(self) -> None:
        result = inspect_validation_evidence(
            alert_payload={
                "dedup": {
                    "fingerprint": "abc",
                    "duplicate": True,
                    "cooldown_seconds": 10800,
                }
            },
            alert_markdown="# ARW Immediate Alert\n",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "alert_json",
                "gate": "dedup",
                "missing_fields": ["last_alert_at", "suppressed", "reason"],
                "reason": "missing_fields",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_distinguishes_missing_heading_from_missing_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- reason: within_threshold",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "freshness",
                "missing_fields": ["- latest_run_age/max_age/source_count:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_suppressed_alerts_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- reason: no_suppressed_alerts",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "suppressed_alerts",
                "missing_fields": ["- count/latest_suppressed_at/active_fingerprints:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_validation_drift_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- reason: no_validation_failures",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "validation_drift",
                "missing_fields": ["- count/latest_failed_at/active_failed_checks:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_alert_escalation_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- reason: no_active_severe_streaks",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "alert_escalation",
                "missing_fields": ["- longest_active_streak/latest_severe_at/active_fingerprints:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_coverage_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- reason: full_probe_coverage",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_coverage_drift",
                "missing_fields": ["- missing_probe_count/missing_probes/latest_seen_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_severity_mix_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- reason: all_healthy_or_severe_only_window",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "severity_mix_drift",
                "missing_fields": ["- warning_count/severe_count/run_count/warning_ratio:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_unknown_outcome_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- reason: no_unknown_outcomes",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "unknown_outcome_drift",
                "missing_fields": ["- unknown_run_count/unknown_probe_count/latest_unknown_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_recovery_loop_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                    "## Probe runtime drift gate",
                    "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                    "## Recovery loop drift gate",
                    "- reason: no_recovery_loops",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "recovery_loop_drift",
                "missing_fields": ["- recovery_event_count/looped_failed_checks/latest_recovery_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_flap_streak_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                    "## Probe runtime drift gate",
                    "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                    "## Recovery loop drift gate",
                    "- recovery_event_count/looped_failed_checks/latest_recovery_at: 0/0/none",
                    "## Delivery latency drift gate",
                    "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 0/none/900",
                    "## Probe flap streak gate",
                    "- reason: no_flap_streaks",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_flap_streak",
                "missing_fields": ["- flapping_probe_count/longest_flap_streak/latest_flap_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_gate_passes_when_all_checks_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_path = root / "arw-digest-20260226T170000Z.json"
            md_path = root / "arw-digest-20260226T170000Z.md"
            json_path.write_text(
                """{
  "validation_gate": {"passed": true, "failed_checks": [], "checks": {}, "artifact": {}, "evidence": {}},
  "operator_summary": {"status_line": "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=0; slowest_delivery_s=0; flapping_probes=0; longest_flap_streak=0; failing_probes=0; longest_failure_streak=0; stale_remediations=0; longest_stale_span=0; stale_probe_evidence=0; oldest_probe_evidence_s=0; missing_probe_timestamps=0; regressing_probe_timestamps=0; largest_missing_timestamp_streak=0; regressing_probe_evidence=0; largest_evidence_regression_s=0; future_probe_evidence=0; largest_future_gap_s=0; churning_probe_timestamps=0; largest_timestamp_delta_s=0; dominant_timestamp_jump_probe=none; dominant_timestamp_jump_ratio=0.000; largest_timestamp_cohort=0; timestamp_cohort_at=none; recurring_timestamp_cohorts=0; longest_timestamp_cohort_recurrence=0; expanding_timestamp_cohorts=0; largest_timestamp_cohort_expansion=0; contracting_timestamp_cohorts=0; largest_timestamp_cohort_contraction=0; rotating_timestamp_cohorts=0; largest_timestamp_cohort_rotation=0; backsliding_probe_timestamps=0; largest_timestamp_backslide_s=0; frozen_probe_timestamps=0; largest_timestamp_freeze_streak=0", "severity": "healthy", "freshness_state": "fresh", "validation_state": "passed", "unstable_probe_count": 0, "suppressed_severe_alert_count": 0, "validation_drift_failure_count": 0, "alert_escalation_streak": 0, "missing_probe_count": 0, "warning_run_count": 0, "warning_ratio": 0.0, "unknown_run_count": 0, "unknown_probe_count": 0, "slow_probe_count": 0, "slowest_probe_ms": 0, "recovery_loop_count": 0, "looped_check_count": 0, "slow_delivery_count": 0, "slowest_delivery_seconds": 0, "flapping_probe_count": 0, "longest_flap_streak": 0, "failing_probe_count": 0, "longest_failure_streak": 0, "stale_remediation_count": 0, "longest_stale_run_span": 0, "stale_probe_evidence_count": 0, "oldest_probe_evidence_seconds": 0, "misaligned_probe_evidence_count": 0, "largest_alignment_gap_seconds": 0, "missing_timestamp_probe_count": 0, "regressing_timestamp_probe_count": 0, "largest_missing_run_streak": 0, "regressing_probe_evidence_count": 0, "largest_evidence_regression_delta_seconds": 0, "future_probe_evidence_count": 0, "largest_future_gap_seconds": 0, "churning_timestamp_probe_count": 0, "largest_timestamp_delta_seconds": 0, "dominant_timestamp_jump_probe": "", "dominant_timestamp_jump_ratio": 0.0, "largest_timestamp_cohort": 0, "timestamp_cohort_at": "", "recurring_timestamp_cohort_count": 0, "longest_timestamp_cohort_recurrence": 0, "expanding_timestamp_cohort_count": 0, "largest_timestamp_cohort_expansion": 0, "contracting_timestamp_cohort_count": 0, "largest_timestamp_cohort_contraction": 0, "rotating_timestamp_cohort_count": 0, "largest_timestamp_cohort_rotation": 0, "backsliding_timestamp_probe_count": 0, "largest_timestamp_backslide_seconds": 0, "frozen_timestamp_probe_count": 0, "largest_timestamp_freeze_streak": 0, "failed_validation_checks": [], "checks": {}},
  "freshness": {"fresh": true, "latest_run_age_seconds": 10, "max_age_seconds": 93600, "source_count": 1, "reason": "within_threshold"},
  "probe_trends": [],
  "unstable_probes": [],
  "suppressed_alerts": {"count": 0, "latest_suppressed_at": "", "active_fingerprints": [], "suppressed_alerts": [], "reason": "no_suppressed_alerts"},
  "validation_drift": {"count": 0, "latest_failed_at": "", "active_failed_checks": [], "failures": [], "reason": "no_validation_failures"},
  "alert_escalation": {"longest_active_streak": 0, "latest_severe_at": "", "active_fingerprints": [], "streaks": [], "reason": "no_active_severe_streaks"},
  "probe_coverage_drift": {"missing_probe_count": 0, "missing_probes": [], "latest_seen_at_by_probe": {}, "probes": [], "reason": "full_probe_coverage"},
  "severity_mix_drift": {"run_count": 1, "healthy_count": 1, "warning_count": 0, "severe_count": 0, "warning_ratio": 0.0, "runs": [], "reason": "all_healthy_or_severe_only_window"},
  "unknown_outcome_drift": {"run_count": 1, "unknown_run_count": 0, "unknown_probe_count": 0, "latest_unknown_at": "", "runs": [], "reason": "no_unknown_outcomes"},
  "probe_runtime_drift": {"slow_probe_count": 0, "slow_probes": [], "latest_slow_at": "", "slowest_probe_ms": 0, "probes": [], "reason": "no_slow_probes"},
  "recovery_loop_drift": {"recovery_event_count": 0, "looped_failed_checks": [], "latest_recovery_at": "", "events": [], "reason": "no_recovery_loops"},
  "delivery_latency_drift": {"slow_delivery_count": 0, "latest_slow_delivery_at": "", "max_delivery_latency_seconds": 900, "slowest_delivery_seconds": 0, "deliveries": [], "reason": "no_slow_deliveries"},
  "probe_flap_streak": {"flapping_probe_count": 0, "longest_flap_streak": 0, "latest_flap_at": "", "probes": [], "reason": "no_flap_streaks"},
  "probe_failure_streak": {"failing_probe_count": 0, "longest_failure_streak": 0, "latest_failure_at": "", "probes": [], "reason": "no_failure_streaks"},
  "probe_remediation_staleness": {"stale_probe_count": 0, "longest_stale_run_span": 0, "latest_stale_at": "", "probes": [], "reason": "no_stale_remediations"},
  "probe_evidence_age_drift": {"stale_evidence_probe_count": 0, "stale_evidence_probes": [], "latest_stale_evidence_at": "", "max_probe_evidence_age_seconds": 21600, "oldest_probe_evidence_seconds": 0, "probes": [], "reason": "no_stale_probe_evidence"},
  "probe_evidence_freshness_alignment": {"misaligned_probe_count": 0, "misaligned_probes": [], "latest_misaligned_at": "", "max_alignment_gap_seconds": 900, "largest_alignment_gap_seconds": 0, "probes": [], "reason": "aligned_probe_evidence"},
  "probe_evidence_timestamp_coverage": {"missing_timestamp_probe_count": 0, "missing_timestamp_probes": [], "latest_missing_timestamp_at": "", "probes": [], "reason": "full_probe_evidence_timestamp_coverage"},
  "probe_evidence_timestamp_regression": {"regressing_timestamp_probe_count": 0, "regressing_timestamp_probes": [], "latest_timestamp_regression_at": "", "largest_missing_run_streak": 0, "probes": [], "reason": "no_probe_evidence_timestamp_regressions"},
  "probe_evidence_freshness_regression": {"regressing_probe_count": 0, "regressing_probes": [], "latest_regression_at": "", "largest_regression_delta_seconds": 0, "probes": [], "reason": "no_probe_evidence_regressions"},
  "probe_evidence_future_timestamp": {"future_timestamp_probe_count": 0, "future_timestamp_probes": [], "latest_future_timestamp_at": "", "largest_future_gap_seconds": 0, "probes": [], "reason": "no_future_probe_evidence"},
  "probe_evidence_timestamp_churn": {"churning_timestamp_probe_count": 0, "churning_timestamp_probes": [], "latest_timestamp_churn_at": "", "largest_timestamp_delta_seconds": 0, "probes": [], "reason": "no_probe_evidence_timestamp_churn"},
  "probe_evidence_timestamp_jump_concentration": {"dominant_probe_name": "", "dominant_probe_jump_count": 0, "dominant_probe_jump_ratio": 0.0, "latest_dominant_jump_at": "", "probes": [], "reason": "no_dominant_timestamp_jump_probe"},
  "probe_evidence_timestamp_cohort": {"largest_timestamp_cohort_size": 0, "largest_timestamp_cohort_at": "", "largest_timestamp_cohort_run_at": "", "cohort_probe_names": [], "cohorts": [], "reason": "no_probe_evidence_timestamp_cohorts"},
  "probe_evidence_timestamp_cohort_recurrence": {"recurring_cohort_count": 0, "longest_cohort_recurrence": 0, "latest_recurring_cohort_at": "", "dominant_recurring_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_recurrence"},
  "probe_evidence_timestamp_cohort_expansion": {"expanding_cohort_count": 0, "largest_cohort_expansion": 0, "latest_expanding_cohort_at": "", "dominant_expanding_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_expansion"},
  "probe_evidence_timestamp_cohort_contraction": {"contracting_cohort_count": 0, "largest_contraction_probe_count": 0, "latest_contracting_cohort_at": "", "dominant_contracting_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_contraction"},
  "probe_evidence_timestamp_cohort_rotation": {"rotating_cohort_count": 0, "largest_rotation_probe_count": 0, "latest_rotating_cohort_at": "", "dominant_rotating_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_rotation"},
  "probe_evidence_timestamp_backslide": {"backsliding_timestamp_probe_count": 0, "backsliding_timestamp_probes": [], "latest_timestamp_backslide_at": "", "largest_timestamp_backslide_seconds": 0, "probes": [], "reason": "no_probe_evidence_timestamp_backslide"},
  "probe_evidence_timestamp_freeze": {"frozen_timestamp_probe_count": 0, "frozen_timestamp_probes": [], "latest_timestamp_freeze_at": "", "largest_timestamp_freeze_streak": 0, "probes": [], "reason": "no_probe_evidence_timestamp_freeze"}
}
""",
                encoding="utf-8",
            )
            md_path.write_text(self._digest_markdown() + "\n", encoding="utf-8")

            gate = build_scorecard_validation_gate(
                artifact_json_path=str(json_path),
                artifact_markdown_path=str(md_path),
                expected_recipient="discord:channel:1470629147201110081",
                actual_recipient="discord:channel:1470629147201110081",
                send_ref="msg-123",
                confirmation_ref="ack-123",
            )

            self.assertTrue(gate["passed"])
            self.assertEqual(gate["status_line"], "gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none")
            self.assertEqual(gate["failed_checks"], [])
            self.assertEqual(gate["evidence"]["missing_evidence"], [])

    def test_gate_fails_closed_when_required_evidence_missing(self) -> None:
        gate = build_scorecard_validation_gate(
            artifact_json_path="/missing/arw-digest.json",
            artifact_markdown_path="/missing/arw-digest.md",
            expected_recipient="discord:channel:1470629147201110081",
            actual_recipient="discord:channel:DIFFERENT",
            send_ref="",
            confirmation_ref="",
        )

        self.assertFalse(gate["passed"])
        self.assertEqual(
            gate["failed_checks"],
            [
                "artifact_present",
                "recipient_verified",
                "send_evidence_present",
                "channel_confirmation_present",
            ],
        )

    def test_gate_output_contract_shape_is_stable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_path = root / "arw-digest-20260226T170000Z.json"
            md_path = root / "arw-digest-20260226T170000Z.md"
            json_path.write_text(
                """{
  "validation_gate": {"passed": true, "failed_checks": [], "checks": {}, "artifact": {}, "evidence": {}},
  "operator_summary": {"status_line": "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=0; slowest_delivery_s=0; flapping_probes=0; longest_flap_streak=0; failing_probes=0; longest_failure_streak=0; stale_remediations=0; longest_stale_span=0; stale_probe_evidence=0; oldest_probe_evidence_s=0; missing_probe_timestamps=0; regressing_probe_timestamps=0; largest_missing_timestamp_streak=0; regressing_probe_evidence=0; largest_evidence_regression_s=0; future_probe_evidence=0; largest_future_gap_s=0; churning_probe_timestamps=0; largest_timestamp_delta_s=0; dominant_timestamp_jump_probe=none; dominant_timestamp_jump_ratio=0.000; largest_timestamp_cohort=0; timestamp_cohort_at=none; recurring_timestamp_cohorts=0; longest_timestamp_cohort_recurrence=0; expanding_timestamp_cohorts=0; largest_timestamp_cohort_expansion=0; contracting_timestamp_cohorts=0; largest_timestamp_cohort_contraction=0; rotating_timestamp_cohorts=0; largest_timestamp_cohort_rotation=0; backsliding_probe_timestamps=0; largest_timestamp_backslide_s=0; frozen_probe_timestamps=0; largest_timestamp_freeze_streak=0", "severity": "healthy", "freshness_state": "fresh", "validation_state": "passed", "unstable_probe_count": 0, "suppressed_severe_alert_count": 0, "validation_drift_failure_count": 0, "alert_escalation_streak": 0, "missing_probe_count": 0, "warning_run_count": 0, "warning_ratio": 0.0, "unknown_run_count": 0, "unknown_probe_count": 0, "slow_probe_count": 0, "slowest_probe_ms": 0, "recovery_loop_count": 0, "looped_check_count": 0, "slow_delivery_count": 0, "slowest_delivery_seconds": 0, "flapping_probe_count": 0, "longest_flap_streak": 0, "failing_probe_count": 0, "longest_failure_streak": 0, "stale_remediation_count": 0, "longest_stale_run_span": 0, "stale_probe_evidence_count": 0, "oldest_probe_evidence_seconds": 0, "misaligned_probe_evidence_count": 0, "largest_alignment_gap_seconds": 0, "missing_timestamp_probe_count": 0, "regressing_timestamp_probe_count": 0, "largest_missing_run_streak": 0, "regressing_probe_evidence_count": 0, "largest_evidence_regression_delta_seconds": 0, "future_probe_evidence_count": 0, "largest_future_gap_seconds": 0, "churning_timestamp_probe_count": 0, "largest_timestamp_delta_seconds": 0, "dominant_timestamp_jump_probe": "", "dominant_timestamp_jump_ratio": 0.0, "largest_timestamp_cohort": 0, "timestamp_cohort_at": "", "recurring_timestamp_cohort_count": 0, "longest_timestamp_cohort_recurrence": 0, "expanding_timestamp_cohort_count": 0, "largest_timestamp_cohort_expansion": 0, "contracting_timestamp_cohort_count": 0, "largest_timestamp_cohort_contraction": 0, "rotating_timestamp_cohort_count": 0, "largest_timestamp_cohort_rotation": 0, "backsliding_timestamp_probe_count": 0, "largest_timestamp_backslide_seconds": 0, "frozen_timestamp_probe_count": 0, "largest_timestamp_freeze_streak": 0, "failed_validation_checks": [], "checks": {}},
  "freshness": {"fresh": true, "latest_run_age_seconds": 10, "max_age_seconds": 93600, "source_count": 1, "reason": "within_threshold"},
  "probe_trends": [],
  "unstable_probes": [],
  "suppressed_alerts": {"count": 0, "latest_suppressed_at": "", "active_fingerprints": [], "suppressed_alerts": [], "reason": "no_suppressed_alerts"},
  "validation_drift": {"count": 0, "latest_failed_at": "", "active_failed_checks": [], "failures": [], "reason": "no_validation_failures"},
  "alert_escalation": {"longest_active_streak": 0, "latest_severe_at": "", "active_fingerprints": [], "streaks": [], "reason": "no_active_severe_streaks"},
  "probe_coverage_drift": {"missing_probe_count": 0, "missing_probes": [], "latest_seen_at_by_probe": {}, "probes": [], "reason": "full_probe_coverage"},
  "severity_mix_drift": {"run_count": 1, "healthy_count": 1, "warning_count": 0, "severe_count": 0, "warning_ratio": 0.0, "runs": [], "reason": "all_healthy_or_severe_only_window"},
  "unknown_outcome_drift": {"run_count": 1, "unknown_run_count": 0, "unknown_probe_count": 0, "latest_unknown_at": "", "runs": [], "reason": "no_unknown_outcomes"},
  "probe_runtime_drift": {"slow_probe_count": 0, "slow_probes": [], "latest_slow_at": "", "slowest_probe_ms": 0, "probes": [], "reason": "no_slow_probes"},
  "recovery_loop_drift": {"recovery_event_count": 0, "looped_failed_checks": [], "latest_recovery_at": "", "events": [], "reason": "no_recovery_loops"},
  "delivery_latency_drift": {"slow_delivery_count": 0, "latest_slow_delivery_at": "", "max_delivery_latency_seconds": 900, "slowest_delivery_seconds": 0, "deliveries": [], "reason": "no_slow_deliveries"},
  "probe_flap_streak": {"flapping_probe_count": 0, "longest_flap_streak": 0, "latest_flap_at": "", "probes": [], "reason": "no_flap_streaks"},
  "probe_failure_streak": {"failing_probe_count": 0, "longest_failure_streak": 0, "latest_failure_at": "", "probes": [], "reason": "no_failure_streaks"},
  "probe_remediation_staleness": {"stale_probe_count": 0, "longest_stale_run_span": 0, "latest_stale_at": "", "probes": [], "reason": "no_stale_remediations"},
  "probe_evidence_age_drift": {"stale_evidence_probe_count": 0, "stale_evidence_probes": [], "latest_stale_evidence_at": "", "max_probe_evidence_age_seconds": 21600, "oldest_probe_evidence_seconds": 0, "probes": [], "reason": "no_stale_probe_evidence"},
  "probe_evidence_freshness_alignment": {"misaligned_probe_count": 0, "misaligned_probes": [], "latest_misaligned_at": "", "max_alignment_gap_seconds": 900, "largest_alignment_gap_seconds": 0, "probes": [], "reason": "aligned_probe_evidence"},
  "probe_evidence_timestamp_coverage": {"missing_timestamp_probe_count": 0, "missing_timestamp_probes": [], "latest_missing_timestamp_at": "", "probes": [], "reason": "full_probe_evidence_timestamp_coverage"},
  "probe_evidence_timestamp_regression": {"regressing_timestamp_probe_count": 0, "regressing_timestamp_probes": [], "latest_timestamp_regression_at": "", "largest_missing_run_streak": 0, "probes": [], "reason": "no_probe_evidence_timestamp_regressions"},
  "probe_evidence_freshness_regression": {"regressing_probe_count": 0, "regressing_probes": [], "latest_regression_at": "", "largest_regression_delta_seconds": 0, "probes": [], "reason": "no_probe_evidence_regressions"},
  "probe_evidence_future_timestamp": {"future_timestamp_probe_count": 0, "future_timestamp_probes": [], "latest_future_timestamp_at": "", "largest_future_gap_seconds": 0, "probes": [], "reason": "no_future_probe_evidence"},
  "probe_evidence_timestamp_churn": {"churning_timestamp_probe_count": 0, "churning_timestamp_probes": [], "latest_timestamp_churn_at": "", "largest_timestamp_delta_seconds": 0, "probes": [], "reason": "no_probe_evidence_timestamp_churn"},
  "probe_evidence_timestamp_jump_concentration": {"dominant_probe_name": "", "dominant_probe_jump_count": 0, "dominant_probe_jump_ratio": 0.0, "latest_dominant_jump_at": "", "probes": [], "reason": "no_dominant_timestamp_jump_probe"},
  "probe_evidence_timestamp_cohort": {"largest_timestamp_cohort_size": 0, "largest_timestamp_cohort_at": "", "largest_timestamp_cohort_run_at": "", "cohort_probe_names": [], "cohorts": [], "reason": "no_probe_evidence_timestamp_cohorts"},
  "probe_evidence_timestamp_cohort_recurrence": {"recurring_cohort_count": 0, "longest_cohort_recurrence": 0, "latest_recurring_cohort_at": "", "dominant_recurring_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_recurrence"},
  "probe_evidence_timestamp_cohort_expansion": {"expanding_cohort_count": 0, "largest_cohort_expansion": 0, "latest_expanding_cohort_at": "", "dominant_expanding_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_expansion"},
  "probe_evidence_timestamp_cohort_contraction": {"contracting_cohort_count": 0, "largest_contraction_probe_count": 0, "latest_contracting_cohort_at": "", "dominant_contracting_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_contraction"},
  "probe_evidence_timestamp_cohort_rotation": {"rotating_cohort_count": 0, "largest_rotation_probe_count": 0, "latest_rotating_cohort_at": "", "dominant_rotating_cohort": "", "cohorts": [], "reason": "no_probe_evidence_timestamp_cohort_rotation"},
  "probe_evidence_timestamp_backslide": {"backsliding_timestamp_probe_count": 0, "backsliding_timestamp_probes": [], "latest_timestamp_backslide_at": "", "largest_timestamp_backslide_seconds": 0, "probes": [], "reason": "no_probe_evidence_timestamp_backslide"},
  "probe_evidence_timestamp_freeze": {"frozen_timestamp_probe_count": 0, "frozen_timestamp_probes": [], "latest_timestamp_freeze_at": "", "largest_timestamp_freeze_streak": 0, "probes": [], "reason": "no_probe_evidence_timestamp_freeze"}
}
""",
                encoding="utf-8",
            )
            md_path.write_text(self._digest_markdown() + "\n", encoding="utf-8")

            gate = build_scorecard_validation_gate(
                artifact_json_path=str(json_path),
                artifact_markdown_path=str(md_path),
                expected_recipient="discord:channel:1470629147201110081",
                actual_recipient="discord:channel:1470629147201110081",
                send_ref=None,
                confirmation_ref=None,
            )

            self.assertEqual(
                set(gate.keys()),
                {
                    "kind",
                    "version",
                    "generated_at",
                    "passed",
                    "status_line",
                    "checks",
                    "artifact",
                    "evidence",
                    "failed_checks",
                },
            )
            self.assertIn("validation_evidence_present", gate["checks"])
            self.assertEqual(
                gate["status_line"],
                "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present,channel_confirmation_present",
            )
            self.assertEqual(gate["evidence"]["send_ref"], "")
            self.assertEqual(gate["evidence"]["confirmation_ref"], "")
            self.assertEqual(
                gate["evidence"]["operator_summary"],
                {
                    "present": True,
                    "status_line": "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=0; slowest_delivery_s=0; flapping_probes=0; longest_flap_streak=0; failing_probes=0; longest_failure_streak=0; stale_remediations=0; longest_stale_span=0; stale_probe_evidence=0; oldest_probe_evidence_s=0; missing_probe_timestamps=0; regressing_probe_timestamps=0; largest_missing_timestamp_streak=0; regressing_probe_evidence=0; largest_evidence_regression_s=0; future_probe_evidence=0; largest_future_gap_s=0; churning_probe_timestamps=0; largest_timestamp_delta_s=0; dominant_timestamp_jump_probe=none; dominant_timestamp_jump_ratio=0.000; largest_timestamp_cohort=0; timestamp_cohort_at=none; recurring_timestamp_cohorts=0; longest_timestamp_cohort_recurrence=0; expanding_timestamp_cohorts=0; largest_timestamp_cohort_expansion=0; contracting_timestamp_cohorts=0; largest_timestamp_cohort_contraction=0; rotating_timestamp_cohorts=0; largest_timestamp_cohort_rotation=0; backsliding_probe_timestamps=0; largest_timestamp_backslide_s=0; frozen_probe_timestamps=0; largest_timestamp_freeze_streak=0",
                    "severity": "healthy",
                    "freshness_state": "fresh",
                    "validation_state": "passed",
                    "unstable_probe_count": 0,
                    "suppressed_severe_alert_count": 0,
                    "validation_drift_failure_count": 0,
                    "alert_escalation_streak": 0,
                    "missing_probe_count": 0,
                    "warning_run_count": 0,
                    "warning_ratio": 0.0,
                    "unknown_run_count": 0,
                    "unknown_probe_count": 0,
                    "slow_probe_count": 0,
                    "slowest_probe_ms": 0,
                    "recovery_loop_count": 0,
                    "looped_check_count": 0,
                    "slow_delivery_count": 0,
                    "slowest_delivery_seconds": 0,
                    "flapping_probe_count": 0,
                    "longest_flap_streak": 0,
                    "failing_probe_count": 0,
                    "longest_failure_streak": 0,
                    "stale_remediation_count": 0,
                    "longest_stale_run_span": 0,
                    "stale_probe_evidence_count": 0,
                    "oldest_probe_evidence_seconds": 0,
                    "misaligned_probe_evidence_count": 0,
                    "largest_alignment_gap_seconds": 0,
                    "missing_timestamp_probe_count": 0,
                    "regressing_timestamp_probe_count": 0,
                    "largest_missing_run_streak": 0,
                    "regressing_probe_evidence_count": 0,
                    "largest_evidence_regression_delta_seconds": 0,
                    "future_probe_evidence_count": 0,
                    "largest_future_gap_seconds": 0,
                    "churning_timestamp_probe_count": 0,
                    "largest_timestamp_delta_seconds": 0,
                    "dominant_timestamp_jump_probe": "",
                    "dominant_timestamp_jump_ratio": 0.0,
                    "largest_timestamp_cohort": 0,
                    "timestamp_cohort_at": "",
                    "recurring_timestamp_cohort_count": 0,
                    "longest_timestamp_cohort_recurrence": 0,
                    "expanding_timestamp_cohort_count": 0,
                    "largest_timestamp_cohort_expansion": 0,
                    "contracting_timestamp_cohort_count": 0,
                    "largest_timestamp_cohort_contraction": 0,
                    "rotating_timestamp_cohort_count": 0,
                    "largest_timestamp_cohort_rotation": 0,
                    "backsliding_timestamp_probe_count": 0,
                    "largest_timestamp_backslide_seconds": 0,
                    "frozen_timestamp_probe_count": 0,
                    "largest_timestamp_freeze_streak": 0,
                    "failed_validation_checks": [],
                },
            )
            self.assertEqual(gate["evidence"]["missing_evidence"], [])

    def test_gate_fails_closed_when_digest_markdown_rationale_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_path = root / "arw-digest-20260226T170000Z.json"
            md_path = root / "arw-digest-20260226T170000Z.md"
            json_path.write_text(
                """{
  \"validation_gate\": {\"passed\": true, \"failed_checks\": [], \"checks\": {}, \"artifact\": {}, \"evidence\": {}},
  \"operator_summary\": {\"status_line\": \"severity=healthy; freshness=fresh; validation=passed; unstable_probes=0\", \"severity\": \"healthy\", \"freshness_state\": \"fresh\", \"validation_state\": \"passed\", \"unstable_probe_count\": 0, \"failed_validation_checks\": [], \"checks\": {}},
  \"freshness\": {\"fresh\": true, \"latest_run_age_seconds\": 10, \"max_age_seconds\": 93600, \"source_count\": 1, \"reason\": \"within_threshold\"},
  \"probe_trends\": [],
  \"unstable_probes\": [],
  \"suppressed_alerts\": {\"count\": 0, \"latest_suppressed_at\": \"\", \"active_fingerprints\": [], \"suppressed_alerts\": [], \"reason\": \"no_suppressed_alerts\"}
}\n""",
                encoding="utf-8",
            )
            md_path.write_text(
                "# ARW Daily Digest\n\n## Operator summary\n- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0\n## Digest freshness gate\n- reason: within_threshold\n## Probe stability trend gate\n- unstable probes: 0\n",
                encoding="utf-8",
            )

            gate = build_scorecard_validation_gate(
                artifact_json_path=str(json_path),
                artifact_markdown_path=str(md_path),
                expected_recipient="discord:channel:1470629147201110081",
                actual_recipient="discord:channel:1470629147201110081",
                send_ref="msg-123",
                confirmation_ref="ack-123",
            )

            self.assertFalse(gate["passed"])
            self.assertIn("validation_evidence_present", gate["failed_checks"])
            self.assertIn(
                {
                    "artifact": "digest_markdown",
                    "gate": "freshness",
                    "missing_fields": ["- latest_run_age/max_age/source_count:"],
                    "reason": "missing_rationale",
                },
                gate["evidence"]["missing_evidence"],
            )

    def test_gate_persists_missing_operator_summary_evidence_for_downstream_delivery(self) -> None:
        gate = build_scorecard_validation_gate(
            artifact_json_path="/missing/arw-digest.json",
            artifact_markdown_path="/missing/arw-digest.md",
            expected_recipient="discord:channel:1470629147201110081",
            actual_recipient="discord:channel:1470629147201110081",
            send_ref="msg-123",
            confirmation_ref="ack-123",
        )

        self.assertEqual(gate["status_line"], "")
        self.assertEqual(
            gate["evidence"]["operator_summary"],
            {
                "present": False,
                "status_line": "",
                "severity": "",
                "freshness_state": "",
                "validation_state": "",
                "unstable_probe_count": None,
                "suppressed_severe_alert_count": 0,
                "validation_drift_failure_count": 0,
                "alert_escalation_streak": 0,
                "missing_probe_count": 0,
                "warning_run_count": 0,
                "warning_ratio": 0.0,
                "unknown_run_count": 0,
                "unknown_probe_count": 0,
                "slow_probe_count": 0,
                "slowest_probe_ms": 0,
                "recovery_loop_count": 0,
                "looped_check_count": 0,
                "slow_delivery_count": 0,
                "slowest_delivery_seconds": 0,
                "flapping_probe_count": 0,
                "longest_flap_streak": 0,
                "failing_probe_count": 0,
                "longest_failure_streak": 0,
                "stale_remediation_count": 0,
                "longest_stale_run_span": 0,
                "stale_probe_evidence_count": 0,
                "oldest_probe_evidence_seconds": 0,
                "misaligned_probe_evidence_count": 0,
                "largest_alignment_gap_seconds": 0,
                "missing_timestamp_probe_count": 0,
                "regressing_timestamp_probe_count": 0,
                "largest_missing_run_streak": 0,
                "regressing_probe_evidence_count": 0,
                "largest_evidence_regression_delta_seconds": 0,
                "future_probe_evidence_count": 0,
                "largest_future_gap_seconds": 0,
                "churning_timestamp_probe_count": 0,
                "largest_timestamp_delta_seconds": 0,
                "dominant_timestamp_jump_probe": "",
                "dominant_timestamp_jump_ratio": 0.0,
                "largest_timestamp_cohort": 0,
                "timestamp_cohort_at": "",
                "recurring_timestamp_cohort_count": 0,
                "longest_timestamp_cohort_recurrence": 0,
                "expanding_timestamp_cohort_count": 0,
                "largest_timestamp_cohort_expansion": 0,
                "contracting_timestamp_cohort_count": 0,
                "largest_timestamp_cohort_contraction": 0,
                "rotating_timestamp_cohort_count": 0,
                "largest_timestamp_cohort_rotation": 0,
                "backsliding_timestamp_probe_count": 0,
                "largest_timestamp_backslide_seconds": 0,
                "frozen_timestamp_probe_count": 0,
                "largest_timestamp_freeze_streak": 0,
                "failed_validation_checks": [],
            },
        )

    def test_render_validation_delivery_preamble_uses_single_line_status_and_artifacts(self) -> None:
        preamble = render_validation_delivery_preamble(
            {
                "status_line": "gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none",
                "artifact": {
                    "json_path": "/tmp/arw-digest-20260312T181500Z.json",
                    "markdown_path": "/tmp/arw-digest-20260312T181500Z.md",
                },
            }
        )

        self.assertEqual(
            preamble,
            "ARW scorecard: gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none | artifacts=arw-digest-20260312T181500Z.json,arw-digest-20260312T181500Z.md",
        )

    def test_render_validation_delivery_preamble_fails_closed_when_status_line_missing(self) -> None:
        self.assertEqual(render_validation_delivery_preamble({"artifact": {"json_path": "/tmp/x.json"}}), "")
        self.assertEqual(render_validation_delivery_preamble(None), "")

    def test_persist_writes_validation_artifact_with_expected_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "artifacts" / "arw"
            gate = {
                "kind": "scorecard_validation_gate",
                "version": "1.2",
                "passed": True,
                "checks": {},
                "artifact": {},
                "evidence": {},
                "failed_checks": [],
            }

            path = persist_scorecard_validation_gate(gate, out_dir)

            self.assertTrue(path.is_file())
            self.assertTrue(path.name.startswith("validation-"))
            self.assertEqual(path.suffix, ".json")

    def test_inspect_validation_evidence_flags_missing_probe_failure_streak_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_failure_streak")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_failure_streak",
                "missing_fields": [
                    "failing_probe_count",
                    "longest_failure_streak",
                    "latest_failure_at",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_failure_streak_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                    "## Probe runtime drift gate",
                    "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                    "## Recovery loop drift gate",
                    "- recovery_event_count/looped_failed_checks/latest_recovery_at: 0/0/none",
                    "## Delivery latency drift gate",
                    "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 0/none/900",
                    "## Probe flap streak gate",
                    "- flapping_probe_count/longest_flap_streak/latest_flap_at: 0/0/none",
                    "## Probe failure streak gate",
                    "- reason: no_failure_streaks",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_failure_streak",
                "missing_fields": ["- failing_probe_count/longest_failure_streak/latest_failure_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )



    def test_inspect_validation_evidence_flags_missing_probe_remediation_staleness_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_remediation_staleness")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_remediation_staleness",
                "missing_fields": [
                    "stale_probe_count",
                    "longest_stale_run_span",
                    "latest_stale_at",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_remediation_staleness_markdown_heading(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                    "## Probe runtime drift gate",
                    "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                    "## Recovery loop drift gate",
                    "- recovery_event_count/looped_failed_checks/latest_recovery_at: 0/0/none",
                    "## Delivery latency drift gate",
                    "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 0/none/900",
                    "## Probe flap streak gate",
                    "- flapping_probe_count/longest_flap_streak/latest_flap_at: 0/0/none",
                    "## Probe failure streak gate",
                    "- failing_probe_count/longest_failure_streak/latest_failure_at: 0/0/none",
                    "## Missing probe remediation staleness heading",
                    "- stale_probe_count/longest_stale_run_span/latest_stale_at: 0/0/none",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_remediation_staleness",
                "missing_fields": ["## Probe remediation staleness gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_remediation_staleness_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                    "## Probe runtime drift gate",
                    "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                    "## Recovery loop drift gate",
                    "- recovery_event_count/looped_failed_checks/latest_recovery_at: 0/0/none",
                    "## Delivery latency drift gate",
                    "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 0/none/900",
                    "## Probe flap streak gate",
                    "- flapping_probe_count/longest_flap_streak/latest_flap_at: 0/0/none",
                    "## Probe failure streak gate",
                    "- failing_probe_count/longest_failure_streak/latest_failure_at: 0/0/none",
                    "## Probe remediation staleness gate",
                    "- reason: no_stale_remediations",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_remediation_staleness",
                "missing_fields": ["- stale_probe_count/longest_stale_run_span/latest_stale_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )


    def test_inspect_validation_evidence_flags_missing_probe_evidence_age_drift_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_age_drift")
        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_age_drift",
                "missing_fields": [
                    "stale_evidence_probe_count",
                    "stale_evidence_probes",
                    "latest_stale_evidence_at",
                    "max_probe_evidence_age_seconds",
                    "oldest_probe_evidence_seconds",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_age_drift_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown="\n".join(
                [
                    "# ARW Daily Digest",
                    "## Operator summary",
                    "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0",
                    "## Digest freshness gate",
                    "- latest_run_age/max_age/source_count: 10/93600/1 (fresh)",
                    "## Probe stability trend gate",
                    "- unstable probes: 0",
                    "## Suppressed severe alert visibility",
                    "- count/latest_suppressed_at/active_fingerprints: 0/none/0",
                    "## Validation drift visibility",
                    "- count/latest_failed_at/active_failed_checks: 0/none/0",
                    "## Alert escalation streak gate",
                    "- longest_active_streak/latest_severe_at/active_fingerprints: 0/none/0",
                    "## Missing probe coverage drift gate",
                    "- missing_probe_count/missing_probes/latest_seen_at: 0/0/none",
                    "## Severity mix drift gate",
                    "- warning_count/severe_count/run_count/warning_ratio: 0/0/1/0.000",
                    "## Unknown outcome drift gate",
                    "- unknown_run_count/unknown_probe_count/latest_unknown_at: 0/0/none",
                    "## Probe runtime drift gate",
                    "- slow_probe_count/slow_probes/latest_slow_at: 0/0/none",
                    "## Recovery loop drift gate",
                    "- recovery_event_count/looped_failed_checks/latest_recovery_at: 0/0/none",
                    "## Delivery latency drift gate",
                    "- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 0/none/900",
                    "## Probe flap streak gate",
                    "- flapping_probe_count/longest_flap_streak/latest_flap_at: 0/0/none",
                    "## Probe failure streak gate",
                    "- failing_probe_count/longest_failure_streak/latest_failure_at: 0/0/none",
                    "## Probe remediation staleness gate",
                    "- stale_probe_count/longest_stale_run_span/latest_stale_at: 0/0/none",
                    "## Probe evidence age drift gate",
                    "- reason: no_stale_probe_evidence",
                ]
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_age_drift",
                "missing_fields": ["- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )



    def test_inspect_validation_evidence_flags_missing_probe_evidence_freshness_alignment_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_freshness_alignment")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_freshness_alignment",
                "missing_fields": [
                    "misaligned_probe_count",
                    "misaligned_probes",
                    "latest_misaligned_at",
                    "max_alignment_gap_seconds",
                    "largest_alignment_gap_seconds",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_freshness_alignment_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- misaligned_probe_count/misaligned_probes/latest_misaligned_at: 0/0/none",
                "- freshness alignment drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_freshness_alignment",
                "missing_fields": [
                    "- misaligned_probe_count/misaligned_probes/latest_misaligned_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_coverage_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_coverage")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_coverage",
                "missing_fields": [
                    "missing_timestamp_probe_count",
                    "missing_timestamp_probes",
                    "latest_missing_timestamp_at",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_coverage_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at: 0/0/none",
                "- timestamp coverage drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_coverage",
                "missing_fields": [
                    "- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_regression_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_regression")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_regression",
                "missing_fields": [
                    "regressing_timestamp_probe_count",
                    "regressing_timestamp_probes",
                    "latest_timestamp_regression_at",
                    "largest_missing_run_streak",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_regression_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at: 0/0/none",
                "- timestamp regression drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_regression",
                "missing_fields": [
                    "- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_freshness_regression_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_freshness_regression")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_freshness_regression",
                "missing_fields": [
                    "regressing_probe_count",
                    "regressing_probes",
                    "latest_regression_at",
                    "largest_regression_delta_seconds",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_freshness_regression_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- regressing_probe_count/regressing_probes/latest_regression_at: 0/0/none",
                "- evidence freshness regression drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_freshness_regression",
                "missing_fields": [
                    "- regressing_probe_count/regressing_probes/latest_regression_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )



    def test_inspect_validation_evidence_flags_missing_probe_evidence_future_timestamp_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_future_timestamp")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_future_timestamp",
                "missing_fields": [
                    "future_timestamp_probe_count",
                    "future_timestamp_probes",
                    "latest_future_timestamp_at",
                    "largest_future_gap_seconds",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_future_timestamp_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at: 0/0/none",
                "- future timestamp drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_future_timestamp",
                "missing_fields": [
                    "- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_churn_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_churn")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_churn",
                "missing_fields": [
                    "churning_timestamp_probe_count",
                    "churning_timestamp_probes",
                    "latest_timestamp_churn_at",
                    "largest_timestamp_delta_seconds",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_churn_markdown_heading(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "## Probe evidence timestamp churn gate",
                "## Timestamp churn drift gate",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_churn",
                "missing_fields": ["## Probe evidence timestamp churn gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_churn_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at: 0/0/none",
                "- timestamp churn drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_churn",
                "missing_fields": [
                    "- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_jump_concentration_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_jump_concentration")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_jump_concentration",
                "missing_fields": [
                    "dominant_probe_name",
                    "dominant_probe_jump_count",
                    "dominant_probe_jump_ratio",
                    "latest_dominant_jump_at",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_jump_concentration_markdown_heading(self) -> None:
        markdown = self._digest_markdown().replace("## Probe evidence timestamp jump concentration gate\n", "")

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_jump_concentration",
                "missing_fields": ["## Probe evidence timestamp jump concentration gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_jump_concentration_markdown_rationale(self) -> None:
        markdown = self._digest_markdown().replace(
            "- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at: none/0/0.000/none\n",
            "",
        )

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_jump_concentration",
                "missing_fields": ["- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_cohort")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_cohort",
                "missing_fields": [
                    "largest_timestamp_cohort_size",
                    "largest_timestamp_cohort_at",
                    "largest_timestamp_cohort_run_at",
                    "cohort_probe_names",
                    "cohorts",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_markdown_heading(self) -> None:
        markdown = self._digest_markdown().replace("## Probe evidence timestamp cohort gate\n", "")

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort",
                "missing_fields": ["## Probe evidence timestamp cohort gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_markdown_rationale(self) -> None:
        markdown = self._digest_markdown().replace(
            "- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at: 0/none/none\n",
            "",
        )

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort",
                "missing_fields": ["- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_recurrence_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_cohort_recurrence")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_cohort_recurrence",
                "missing_fields": [
                    "recurring_cohort_count",
                    "longest_cohort_recurrence",
                    "latest_recurring_cohort_at",
                    "dominant_recurring_cohort",
                    "cohorts",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_recurrence_markdown_heading(self) -> None:
        markdown = self._digest_markdown().replace("## Probe evidence timestamp cohort recurrence gate\n", "")

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_recurrence",
                "missing_fields": ["## Probe evidence timestamp cohort recurrence gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_recurrence_markdown_rationale(self) -> None:
        markdown = self._digest_markdown().replace(
            "- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at: 0/0/none\n",
            "",
        )

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_recurrence",
                "missing_fields": ["- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_expansion_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_cohort_expansion")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_cohort_expansion",
                "missing_fields": [
                    "expanding_cohort_count",
                    "largest_cohort_expansion",
                    "latest_expanding_cohort_at",
                    "dominant_expanding_cohort",
                    "cohorts",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_expansion_markdown_heading(self) -> None:
        markdown = self._digest_markdown().replace("## Probe evidence timestamp cohort expansion gate\n", "")

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_expansion",
                "missing_fields": ["## Probe evidence timestamp cohort expansion gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_expansion_markdown_rationale(self) -> None:
        markdown = self._digest_markdown().replace(
            "- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at: 0/0/none\n",
            "",
        )

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_expansion",
                "missing_fields": ["- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_contraction_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_cohort_contraction")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_cohort_contraction",
                "missing_fields": [
                    "contracting_cohort_count",
                    "largest_contraction_probe_count",
                    "latest_contracting_cohort_at",
                    "dominant_contracting_cohort",
                    "cohorts",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_contraction_markdown_heading(self) -> None:
        markdown = self._digest_markdown().replace("## Probe evidence timestamp cohort contraction gate\n", "")

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_contraction",
                "missing_fields": ["## Probe evidence timestamp cohort contraction gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_contraction_markdown_rationale(self) -> None:
        markdown = self._digest_markdown().replace(
            "- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at: 0/0/none\n",
            "",
        )

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_contraction",
                "missing_fields": ["- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_rotation_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_cohort_rotation")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_cohort_rotation",
                "missing_fields": [
                    "rotating_cohort_count",
                    "largest_rotation_probe_count",
                    "latest_rotating_cohort_at",
                    "dominant_rotating_cohort",
                    "cohorts",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_rotation_markdown_heading(self) -> None:
        markdown = self._digest_markdown().replace("## Probe evidence timestamp cohort rotation gate\n", "")

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_rotation",
                "missing_fields": ["## Probe evidence timestamp cohort rotation gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_cohort_rotation_markdown_rationale(self) -> None:
        markdown = self._digest_markdown().replace(
            "- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at: 0/0/none\n",
            "",
        )

        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=markdown,
            alert_payload=None,
            alert_markdown="",
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_cohort_rotation",
                "missing_fields": ["- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:"],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_backslide_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_backslide")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_backslide",
                "missing_fields": [
                    "backsliding_timestamp_probe_count",
                    "backsliding_timestamp_probes",
                    "latest_timestamp_backslide_at",
                    "largest_timestamp_backslide_seconds",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_backslide_markdown_heading(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "## Probe evidence timestamp backslide gate",
                "## Timestamp backslide drift gate",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_backslide",
                "missing_fields": ["## Probe evidence timestamp backslide gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_backslide_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at: 0/0/none",
                "- timestamp backslide drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_backslide",
                "missing_fields": [
                    "- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_freeze_block(self) -> None:
        payload = self._digest_payload()
        payload.pop("probe_evidence_timestamp_freeze")

        result = inspect_validation_evidence(
            digest_payload=payload,
            digest_markdown=self._digest_markdown(),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_json",
                "gate": "probe_evidence_timestamp_freeze",
                "missing_fields": [
                    "frozen_timestamp_probe_count",
                    "frozen_timestamp_probes",
                    "latest_timestamp_freeze_at",
                    "largest_timestamp_freeze_streak",
                    "probes",
                    "reason",
                ],
                "reason": "missing_block",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_freeze_markdown_heading(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "## Probe evidence timestamp freeze gate",
                "## Timestamp freeze drift gate",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_freeze",
                "missing_fields": ["## Probe evidence timestamp freeze gate"],
                "reason": "missing_heading",
            },
            result["missing_evidence"],
        )

    def test_inspect_validation_evidence_flags_missing_probe_evidence_timestamp_freeze_markdown_rationale(self) -> None:
        result = inspect_validation_evidence(
            digest_payload=self._digest_payload(),
            digest_markdown=self._digest_markdown().replace(
                "- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at: 0/0/none",
                "- timestamp freeze drift: unavailable",
            ),
        )

        self.assertFalse(result["ok"])
        self.assertIn(
            {
                "artifact": "digest_markdown",
                "gate": "probe_evidence_timestamp_freeze",
                "missing_fields": [
                    "- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:",
                ],
                "reason": "missing_rationale",
            },
            result["missing_evidence"],
        )

if __name__ == "__main__":
    unittest.main()
