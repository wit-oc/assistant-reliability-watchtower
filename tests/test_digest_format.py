from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from arw.digest import (
    DigestWindow,
    load_alert_escalation_rollup,
    load_probe_coverage_drift_rollup,
    load_probe_evidence_freshness_alignment_rollup,
    load_probe_evidence_timestamp_regression_rollup,
    load_probe_evidence_freshness_regression_rollup,
    load_probe_evidence_future_timestamp_rollup,
    load_probe_evidence_timestamp_churn_rollup,
    load_probe_evidence_timestamp_jump_concentration_rollup,
    load_probe_evidence_timestamp_cohort_rollup,
    load_probe_evidence_timestamp_cohort_recurrence_rollup,
    load_probe_evidence_timestamp_cohort_expansion_rollup,
    load_probe_evidence_timestamp_cohort_contraction_rollup,
    load_probe_evidence_timestamp_cohort_rotation_rollup,
    load_probe_evidence_timestamp_backslide_rollup,
    load_probe_evidence_timestamp_freeze_rollup,
    load_probe_runtime_drift_rollup,
    load_probe_flap_streak_rollup,
    load_probe_failure_streak_rollup,
    load_probe_remediation_staleness_rollup,
    load_probe_evidence_age_drift_rollup,
    load_probe_evidence_timestamp_coverage_rollup,
    load_recovery_loop_drift_rollup,
    load_delivery_latency_drift_rollup,
    load_severity_mix_drift_rollup,
    load_suppressed_alert_rollup,
    load_unknown_outcome_drift_rollup,
    load_validation_drift_rollup,
    render_digest_markdown,
)


