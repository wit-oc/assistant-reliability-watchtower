from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from arw.alert import (
    build_immediate_alert,
    compute_alert_dedup,
    load_latest_severe_alert_artifacts,
    load_latest_severe_alert_metadata,
    persist_suppressed_alert_evidence,
)
from arw.types import ProbeResult, ProbeStatus, RunSummary


class ImmediateAlertDedupTests(unittest.TestCase):
    def _summary(self, failed_probe_name: str = "routing.smoke") -> RunSummary:
        return RunSummary(
            suite="smoke",
            started_at="2026-03-10T14:00:00+00:00",
            finished_at="2026-03-10T14:00:05+00:00",
            results=[
                ProbeResult(
                    name=failed_probe_name,
                    status=ProbeStatus.FAIL,
                    confidence=0.99,
                    impact="Critical user-visible misroute.",
                    suggested_remediation="Revert routing guard to last known-good config.",
                    evidence={"expected": "X", "actual": "Y"},
                ),
                ProbeResult(
                    name="recall.smoke",
                    status=ProbeStatus.PASS,
                    confidence=0.90,
                    impact="None",
                    suggested_remediation="None",
                    evidence={"ok": True},
                ),
            ],
        )

    def test_first_alert_defaults_to_not_duplicate(self) -> None:
        alert = build_immediate_alert(self._summary())
        assert alert is not None

        dedup = compute_alert_dedup(alert)
        self.assertFalse(dedup["duplicate"])
        self.assertFalse(dedup["suppressed"])
        self.assertEqual(dedup["reason"], "first_severe_alert")
        self.assertEqual(dedup["cooldown_seconds"], 10800)
        self.assertEqual(dedup["last_alert_at"], "")

    def test_duplicate_within_cooldown_is_suppressed(self) -> None:
        alert = build_immediate_alert(self._summary())
        assert alert is not None
        fingerprint = compute_alert_dedup(alert)["fingerprint"]

        dedup = compute_alert_dedup(
            alert,
            last_alert_at="2026-03-10T14:30:00+00:00",
            last_fingerprint=fingerprint,
            cooldown_seconds=10800,
            now=datetime(2026, 3, 10, 16, 0, 0, tzinfo=timezone.utc),
        )
        self.assertTrue(dedup["duplicate"])
        self.assertTrue(dedup["suppressed"])
        self.assertEqual(dedup["reason"], "within_cooldown_duplicate")

    def test_duplicate_after_cooldown_is_not_suppressed(self) -> None:
        alert = build_immediate_alert(self._summary())
        assert alert is not None
        fingerprint = compute_alert_dedup(alert)["fingerprint"]

        dedup = compute_alert_dedup(
            alert,
            last_alert_at="2026-03-10T10:00:00+00:00",
            last_fingerprint=fingerprint,
            cooldown_seconds=10800,
            now=datetime(2026, 3, 10, 14, 0, 1, tzinfo=timezone.utc),
        )
        self.assertTrue(dedup["duplicate"])
        self.assertFalse(dedup["suppressed"])
        self.assertEqual(dedup["reason"], "outside_cooldown")

    def test_changed_fingerprint_is_not_duplicate(self) -> None:
        alert = build_immediate_alert(self._summary("routing.smoke"))
        changed_alert = build_immediate_alert(self._summary("think_state.consistency"))
        assert alert is not None
        assert changed_alert is not None

        fingerprint = compute_alert_dedup(alert)["fingerprint"]
        dedup = compute_alert_dedup(
            changed_alert,
            last_alert_at="2026-03-10T14:30:00+00:00",
            last_fingerprint=fingerprint,
            now=datetime(2026, 3, 10, 16, 0, 0, tzinfo=timezone.utc),
        )
        self.assertFalse(dedup["duplicate"])
        self.assertFalse(dedup["suppressed"])
        self.assertEqual(dedup["reason"], "changed_fingerprint")

    def test_missing_or_invalid_metadata_fails_closed(self) -> None:
        alert = build_immediate_alert(self._summary())
        assert alert is not None
        fingerprint = compute_alert_dedup(alert)["fingerprint"]

        missing_time = compute_alert_dedup(alert, last_fingerprint=fingerprint)
        self.assertEqual(missing_time["reason"], "metadata_unavailable")
        self.assertFalse(missing_time["suppressed"])

        invalid_time = compute_alert_dedup(
            alert,
            last_alert_at="not-a-timestamp",
            last_fingerprint=fingerprint,
        )
        self.assertEqual(invalid_time["reason"], "metadata_unavailable")
        self.assertFalse(invalid_time["suppressed"])

    def test_fingerprint_is_stable_for_failed_probe_order(self) -> None:
        alert = {
            "suite": "smoke",
            "severity": "severe",
            "what_changed": "Probe `routing.smoke` regressed to fail state.",
            "best_next_action": "Revert routing guard to last known-good config.",
            "failed_probes": [{"name": "b"}, {"name": "a"}],
        }
        dedup = compute_alert_dedup(alert)

        expected_payload = {
            "suite": "smoke",
            "severity": "severe",
            "failed_probe_names": ["a", "b"],
            "what_changed": "Probe `routing.smoke` regressed to fail state.",
            "best_next_action": "Revert routing guard to last known-good config.",
        }
        expected_fingerprint = hashlib.sha256(
            json.dumps(expected_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        self.assertEqual(dedup["fingerprint"], expected_fingerprint)

    def test_build_immediate_alert_uses_prior_metadata_when_provided(self) -> None:
        prior_alert = build_immediate_alert(self._summary())
        assert prior_alert is not None
        fingerprint = prior_alert["dedup"]["fingerprint"]

        alert = build_immediate_alert(
            self._summary(),
            last_alert_at="2026-03-10T14:30:00+00:00",
            last_fingerprint=fingerprint,
            cooldown_seconds=10800,
            now=datetime(2026, 3, 10, 16, 0, 0, tzinfo=timezone.utc),
        )
        assert alert is not None

        self.assertTrue(alert["dedup"]["suppressed"])
        self.assertEqual(alert["dedup"]["reason"], "within_cooldown_duplicate")

    def test_load_latest_severe_alert_metadata_reads_latest_alert(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            first = build_immediate_alert(self._summary("routing.smoke"))
            second = build_immediate_alert(self._summary("think_state.consistency"))
            assert first is not None and second is not None
            first["generated_at"] = "2026-03-10T14:00:00+00:00"
            second["generated_at"] = "2026-03-10T16:00:00+00:00"
            first["dedup"] = compute_alert_dedup(first)
            second["dedup"] = compute_alert_dedup(second)

            (out_dir / "arw-alert-20260310T140000Z.json").write_text(
                json.dumps(first, indent=2) + "\n",
                encoding="utf-8",
            )
            (out_dir / "arw-alert-20260310T160000Z.json").write_text(
                json.dumps(second, indent=2) + "\n",
                encoding="utf-8",
            )

            metadata = load_latest_severe_alert_metadata(out_dir)
            self.assertEqual(metadata["last_alert_at"], "2026-03-10T16:00:00+00:00")
            self.assertEqual(metadata["last_fingerprint"], second["dedup"]["fingerprint"])

    def test_load_latest_severe_alert_artifacts_returns_matching_json_and_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            first = build_immediate_alert(self._summary("routing.smoke"))
            second = build_immediate_alert(self._summary("think_state.consistency"))
            assert first is not None and second is not None
            first["generated_at"] = "2026-03-10T14:00:00+00:00"
            second["generated_at"] = "2026-03-10T16:00:00+00:00"
            first["dedup"] = compute_alert_dedup(first)
            second["dedup"] = compute_alert_dedup(second)

            first_json = out_dir / "arw-alert-20260310T140000Z.json"
            second_json = out_dir / "arw-alert-20260310T160000Z.json"
            first_md = out_dir / "arw-alert-20260310T140000Z.md"
            second_md = out_dir / "arw-alert-20260310T160000Z.md"
            first_json.write_text(json.dumps(first, indent=2) + "\n", encoding="utf-8")
            second_json.write_text(json.dumps(second, indent=2) + "\n", encoding="utf-8")
            first_md.write_text("# old alert\n", encoding="utf-8")
            second_md.write_text("# latest alert\n", encoding="utf-8")

            artifacts = load_latest_severe_alert_artifacts(out_dir)
            self.assertEqual(artifacts["json_path"], str(second_json))
            self.assertEqual(artifacts["markdown_path"], str(second_md))

    def test_load_latest_severe_alert_artifacts_fails_closed_without_markdown_pair(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            alert = build_immediate_alert(self._summary())
            assert alert is not None
            alert["generated_at"] = "2026-03-10T16:00:00+00:00"
            alert["dedup"] = compute_alert_dedup(alert)
            (out_dir / "arw-alert-20260310T160000Z.json").write_text(
                json.dumps(alert, indent=2) + "\n",
                encoding="utf-8",
            )

            artifacts = load_latest_severe_alert_artifacts(out_dir)
            self.assertEqual(artifacts, {"json_path": "", "markdown_path": ""})

    def test_persist_suppressed_alert_evidence_writes_machine_readable_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            out_dir = Path(tmp_dir)
            alert = build_immediate_alert(self._summary())
            assert alert is not None
            alert["dedup"]["suppressed"] = True
            alert["dedup"]["reason"] = "within_cooldown_duplicate"

            evidence_path = persist_suppressed_alert_evidence(alert, out_dir)
            payload = json.loads(evidence_path.read_text(encoding="utf-8"))

            self.assertEqual(payload["kind"], "immediate_alert_dedup_evidence")
            self.assertTrue(payload["dedup"]["suppressed"])
            self.assertEqual(payload["failed_probe_names"], ["routing.smoke"])


if __name__ == "__main__":
    unittest.main()
