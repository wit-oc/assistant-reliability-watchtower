from __future__ import annotations

import unittest
from datetime import datetime

from arw.alert import build_immediate_alert, render_immediate_alert_markdown
from arw.types import ProbeResult, ProbeStatus, RunSummary


class ImmediateAlertFormatTests(unittest.TestCase):
    def _failing_summary(self) -> RunSummary:
        return RunSummary(
            suite="smoke",
            started_at="2026-02-15T17:00:00+00:00",
            finished_at="2026-02-15T17:00:05+00:00",
            results=[
                ProbeResult(
                    name="routing.smoke",
                    status=ProbeStatus.FAIL,
                    confidence=0.99,
                    impact="Critical user-visible misroute.",
                    suggested_remediation="Revert routing guard to last known-good config.",
                    evidence={"expected": "X", "actual": "Y"},
                ),
                ProbeResult(
                    name="recall.smoke",
                    status=ProbeStatus.PASS,
                    confidence=0.9,
                    impact="None",
                    suggested_remediation="None",
                    evidence={"ok": True},
                ),
            ],
        )

    def test_returns_none_when_not_severe(self) -> None:
        summary = RunSummary(
            suite="smoke",
            started_at="2026-02-15T17:00:00+00:00",
            finished_at="2026-02-15T17:00:05+00:00",
            results=[
                ProbeResult(
                    name="think_state.consistency",
                    status=ProbeStatus.PASS,
                    confidence=0.95,
                    impact="None",
                    suggested_remediation="None",
                    evidence={"ok": True},
                )
            ],
        )
        self.assertIsNone(build_immediate_alert(summary))

    def test_severe_alert_payload_shape(self) -> None:
        alert = build_immediate_alert(self._failing_summary())
        self.assertIsNotNone(alert)

        assert alert is not None
        self.assertEqual(alert["kind"], "immediate_alert")
        self.assertEqual(alert["severity"], "severe")
        self.assertEqual(alert["suite"], "smoke")
        self.assertEqual(alert["source_run"]["started_at"], "2026-02-15T17:00:00+00:00")
        self.assertEqual(alert["source_run"]["finished_at"], "2026-02-15T17:00:05+00:00")
        self.assertIn("routing.smoke", alert["what_changed"])
        self.assertEqual(alert["user_visible_impact"], "Critical user-visible misroute.")
        self.assertEqual(alert["confidence"], 0.99)

        self.assertGreaterEqual(len(alert["repro_steps"]), 3)
        self.assertEqual(alert["failed_probes"][0]["name"], "routing.smoke")
        self.assertEqual(
            alert["failed_probes"][0]["suggested_remediation"],
            "Revert routing guard to last known-good config.",
        )
        self.assertIn("dedup", alert)
        self.assertEqual(alert["dedup"]["reason"], "first_severe_alert")
        self.assertFalse(alert["dedup"]["suppressed"])

        # Ensure generated timestamp is valid ISO-8601.
        datetime.fromisoformat(alert["generated_at"])

    def test_markdown_contains_required_sections(self) -> None:
        alert = build_immediate_alert(self._failing_summary())
        assert alert is not None

        md = render_immediate_alert_markdown(alert)
        self.assertIn("# ARW Immediate Alert", md)
        self.assertIn("## What changed", md)
        self.assertIn("## User-visible impact", md)
        self.assertIn("## Confidence", md)
        self.assertIn("## Repro steps", md)
        self.assertIn("## Best next action", md)
        self.assertIn("## Deduplication gate", md)


if __name__ == "__main__":
    unittest.main()