class DigestFormatTests(unittest.TestCase):
    def _base_digest(self) -> dict:
        return {
            "generated_at": "2026-02-26T15:00:00+00:00",
            "window": {
                "hours": 24,
                "started_at": "2026-02-25T15:00:00+00:00",
                "finished_at": "2026-02-26T15:00:00+00:00",
            },
            "run_count": 1,
            "severity": "healthy",
            "totals": {"pass": 3, "degraded": 0, "fail": 0},
            "operator_summary": {
                "status_line": "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=0; slowest_delivery_s=0; missing_probe_timestamps=0; regressing_probe_timestamps=0; largest_missing_timestamp_streak=0; regressing_probe_evidence=0; largest_evidence_regression_s=0; future_probe_evidence=0; largest_future_gap_s=0; churning_probe_timestamps=0; largest_timestamp_delta_s=0; dominant_timestamp_jump_probe=none; dominant_timestamp_jump_ratio=0.000; largest_timestamp_cohort=0; timestamp_cohort_at=none; recurring_timestamp_cohorts=0; longest_timestamp_cohort_recurrence=0; expanding_timestamp_cohorts=0; largest_timestamp_cohort_expansion=0; contracting_timestamp_cohorts=0; largest_timestamp_cohort_contraction=0; rotating_timestamp_cohorts=0; largest_timestamp_cohort_rotation=0; backsliding_probe_timestamps=0; largest_timestamp_backslide_s=0; frozen_probe_timestamps=0; largest_timestamp_freeze_streak=0",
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
                "checks": {
                    "freshness_present": True,
                    "probe_trends_present": True,
                    "unstable_probes_present": True,
                    "suppressed_alert_visibility_present": True,
                    "validation_drift_present": True,
                    "alert_escalation_present": True,
                    "probe_coverage_drift_present": True,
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
            },
            "suite_breakdown": {
                "smoke": {"pass": 3, "degraded": 0, "fail": 0}
            },
            "probe_breakdown": {
                "smoke": {
                    "run_count": 1,
                    "tests": {
                        "routing_smoke": {"pass": 1, "degraded": 0, "fail": 0, "unknown": 0},
                        "think_state_consistency": {"pass": 1, "degraded": 0, "fail": 0, "unknown": 0},
                        "recall_smoke": {"pass": 1, "degraded": 0, "fail": 0, "unknown": 0},
                    },
                }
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
                "latest_seen_at_by_probe": {
                    "recall_smoke": "2026-02-26T15:00:00+00:00",
                    "routing_smoke": "2026-02-26T15:00:00+00:00",
                    "think_state_consistency": "2026-02-26T15:00:00+00:00"
                },
                "probes": [
                    {"probe_name": "recall_smoke", "seen": True, "latest_seen_at": "2026-02-26T15:00:00+00:00", "reason": "seen_in_window"},
                    {"probe_name": "routing_smoke", "seen": True, "latest_seen_at": "2026-02-26T15:00:00+00:00", "reason": "seen_in_window"},
                    {"probe_name": "think_state_consistency", "seen": True, "latest_seen_at": "2026-02-26T15:00:00+00:00", "reason": "seen_in_window"}
                ],
                "reason": "full_probe_coverage",
            },
            "severity_mix_drift": {
                "run_count": 1,
                "healthy_count": 1,
                "warning_count": 0,
                "severe_count": 0,
                "warning_ratio": 0.0,
                "runs": [
                    {
                        "finished_at": "2026-02-26T15:00:00+00:00",
                        "suite": "smoke",
                        "severity": "healthy",
                        "pass_count": 3,
                        "warning_count": 0,
                        "severe_count": 0,
                        "reason": "all_probes_passing"
                    }
                ],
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
            "probe_evidence_freshness_regression": {
                "regressing_probe_count": 0,
                "regressing_probes": [],
                "latest_regression_at": "",
                "largest_regression_delta_seconds": 0,
                "probes": [],
                "reason": "no_probe_evidence_regressions",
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

    def test_markdown_includes_test_logic_snippets_section(self) -> None:
        digest = self._base_digest()

        md = render_digest_markdown(digest)
        self.assertIn("## Test logic snippets (pass/fail)", md)
        self.assertIn("- routing_smoke: PASS when all route fixtures resolve to expected handlers; FAIL on any misroute.", md)
        self.assertIn("- think_state_consistency: PASS when configured and runtime think-state labels match exactly; FAIL on drift.", md)
        self.assertIn("- recall_smoke: PASS when recall hit count meets floor for required concepts; FAIL when below floor.", md)

    def test_markdown_includes_operator_summary_section(self) -> None:
        md = render_digest_markdown(self._base_digest())

        self.assertIn("## Operator summary", md)
        self.assertIn(
            "- status: severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=0; slowest_delivery_s=0",
            md,
        )
        self.assertIn("- validation failed checks: none", md)
        self.assertIn(
            "- gate coverage: freshness_present=True/probe_trends_present=True/unstable_probes_present=True/suppressed_alert_visibility_present=True/validation_drift_present=True/alert_escalation_present=True/probe_coverage_drift_present=True/severity_mix_drift_present=True/unknown_outcome_drift_present=True/probe_runtime_drift_present=True/recovery_loop_drift_present=True",
            md,
        )

    def test_markdown_includes_suppressed_alert_visibility_section(self) -> None:
        digest = self._base_digest()
        digest["suppressed_alerts"] = {
            "count": 2,
            "latest_suppressed_at": "2026-03-23T22:15:00+00:00",
            "active_fingerprints": ["fp-a"],
            "suppressed_alerts": [
                {
                    "fingerprint": "fp-a",
                    "suppressed_at": "2026-03-23T20:15:00+00:00",
                    "reason": "within_cooldown_duplicate",
                },
                {
                    "fingerprint": "fp-a",
                    "suppressed_at": "2026-03-23T22:15:00+00:00",
                    "reason": "within_cooldown_duplicate",
                },
            ],
            "reason": "suppressed_alerts_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=2; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000"
        digest["operator_summary"]["suppressed_severe_alert_count"] = 2

        md = render_digest_markdown(digest)

        self.assertIn("## Suppressed severe alert visibility", md)
        self.assertIn(
            "- count/latest_suppressed_at/active_fingerprints: 2/2026-03-23T22:15:00+00:00/1",
            md,
        )
        self.assertIn("- reason: suppressed_alerts_present", md)
        self.assertIn("fingerprint=fp-a; reason=within_cooldown_duplicate", md)

    def test_load_suppressed_alert_rollup_returns_no_suppressed_alerts_when_window_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)

            rollup = load_suppressed_alert_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 23, 19, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 23, 23, 0, 0, tzinfo=timezone.utc),
                ),
            )

            self.assertEqual(rollup["count"], 0)
            self.assertEqual(rollup["latest_suppressed_at"], "")
            self.assertEqual(rollup["active_fingerprints"], [])
            self.assertEqual(rollup["suppressed_alerts"], [])
            self.assertEqual(rollup["reason"], "no_suppressed_alerts")

    def test_load_suppressed_alert_rollup_keeps_single_in_window_suppressed_alert(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            (out_dir / "arw-dedup-suppressed-single.json").write_text(
                json.dumps(
                    {
                        "kind": "immediate_alert_dedup_evidence",
                        "generated_at": "2026-03-23T21:15:00+00:00",
                        "dedup": {"fingerprint": "fp-a", "reason": "within_cooldown_duplicate"},
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

            rollup = load_suppressed_alert_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 23, 19, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 23, 23, 0, 0, tzinfo=timezone.utc),
                ),
            )

            self.assertEqual(rollup["count"], 1)
            self.assertEqual(rollup["latest_suppressed_at"], "2026-03-23T21:15:00+00:00")
            self.assertEqual(rollup["active_fingerprints"], ["fp-a"])
            self.assertEqual(
                rollup["suppressed_alerts"],
                [
                    {
                        "fingerprint": "fp-a",
                        "suppressed_at": "2026-03-23T21:15:00+00:00",
                        "reason": "within_cooldown_duplicate",
                    }
                ],
            )
            self.assertEqual(rollup["reason"], "suppressed_alerts_present")

    def test_markdown_includes_validation_drift_visibility_section(self) -> None:
        digest = self._base_digest()
        digest["validation_drift"] = {
            "count": 2,
            "latest_failed_at": "2026-03-24T12:15:00+00:00",
            "active_failed_checks": ["validation_evidence_present", "send_evidence_present"],
            "failures": [
                {
                    "failed_at": "2026-03-24T10:15:00+00:00",
                    "failed_checks": ["validation_evidence_present"],
                    "reason": "failed_checks_present",
                    "status_line": "gate=failed; severity=warning; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present",
                },
                {
                    "failed_at": "2026-03-24T12:15:00+00:00",
                    "failed_checks": ["send_evidence_present", "validation_evidence_present"],
                    "reason": "failed_checks_present",
                    "status_line": "gate=failed; severity=warning; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present,validation_evidence_present",
                },
            ],
            "reason": "validation_failures_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=2; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000"
        digest["operator_summary"]["validation_drift_failure_count"] = 2

        md = render_digest_markdown(digest)

        self.assertIn("## Validation drift visibility", md)
        self.assertIn(
            "- count/latest_failed_at/active_failed_checks: 2/2026-03-24T12:15:00+00:00/2",
            md,
        )
        self.assertIn("- reason: validation_failures_present", md)
        self.assertIn("failed_checks=validation_evidence_present; reason=failed_checks_present", md)

    def test_load_suppressed_alert_rollup_collapses_active_fingerprints_but_keeps_raw_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            payloads = [
                {
                    "name": "first",
                    "generated_at": "2026-03-23T20:15:00+00:00",
                    "dedup": {"fingerprint": "fp-a", "reason": "within_cooldown_duplicate"},
                },
                {
                    "name": "second",
                    "generated_at": "2026-03-23T21:15:00+00:00",
                    "dedup": {"fingerprint": "fp-a", "reason": "within_cooldown_duplicate"},
                },
                {
                    "name": "third",
                    "generated_at": "2026-03-23T22:15:00+00:00",
                    "dedup": {"fingerprint": "fp-b", "reason": "within_cooldown_duplicate"},
                },
            ]
            for item in payloads:
                (out_dir / f"arw-dedup-suppressed-{item['name']}.json").write_text(
                    json.dumps(
                        {
                            "kind": "immediate_alert_dedup_evidence",
                            "generated_at": item["generated_at"],
                            "dedup": item["dedup"],
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            rollup = load_suppressed_alert_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 23, 19, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 23, 23, 0, 0, tzinfo=timezone.utc),
                ),
            )

            self.assertEqual(rollup["count"], 3)
            self.assertEqual(rollup["latest_suppressed_at"], "2026-03-23T22:15:00+00:00")
            self.assertEqual(rollup["active_fingerprints"], ["fp-a", "fp-b"])
            self.assertEqual(len(rollup["suppressed_alerts"]), 3)
            self.assertEqual(rollup["reason"], "suppressed_alerts_present")

    def test_markdown_includes_alert_escalation_section(self) -> None:
        digest = self._base_digest()
        digest["alert_escalation"] = {
            "longest_active_streak": 3,
            "latest_severe_at": "2026-03-25T16:15:00+00:00",
            "active_fingerprints": ["fp-a", "fp-b"],
            "streaks": [
                {
                    "fingerprint": "fp-a",
                    "streak_count": 3,
                    "latest_severe_at": "2026-03-25T16:15:00+00:00",
                    "sources": ["alert", "suppressed", "suppressed"],
                    "events": [],
                },
                {
                    "fingerprint": "fp-b",
                    "streak_count": 1,
                    "latest_severe_at": "2026-03-25T14:15:00+00:00",
                    "sources": ["alert"],
                    "events": [],
                },
            ],
            "reason": "active_severe_streaks_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=3; missing_probes=0; warning_runs=0; warning_ratio=0.000"
        digest["operator_summary"]["alert_escalation_streak"] = 3

        md = render_digest_markdown(digest)

        self.assertIn("## Alert escalation streak gate", md)
        self.assertIn(
            "- longest_active_streak/latest_severe_at/active_fingerprints: 3/2026-03-25T16:15:00+00:00/2",
            md,
        )
        self.assertIn("- reason: active_severe_streaks_present", md)
        self.assertIn("fingerprint=fp-a; streak_count=3; latest_severe_at=2026-03-25T16:15:00+00:00", md)

    def test_load_alert_escalation_rollup_combines_alert_and_suppressed_streaks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            (out_dir / "arw-alert-20260325T121500Z.json").write_text(
                json.dumps(
                    {
                        "kind": "immediate_alert",
                        "severity": "severe",
                        "generated_at": "2026-03-25T12:15:00+00:00",
                        "dedup": {"fingerprint": "fp-a", "reason": "first_severe_alert"},
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            (out_dir / "arw-dedup-suppressed-20260325T141500Z.json").write_text(
                json.dumps(
                    {
                        "kind": "immediate_alert_dedup_evidence",
                        "generated_at": "2026-03-25T14:15:00+00:00",
                        "dedup": {"fingerprint": "fp-a", "reason": "within_cooldown_duplicate"},
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            (out_dir / "arw-alert-20260325T161500Z.json").write_text(
                json.dumps(
                    {
                        "kind": "immediate_alert",
                        "severity": "severe",
                        "generated_at": "2026-03-25T16:15:00+00:00",
                        "dedup": {"fingerprint": "fp-b", "reason": "changed_fingerprint"},
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

            rollup = load_alert_escalation_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 25, 11, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 25, 17, 0, 0, tzinfo=timezone.utc),
                ),
            )

            self.assertEqual(rollup["longest_active_streak"], 2)
            self.assertEqual(rollup["latest_severe_at"], "2026-03-25T16:15:00+00:00")
            self.assertEqual(rollup["active_fingerprints"], ["fp-a", "fp-b"])
            self.assertEqual(rollup["streaks"][0]["fingerprint"], "fp-a")
            self.assertEqual(rollup["streaks"][0]["streak_count"], 2)
            self.assertEqual(rollup["streaks"][1]["fingerprint"], "fp-b")
            self.assertEqual(rollup["streaks"][1]["streak_count"], 1)
            self.assertEqual(rollup["reason"], "active_severe_streaks_present")

    def test_markdown_includes_probe_coverage_drift_section(self) -> None:
        digest = self._base_digest()
        digest["probe_coverage_drift"] = {
            "missing_probe_count": 1,
            "missing_probes": ["recall_smoke"],
            "latest_seen_at_by_probe": {
                "recall_smoke": "",
                "routing_smoke": "2026-02-26T15:00:00+00:00",
                "think_state_consistency": "2026-02-26T15:00:00+00:00",
            },
            "probes": [
                {"probe_name": "recall_smoke", "seen": False, "latest_seen_at": "", "reason": "missing_from_window"},
                {"probe_name": "routing_smoke", "seen": True, "latest_seen_at": "2026-02-26T15:00:00+00:00", "reason": "seen_in_window"},
                {"probe_name": "think_state_consistency", "seen": True, "latest_seen_at": "2026-02-26T15:00:00+00:00", "reason": "seen_in_window"},
            ],
            "reason": "missing_probe_coverage_detected",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=1; warning_runs=0; warning_ratio=0.000"
        digest["operator_summary"]["missing_probe_count"] = 1

        md = render_digest_markdown(digest)

        self.assertIn("## Missing probe coverage drift gate", md)
        self.assertIn("- missing_probe_count/missing_probes/latest_seen_at: 1/1/2026-02-26T15:00:00+00:00", md)
        self.assertIn("- reason: missing_probe_coverage_detected", md)
        self.assertIn("recall_smoke: seen=False; latest_seen_at=none; reason=missing_from_window", md)

    def test_load_probe_coverage_drift_rollup_detects_missing_expected_probe(self) -> None:
        runs = [
            {
                "finished_at": "2026-03-25T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "pass"},
                    {"name": "think_state_consistency", "status": "pass"},
                ],
            }
        ]

        rollup = load_probe_coverage_drift_rollup(runs=runs)

        self.assertEqual(rollup["missing_probe_count"], 1)
        self.assertEqual(rollup["missing_probes"], ["recall_smoke"])
        self.assertEqual(rollup["latest_seen_at_by_probe"]["recall_smoke"], "")
        self.assertEqual(rollup["latest_seen_at_by_probe"]["routing_smoke"], "2026-03-25T18:15:00+00:00")
        self.assertEqual(rollup["reason"], "missing_probe_coverage_detected")

    def test_markdown_includes_severity_mix_drift_section(self) -> None:
        digest = self._base_digest()
        digest["severity_mix_drift"] = {
            "run_count": 3,
            "healthy_count": 1,
            "warning_count": 2,
            "severe_count": 0,
            "warning_ratio": 0.667,
            "runs": [
                {
                    "finished_at": "2026-03-25T10:15:00+00:00",
                    "suite": "smoke",
                    "severity": "warning",
                    "pass_count": 2,
                    "warning_count": 1,
                    "severe_count": 0,
                    "reason": "degraded_probes_present",
                },
                {
                    "finished_at": "2026-03-25T12:15:00+00:00",
                    "suite": "smoke",
                    "severity": "healthy",
                    "pass_count": 3,
                    "warning_count": 0,
                    "severe_count": 0,
                    "reason": "all_probes_passing",
                },
                {
                    "finished_at": "2026-03-25T14:15:00+00:00",
                    "suite": "smoke",
                    "severity": "warning",
                    "pass_count": 1,
                    "warning_count": 2,
                    "severe_count": 0,
                    "reason": "degraded_probes_present",
                },
            ],
            "reason": "warning_heavy_window",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=2; warning_ratio=0.667"
        digest["operator_summary"]["warning_run_count"] = 2
        digest["operator_summary"]["warning_ratio"] = 0.667

        md = render_digest_markdown(digest)

        self.assertIn("## Severity mix drift gate", md)
        self.assertIn("- warning_count/severe_count/run_count/warning_ratio: 2/0/3/0.667", md)
        self.assertIn("- reason: warning_heavy_window", md)
        self.assertIn("severity=warning; pass=2; warning=1; severe=0; reason=degraded_probes_present", md)

    def test_load_severity_mix_drift_rollup_counts_healthy_warning_and_severe_runs(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-25T10:15:00+00:00",
                "counts": {"pass": 3, "degraded": 0, "fail": 0},
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-25T12:15:00+00:00",
                "counts": {"pass": 2, "degraded": 1, "fail": 0},
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-25T14:15:00+00:00",
                "counts": {"pass": 1, "degraded": 0, "fail": 1},
            },
        ]

        rollup = load_severity_mix_drift_rollup(runs=runs)

        self.assertEqual(rollup["run_count"], 3)
        self.assertEqual(rollup["healthy_count"], 1)
        self.assertEqual(rollup["warning_count"], 1)
        self.assertEqual(rollup["severe_count"], 1)
        self.assertEqual(rollup["warning_ratio"], 0.333)
        self.assertEqual(rollup["runs"][0]["severity"], "healthy")
        self.assertEqual(rollup["runs"][1]["severity"], "warning")
        self.assertEqual(rollup["runs"][2]["severity"], "severe")

    def test_markdown_includes_unknown_outcome_drift_section(self) -> None:
        digest = self._base_digest()
        digest["unknown_outcome_drift"] = {
            "run_count": 3,
            "unknown_run_count": 2,
            "unknown_probe_count": 2,
            "latest_unknown_at": "2026-03-26T14:15:00+00:00",
            "runs": [
                {
                    "finished_at": "2026-03-26T12:15:00+00:00",
                    "suite": "smoke",
                    "unknown_count": 1,
                    "unknown_probes": ["routing_smoke"],
                    "reason": "unknown_probe_outcomes_present",
                },
                {
                    "finished_at": "2026-03-26T14:15:00+00:00",
                    "suite": "smoke",
                    "unknown_count": 2,
                    "unknown_probes": ["recall_smoke", "routing_smoke"],
                    "reason": "unknown_probe_outcomes_present",
                },
            ],
            "reason": "unknown_outcomes_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=2; unknown_probes=2"
        digest["operator_summary"]["unknown_run_count"] = 2
        digest["operator_summary"]["unknown_probe_count"] = 2

        md = render_digest_markdown(digest)

        self.assertIn("## Unknown outcome drift gate", md)
        self.assertIn("- unknown_run_count/unknown_probe_count/latest_unknown_at: 2/2/2026-03-26T14:15:00+00:00", md)
        self.assertIn("- reason: unknown_outcomes_present", md)
        self.assertIn("unknown_count=2; unknown_probes=recall_smoke,routing_smoke; reason=unknown_probe_outcomes_present", md)

    def test_load_unknown_outcome_drift_rollup_counts_unknown_runs_and_distinct_probes(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-26T10:15:00+00:00",
                "counts": {"pass": 2, "degraded": 0, "fail": 0},
                "results": [
                    {"name": "routing_smoke", "status": "pass"},
                    {"name": "think_state_consistency", "status": "pass"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-26T12:15:00+00:00",
                "counts": {"pass": 1, "degraded": 0, "fail": 0},
                "results": [
                    {"name": "routing_smoke", "status": "unknown"},
                    {"name": "think_state_consistency", "status": "pass"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-26T14:15:00+00:00",
                "counts": {"pass": 1, "degraded": 0, "fail": 0},
                "results": [
                    {"name": "routing_smoke", "status": "unknown"},
                    {"name": "recall_smoke", "status": "unknown"},
                ],
            },
        ]

        rollup = load_unknown_outcome_drift_rollup(runs=runs)

        self.assertEqual(rollup["run_count"], 3)
        self.assertEqual(rollup["unknown_run_count"], 2)
        self.assertEqual(rollup["unknown_probe_count"], 2)
        self.assertEqual(rollup["latest_unknown_at"], "2026-03-26T14:15:00+00:00")
        self.assertEqual(rollup["runs"][0]["unknown_probes"], ["routing_smoke"])
        self.assertEqual(rollup["runs"][1]["unknown_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["reason"], "unknown_outcomes_present")

    def test_markdown_includes_probe_runtime_drift_section(self) -> None:
        digest = self._base_digest()
        digest["probe_runtime_drift"] = {
            "slow_probe_count": 2,
            "slow_probes": ["recall_smoke", "routing_smoke"],
            "latest_slow_at": "2026-03-26T16:15:00+00:00",
            "slowest_probe_ms": 420,
            "probes": [
                {
                    "probe_name": "recall_smoke",
                    "latest_slow_at": "2026-03-26T14:15:00+00:00",
                    "slowest_runtime_ms": 275,
                    "threshold_ms": 250,
                    "run_count": 1,
                    "reason": "slow_probe_runtime_present",
                },
                {
                    "probe_name": "routing_smoke",
                    "latest_slow_at": "2026-03-26T16:15:00+00:00",
                    "slowest_runtime_ms": 420,
                    "threshold_ms": 250,
                    "run_count": 2,
                    "reason": "slow_probe_runtime_present",
                },
            ],
            "reason": "slow_probes_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=2; slowest_probe_ms=420"
        digest["operator_summary"]["slow_probe_count"] = 2
        digest["operator_summary"]["slowest_probe_ms"] = 420

        md = render_digest_markdown(digest)

        self.assertIn("## Probe runtime drift gate", md)
        self.assertIn("- slow_probe_count/slow_probes/latest_slow_at: 2/2/2026-03-26T16:15:00+00:00", md)
        self.assertIn("- reason: slow_probes_present", md)
        self.assertIn("routing_smoke: latest_slow_at=2026-03-26T16:15:00+00:00; slowest_runtime_ms=420; threshold_ms=250; run_count=2; reason=slow_probe_runtime_present", md)

    def test_load_probe_runtime_drift_rollup_tracks_slow_probes_and_latest_runtime(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-26T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"runtime_ms": 240}},
                    {"name": "recall_smoke", "evidence": {"runtime_ms": 260}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-26T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"runtime_ms": 420}},
                    {"name": "recall_smoke", "evidence": {"runtime_ms": 180}},
                ],
            },
        ]

        rollup = load_probe_runtime_drift_rollup(runs=runs, threshold_ms=250)

        self.assertEqual(rollup["slow_probe_count"], 2)
        self.assertEqual(rollup["slow_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_slow_at"], "2026-03-26T16:15:00+00:00")
        self.assertEqual(rollup["slowest_probe_ms"], 420)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["run_count"], 1)
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["run_count"], 1)
        self.assertEqual(rollup["reason"], "slow_probes_present")

    def test_load_validation_drift_rollup_collapses_active_failed_checks_but_keeps_raw_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            payloads = [
                {
                    "name": "first",
                    "generated_at": "2026-03-24T10:15:00+00:00",
                    "passed": False,
                    "failed_checks": ["validation_evidence_present"],
                },
                {
                    "name": "second",
                    "generated_at": "2026-03-24T11:15:00+00:00",
                    "passed": False,
                    "failed_checks": ["validation_evidence_present", "send_evidence_present"],
                },
                {
                    "name": "ignored-pass",
                    "generated_at": "2026-03-24T12:15:00+00:00",
                    "passed": True,
                    "failed_checks": [],
                },
            ]
            for item in payloads:
                (out_dir / f"validation-{item['name']}.json").write_text(
                    json.dumps(
                        {
                            "kind": "scorecard_validation_gate",
                            "generated_at": item["generated_at"],
                            "passed": item["passed"],
                            "failed_checks": item["failed_checks"],
                            "status_line": "gate=failed",
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            rollup = load_validation_drift_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 24, 9, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 24, 12, 0, 0, tzinfo=timezone.utc),
                ),
            )

            self.assertEqual(rollup["count"], 2)
            self.assertEqual(rollup["latest_failed_at"], "2026-03-24T11:15:00+00:00")
            self.assertEqual(rollup["active_failed_checks"], ["send_evidence_present", "validation_evidence_present"])
            self.assertEqual(len(rollup["failures"]), 2)
            self.assertEqual(rollup["reason"], "validation_failures_present")

    def test_markdown_includes_recovery_loop_drift_section(self) -> None:
        digest = self._base_digest()
        digest["recovery_loop_drift"] = {
            "recovery_event_count": 2,
            "looped_failed_checks": ["recipient_verified", "validation_evidence_present"],
            "latest_recovery_at": "2026-03-27T14:15:00+00:00",
            "events": [
                {
                    "recovered_at": "2026-03-27T12:15:00+00:00",
                    "source": "validation_artifact",
                    "failed_checks": ["validation_evidence_present"],
                    "status_line": "gate=failed",
                    "reason": "repeated_failed_checks",
                },
                {
                    "recovered_at": "2026-03-27T14:15:00+00:00",
                    "source": "validation_artifact",
                    "failed_checks": ["recipient_verified", "validation_evidence_present"],
                    "status_line": "gate=failed",
                    "reason": "repeated_failed_checks",
                },
            ],
            "reason": "recovery_loops_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=2; looped_checks=2"
        digest["operator_summary"]["recovery_loop_count"] = 2
        digest["operator_summary"]["looped_check_count"] = 2

        md = render_digest_markdown(digest)

        self.assertIn("## Recovery loop drift gate", md)
        self.assertIn("- recovery_event_count/looped_failed_checks/latest_recovery_at: 2/2/2026-03-27T14:15:00+00:00", md)
        self.assertIn("- reason: recovery_loops_present", md)
        self.assertIn("source=validation_artifact; failed_checks=recipient_verified,validation_evidence_present; reason=repeated_failed_checks", md)

    def test_load_recovery_loop_drift_rollup_counts_only_repeated_failed_check_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            payloads = [
                {
                    "name": "first",
                    "generated_at": "2026-03-27T10:15:00+00:00",
                    "failed_checks": ["validation_evidence_present"],
                },
                {
                    "name": "second",
                    "generated_at": "2026-03-27T12:15:00+00:00",
                    "failed_checks": ["validation_evidence_present"],
                },
                {
                    "name": "third",
                    "generated_at": "2026-03-27T14:15:00+00:00",
                    "failed_checks": ["recipient_verified", "validation_evidence_present"],
                },
                {
                    "name": "pass",
                    "generated_at": "2026-03-27T16:15:00+00:00",
                    "failed_checks": [],
                },
            ]
            for item in payloads:
                (out_dir / f"validation-{item['name']}.json").write_text(
                    json.dumps(
                        {
                            "kind": "scorecard_validation_gate",
                            "generated_at": item["generated_at"],
                            "failed_checks": item["failed_checks"],
                            "status_line": "gate=failed",
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            rollup = load_recovery_loop_drift_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 27, 9, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 27, 15, 0, 0, tzinfo=timezone.utc),
                ),
            )

            self.assertEqual(rollup["recovery_event_count"], 2)
            self.assertEqual(rollup["looped_failed_checks"], ["recipient_verified", "validation_evidence_present"])
            self.assertEqual(rollup["latest_recovery_at"], "2026-03-27T14:15:00+00:00")
            self.assertEqual(len(rollup["events"]), 2)
            self.assertEqual(rollup["reason"], "recovery_loops_present")

    def test_markdown_includes_delivery_latency_drift_section(self) -> None:
        digest = self._base_digest()
        digest["delivery_latency_drift"] = {
            "slow_delivery_count": 1,
            "latest_slow_delivery_at": "2026-03-27T18:15:00+00:00",
            "max_delivery_latency_seconds": 900,
            "slowest_delivery_seconds": 1200,
            "deliveries": [
                {
                    "validated_at": "2026-03-27T18:15:00+00:00",
                    "send_started_at": "2026-03-27T18:20:00+00:00",
                    "confirmation_at": "2026-03-27T18:35:00+00:00",
                    "delivery_latency_seconds": 1200,
                    "reason": "slow_confirmation_latency",
                }
            ],
            "reason": "slow_deliveries_present",
        }
        digest["operator_summary"]["status_line"] = "severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=0; validation_drift_failures=0; alert_escalation_streak=0; missing_probes=0; warning_runs=0; warning_ratio=0.000; unknown_runs=0; unknown_probes=0; slow_probes=0; slowest_probe_ms=0; recovery_loops=0; looped_checks=0; slow_deliveries=1; slowest_delivery_s=1200"
        digest["operator_summary"]["slow_delivery_count"] = 1
        digest["operator_summary"]["slowest_delivery_seconds"] = 1200

        md = render_digest_markdown(digest)

        self.assertIn("## Delivery latency drift gate", md)
        self.assertIn("- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds: 1/2026-03-27T18:15:00+00:00/900", md)
        self.assertIn("delivery_latency_seconds=1200", md)

    def test_load_delivery_latency_drift_rollup_reports_no_slow_deliveries_when_all_artifacts_are_within_threshold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            payloads = [
                {
                    "name": "threshold-edge",
                    "generated_at": "2026-03-27T18:15:00+00:00",
                    "evidence": {
                        "send_started_at": "2026-03-27T18:20:00+00:00",
                        "confirmation_at": "2026-03-27T18:30:00+00:00",
                    },
                },
                {
                    "name": "fast-confirmed",
                    "generated_at": "2026-03-27T19:15:00+00:00",
                    "evidence": {
                        "send_started_at": "2026-03-27T19:16:00+00:00",
                        "confirmation_at": "2026-03-27T19:20:00+00:00",
                    },
                },
            ]
            for item in payloads:
                (out_dir / f"validation-{item['name']}.json").write_text(
                    json.dumps(
                        {
                            "kind": "scorecard_validation_gate",
                            "generated_at": item["generated_at"],
                            "evidence": item["evidence"],
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            rollup = load_delivery_latency_drift_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 27, 18, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 27, 20, 0, 0, tzinfo=timezone.utc),
                ),
                max_delivery_latency_seconds=900,
            )

            self.assertEqual(rollup["slow_delivery_count"], 0)
            self.assertEqual(rollup["latest_slow_delivery_at"], "")
            self.assertEqual(rollup["slowest_delivery_seconds"], 0)
            self.assertEqual(rollup["deliveries"], [])
            self.assertEqual(rollup["reason"], "no_slow_deliveries")

    def test_load_delivery_latency_drift_rollup_counts_only_slow_deliveries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            payloads = [
                {
                    "name": "slow-confirmed",
                    "generated_at": "2026-03-27T18:15:00+00:00",
                    "evidence": {
                        "send_started_at": "2026-03-27T18:20:00+00:00",
                        "confirmation_at": "2026-03-27T18:35:00+00:00",
                    },
                },
                {
                    "name": "fast-confirmed",
                    "generated_at": "2026-03-27T19:15:00+00:00",
                    "evidence": {
                        "send_started_at": "2026-03-27T19:16:00+00:00",
                        "confirmation_at": "2026-03-27T19:20:00+00:00",
                    },
                },
                {
                    "name": "slow-send-only",
                    "generated_at": "2026-03-27T20:15:00+00:00",
                    "evidence": {
                        "send_started_at": "2026-03-27T20:35:30+00:00",
                    },
                },
            ]
            for item in payloads:
                (out_dir / f"validation-{item['name']}.json").write_text(
                    json.dumps(
                        {
                            "kind": "scorecard_validation_gate",
                            "generated_at": item["generated_at"],
                            "evidence": item["evidence"],
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

            rollup = load_delivery_latency_drift_rollup(
                out_dir=out_dir,
                window=DigestWindow(
                    started_at=datetime(2026, 3, 27, 18, 0, 0, tzinfo=timezone.utc),
                    finished_at=datetime(2026, 3, 27, 21, 0, 0, tzinfo=timezone.utc),
                ),
                max_delivery_latency_seconds=900,
            )

            self.assertEqual(rollup["slow_delivery_count"], 2)
            self.assertEqual(rollup["latest_slow_delivery_at"], "2026-03-27T20:15:00+00:00")
            self.assertEqual(rollup["max_delivery_latency_seconds"], 900)
            self.assertEqual(rollup["slowest_delivery_seconds"], 1230)
            self.assertEqual([item["reason"] for item in rollup["deliveries"]], ["slow_confirmation_latency", "slow_send_latency"])
            self.assertEqual(rollup["reason"], "slow_deliveries_present")

    def test_markdown_includes_probe_flap_streak_section(self) -> None:
        digest = self._base_digest()
        digest["probe_flap_streak"] = {
            "flapping_probe_count": 1,
            "longest_flap_streak": 2,
            "latest_flap_at": "2026-03-28T16:15:00+00:00",
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "streak_count": 2,
                    "latest_flap_at": "2026-03-28T16:15:00+00:00",
                    "flip_count": 3,
                    "window": 4,
                    "reason": "flap_streak_active",
                }
            ],
            "reason": "flap_streaks_present",
        }
        digest["operator_summary"]["status_line"] += "; flapping_probes=1; longest_flap_streak=2"
        digest["operator_summary"]["flapping_probe_count"] = 1
        digest["operator_summary"]["longest_flap_streak"] = 2

        md = render_digest_markdown(digest)

        self.assertIn("## Probe flap streak gate", md)
        self.assertIn("- flapping_probe_count/longest_flap_streak/latest_flap_at: 1/2/2026-03-28T16:15:00+00:00", md)
        self.assertIn("- reason: flap_streaks_present", md)
        self.assertIn("routing_smoke: latest_flap_at=2026-03-28T16:15:00+00:00; streak_count=2; flip_count=3; window=4; reason=flap_streak_active", md)

    def test_load_probe_flap_streak_rollup_tracks_active_flap_streaks(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T10:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T12:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "fail"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T14:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T16:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "fail"}],
            },
        ]

        rollup = load_probe_flap_streak_rollup(runs=runs, trend_window=4, trend_flip_threshold=2)

        self.assertEqual(rollup["flapping_probe_count"], 1)
        self.assertEqual(rollup["longest_flap_streak"], 1)
        self.assertEqual(rollup["latest_flap_at"], "2026-03-28T16:15:00+00:00")
        self.assertEqual(rollup["probes"][0]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][0]["streak_count"], 1)
        self.assertEqual(rollup["probes"][0]["flip_count"], 3)
        self.assertEqual(rollup["probes"][0]["window"], 4)
        self.assertEqual(rollup["reason"], "flap_streaks_present")

    def test_load_probe_flap_streak_rollup_returns_no_flap_streaks_for_isolated_instability(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T10:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T12:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "fail"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T14:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-28T16:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
        ]

        rollup = load_probe_flap_streak_rollup(runs=runs, trend_window=4, trend_flip_threshold=1)

        self.assertEqual(rollup["flapping_probe_count"], 1)
        self.assertEqual(rollup["longest_flap_streak"], 2)
        self.assertEqual(rollup["latest_flap_at"], "2026-03-28T16:15:00+00:00")
        self.assertEqual(rollup["probes"][0]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][0]["streak_count"], 2)
        self.assertEqual(rollup["reason"], "flap_streaks_present")


    def test_markdown_includes_probe_failure_streak_section(self) -> None:
        digest = self._base_digest()
        digest["probe_failure_streak"] = {
            "failing_probe_count": 1,
            "longest_failure_streak": 2,
            "latest_failure_at": "2026-03-30T18:15:00+00:00",
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "streak_count": 2,
                    "latest_failure_at": "2026-03-30T18:15:00+00:00",
                    "failed_run_count": 2,
                    "reason": "failure_streak_active",
                }
            ],
            "reason": "failure_streaks_present",
        }
        digest["operator_summary"]["status_line"] += "; failing_probes=1; longest_failure_streak=2"
        digest["operator_summary"]["failing_probe_count"] = 1
        digest["operator_summary"]["longest_failure_streak"] = 2

        md = render_digest_markdown(digest)

        self.assertIn("## Probe failure streak gate", md)
        self.assertIn("- failing_probe_count/longest_failure_streak/latest_failure_at: 1/2/2026-03-30T18:15:00+00:00", md)
        self.assertIn("- reason: failure_streaks_present", md)
        self.assertIn("routing_smoke: latest_failure_at=2026-03-30T18:15:00+00:00; streak_count=2; failed_run_count=2; reason=failure_streak_active", md)

    def test_load_probe_failure_streak_rollup_tracks_active_failure_streaks(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-30T12:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-30T14:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "fail"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-30T16:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "fail"}],
            },
        ]

        rollup = load_probe_failure_streak_rollup(runs=runs)

        self.assertEqual(rollup["failing_probe_count"], 1)
        self.assertEqual(rollup["longest_failure_streak"], 2)
        self.assertEqual(rollup["latest_failure_at"], "2026-03-30T16:15:00+00:00")
        self.assertEqual(rollup["probes"][0]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][0]["streak_count"], 2)
        self.assertEqual(rollup["probes"][0]["failed_run_count"], 2)
        self.assertEqual(rollup["reason"], "failure_streaks_present")

    def test_load_probe_failure_streak_rollup_returns_no_failure_streaks_after_non_fail_break(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-30T12:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "fail"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-30T14:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "degraded"}],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-30T16:15:00+00:00",
                "results": [{"name": "routing_smoke", "status": "pass"}],
            },
        ]

        rollup = load_probe_failure_streak_rollup(runs=runs)

        self.assertEqual(rollup["failing_probe_count"], 0)
        self.assertEqual(rollup["longest_failure_streak"], 0)
        self.assertEqual(rollup["latest_failure_at"], "")
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_failure_streaks")



    def test_markdown_includes_probe_remediation_staleness_section(self) -> None:
        digest = self._base_digest()
        digest["probe_remediation_staleness"] = {
            "stale_probe_count": 1,
            "longest_stale_run_span": 3,
            "latest_stale_at": "2026-03-31T14:15:00+00:00",
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "remediation": "Update routing rules for /task and mention precedence",
                    "stale_run_span": 3,
                    "latest_stale_at": "2026-03-31T14:15:00+00:00",
                    "statuses": ["degraded", "fail", "fail"],
                    "reason": "stale_remediation_span_present",
                }
            ],
            "reason": "stale_remediations_present",
        }
        digest["operator_summary"]["status_line"] += "; stale_remediations=1; longest_stale_span=3"
        digest["operator_summary"]["stale_remediation_count"] = 1
        digest["operator_summary"]["longest_stale_run_span"] = 3

        md = render_digest_markdown(digest)

        self.assertIn("## Probe remediation staleness gate", md)
        self.assertIn("- stale_probe_count/longest_stale_run_span/latest_stale_at: 1/3/2026-03-31T14:15:00+00:00", md)
        self.assertIn("- reason: stale_remediations_present", md)
        self.assertIn("routing_smoke: latest_stale_at=2026-03-31T14:15:00+00:00; stale_run_span=3; statuses=degraded,fail,fail; remediation=Update routing rules for /task and mention precedence; reason=stale_remediation_span_present", md)

    def test_load_probe_remediation_staleness_rollup_reports_no_stale_remediations_for_empty_window(self) -> None:
        rollup = load_probe_remediation_staleness_rollup(runs=[])

        self.assertEqual(rollup["stale_probe_count"], 0)
        self.assertEqual(rollup["longest_stale_run_span"], 0)
        self.assertEqual(rollup["latest_stale_at"], "")
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_stale_remediations")

    def test_load_probe_remediation_staleness_rollup_tracks_longest_repeated_span(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "degraded", "suggested_remediation": "Update routing rules for /task and mention precedence"},
                    {"name": "recall_smoke", "status": "fail", "suggested_remediation": "Refresh recall fixtures and retrieval index coverage"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "fail", "suggested_remediation": "Update routing rules for /task and mention precedence"},
                    {"name": "recall_smoke", "status": "fail", "suggested_remediation": "Refresh recall fixtures and retrieval index coverage"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "fail", "suggested_remediation": "Update routing rules for /task and mention precedence"},
                    {"name": "recall_smoke", "status": "pass", "suggested_remediation": "No action needed"},
                ],
            },
        ]

        rollup = load_probe_remediation_staleness_rollup(runs=runs)

        self.assertEqual(rollup["stale_probe_count"], 2)
        self.assertEqual(rollup["longest_stale_run_span"], 3)
        self.assertEqual(rollup["latest_stale_at"], "2026-03-31T14:15:00+00:00")
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["stale_run_span"], 2)
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["stale_run_span"], 3)
        self.assertEqual(rollup["reason"], "stale_remediations_present")

    def test_load_probe_remediation_staleness_rollup_prefers_longest_span_after_changed_guidance_break(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "degraded", "suggested_remediation": "Update route precedence for /task mentions"},
                    {"name": "recall_smoke", "status": "fail", "suggested_remediation": "Refresh retrieval index coverage"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "fail", "suggested_remediation": "Update route precedence for /task mentions"},
                    {"name": "recall_smoke", "status": "fail", "suggested_remediation": "Refresh retrieval index coverage"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "fail", "suggested_remediation": "Rollback route precedence experiment"},
                    {"name": "recall_smoke", "status": "degraded", "suggested_remediation": "Refresh retrieval index coverage"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "status": "pass", "suggested_remediation": "No action needed"},
                    {"name": "recall_smoke", "status": "fail", "suggested_remediation": "Refresh retrieval index coverage"},
                ],
            },
        ]

        rollup = load_probe_remediation_staleness_rollup(runs=runs)

        self.assertEqual(rollup["stale_probe_count"], 2)
        self.assertEqual(rollup["longest_stale_run_span"], 4)
        self.assertEqual(rollup["latest_stale_at"], "2026-03-31T16:15:00+00:00")
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["stale_run_span"], 4)
        self.assertEqual(rollup["probes"][0]["statuses"], ["fail", "fail", "degraded", "fail"])
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["stale_run_span"], 2)
        self.assertEqual(rollup["probes"][1]["statuses"], ["degraded", "fail"])
        self.assertEqual(rollup["reason"], "stale_remediations_present")


    def test_markdown_includes_probe_evidence_age_drift_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_age_drift"] = {
            "stale_evidence_probe_count": 2,
            "stale_evidence_probes": ["recall_smoke", "routing_smoke"],
            "latest_stale_evidence_at": "2026-03-31T18:15:00+00:00",
            "max_probe_evidence_age_seconds": 21600,
            "oldest_probe_evidence_seconds": 90000,
            "probes": [
                {
                    "probe_name": "recall_smoke",
                    "evidence_recorded_at": "2026-03-30T17:15:00+00:00",
                    "evidence_age_seconds": 90000,
                    "threshold_seconds": 21600,
                    "run_count": 1,
                    "latest_stale_evidence_at": "2026-03-31T16:15:00+00:00",
                    "reason": "stale_probe_evidence_present",
                },
                {
                    "probe_name": "routing_smoke",
                    "evidence_recorded_at": "2026-03-31T11:15:00+00:00",
                    "evidence_age_seconds": 25200,
                    "threshold_seconds": 21600,
                    "run_count": 2,
                    "latest_stale_evidence_at": "2026-03-31T18:15:00+00:00",
                    "reason": "stale_probe_evidence_present",
                },
            ],
            "reason": "stale_probe_evidence_present",
        }
        digest["operator_summary"]["status_line"] += "; stale_probe_evidence=2; oldest_probe_evidence_s=90000"
        digest["operator_summary"]["stale_probe_evidence_count"] = 2
        digest["operator_summary"]["oldest_probe_evidence_seconds"] = 90000
        digest["operator_summary"]["checks"]["probe_evidence_age_drift_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence age drift gate", md)
        self.assertIn("- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at: 2/2/2026-03-31T18:15:00+00:00", md)
        self.assertIn("- reason: stale_probe_evidence_present", md)
        self.assertIn("routing_smoke: evidence_recorded_at=2026-03-31T11:15:00+00:00; evidence_age_seconds=25200; threshold_seconds=21600; run_count=2; reason=stale_probe_evidence_present", md)

    def test_load_probe_evidence_age_drift_rollup_tracks_stale_probe_evidence_and_oldest_age(self) -> None:
        as_of = datetime(2026, 4, 1, 0, 15, 0, tzinfo=timezone.utc)
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T22:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-03-31T17:15:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-03-30T17:15:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-01T00:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-03-31T11:15:00+00:00"}},
                    {"name": "think_state_consistency", "evidence": {"evidence_recorded_at": "2026-03-31T23:15:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_age_drift_rollup(
            runs=runs,
            as_of=as_of,
            max_probe_evidence_age_seconds=21600,
        )

        self.assertEqual(rollup["stale_evidence_probe_count"], 2)
        self.assertEqual(rollup["stale_evidence_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_stale_evidence_at"], "2026-04-01T00:15:00+00:00")
        self.assertEqual(rollup["max_probe_evidence_age_seconds"], 21600)
        self.assertEqual(rollup["oldest_probe_evidence_seconds"], 111600)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["run_count"], 2)
        self.assertEqual(rollup["reason"], "stale_probe_evidence_present")

    def test_load_probe_evidence_age_drift_rollup_returns_no_stale_probes_when_evidence_is_fresh(self) -> None:
        rollup = load_probe_evidence_age_drift_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-01T00:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-03-31T23:30:00+00:00"}},
                    ],
                }
            ],
            as_of=datetime(2026, 4, 1, 0, 15, 0, tzinfo=timezone.utc),
            max_probe_evidence_age_seconds=21600,
        )

        self.assertEqual(rollup["stale_evidence_probe_count"], 0)
        self.assertEqual(rollup["stale_evidence_probes"], [])
        self.assertEqual(rollup["latest_stale_evidence_at"], "")
        self.assertEqual(rollup["oldest_probe_evidence_seconds"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_stale_probe_evidence")


    def test_markdown_includes_probe_evidence_freshness_alignment_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_freshness_alignment"] = {
            "misaligned_probe_count": 1,
            "misaligned_probes": ["routing_smoke"],
            "latest_misaligned_at": "2026-04-01T00:15:00+00:00",
            "max_alignment_gap_seconds": 900,
            "largest_alignment_gap_seconds": 3600,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "finished_at": "2026-04-01T00:15:00+00:00",
                    "evidence_recorded_at": "2026-03-31T23:15:00+00:00",
                    "alignment_gap_seconds": 3600,
                    "threshold_seconds": 900,
                    "run_count": 2,
                    "reason": "misaligned_probe_evidence_present",
                }
            ],
            "reason": "misaligned_probe_evidence_present",
        }
        digest["operator_summary"]["status_line"] += "; misaligned_probe_evidence=1; largest_alignment_gap_s=3600"
        digest["operator_summary"]["misaligned_probe_evidence_count"] = 1
        digest["operator_summary"]["largest_alignment_gap_seconds"] = 3600
        digest["operator_summary"]["checks"]["probe_evidence_freshness_alignment_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence freshness alignment gate", md)
        self.assertIn("- misaligned_probe_count/misaligned_probes/latest_misaligned_at: 1/1/2026-04-01T00:15:00+00:00", md)
        self.assertIn("routing_smoke: finished_at=2026-04-01T00:15:00+00:00; evidence_recorded_at=2026-03-31T23:15:00+00:00; alignment_gap_seconds=3600; threshold_seconds=900; run_count=2; reason=misaligned_probe_evidence_present", md)

    def test_load_probe_evidence_freshness_alignment_rollup_tracks_largest_gap_and_latest_run(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T22:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-03-31T22:05:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-03-31T21:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-01T00:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-03-31T23:15:00+00:00"}},
                    {"name": "think_state_consistency", "evidence": {"evidence_recorded_at": "2026-04-01T00:10:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_freshness_alignment_rollup(runs=runs, max_alignment_gap_seconds=900)

        self.assertEqual(rollup["misaligned_probe_count"], 2)
        self.assertEqual(rollup["misaligned_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_misaligned_at"], "2026-04-01T00:15:00+00:00")
        self.assertEqual(rollup["max_alignment_gap_seconds"], 900)
        self.assertEqual(rollup["largest_alignment_gap_seconds"], 4500)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["run_count"], 1)
        self.assertEqual(rollup["reason"], "misaligned_probe_evidence_present")

    def test_load_probe_evidence_freshness_alignment_rollup_returns_aligned_when_all_gaps_are_within_threshold(self) -> None:
        rollup = load_probe_evidence_freshness_alignment_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-01T00:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-01T00:10:00+00:00"}},
                    ],
                }
            ],
            max_alignment_gap_seconds=900,
        )

        self.assertEqual(rollup["misaligned_probe_count"], 0)
        self.assertEqual(rollup["misaligned_probes"], [])
        self.assertEqual(rollup["latest_misaligned_at"], "")
        self.assertEqual(rollup["largest_alignment_gap_seconds"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "aligned_probe_evidence")

    def test_markdown_includes_probe_evidence_timestamp_churn_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_churn"] = {
            "churning_timestamp_probe_count": 1,
            "churning_timestamp_probes": ["routing_smoke"],
            "latest_timestamp_churn_at": "2026-04-06T14:15:00+00:00",
            "largest_timestamp_delta_seconds": 7200,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "previous_evidence_recorded_at": "2026-04-06T10:00:00+00:00",
                    "current_evidence_recorded_at": "2026-04-06T12:00:00+00:00",
                    "timestamp_delta_seconds": 7200,
                    "threshold_seconds": 3600,
                    "latest_timestamp_churn_at": "2026-04-06T14:15:00+00:00",
                    "reason": "probe_evidence_timestamp_churn_present",
                }
            ],
            "reason": "probe_evidence_timestamp_churn_present",
        }
        digest["operator_summary"]["status_line"] += "; churning_probe_timestamps=1; largest_timestamp_delta_s=7200"
        digest["operator_summary"]["churning_timestamp_probe_count"] = 1
        digest["operator_summary"]["largest_timestamp_delta_seconds"] = 7200
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_churn_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp churn gate", md)
        self.assertIn("- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at: 1/1/2026-04-06T14:15:00+00:00", md)
        self.assertIn("routing_smoke: previous_evidence_recorded_at=2026-04-06T10:00:00+00:00; current_evidence_recorded_at=2026-04-06T12:00:00+00:00; timestamp_delta_seconds=7200; threshold_seconds=3600; latest_timestamp_churn_at=2026-04-06T14:15:00+00:00; reason=probe_evidence_timestamp_churn_present", md)

    def test_load_probe_evidence_timestamp_churn_rollup_tracks_largest_delta_and_latest_run(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:30:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:30:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:31:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T13:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T13:40:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_churn_rollup(runs=runs, threshold_seconds=3600)

        self.assertEqual(rollup["churning_timestamp_probe_count"], 2)
        self.assertEqual(rollup["churning_timestamp_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_timestamp_churn_at"], "2026-04-06T14:15:00+00:00")
        self.assertEqual(rollup["largest_timestamp_delta_seconds"], 11340)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["timestamp_delta_seconds"], 11340)
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["timestamp_delta_seconds"], 9000)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_churn_present")

    def test_load_probe_evidence_timestamp_churn_rollup_returns_no_churn_when_deltas_stay_within_threshold(self) -> None:
        rollup = load_probe_evidence_timestamp_churn_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T10:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:55:00+00:00"}},
                    ],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T12:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:20:00+00:00"}},
                    ],
                },
            ],
            threshold_seconds=3600,
        )

        self.assertEqual(rollup["churning_timestamp_probe_count"], 0)
        self.assertEqual(rollup["churning_timestamp_probes"], [])
        self.assertEqual(rollup["latest_timestamp_churn_at"], "")
        self.assertEqual(rollup["largest_timestamp_delta_seconds"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_churn")

    def test_markdown_includes_probe_evidence_timestamp_jump_concentration_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_jump_concentration"] = {
            "dominant_probe_name": "routing_smoke",
            "dominant_probe_jump_count": 2,
            "dominant_probe_jump_ratio": 0.667,
            "latest_dominant_jump_at": "2026-04-06T14:15:00+00:00",
            "probes": [
                {
                    "probe_name": "recall_smoke",
                    "jump_count": 1,
                    "jump_ratio": 0.333,
                    "latest_jump_at": "2026-04-06T12:15:00+00:00",
                    "largest_timestamp_delta_seconds": 4200,
                    "reason": "timestamp_jump_concentration_candidate",
                },
                {
                    "probe_name": "routing_smoke",
                    "jump_count": 2,
                    "jump_ratio": 0.667,
                    "latest_jump_at": "2026-04-06T14:15:00+00:00",
                    "largest_timestamp_delta_seconds": 7200,
                    "reason": "timestamp_jump_concentration_candidate",
                },
            ],
            "reason": "dominant_timestamp_jump_probe_present",
        }
        digest["operator_summary"]["status_line"] += "; dominant_timestamp_jump_probe=routing_smoke; dominant_timestamp_jump_ratio=0.667"
        digest["operator_summary"]["dominant_timestamp_jump_probe"] = "routing_smoke"
        digest["operator_summary"]["dominant_timestamp_jump_ratio"] = 0.667
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_jump_concentration_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp jump concentration gate", md)
        self.assertIn("- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at: routing_smoke/2/0.667/2026-04-06T14:15:00+00:00", md)
        self.assertIn("routing_smoke: jump_count=2; jump_ratio=0.667; latest_jump_at=2026-04-06T14:15:00+00:00; largest_timestamp_delta_seconds=7200; reason=timestamp_jump_concentration_candidate", md)

    def test_load_probe_evidence_timestamp_jump_concentration_rollup_returns_no_dominant_probe_for_even_split(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:10:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:30:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:40:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_jump_concentration_rollup(runs=runs)

        self.assertEqual(rollup["dominant_probe_name"], "")
        self.assertEqual(rollup["dominant_probe_jump_count"], 0)
        self.assertEqual(rollup["dominant_probe_jump_ratio"], 0.0)
        self.assertEqual(rollup["latest_dominant_jump_at"], "")
        self.assertEqual(rollup["reason"], "no_dominant_timestamp_jump_probe")
        self.assertEqual([item["jump_ratio"] for item in rollup["probes"]], [0.5, 0.5])

    def test_load_probe_evidence_timestamp_jump_concentration_rollup_tracks_dominant_probe(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:10:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:30:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:40:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T12:30:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:40:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_jump_concentration_rollup(runs=runs)

        self.assertEqual(rollup["dominant_probe_name"], "routing_smoke")
        self.assertEqual(rollup["dominant_probe_jump_count"], 2)
        self.assertEqual(rollup["dominant_probe_jump_ratio"], 0.667)
        self.assertEqual(rollup["latest_dominant_jump_at"], "2026-04-06T14:15:00+00:00")
        self.assertEqual(rollup["reason"], "dominant_timestamp_jump_probe_present")
        self.assertEqual(rollup["probes"][1]["largest_timestamp_delta_seconds"], 7200)

    def test_markdown_includes_probe_evidence_timestamp_cohort_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_cohort"] = {
            "largest_timestamp_cohort_size": 3,
            "largest_timestamp_cohort_at": "2026-04-07T13:00:00+00:00",
            "largest_timestamp_cohort_run_at": "2026-04-07T14:15:00+00:00",
            "cohort_probe_names": ["queue_smoke", "recall_smoke", "routing_smoke"],
            "cohorts": [
                {
                    "run_finished_at": "2026-04-07T14:15:00+00:00",
                    "evidence_recorded_at": "2026-04-07T13:00:00+00:00",
                    "probe_names": ["queue_smoke", "recall_smoke", "routing_smoke"],
                    "probe_count": 3,
                    "reason": "probe_evidence_timestamp_cohort_present",
                }
            ],
            "reason": "probe_evidence_timestamp_cohort_present",
        }
        digest["operator_summary"]["status_line"] += "; largest_timestamp_cohort=3; timestamp_cohort_at=2026-04-07T13:00:00+00:00"
        digest["operator_summary"]["largest_timestamp_cohort"] = 3
        digest["operator_summary"]["timestamp_cohort_at"] = "2026-04-07T13:00:00+00:00"
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_cohort_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp cohort gate", md)
        self.assertIn("- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at: 3/2026-04-07T13:00:00+00:00/2026-04-07T14:15:00+00:00", md)
        self.assertIn("run_finished_at=2026-04-07T14:15:00+00:00; evidence_recorded_at=2026-04-07T13:00:00+00:00; probe_count=3; probe_names=queue_smoke,recall_smoke,routing_smoke; reason=probe_evidence_timestamp_cohort_present", md)

    def test_load_probe_evidence_timestamp_cohort_rollup_ignores_below_threshold_pairs(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:05:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_rollup(runs=runs)

        self.assertEqual(rollup["largest_timestamp_cohort_size"], 0)
        self.assertEqual(rollup["largest_timestamp_cohort_at"], "")
        self.assertEqual(rollup["largest_timestamp_cohort_run_at"], "")
        self.assertEqual(rollup["cohort_probe_names"], [])
        self.assertEqual(rollup["cohorts"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohorts")

    def test_load_probe_evidence_timestamp_cohort_rollup_tracks_largest_cohort(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_rollup(runs=runs)

        self.assertEqual(rollup["largest_timestamp_cohort_size"], 4)
        self.assertEqual(rollup["largest_timestamp_cohort_at"], "2026-04-07T13:00:00+00:00")
        self.assertEqual(rollup["largest_timestamp_cohort_run_at"], "2026-04-07T14:15:00+00:00")
        self.assertEqual(rollup["cohort_probe_names"], ["memory_smoke", "queue_smoke", "recall_smoke", "routing_smoke"])
        self.assertEqual(len(rollup["cohorts"]), 2)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_cohort_present")

    def test_markdown_includes_probe_evidence_timestamp_cohort_recurrence_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_cohort_recurrence"] = {
            "recurring_cohort_count": 1,
            "longest_cohort_recurrence": 3,
            "latest_recurring_cohort_at": "2026-04-07T16:15:00+00:00",
            "dominant_recurring_cohort": "2026-04-07T13:00:00+00:00|queue_smoke,recall_smoke,routing_smoke",
            "cohorts": [
                {
                    "signature": "2026-04-07T13:00:00+00:00|queue_smoke,recall_smoke,routing_smoke",
                    "latest_recurring_cohort_at": "2026-04-07T16:15:00+00:00",
                    "recurrence_count": 3,
                    "probe_count": 3,
                    "probe_names": ["queue_smoke", "recall_smoke", "routing_smoke"],
                    "reason": "probe_evidence_timestamp_cohort_recurrence_present",
                }
            ],
            "reason": "probe_evidence_timestamp_cohort_recurrence_present",
        }
        md = render_digest_markdown(digest)
        self.assertIn("## Probe evidence timestamp cohort recurrence gate", md)
        self.assertIn("- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at: 1/3/2026-04-07T16:15:00+00:00", md)
        self.assertIn("signature=2026-04-07T13:00:00+00:00|queue_smoke,recall_smoke,routing_smoke; latest_recurring_cohort_at=2026-04-07T16:15:00+00:00; recurrence_count=3; probe_count=3; probe_names=queue_smoke,recall_smoke,routing_smoke; reason=probe_evidence_timestamp_cohort_recurrence_present", md)

    def test_load_probe_evidence_timestamp_cohort_recurrence_rollup_ignores_one_off_cohorts(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:00:00+00:00"}},
                ],
            },
        ]
        rollup = load_probe_evidence_timestamp_cohort_recurrence_rollup(runs=runs)
        self.assertEqual(rollup["recurring_cohort_count"], 0)
        self.assertEqual(rollup["longest_cohort_recurrence"], 0)
        self.assertEqual(rollup["latest_recurring_cohort_at"], "")
        self.assertEqual(rollup["dominant_recurring_cohort"], "")
        self.assertEqual(rollup["cohorts"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_recurrence")

    def test_load_probe_evidence_timestamp_cohort_recurrence_rollup_tracks_consecutive_repeats(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:30:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-07T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T11:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-07T13:30:00+00:00"}},
                ],
            },
        ]
        rollup = load_probe_evidence_timestamp_cohort_recurrence_rollup(runs=runs)
        self.assertEqual(rollup["recurring_cohort_count"], 1)
        self.assertEqual(rollup["longest_cohort_recurrence"], 3)
        self.assertEqual(rollup["latest_recurring_cohort_at"], "2026-04-07T16:15:00+00:00")
        self.assertEqual(rollup["dominant_recurring_cohort"], "2026-04-07T11:00:00+00:00|queue_smoke,recall_smoke,routing_smoke")
        self.assertEqual(rollup["cohorts"][0]["recurrence_count"], 3)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_cohort_recurrence_present")

    def test_markdown_includes_probe_evidence_timestamp_cohort_expansion_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_cohort_expansion"] = {
            "expanding_cohort_count": 1,
            "largest_cohort_expansion": 2,
            "latest_expanding_cohort_at": "2026-04-08T16:15:00+00:00",
            "dominant_expanding_cohort": "2026-04-08T11:00:00+00:00|memory_smoke,queue_smoke,recall_smoke,routing_smoke,search_smoke",
            "cohorts": [
                {
                    "signature": "2026-04-08T11:00:00+00:00|memory_smoke,queue_smoke,recall_smoke,routing_smoke,search_smoke",
                    "latest_expanding_cohort_at": "2026-04-08T16:15:00+00:00",
                    "cohort_growth": 2,
                    "previous_probe_count": 3,
                    "probe_count": 5,
                    "overlap_probe_names": ["queue_smoke", "recall_smoke", "routing_smoke"],
                    "probe_names": ["memory_smoke", "queue_smoke", "recall_smoke", "routing_smoke", "search_smoke"],
                    "reason": "probe_evidence_timestamp_cohort_expansion_present",
                }
            ],
            "reason": "probe_evidence_timestamp_cohort_expansion_present",
        }

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp cohort expansion gate", md)
        self.assertIn("- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at: 1/2/2026-04-08T16:15:00+00:00", md)
        self.assertIn("signature=2026-04-08T11:00:00+00:00|memory_smoke,queue_smoke,recall_smoke,routing_smoke,search_smoke; latest_expanding_cohort_at=2026-04-08T16:15:00+00:00; cohort_growth=2; previous_probe_count=3; probe_count=5; overlap_probe_names=queue_smoke,recall_smoke,routing_smoke; probe_names=memory_smoke,queue_smoke,recall_smoke,routing_smoke,search_smoke; reason=probe_evidence_timestamp_cohort_expansion_present", md)

    def test_load_probe_evidence_timestamp_cohort_expansion_rollup_returns_empty_when_no_expansions_exist(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:05:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:10:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T12:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T12:05:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T12:10:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_expansion_rollup(runs=runs)

        self.assertEqual(rollup["expanding_cohort_count"], 0)
        self.assertEqual(rollup["largest_cohort_expansion"], 0)
        self.assertEqual(rollup["latest_expanding_cohort_at"], "")
        self.assertEqual(rollup["dominant_expanding_cohort"], "")
        self.assertEqual(rollup["cohorts"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_expansion")

    def test_load_probe_evidence_timestamp_cohort_rotation_rollup_detects_membership_swaps(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-09T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-09T18:15:00+00:00",
                "results": [
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "search_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_rotation_rollup(runs=runs)

        self.assertEqual(rollup["rotating_cohort_count"], 1)
        self.assertEqual(rollup["largest_rotation_probe_count"], 2)
        self.assertEqual(rollup["latest_rotating_cohort_at"], "2026-04-09T18:15:00+00:00")
        self.assertEqual(
            rollup["dominant_rotating_cohort"],
            "2026-04-09T15:00:00+00:00|queue_smoke,recall_smoke,search_smoke",
        )
        self.assertEqual(rollup["cohorts"][0]["overlap_probe_names"], ["queue_smoke", "recall_smoke"])
        self.assertEqual(rollup["cohorts"][0]["entering_probe_names"], ["search_smoke"])
        self.assertEqual(rollup["cohorts"][0]["exiting_probe_names"], ["routing_smoke"])
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_cohort_rotation_present")

    def test_markdown_includes_probe_evidence_timestamp_cohort_rotation_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_cohort_rotation"] = {
            "rotating_cohort_count": 1,
            "largest_rotation_probe_count": 2,
            "latest_rotating_cohort_at": "2026-04-09T18:15:00+00:00",
            "dominant_rotating_cohort": "2026-04-09T15:00:00+00:00|queue_smoke,recall_smoke,search_smoke",
            "cohorts": [
                {
                    "signature": "2026-04-09T15:00:00+00:00|queue_smoke,recall_smoke,search_smoke",
                    "latest_rotating_cohort_at": "2026-04-09T18:15:00+00:00",
                    "rotation_probe_count": 2,
                    "previous_probe_count": 3,
                    "probe_count": 3,
                    "overlap_probe_names": ["queue_smoke", "recall_smoke"],
                    "entering_probe_names": ["search_smoke"],
                    "exiting_probe_names": ["routing_smoke"],
                    "probe_names": ["queue_smoke", "recall_smoke", "search_smoke"],
                    "reason": "probe_evidence_timestamp_cohort_rotation_present",
                }
            ],
            "reason": "probe_evidence_timestamp_cohort_rotation_present",
        }

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp cohort rotation gate", md)
        self.assertIn("- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at: 1/2/2026-04-09T18:15:00+00:00", md)
        self.assertIn("signature=2026-04-09T15:00:00+00:00|queue_smoke,recall_smoke,search_smoke; latest_rotating_cohort_at=2026-04-09T18:15:00+00:00; rotation_probe_count=2; previous_probe_count=3; probe_count=3; overlap_probe_names=queue_smoke,recall_smoke; entering_probe_names=search_smoke; exiting_probe_names=routing_smoke; probe_names=queue_smoke,recall_smoke,search_smoke; reason=probe_evidence_timestamp_cohort_rotation_present", md)

    def test_load_probe_evidence_timestamp_cohort_rotation_rollup_returns_empty_when_no_rotations_exist(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-09T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-09T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-09T15:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_rotation_rollup(runs=runs)

        self.assertEqual(rollup["rotating_cohort_count"], 0)
        self.assertEqual(rollup["largest_rotation_probe_count"], 0)
        self.assertEqual(rollup["latest_rotating_cohort_at"], "")
        self.assertEqual(rollup["dominant_rotating_cohort"], "")
        self.assertEqual(rollup["cohorts"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_rotation")

    def test_load_probe_evidence_timestamp_cohort_expansion_rollup_ignores_exact_same_size_recurrence(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_expansion_rollup(runs=runs)

        self.assertEqual(rollup["expanding_cohort_count"], 0)
        self.assertEqual(rollup["largest_cohort_expansion"], 0)
        self.assertEqual(rollup["latest_expanding_cohort_at"], "")
        self.assertEqual(rollup["dominant_expanding_cohort"], "")
        self.assertEqual(rollup["cohorts"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_expansion")

    def test_load_probe_evidence_timestamp_cohort_expansion_rollup_tracks_growth(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_expansion_rollup(runs=runs)

        self.assertEqual(rollup["expanding_cohort_count"], 1)
        self.assertEqual(rollup["largest_cohort_expansion"], 1)
        self.assertEqual(rollup["latest_expanding_cohort_at"], "2026-04-08T14:15:00+00:00")
        self.assertEqual(rollup["dominant_expanding_cohort"], "2026-04-08T11:00:00+00:00|memory_smoke,queue_smoke,recall_smoke,routing_smoke")
        self.assertEqual(rollup["cohorts"][0]["overlap_probe_names"], ["queue_smoke", "recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["cohorts"][0]["cohort_growth"], 1)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_cohort_expansion_present")

    def test_load_probe_evidence_timestamp_cohort_expansion_rollup_tracks_largest_growth(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "ops_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                    {"name": "audit_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                    {"name": "notify_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-08T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T11:00:00+00:00"}},
                    {"name": "ops_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                    {"name": "audit_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                    {"name": "notify_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                    {"name": "report_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                    {"name": "search_smoke", "evidence": {"evidence_recorded_at": "2026-04-08T10:30:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_expansion_rollup(runs=runs)

        self.assertEqual(rollup["expanding_cohort_count"], 2)
        self.assertEqual(rollup["largest_cohort_expansion"], 2)
        self.assertEqual(rollup["latest_expanding_cohort_at"], "2026-04-08T14:15:00+00:00")
        self.assertEqual(rollup["dominant_expanding_cohort"], "2026-04-08T10:30:00+00:00|audit_smoke,notify_smoke,ops_smoke,report_smoke,search_smoke")
        self.assertEqual(rollup["cohorts"][0]["cohort_growth"], 2)
        self.assertEqual(rollup["cohorts"][1]["cohort_growth"], 1)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_cohort_expansion_present")

    def test_markdown_includes_probe_evidence_timestamp_cohort_contraction_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_cohort_contraction"] = {
            "contracting_cohort_count": 1,
            "largest_contraction_probe_count": 1,
            "latest_contracting_cohort_at": "2026-04-10T18:15:00+00:00",
            "dominant_contracting_cohort": "2026-04-10T15:00:00+00:00|queue_smoke,recall_smoke,routing_smoke",
            "cohorts": [
                {
                    "signature": "2026-04-10T15:00:00+00:00|queue_smoke,recall_smoke,routing_smoke",
                    "latest_contracting_cohort_at": "2026-04-10T18:15:00+00:00",
                    "contraction_probe_count": 1,
                    "previous_probe_count": 4,
                    "probe_count": 3,
                    "overlap_probe_names": ["queue_smoke", "recall_smoke", "routing_smoke"],
                    "exiting_probe_names": ["memory_smoke"],
                    "probe_names": ["queue_smoke", "recall_smoke", "routing_smoke"],
                    "reason": "probe_evidence_timestamp_cohort_contraction_present",
                }
            ],
            "reason": "probe_evidence_timestamp_cohort_contraction_present",
        }

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp cohort contraction gate", md)
        self.assertIn("- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at: 1/1/2026-04-10T18:15:00+00:00", md)
        self.assertIn("signature=2026-04-10T15:00:00+00:00|queue_smoke,recall_smoke,routing_smoke; latest_contracting_cohort_at=2026-04-10T18:15:00+00:00; contraction_probe_count=1; previous_probe_count=4; probe_count=3; overlap_probe_names=queue_smoke,recall_smoke,routing_smoke; exiting_probe_names=memory_smoke; probe_names=queue_smoke,recall_smoke,routing_smoke; reason=probe_evidence_timestamp_cohort_contraction_present", md)

    def test_load_probe_evidence_timestamp_cohort_contraction_rollup_detects_exits_only_shrinkage(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_contraction_rollup(runs=runs)

        self.assertEqual(rollup["contracting_cohort_count"], 1)
        self.assertEqual(rollup["largest_contraction_probe_count"], 1)
        self.assertEqual(rollup["latest_contracting_cohort_at"], "2026-04-10T18:15:00+00:00")
        self.assertEqual(
            rollup["dominant_contracting_cohort"],
            "2026-04-10T15:00:00+00:00|queue_smoke,recall_smoke,routing_smoke",
        )
        self.assertEqual(rollup["cohorts"][0]["exiting_probe_names"], ["memory_smoke"])
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_cohort_contraction_present")

    def test_load_probe_evidence_timestamp_cohort_contraction_rollup_returns_empty_when_no_contractions_exist(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_contraction_rollup(runs=runs)

        self.assertEqual(rollup["contracting_cohort_count"], 0)
        self.assertEqual(rollup["largest_contraction_probe_count"], 0)
        self.assertEqual(rollup["latest_contracting_cohort_at"], "")
        self.assertEqual(rollup["dominant_contracting_cohort"], "")
        self.assertEqual(rollup["cohorts"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_contraction")

    def test_load_probe_evidence_timestamp_cohort_contraction_rollup_ignores_pure_expansion(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "memory_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_contraction_rollup(runs=runs)

        self.assertEqual(rollup["contracting_cohort_count"], 0)
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_contraction")

    def test_load_probe_evidence_timestamp_cohort_contraction_rollup_ignores_rotation(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-10T18:15:00+00:00",
                "results": [
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "queue_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                    {"name": "search_smoke", "evidence": {"evidence_recorded_at": "2026-04-10T15:00:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_cohort_contraction_rollup(runs=runs)

        self.assertEqual(rollup["contracting_cohort_count"], 0)
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_cohort_contraction")

    def test_markdown_includes_probe_evidence_timestamp_backslide_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_backslide"] = {
            "backsliding_timestamp_probe_count": 1,
            "backsliding_timestamp_probes": ["routing_smoke"],
            "latest_timestamp_backslide_at": "2026-04-06T14:15:00+00:00",
            "largest_timestamp_backslide_seconds": 180,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "previous_evidence_recorded_at": "2026-04-06T10:00:00+00:00",
                    "current_evidence_recorded_at": "2026-04-06T09:57:00+00:00",
                    "timestamp_backslide_seconds": 180,
                    "latest_timestamp_backslide_at": "2026-04-06T14:15:00+00:00",
                    "reason": "probe_evidence_timestamp_backslide_present",
                }
            ],
            "reason": "probe_evidence_timestamp_backslide_present",
        }
        digest["operator_summary"]["status_line"] += "; backsliding_probe_timestamps=1; largest_timestamp_backslide_s=180"
        digest["operator_summary"]["backsliding_timestamp_probe_count"] = 1
        digest["operator_summary"]["largest_timestamp_backslide_seconds"] = 180
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_backslide_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp backslide gate", md)
        self.assertIn("- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at: 1/1/2026-04-06T14:15:00+00:00", md)
        self.assertIn("routing_smoke: previous_evidence_recorded_at=2026-04-06T10:00:00+00:00; current_evidence_recorded_at=2026-04-06T09:57:00+00:00; timestamp_backslide_seconds=180; latest_timestamp_backslide_at=2026-04-06T14:15:00+00:00; reason=probe_evidence_timestamp_backslide_present", md)

    def test_load_probe_evidence_timestamp_backslide_rollup_tracks_largest_backslide_and_latest_run(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:30:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:58:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:20:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:30:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:10:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_backslide_rollup(runs=runs)

        self.assertEqual(rollup["backsliding_timestamp_probe_count"], 2)
        self.assertEqual(rollup["backsliding_timestamp_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_timestamp_backslide_at"], "2026-04-06T14:15:00+00:00")
        self.assertEqual(rollup["largest_timestamp_backslide_seconds"], 600)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["timestamp_backslide_seconds"], 600)
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["timestamp_backslide_seconds"], 120)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_backslide_present")

    def test_load_probe_evidence_timestamp_backslide_rollup_returns_no_backslide_when_timestamps_only_hold_or_advance(self) -> None:
        rollup = load_probe_evidence_timestamp_backslide_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T10:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:55:00+00:00"}},
                    ],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T12:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:55:00+00:00"}},
                    ],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T14:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:00:00+00:00"}},
                    ],
                },
            ],
        )

        self.assertEqual(rollup["backsliding_timestamp_probe_count"], 0)
        self.assertEqual(rollup["backsliding_timestamp_probes"], [])
        self.assertEqual(rollup["latest_timestamp_backslide_at"], "")
        self.assertEqual(rollup["largest_timestamp_backslide_seconds"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_backslide")

    def test_markdown_includes_probe_evidence_timestamp_freeze_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_freeze"] = {
            "frozen_timestamp_probe_count": 1,
            "frozen_timestamp_probes": ["routing_smoke"],
            "latest_timestamp_freeze_at": "2026-04-06T14:15:00+00:00",
            "largest_timestamp_freeze_streak": 3,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "evidence_recorded_at": "2026-04-06T10:00:00+00:00",
                    "freeze_streak": 3,
                    "latest_timestamp_freeze_at": "2026-04-06T14:15:00+00:00",
                    "reason": "probe_evidence_timestamp_freeze_present",
                }
            ],
            "reason": "probe_evidence_timestamp_freeze_present",
        }
        digest["operator_summary"]["status_line"] += "; frozen_probe_timestamps=1; largest_timestamp_freeze_streak=3"
        digest["operator_summary"]["frozen_timestamp_probe_count"] = 1
        digest["operator_summary"]["largest_timestamp_freeze_streak"] = 3
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_freeze_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp freeze gate", md)
        self.assertIn("- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at: 1/1/2026-04-06T14:15:00+00:00", md)
        self.assertIn("routing_smoke: evidence_recorded_at=2026-04-06T10:00:00+00:00; freeze_streak=3; latest_timestamp_freeze_at=2026-04-06T14:15:00+00:00; reason=probe_evidence_timestamp_freeze_present", md)

    def test_load_probe_evidence_timestamp_freeze_rollup_tracks_largest_streak_and_latest_run(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T10:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:30:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T12:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:30:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:00:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:45:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-06T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:20:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:45:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_freeze_rollup(runs=runs)

        self.assertEqual(rollup["frozen_timestamp_probe_count"], 2)
        self.assertEqual(rollup["frozen_timestamp_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_timestamp_freeze_at"], "2026-04-06T16:15:00+00:00")
        self.assertEqual(rollup["largest_timestamp_freeze_streak"], 3)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["freeze_streak"], 2)
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["freeze_streak"], 3)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_freeze_present")

    def test_load_probe_evidence_timestamp_freeze_rollup_returns_no_freeze_when_streak_too_short(self) -> None:
        rollup = load_probe_evidence_timestamp_freeze_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T10:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:55:00+00:00"}},
                    ],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T12:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T09:55:00+00:00"}},
                    ],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-06T14:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-06T10:00:00+00:00"}},
                    ],
                },
            ],
            min_streak=3,
        )

        self.assertEqual(rollup["frozen_timestamp_probe_count"], 0)
        self.assertEqual(rollup["frozen_timestamp_probes"], [])
        self.assertEqual(rollup["latest_timestamp_freeze_at"], "")
        self.assertEqual(rollup["largest_timestamp_freeze_streak"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_freeze")

    def test_markdown_includes_probe_evidence_timestamp_coverage_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_coverage"] = {
            "missing_timestamp_probe_count": 2,
            "missing_timestamp_probes": ["recall_smoke", "routing_smoke"],
            "latest_missing_timestamp_at": "2026-04-01T00:15:00+00:00",
            "probes": [
                {
                    "probe_name": "recall_smoke",
                    "missing_run_count": 1,
                    "latest_missing_timestamp_at": "2026-03-31T22:15:00+00:00",
                    "latest_seen_at": "2026-03-31T22:15:00+00:00",
                    "reason": "missing_probe_evidence_timestamps_present",
                },
                {
                    "probe_name": "routing_smoke",
                    "missing_run_count": 2,
                    "latest_missing_timestamp_at": "2026-04-01T00:15:00+00:00",
                    "latest_seen_at": "2026-04-01T00:15:00+00:00",
                    "reason": "missing_probe_evidence_timestamps_present",
                },
            ],
            "reason": "missing_probe_evidence_timestamps_present",
        }
        digest["operator_summary"]["status_line"] += "; missing_probe_timestamps=2"
        digest["operator_summary"]["missing_timestamp_probe_count"] = 2
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_coverage_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence timestamp coverage gate", md)
        self.assertIn("- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at: 2/2/2026-04-01T00:15:00+00:00", md)
        self.assertIn("routing_smoke: missing_run_count=2; latest_missing_timestamp_at=2026-04-01T00:15:00+00:00; latest_seen_at=2026-04-01T00:15:00+00:00; reason=missing_probe_evidence_timestamps_present", md)

    def test_load_probe_evidence_timestamp_coverage_rollup_tracks_missing_timestamps(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-03-31T22:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {}},
                    {"name": "recall_smoke"},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-01T00:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"expected": "fresh"}},
                    {"name": "think_state_consistency", "evidence": {"evidence_recorded_at": "2026-04-01T00:10:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_coverage_rollup(runs=runs)

        self.assertEqual(rollup["missing_timestamp_probe_count"], 2)
        self.assertEqual(rollup["missing_timestamp_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_missing_timestamp_at"], "2026-04-01T00:15:00+00:00")
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["missing_run_count"], 2)
        self.assertEqual(rollup["reason"], "missing_probe_evidence_timestamps_present")

    def test_load_probe_evidence_timestamp_coverage_rollup_returns_full_coverage_when_all_timestamps_present(self) -> None:
        rollup = load_probe_evidence_timestamp_coverage_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-01T00:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-01T00:10:00+00:00"}},
                    ],
                }
            ]
        )

        self.assertEqual(rollup["missing_timestamp_probe_count"], 0)
        self.assertEqual(rollup["missing_timestamp_probes"], [])
        self.assertEqual(rollup["latest_missing_timestamp_at"], "")
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "full_probe_evidence_timestamp_coverage")

    def test_markdown_includes_probe_evidence_timestamp_regression_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_timestamp_regression"] = {
            "regressing_timestamp_probe_count": 1,
            "regressing_timestamp_probes": ["routing_smoke"],
            "latest_timestamp_regression_at": "2026-04-03T18:15:00+00:00",
            "largest_missing_run_streak": 2,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "previous_timestamp_present": True,
                    "current_timestamp_present": False,
                    "missing_run_streak": 2,
                    "latest_timestamp_regression_at": "2026-04-03T18:15:00+00:00",
                    "latest_seen_at": "2026-04-03T18:15:00+00:00",
                    "reason": "probe_evidence_timestamp_regressed",
                }
            ],
            "reason": "probe_evidence_timestamp_regressions_present",
        }
        digest["operator_summary"]["status_line"] += "; regressing_probe_timestamps=1; largest_missing_timestamp_streak=2"
        digest["operator_summary"]["regressing_timestamp_probe_count"] = 1
        digest["operator_summary"]["largest_missing_run_streak"] = 2
        digest["operator_summary"]["checks"]["probe_evidence_timestamp_regression_present"] = True

        md = render_digest_markdown(digest)
        self.assertIn("## Probe evidence timestamp regression gate", md)
        self.assertIn("- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at: 1/1/2026-04-03T18:15:00+00:00", md)
        self.assertIn("routing_smoke: previous_timestamp_present=True; current_timestamp_present=False; missing_run_streak=2; latest_timestamp_regression_at=2026-04-03T18:15:00+00:00; latest_seen_at=2026-04-03T18:15:00+00:00; reason=probe_evidence_timestamp_regressed", md)

    def test_load_probe_evidence_timestamp_regression_rollup_tracks_newest_drop_after_present_timestamp(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-03T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T14:10:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T14:09:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-03T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T16:10:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-03T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {}},
                    {"name": "recall_smoke", "evidence": {}},
                ],
            },
        ]

        rollup = load_probe_evidence_timestamp_regression_rollup(runs=runs)

        self.assertEqual(rollup["regressing_timestamp_probe_count"], 1)
        self.assertEqual(rollup["regressing_timestamp_probes"], ["recall_smoke"])
        self.assertEqual(rollup["latest_timestamp_regression_at"], "2026-04-03T18:15:00+00:00")
        self.assertEqual(rollup["largest_missing_run_streak"], 1)
        self.assertEqual(rollup["probes"][0]["probe_name"], "recall_smoke")
        self.assertEqual(rollup["probes"][0]["missing_run_streak"], 1)
        self.assertEqual(rollup["reason"], "probe_evidence_timestamp_regressions_present")

    def test_load_probe_evidence_timestamp_regression_rollup_ignores_already_missing_or_recovered_timestamps(self) -> None:
        rollup = load_probe_evidence_timestamp_regression_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-03T14:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {}},
                        {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T14:10:00+00:00"}},
                    ],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-03T16:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {}},
                        {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T16:10:00+00:00"}},
                    ],
                },
            ]
        )

        self.assertEqual(rollup["regressing_timestamp_probe_count"], 0)
        self.assertEqual(rollup["regressing_timestamp_probes"], [])
        self.assertEqual(rollup["latest_timestamp_regression_at"], "")
        self.assertEqual(rollup["largest_missing_run_streak"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_probe_evidence_timestamp_regressions")

    def test_markdown_includes_probe_evidence_freshness_regression_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_freshness_regression"] = {
            "regressing_probe_count": 1,
            "regressing_probes": ["routing_smoke"],
            "latest_regression_at": "2026-04-02T18:15:00+00:00",
            "largest_regression_delta_seconds": 1200,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "previous_evidence_age_seconds": 300,
                    "current_evidence_age_seconds": 1500,
                    "regression_delta_seconds": 1200,
                    "finished_at": "2026-04-02T18:15:00+00:00",
                    "evidence_recorded_at": "2026-04-02T17:50:00+00:00",
                    "reason": "probe_evidence_freshness_regressed",
                }
            ],
            "reason": "probe_evidence_regressions_present",
        }
        digest["operator_summary"]["status_line"] += "; regressing_probe_evidence=1; largest_evidence_regression_s=1200"
        digest["operator_summary"]["regressing_probe_evidence_count"] = 1
        digest["operator_summary"]["largest_evidence_regression_delta_seconds"] = 1200
        digest["operator_summary"]["checks"]["probe_evidence_freshness_regression_present"] = True

        md = render_digest_markdown(digest)
        self.assertIn("## Probe evidence freshness regression gate", md)
        self.assertIn("- regressing_probe_count/regressing_probes/latest_regression_at: 1/1/2026-04-02T18:15:00+00:00", md)
        self.assertIn("routing_smoke: previous_evidence_age_seconds=300; current_evidence_age_seconds=1500; regression_delta_seconds=1200; finished_at=2026-04-02T18:15:00+00:00; evidence_recorded_at=2026-04-02T17:50:00+00:00; reason=probe_evidence_freshness_regressed", md)

    def test_load_probe_evidence_freshness_regression_rollup_tracks_newest_step_regressions(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-02T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-02T16:10:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-02T16:05:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-02T18:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-02T17:50:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-02T18:10:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_freshness_regression_rollup(runs=runs)
        self.assertEqual(rollup["regressing_probe_count"], 1)
        self.assertEqual(rollup["regressing_probes"], ["routing_smoke"])
        self.assertEqual(rollup["latest_regression_at"], "2026-04-02T18:15:00+00:00")
        self.assertEqual(rollup["largest_regression_delta_seconds"], 1200)
        self.assertEqual(rollup["probes"][0]["previous_evidence_age_seconds"], 300)
        self.assertEqual(rollup["probes"][0]["current_evidence_age_seconds"], 1500)
        self.assertEqual(rollup["reason"], "probe_evidence_regressions_present")



    def test_markdown_includes_probe_evidence_future_timestamp_section(self) -> None:
        digest = self._base_digest()
        digest["probe_evidence_future_timestamp"] = {
            "future_timestamp_probe_count": 1,
            "future_timestamp_probes": ["routing_smoke"],
            "latest_future_timestamp_at": "2026-04-03T16:15:00+00:00",
            "largest_future_gap_seconds": 180,
            "probes": [
                {
                    "probe_name": "routing_smoke",
                    "finished_at": "2026-04-03T16:15:00+00:00",
                    "evidence_recorded_at": "2026-04-03T16:18:00+00:00",
                    "future_gap_seconds": 180,
                    "threshold_seconds": 0,
                    "run_count": 2,
                    "reason": "future_probe_evidence_present",
                }
            ],
            "reason": "future_probe_evidence_present",
        }
        digest["operator_summary"]["status_line"] += "; future_probe_evidence=1; largest_future_gap_s=180"
        digest["operator_summary"]["future_probe_evidence_count"] = 1
        digest["operator_summary"]["largest_future_gap_seconds"] = 180
        digest["operator_summary"]["checks"]["probe_evidence_future_timestamp_present"] = True

        md = render_digest_markdown(digest)

        self.assertIn("## Probe evidence future timestamp gate", md)
        self.assertIn("- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at: 1/1/2026-04-03T16:15:00+00:00", md)
        self.assertIn("routing_smoke: finished_at=2026-04-03T16:15:00+00:00; evidence_recorded_at=2026-04-03T16:18:00+00:00; future_gap_seconds=180; threshold_seconds=0; run_count=2; reason=future_probe_evidence_present", md)

    def test_load_probe_evidence_future_timestamp_rollup_tracks_largest_gap_and_latest_run(self) -> None:
        runs = [
            {
                "suite": "smoke",
                "finished_at": "2026-04-03T14:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T14:18:00+00:00"}},
                    {"name": "recall_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T14:17:00+00:00"}},
                ],
            },
            {
                "suite": "smoke",
                "finished_at": "2026-04-03T16:15:00+00:00",
                "results": [
                    {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T16:18:00+00:00"}},
                    {"name": "think_state_consistency", "evidence": {"evidence_recorded_at": "2026-04-03T16:15:00+00:00"}},
                ],
            },
        ]

        rollup = load_probe_evidence_future_timestamp_rollup(runs=runs)

        self.assertEqual(rollup["future_timestamp_probe_count"], 2)
        self.assertEqual(rollup["future_timestamp_probes"], ["recall_smoke", "routing_smoke"])
        self.assertEqual(rollup["latest_future_timestamp_at"], "2026-04-03T16:15:00+00:00")
        self.assertEqual(rollup["largest_future_gap_seconds"], 180)
        self.assertEqual(rollup["probes"][1]["probe_name"], "routing_smoke")
        self.assertEqual(rollup["probes"][1]["run_count"], 2)
        self.assertEqual(rollup["reason"], "future_probe_evidence_present")

    def test_load_probe_evidence_future_timestamp_rollup_returns_clean_when_all_timestamps_are_not_future_dated(self) -> None:
        rollup = load_probe_evidence_future_timestamp_rollup(
            runs=[
                {
                    "suite": "smoke",
                    "finished_at": "2026-04-03T16:15:00+00:00",
                    "results": [
                        {"name": "routing_smoke", "evidence": {"evidence_recorded_at": "2026-04-03T16:15:00+00:00"}},
                    ],
                }
            ]
        )

        self.assertEqual(rollup["future_timestamp_probe_count"], 0)
        self.assertEqual(rollup["future_timestamp_probes"], [])
        self.assertEqual(rollup["latest_future_timestamp_at"], "")
        self.assertEqual(rollup["largest_future_gap_seconds"], 0)
        self.assertEqual(rollup["probes"], [])
        self.assertEqual(rollup["reason"], "no_future_probe_evidence")

if __name__ == "__main__":
    unittest.main()
