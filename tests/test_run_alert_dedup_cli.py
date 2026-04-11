from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from arw.alert import compute_alert_dedup
from arw.run import main
from arw.types import ProbeResult, ProbeStatus, RunSummary


class RunAlertDedupCliTests(unittest.TestCase):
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
                )
            ],
        )

    def _seed_prior_alert(
        self,
        out_dir: Path,
        *,
        failed_probe_name: str = "routing.smoke",
        generated_at: str,
    ) -> dict[str, str]:
        summary = self._summary(failed_probe_name)
        alert = {
            "kind": "immediate_alert",
            "severity": "severe",
            "generated_at": generated_at,
            "suite": summary.suite,
            "source_run": {
                "started_at": summary.started_at,
                "finished_at": summary.finished_at,
            },
            "what_changed": f"Probe `{failed_probe_name}` regressed to fail state.",
            "user_visible_impact": "Critical user-visible misroute.",
            "confidence": 0.99,
            "repro_steps": [
                "Run: python3 -m arw.run --suite smoke --out-dir artifacts/arw",
                f"Inspect failed probe: {failed_probe_name}",
                "Review probe evidence payload for mismatch details",
            ],
            "best_next_action": "Revert routing guard to last known-good config.",
            "failed_probes": [
                {
                    "name": failed_probe_name,
                    "impact": "Critical user-visible misroute.",
                    "confidence": 0.99,
                    "suggested_remediation": "Revert routing guard to last known-good config.",
                    "evidence": {"expected": "X", "actual": "Y"},
                }
            ],
        }
        alert["dedup"] = compute_alert_dedup(alert)
        path = out_dir / "arw-alert-seed.json"
        path.write_text(json.dumps(alert, indent=2) + "\n", encoding="utf-8")
        return {
            "fingerprint": alert["dedup"]["fingerprint"],
            "path": str(path),
        }

    def test_duplicate_within_cooldown_persists_only_suppressed_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                out_dir = Path(tmp) / "artifacts" / "arw"
                out_dir.mkdir(parents=True, exist_ok=True)
                recent = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(timespec="seconds")
                self._seed_prior_alert(out_dir, generated_at=recent)

                with patch(
                    "arw.run.run_suite",
                    return_value=self._summary(),
                ), patch(
                    "sys.argv",
                    [
                        "arw.run",
                        "--suite",
                        "smoke",
                        "--out-dir",
                        "artifacts/arw",
                        "--immediate-alert",
                    ],
                ):
                    exit_code = main()

                self.assertEqual(exit_code, 0)
                self.assertEqual(len(list(out_dir.glob("arw-dedup-suppressed-*.json"))), 1)
                self.assertEqual(len(list(out_dir.glob("arw-alert-*.json"))), 1)
                self.assertEqual(len(list(out_dir.glob("arw-alert-*.md"))), 0)
            finally:
                os.chdir(cwd)

    def test_changed_fingerprint_within_cooldown_still_persists_alert_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                out_dir = Path(tmp) / "artifacts" / "arw"
                out_dir.mkdir(parents=True, exist_ok=True)
                recent = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat(timespec="seconds")
                self._seed_prior_alert(out_dir, failed_probe_name="routing.smoke", generated_at=recent)

                with patch(
                    "arw.run.run_suite",
                    return_value=self._summary("think_state.consistency"),
                ), patch(
                    "sys.argv",
                    [
                        "arw.run",
                        "--suite",
                        "smoke",
                        "--out-dir",
                        "artifacts/arw",
                        "--immediate-alert",
                    ],
                ):
                    exit_code = main()

                self.assertEqual(exit_code, 0)
                self.assertEqual(len(list(out_dir.glob("arw-dedup-suppressed-*.json"))), 0)
                self.assertEqual(len(list(out_dir.glob("arw-alert-*.json"))), 2)
                self.assertEqual(len(list(out_dir.glob("arw-alert-*.md"))), 1)
            finally:
                os.chdir(cwd)

    def test_duplicate_outside_cooldown_still_persists_alert_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                out_dir = Path(tmp) / "artifacts" / "arw"
                out_dir.mkdir(parents=True, exist_ok=True)
                old = (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat(timespec="seconds")
                self._seed_prior_alert(out_dir, generated_at=old)

                with patch(
                    "arw.run.run_suite",
                    return_value=self._summary(),
                ), patch(
                    "sys.argv",
                    [
                        "arw.run",
                        "--suite",
                        "smoke",
                        "--out-dir",
                        "artifacts/arw",
                        "--immediate-alert",
                    ],
                ):
                    exit_code = main()

                self.assertEqual(exit_code, 0)
                self.assertEqual(len(list(out_dir.glob("arw-dedup-suppressed-*.json"))), 0)
                self.assertEqual(len(list(out_dir.glob("arw-alert-*.json"))), 2)
                self.assertEqual(len(list(out_dir.glob("arw-alert-*.md"))), 1)
            finally:
                os.chdir(cwd)

    def test_render_validation_preamble_prints_single_operator_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                validation_path = Path(tmp) / "artifacts" / "arw" / "validation-20260312T181500Z.json"
                validation_path.parent.mkdir(parents=True, exist_ok=True)
                validation_path.write_text(
                    json.dumps(
                        {
                            "status_line": "gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none",
                            "artifact": {
                                "json_path": "/tmp/arw-digest-20260312T181500Z.json",
                                "markdown_path": "/tmp/arw-digest-20260312T181500Z.md",
                            },
                        },
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

                with patch(
                    "sys.argv",
                    [
                        "arw.run",
                        "--render-validation-preamble",
                        "--validation-json-path",
                        str(validation_path),
                    ],
                ), patch("sys.stdout.write") as mock_write:
                    exit_code = main()

                self.assertEqual(exit_code, 0)
                written = "".join(call.args[0] for call in mock_write.call_args_list)
                self.assertIn(
                    "ARW scorecard: gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none | artifacts=arw-digest-20260312T181500Z.json,arw-digest-20260312T181500Z.md",
                    written,
                )
            finally:
                os.chdir(cwd)

    def test_render_validation_preamble_fails_closed_for_missing_status_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                validation_path = Path(tmp) / "artifacts" / "arw" / "validation-20260312T181500Z.json"
                validation_path.parent.mkdir(parents=True, exist_ok=True)
                validation_path.write_text(
                    json.dumps({"artifact": {"json_path": "/tmp/arw-digest.json"}}, indent=2) + "\n",
                    encoding="utf-8",
                )

                with patch(
                    "sys.argv",
                    [
                        "arw.run",
                        "--render-validation-preamble",
                        "--validation-json-path",
                        str(validation_path),
                    ],
                ):
                    exit_code = main()

                self.assertEqual(exit_code, 2)
            finally:
                os.chdir(cwd)

    def test_make_verify_scorecard_preamble_chains_validation_and_rendering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            out_dir = Path(tmp) / "artifacts" / "arw"
            out_dir.mkdir(parents=True, exist_ok=True)
            seeded_run = out_dir / "arw-smoke-seed.json"
            seeded_run.write_text(
                json.dumps(
                    {
                        "suite": "smoke",
                        "started_at": "2026-03-12T17:59:55+00:00",
                        "finished_at": "2026-03-12T18:00:00+00:00",
                        "counts": {"pass": 1, "degraded": 0, "fail": 0},
                        "results": [
                            {
                                "name": "routing.smoke",
                                "status": "pass",
                                "confidence": 0.99,
                                "impact": "Routing behaves normally.",
                                "suggested_remediation": "None",
                                "evidence": {"expected": "ok", "actual": "ok"},
                            }
                        ],
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("artifacts=arw-digest-", result.stdout)
            self.assertIn("failed_checks=none", result.stdout)
            self.assertEqual(len(list(out_dir.glob("validation-*.json"))), 1)
            self.assertEqual(len(list(out_dir.glob("arw-digest-*.json"))), 1)
            self.assertEqual(len(list(out_dir.glob("arw-digest-*.md"))), 1)

    def test_make_verify_scorecard_preamble_freshness_fresh_renders_fresh_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-freshness-fresh"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "freshness-fresh"
            self.assertEqual(len(list(scenario_out_dir.glob("validation-*.json"))), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.json"))), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)

    def test_make_verify_scorecard_preamble_freshness_stale_renders_stale_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-freshness-stale"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("freshness=stale", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "freshness-stale"
            self.assertEqual(len(list(scenario_out_dir.glob("validation-*.json"))), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.json"))), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)

    def test_make_verify_scorecard_preamble_freshness_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-freshness-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "freshness-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_markdown", "gate": "freshness", "missing_fields": ["## Digest freshness gate"], "reason": "missing_heading"}])
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing freshness heading", digest_markdown)
            self.assertNotIn("## Digest freshness gate", digest_markdown)
            self.assertIn("- latest_run_age/max_age/source_count:", digest_markdown)

    def test_make_verify_scorecard_preamble_freshness_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-freshness-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "freshness-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_markdown", "gate": "freshness", "missing_fields": ["- latest_run_age/max_age/source_count:"], "reason": "missing_rationale"}])
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Digest freshness gate", digest_markdown)
            self.assertIn("- malformed freshness rationale:", digest_markdown)
            self.assertNotIn("- latest_run_age/max_age/source_count:", digest_markdown)

    def test_make_verify_scorecard_preamble_unstable_probe_renders_unstable_probe_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-unstable-probe"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("unstable_probes=1", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "unstable-probe"
            self.assertEqual(len(list(scenario_out_dir.glob("validation-*.json"))), 1)
            digest_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            digest = json.loads(digest_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest["operator_summary"]["unstable_probe_count"], 1)
            self.assertEqual(len(digest["unstable_probes"]), 1)
            self.assertEqual(digest["unstable_probes"][0]["probe_name"], "routing_smoke")

    def test_make_verify_scorecard_preamble_probe_trend_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-trend-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=1", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-trend-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=severe; freshness=fresh; validation=failed; unstable_probes=1; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_markdown", "gate": "probe_trends", "missing_fields": ["## Probe stability trend gate"], "reason": "missing_heading"}])
            digest = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest["operator_summary"]["unstable_probe_count"], 1)
            self.assertEqual(len(digest["unstable_probes"]), 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe trend heading", digest_markdown)
            self.assertNotIn("## Probe stability trend gate", digest_markdown)
            self.assertIn("- unstable probes:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_trend_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-trend-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=1", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-trend-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=severe; freshness=fresh; validation=failed; unstable_probes=1; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_markdown", "gate": "probe_trends", "missing_fields": ["- unstable probes:"], "reason": "missing_rationale"}])
            digest = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest["operator_summary"]["unstable_probe_count"], 1)
            self.assertEqual(len(digest["unstable_probes"]), 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe stability trend gate", digest_markdown)
            self.assertIn("- malformed probe trend rationale:", digest_markdown)
            self.assertNotIn("- unstable probes:", digest_markdown)

    def test_make_verify_scorecard_preamble_warning_degraded_renders_warning_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-warning-degraded"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=warning", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "warning-degraded"
            self.assertEqual(len(list(scenario_out_dir.glob("validation-*.json"))), 1)
            digest_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            digest = json.loads(digest_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest["severity"], "warning")
            self.assertEqual(digest["operator_summary"]["severity"], "warning")
            self.assertEqual(digest["totals"]["degraded"], 1)
            self.assertEqual(digest["totals"]["fail"], 0)

    def test_make_verify_scorecard_preamble_no_source_renders_fail_closed_freshness_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-no-source"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=warning", result.stdout)
            self.assertIn("freshness=stale", result.stdout)
            self.assertIn("validation=passed", result.stdout)
            self.assertIn("failed_checks=none", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "no-source"
            self.assertEqual(len(list(scenario_out_dir.glob("validation-*.json"))), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            digest = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest["run_count"], 0)
            self.assertEqual(digest["freshness"]["reason"], "no_source_artifacts")
            self.assertFalse(digest["freshness"]["fresh"])
            self.assertEqual(digest["freshness"]["source_count"], 0)
            self.assertEqual(digest["operator_summary"]["freshness_state"], "stale")
            self.assertEqual(digest["severity"], "warning")

    def test_make_verify_scorecard_preamble_severe_failure_renders_severe_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-severe-failure"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("validation=passed", result.stdout)
            self.assertIn("failed_checks=none", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "severe-failure"
            self.assertEqual(len(list(scenario_out_dir.glob("validation-*.json"))), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            digest = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest["severity"], "severe")
            self.assertEqual(digest["operator_summary"]["severity"], "severe")
            self.assertEqual(digest["operator_summary"]["freshness_state"], "fresh")
            self.assertEqual(digest["totals"]["fail"], 1)
            self.assertEqual(digest["totals"]["degraded"], 0)

    def test_make_verify_scorecard_preamble_validation_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-validation-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=recipient_verified", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "validation-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["recipient_verified"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=recipient_verified")

    def test_make_verify_scorecard_preamble_send_evidence_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-send-evidence-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=send_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "send-evidence-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["send_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present")

    def test_make_verify_scorecard_preamble_channel_confirmation_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-channel-confirmation-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=channel_confirmation_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "channel-confirmation-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["channel_confirmation_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=channel_confirmation_present")

    def test_make_verify_scorecard_preamble_artifact_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-artifact-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=artifact_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "artifact-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 0)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["artifact_present"])
            self.assertFalse(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=artifact_present")

    def test_make_verify_scorecard_preamble_validation_evidence_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-validation-evidence-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "validation-evidence-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_markdown", "gate": "operator_summary", "missing_fields": ["- status:"], "reason": "missing_rationale"}])
            self.assertIn("- malformed status:", digest_md_paths[0].read_text(encoding="utf-8"))

    def test_make_verify_scorecard_preamble_operator_summary_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-operator-summary-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "operator-summary-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_markdown", "gate": "operator_summary", "missing_fields": ["## Operator summary"], "reason": "missing_heading"}])
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing operator summary heading", digest_markdown)
            self.assertNotIn("## Operator summary", digest_markdown)
            self.assertIn("- status:", digest_markdown)

    def test_make_verify_scorecard_preamble_operator_summary_json_missing_fields_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-operator-summary-json-missing-fields-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "operator-summary-json-missing-fields-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_json", "gate": "operator_summary", "missing_fields": ["failed_validation_checks"], "reason": "missing_fields"}])
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertNotIn("failed_validation_checks", digest_payload["operator_summary"])
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Operator summary", digest_markdown)
            self.assertIn("- status:", digest_markdown)

    def test_make_verify_scorecard_preamble_operator_summary_json_missing_block_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-operator-summary-json-missing-block-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "operator-summary-json-missing-block-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "digest_json", "gate": "operator_summary", "missing_fields": ["operator_summary"], "reason": "missing_block"}])
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertNotIn("operator_summary", digest_payload)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Operator summary", digest_markdown)
            self.assertIn("- status:", digest_markdown)

    def test_make_verify_scorecard_preamble_alert_dedup_evidence_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-alert-dedup-evidence-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "alert-dedup-evidence-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            alert_json_paths = list(scenario_out_dir.glob("arw-alert-*.json"))
            self.assertEqual(len(alert_json_paths), 1)
            alert_md_paths = list(scenario_out_dir.glob("arw-alert-*.md"))
            self.assertEqual(len(alert_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertTrue(validation["artifact"]["alert_json_path"].endswith(alert_json_paths[0].name))
            self.assertTrue(validation["artifact"]["alert_markdown_path"].endswith(alert_md_paths[0].name))
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "alert_markdown", "gate": "dedup", "missing_fields": ["- fingerprint/cooldown/last_alert_at/reason:"], "reason": "missing_rationale"}])
            self.assertIn("- malformed dedup rationale:", alert_md_paths[0].read_text(encoding="utf-8"))

    def test_make_verify_scorecard_preamble_alert_dedup_json_missing_fields_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-alert-dedup-json-missing-fields-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "alert-dedup-json-missing-fields-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            alert_json_paths = list(scenario_out_dir.glob("arw-alert-*.json"))
            self.assertEqual(len(alert_json_paths), 1)
            alert_md_paths = list(scenario_out_dir.glob("arw-alert-*.md"))
            self.assertEqual(len(alert_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertTrue(validation["artifact"]["alert_json_path"].endswith(alert_json_paths[0].name))
            self.assertTrue(validation["artifact"]["alert_markdown_path"].endswith(alert_md_paths[0].name))
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "alert_json", "gate": "dedup", "missing_fields": ["reason"], "reason": "missing_fields"}])
            alert_payload = json.loads(alert_json_paths[0].read_text(encoding="utf-8"))
            self.assertNotIn("reason", alert_payload["dedup"])
            self.assertIn("## Deduplication gate", alert_md_paths[0].read_text(encoding="utf-8"))

    def test_make_verify_scorecard_preamble_alert_dedup_json_unreadable_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-alert-dedup-json-unreadable-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "alert-dedup-json-unreadable-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            alert_json_paths = list(scenario_out_dir.glob("arw-alert-*.json"))
            self.assertEqual(len(alert_json_paths), 1)
            alert_md_paths = list(scenario_out_dir.glob("arw-alert-*.md"))
            self.assertEqual(len(alert_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertTrue(validation["artifact"]["alert_json_path"].endswith(alert_json_paths[0].name))
            self.assertTrue(validation["artifact"]["alert_markdown_path"].endswith(alert_md_paths[0].name))
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "alert_json", "gate": "dedup", "missing_fields": ["fingerprint", "duplicate", "cooldown_seconds", "last_alert_at", "suppressed", "reason"], "reason": "missing_block"}])
            self.assertEqual(alert_json_paths[0].read_text(encoding="utf-8"), "{not valid json\n")
            self.assertIn("## Deduplication gate", alert_md_paths[0].read_text(encoding="utf-8"))


    def test_make_verify_scorecard_preamble_alert_dedup_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-alert-dedup-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "alert-dedup-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            self.assertEqual(len(list(scenario_out_dir.glob("arw-digest-*.md"))), 1)
            alert_json_paths = list(scenario_out_dir.glob("arw-alert-*.json"))
            self.assertEqual(len(alert_json_paths), 1)
            alert_md_paths = list(scenario_out_dir.glob("arw-alert-*.md"))
            self.assertEqual(len(alert_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertTrue(validation["artifact"]["alert_json_path"].endswith(alert_json_paths[0].name))
            self.assertTrue(validation["artifact"]["alert_markdown_path"].endswith(alert_md_paths[0].name))
            self.assertEqual(validation["status_line"], "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=validation_evidence_present")
            self.assertEqual(validation["evidence"]["missing_evidence"], [{"artifact": "alert_markdown", "gate": "dedup", "missing_fields": ["## Deduplication gate"], "reason": "missing_heading"}])
            alert_markdown = alert_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing dedup heading", alert_markdown)
            self.assertNotIn("## Deduplication gate", alert_markdown)
            self.assertIn("- fingerprint/cooldown/last_alert_at/reason:", alert_markdown)

    def test_make_verify_scorecard_preamble_suppressed_alert_present_renders_counted_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-suppressed-alert-present"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=passed", result.stdout)
            self.assertIn("validation=passed", result.stdout)
            self.assertIn("failed_checks=none", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            self.assertIn("suppressed_severe_alerts=3", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "suppressed-alert-present"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            suppressed_paths = list(scenario_out_dir.glob("arw-dedup-suppressed-*.json"))
            self.assertEqual(len(suppressed_paths), 3)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertTrue(validation["passed"])
            self.assertEqual(validation["failed_checks"], [])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertTrue(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["status_line"],
                "gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; suppressed_severe_alerts=3; failed_checks=none",
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["suppressed_alerts"]["count"], 3)
            self.assertEqual(digest_payload["suppressed_alerts"]["latest_suppressed_at"], "2026-03-12T18:25:00+00:00")
            self.assertEqual(digest_payload["suppressed_alerts"]["active_fingerprints"], ["fingerprint-alpha", "fingerprint-beta"])
            self.assertEqual(len(digest_payload["suppressed_alerts"]["suppressed_alerts"]), 3)
            self.assertEqual(digest_payload["operator_summary"]["suppressed_severe_alert_count"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Suppressed severe alert visibility", digest_markdown)
            self.assertIn("- count/latest_suppressed_at/active_fingerprints: 3/2026-03-12T18:25:00+00:00/2", digest_markdown)
            self.assertIn("fingerprint=fingerprint-alpha; reason=within_cooldown_duplicate", digest_markdown)
            self.assertIn("fingerprint=fingerprint-beta; reason=within_cooldown_duplicate", digest_markdown)

    def test_make_verify_scorecard_preamble_suppressed_alert_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-suppressed-alert-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            self.assertIn("suppressed_severe_alerts=1", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "suppressed-alert-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            suppressed_paths = list(scenario_out_dir.glob("arw-dedup-suppressed-*.json"))
            self.assertEqual(len(suppressed_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["status_line"],
                "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; suppressed_severe_alerts=1; failed_checks=validation_evidence_present",
            )
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "suppressed_alerts", "missing_fields": ["## Suppressed severe alert visibility"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["suppressed_alerts"]["count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["suppressed_severe_alert_count"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing suppressed alert visibility heading", digest_markdown)
            self.assertNotIn("## Suppressed severe alert visibility", digest_markdown)
            self.assertIn("- count/latest_suppressed_at/active_fingerprints:", digest_markdown)

    def test_make_verify_scorecard_preamble_suppressed_alert_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-suppressed-alert-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            self.assertIn("suppressed_severe_alerts=1", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "suppressed-alert-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            suppressed_paths = list(scenario_out_dir.glob("arw-dedup-suppressed-*.json"))
            self.assertEqual(len(suppressed_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertTrue(validation["checks"]["artifact_present"])
            self.assertTrue(validation["checks"]["recipient_verified"])
            self.assertTrue(validation["checks"]["send_evidence_present"])
            self.assertTrue(validation["checks"]["channel_confirmation_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["status_line"],
                "gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; suppressed_severe_alerts=1; failed_checks=validation_evidence_present",
            )
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "suppressed_alerts", "missing_fields": ["- count/latest_suppressed_at/active_fingerprints:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["suppressed_alerts"]["count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["suppressed_severe_alert_count"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Suppressed severe alert visibility", digest_markdown)
            self.assertNotIn("- count/latest_suppressed_at/active_fingerprints:", digest_markdown)
            self.assertIn("- malformed suppressed alert rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_runtime_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-runtime-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-runtime-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_runtime_drift", "missing_fields": ["## Probe runtime drift gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_runtime_drift"]["slow_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["slow_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["slowest_probe_ms"], 1800)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe runtime heading", digest_markdown)
            self.assertNotIn("## Probe runtime drift gate", digest_markdown)
            self.assertIn("- slow_probe_count/slow_probes/latest_slow_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_runtime_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-runtime-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            self.assertIn("unstable_probes=0", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-runtime-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_runtime_drift", "missing_fields": ["- slow_probe_count/slow_probes/latest_slow_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_runtime_drift"]["slow_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["slow_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["slowest_probe_ms"], 1800)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe runtime drift gate", digest_markdown)
            self.assertNotIn("- slow_probe_count/slow_probes/latest_slow_at:", digest_markdown)
            self.assertIn("- malformed probe runtime rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_recovery_loop_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-recovery-loop-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=warning", result.stdout)
            self.assertIn("freshness=stale", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "recovery-loop-heading-missing-failed"
            validation_paths = [path for path in scenario_out_dir.glob("validation-*.json") if path.name.startswith("validation-20")]
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "recovery_loop_drift", "missing_fields": ["## Recovery loop drift gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["recovery_loop_drift"]["recovery_event_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["recovery_loop_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["looped_check_count"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing recovery loop heading", digest_markdown)
            self.assertNotIn("## Recovery loop drift gate", digest_markdown)
            self.assertIn("- recovery_event_count/looped_failed_checks/latest_recovery_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_recovery_loop_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-recovery-loop-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=warning", result.stdout)
            self.assertIn("freshness=stale", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "recovery-loop-rationale-missing-failed"
            validation_paths = [path for path in scenario_out_dir.glob("validation-*.json") if path.name.startswith("validation-20")]
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "recovery_loop_drift", "missing_fields": ["- recovery_event_count/looped_failed_checks/latest_recovery_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["recovery_loop_drift"]["recovery_event_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["recovery_loop_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["looped_check_count"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Recovery loop drift gate", digest_markdown)
            self.assertNotIn("- recovery_event_count/looped_failed_checks/latest_recovery_at:", digest_markdown)
            self.assertIn("- malformed recovery loop rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_delivery_latency_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-delivery-latency-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=warning", result.stdout)
            self.assertIn("freshness=stale", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "delivery-latency-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "delivery_latency_drift", "missing_fields": ["## Delivery latency drift gate"], "reason": "missing_heading"}],
            )
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing delivery latency heading", digest_markdown)
            self.assertNotIn("## Delivery latency drift gate", digest_markdown)
            self.assertIn("- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:", digest_markdown)

    def test_make_verify_scorecard_preamble_delivery_latency_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-delivery-latency-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=warning", result.stdout)
            self.assertIn("freshness=stale", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "delivery-latency-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "delivery_latency_drift", "missing_fields": ["- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:"], "reason": "missing_rationale"}],
            )
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Delivery latency drift gate", digest_markdown)
            self.assertNotIn("- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:", digest_markdown)
            self.assertIn("- malformed delivery latency rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_flap_streak_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-flap-streak-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-flap-streak-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_flap_streak", "missing_fields": ["## Probe flap streak gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_flap_streak"]["flapping_probe_count"], 1)
            self.assertEqual(digest_payload["probe_flap_streak"]["longest_flap_streak"], 1)
            self.assertEqual(digest_payload["operator_summary"]["flapping_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["longest_flap_streak"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe flap streak heading", digest_markdown)
            self.assertNotIn("## Probe flap streak gate", digest_markdown)
            self.assertIn("- flapping_probe_count/longest_flap_streak/latest_flap_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_flap_streak_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-flap-streak-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-flap-streak-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_flap_streak", "missing_fields": ["- flapping_probe_count/longest_flap_streak/latest_flap_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_flap_streak"]["flapping_probe_count"], 1)
            self.assertEqual(digest_payload["probe_flap_streak"]["longest_flap_streak"], 1)
            self.assertEqual(digest_payload["operator_summary"]["flapping_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["longest_flap_streak"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe flap streak gate", digest_markdown)
            self.assertNotIn("- flapping_probe_count/longest_flap_streak/latest_flap_at:", digest_markdown)
            self.assertIn("- malformed probe flap streak rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_remediation_staleness_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-remediation-staleness-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-remediation-staleness-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_remediation_staleness", "missing_fields": ["## Probe remediation staleness gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_remediation_staleness"]["stale_probe_count"], 1)
            self.assertEqual(digest_payload["probe_remediation_staleness"]["longest_stale_run_span"], 3)
            self.assertEqual(digest_payload["operator_summary"]["stale_remediation_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["longest_stale_run_span"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe remediation staleness heading", digest_markdown)
            self.assertNotIn("## Probe remediation staleness gate", digest_markdown)
            self.assertIn("- stale_probe_count/longest_stale_run_span/latest_stale_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_remediation_staleness_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-remediation-staleness-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=severe", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-remediation-staleness-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_remediation_staleness", "missing_fields": ["- stale_probe_count/longest_stale_run_span/latest_stale_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_remediation_staleness"]["stale_probe_count"], 1)
            self.assertEqual(digest_payload["probe_remediation_staleness"]["longest_stale_run_span"], 3)
            self.assertEqual(digest_payload["operator_summary"]["stale_remediation_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["longest_stale_run_span"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe remediation staleness gate", digest_markdown)
            self.assertNotIn("- stale_probe_count/longest_stale_run_span/latest_stale_at:", digest_markdown)
            self.assertIn("- malformed probe remediation staleness rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_age_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-age-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-age-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_age_drift", "missing_fields": ["## Probe evidence age drift gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_age_drift"]["stale_evidence_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_age_drift"]["oldest_probe_evidence_seconds"], 26100)
            self.assertEqual(digest_payload["operator_summary"]["stale_probe_evidence_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["oldest_probe_evidence_seconds"], 26100)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence age heading", digest_markdown)
            self.assertNotIn("## Probe evidence age drift gate", digest_markdown)
            self.assertIn("- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_age_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-age-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-age-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_age_drift", "missing_fields": ["- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_age_drift"]["stale_evidence_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_age_drift"]["oldest_probe_evidence_seconds"], 26100)
            self.assertEqual(digest_payload["operator_summary"]["stale_probe_evidence_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["oldest_probe_evidence_seconds"], 26100)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence age drift gate", digest_markdown)
            self.assertNotIn("- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:", digest_markdown)
            self.assertIn("- malformed probe evidence age rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_freshness_alignment_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-freshness-alignment-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-freshness-alignment-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_freshness_alignment", "missing_fields": ["## Probe evidence freshness alignment gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_freshness_alignment"]["misaligned_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_freshness_alignment"]["misaligned_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_freshness_alignment"]["largest_alignment_gap_seconds"], 5400)
            self.assertEqual(digest_payload["operator_summary"]["misaligned_probe_evidence_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_alignment_gap_seconds"], 5400)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence freshness alignment heading", digest_markdown)
            self.assertNotIn("## Probe evidence freshness alignment gate", digest_markdown)
            self.assertIn("- misaligned_probe_count/misaligned_probes/latest_misaligned_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_freshness_alignment_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-freshness-alignment-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-freshness-alignment-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_freshness_alignment", "missing_fields": ["- misaligned_probe_count/misaligned_probes/latest_misaligned_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_freshness_alignment"]["misaligned_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_freshness_alignment"]["misaligned_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_freshness_alignment"]["largest_alignment_gap_seconds"], 5400)
            self.assertEqual(digest_payload["operator_summary"]["misaligned_probe_evidence_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_alignment_gap_seconds"], 5400)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence freshness alignment gate", digest_markdown)
            self.assertNotIn("- misaligned_probe_count/misaligned_probes/latest_misaligned_at:", digest_markdown)
            self.assertIn("- malformed probe evidence freshness alignment rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_coverage", "missing_fields": ["## Probe evidence timestamp coverage gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_coverage"]["missing_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_coverage"]["missing_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["operator_summary"]["missing_timestamp_probe_count"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp coverage gate", digest_markdown)
            self.assertIn("- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_coverage", "missing_fields": ["- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_coverage"]["missing_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_coverage"]["missing_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["operator_summary"]["missing_timestamp_probe_count"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp coverage gate", digest_markdown)
            self.assertNotIn("- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_freshness_regression_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-freshness-regression-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-freshness-regression-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_freshness_regression", "missing_fields": ["## Probe evidence freshness regression gate"], "reason": "missing_heading"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_freshness_regression"]["regressing_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_freshness_regression"]["regressing_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["operator_summary"]["regressing_probe_evidence_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_evidence_regression_delta_seconds"], 600)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence freshness regression heading", digest_markdown)
            self.assertNotIn("## Probe evidence freshness regression gate", digest_markdown)
            self.assertIn("- regressing_probe_count/regressing_probes/latest_regression_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_freshness_regression_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-freshness-regression-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-freshness-regression-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertEqual(
                validation["evidence"]["missing_evidence"],
                [{"artifact": "digest_markdown", "gate": "probe_evidence_freshness_regression", "missing_fields": ["- regressing_probe_count/regressing_probes/latest_regression_at:"], "reason": "missing_rationale"}],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_freshness_regression"]["regressing_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_freshness_regression"]["regressing_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["operator_summary"]["regressing_probe_evidence_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_evidence_regression_delta_seconds"], 600)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence freshness regression gate", digest_markdown)
            self.assertNotIn("- regressing_probe_count/regressing_probes/latest_regression_at:", digest_markdown)
            self.assertIn("- malformed probe evidence freshness regression rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_regression_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-regression-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("regressing_probe_timestamps=1", result.stdout)
            self.assertIn("largest_missing_timestamp_streak=1", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-regression-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_regression", "missing_fields": ["## Probe evidence timestamp regression gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_regression"]["regressing_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_regression"]["regressing_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_regression"]["largest_missing_run_streak"], 1)
            self.assertEqual(digest_payload["operator_summary"]["regressing_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_missing_run_streak"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp regression heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp regression gate", digest_markdown)
            self.assertIn("- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_regression_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-regression-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("regressing_probe_timestamps=1", result.stdout)
            self.assertIn("largest_missing_timestamp_streak=1", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-regression-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_regression", "missing_fields": ["- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_regression"]["regressing_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_regression"]["regressing_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_regression"]["largest_missing_run_streak"], 1)
            self.assertEqual(digest_payload["operator_summary"]["regressing_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_missing_run_streak"], 1)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp regression gate", digest_markdown)
            self.assertNotIn("- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp regression rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_churn_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-churn-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("churning_probe_timestamps=1", result.stdout)
            self.assertIn("largest_timestamp_delta_s=7200", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-churn-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_churn", "missing_fields": ["## Probe evidence timestamp churn gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_churn"]["churning_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_churn"]["churning_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_churn"]["largest_timestamp_delta_seconds"], 7200)
            self.assertEqual(digest_payload["operator_summary"]["churning_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_delta_seconds"], 7200)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp churn heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp churn gate", digest_markdown)
            self.assertIn("- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_churn_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-churn-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("churning_probe_timestamps=1", result.stdout)
            self.assertIn("largest_timestamp_delta_s=7200", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-churn-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_churn", "missing_fields": ["- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_churn"]["churning_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_churn"]["churning_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_churn"]["largest_timestamp_delta_seconds"], 7200)
            self.assertEqual(digest_payload["operator_summary"]["churning_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_delta_seconds"], 7200)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp churn gate", digest_markdown)
            self.assertNotIn("- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp churn rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_backslide_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-backslide-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("backsliding_probe_timestamps=1", result.stdout)
            self.assertIn("largest_timestamp_backslide_s=180", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-backslide-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_backslide", "missing_fields": ["## Probe evidence timestamp backslide gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_backslide"]["backsliding_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_backslide"]["backsliding_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_backslide"]["largest_timestamp_backslide_seconds"], 180)
            self.assertEqual(digest_payload["operator_summary"]["backsliding_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_backslide_seconds"], 180)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp backslide heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp backslide gate", digest_markdown)
            self.assertIn("- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_backslide_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-backslide-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("backsliding_probe_timestamps=1", result.stdout)
            self.assertIn("largest_timestamp_backslide_s=180", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-backslide-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_backslide", "missing_fields": ["- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_backslide"]["backsliding_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_backslide"]["backsliding_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_backslide"]["largest_timestamp_backslide_seconds"], 180)
            self.assertEqual(digest_payload["operator_summary"]["backsliding_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_backslide_seconds"], 180)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp backslide gate", digest_markdown)
            self.assertNotIn("- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp backslide rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_freeze_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-freeze-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("frozen_probe_timestamps=1", result.stdout)
            self.assertIn("largest_timestamp_freeze_streak=3", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-freeze-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_freeze", "missing_fields": ["## Probe evidence timestamp freeze gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_freeze"]["frozen_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_freeze"]["frozen_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_freeze"]["largest_timestamp_freeze_streak"], 3)
            self.assertEqual(digest_payload["operator_summary"]["frozen_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_freeze_streak"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp freeze heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp freeze gate", digest_markdown)
            self.assertIn("- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_freeze_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-freeze-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("frozen_probe_timestamps=1", result.stdout)
            self.assertIn("largest_timestamp_freeze_streak=3", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-freeze-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_freeze", "missing_fields": ["- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_freeze"]["frozen_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_freeze"]["frozen_timestamp_probes"], ["queue_smoke"])
            self.assertEqual(digest_payload["probe_evidence_timestamp_freeze"]["largest_timestamp_freeze_streak"], 3)
            self.assertEqual(digest_payload["operator_summary"]["frozen_timestamp_probe_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_freeze_streak"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp freeze gate", digest_markdown)
            self.assertNotIn("- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp freeze rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_jump_concentration_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("dominant_timestamp_jump_probe=queue_smoke", result.stdout)
            self.assertIn("dominant_timestamp_jump_ratio=0.750", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-jump-concentration-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_jump_concentration", "missing_fields": ["## Probe evidence timestamp jump concentration gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_jump_concentration"]["dominant_probe_name"], "queue_smoke")
            self.assertEqual(digest_payload["probe_evidence_timestamp_jump_concentration"]["dominant_probe_jump_count"], 3)
            self.assertEqual(digest_payload["probe_evidence_timestamp_jump_concentration"]["dominant_probe_jump_ratio"], 0.75)
            self.assertEqual(digest_payload["operator_summary"]["dominant_timestamp_jump_probe"], "queue_smoke")
            self.assertEqual(digest_payload["operator_summary"]["dominant_timestamp_jump_ratio"], 0.75)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp jump concentration heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp jump concentration gate", digest_markdown)
            self.assertIn("- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_jump_concentration_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("dominant_timestamp_jump_probe=queue_smoke", result.stdout)
            self.assertIn("dominant_timestamp_jump_ratio=0.750", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-jump-concentration-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_jump_concentration", "missing_fields": ["- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_jump_concentration"]["dominant_probe_name"], "queue_smoke")
            self.assertEqual(digest_payload["probe_evidence_timestamp_jump_concentration"]["dominant_probe_jump_count"], 3)
            self.assertEqual(digest_payload["probe_evidence_timestamp_jump_concentration"]["dominant_probe_jump_ratio"], 0.75)
            self.assertEqual(digest_payload["operator_summary"]["dominant_timestamp_jump_probe"], "queue_smoke")
            self.assertEqual(digest_payload["operator_summary"]["dominant_timestamp_jump_ratio"], 0.75)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp jump concentration gate", digest_markdown)
            self.assertNotIn("- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp jump concentration rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("largest_timestamp_cohort=3", result.stdout)
            self.assertIn("timestamp_cohort_at=2026-04-08T12:35:00+00:00", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort", "missing_fields": ["## Probe evidence timestamp cohort gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["largest_timestamp_cohort_size"], 3)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["largest_timestamp_cohort_at"], "2026-04-08T12:35:00+00:00")
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["largest_timestamp_cohort_run_at"], "2026-04-08T13:00:00+00:00")
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["cohort_probe_names"], ["queue_smoke", "recall_smoke", "routing_smoke"])
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_cohort"], 3)
            self.assertEqual(digest_payload["operator_summary"]["timestamp_cohort_at"], "2026-04-08T12:35:00+00:00")
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp cohort heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp cohort gate", digest_markdown)
            self.assertIn("- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("largest_timestamp_cohort=3", result.stdout)
            self.assertIn("timestamp_cohort_at=2026-04-08T12:35:00+00:00", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort", "missing_fields": ["- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["largest_timestamp_cohort_size"], 3)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["largest_timestamp_cohort_at"], "2026-04-08T12:35:00+00:00")
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["largest_timestamp_cohort_run_at"], "2026-04-08T13:00:00+00:00")
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort"]["cohort_probe_names"], ["queue_smoke", "recall_smoke", "routing_smoke"])
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_cohort"], 3)
            self.assertEqual(digest_payload["operator_summary"]["timestamp_cohort_at"], "2026-04-08T12:35:00+00:00")
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp cohort gate", digest_markdown)
            self.assertNotIn("- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp cohort rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_recurrence_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("recurring_timestamp_cohorts=1", result.stdout)
            self.assertIn("longest_timestamp_cohort_recurrence=3", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-recurrence-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort_recurrence", "missing_fields": ["## Probe evidence timestamp cohort recurrence gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_recurrence"]["recurring_cohort_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_recurrence"]["longest_cohort_recurrence"], 3)
            self.assertEqual(
                digest_payload["probe_evidence_timestamp_cohort_recurrence"]["dominant_recurring_cohort"],
                "2026-04-08T12:35:00+00:00|queue_smoke,recall_smoke,routing_smoke",
            )
            self.assertEqual(digest_payload["operator_summary"]["recurring_timestamp_cohort_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["longest_timestamp_cohort_recurrence"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp cohort recurrence heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp cohort recurrence gate", digest_markdown)
            self.assertIn("- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_recurrence_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("recurring_timestamp_cohorts=1", result.stdout)
            self.assertIn("longest_timestamp_cohort_recurrence=3", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort_recurrence", "missing_fields": ["- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_recurrence"]["recurring_cohort_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_recurrence"]["longest_cohort_recurrence"], 3)
            self.assertEqual(
                digest_payload["probe_evidence_timestamp_cohort_recurrence"]["dominant_recurring_cohort"],
                "2026-04-08T12:35:00+00:00|queue_smoke,recall_smoke,routing_smoke",
            )
            self.assertEqual(digest_payload["operator_summary"]["recurring_timestamp_cohort_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["longest_timestamp_cohort_recurrence"], 3)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp cohort recurrence gate", digest_markdown)
            self.assertNotIn("- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp cohort recurrence rationale:", digest_markdown)


    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_expansion_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("expanding_timestamp_cohorts=1", result.stdout)
            self.assertIn("largest_timestamp_cohort_expansion=2", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-expansion-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort_expansion", "missing_fields": ["## Probe evidence timestamp cohort expansion gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_expansion"]["expanding_cohort_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_expansion"]["largest_cohort_expansion"], 2)
            self.assertEqual(
                digest_payload["probe_evidence_timestamp_cohort_expansion"]["dominant_expanding_cohort"],
                "2026-04-09T12:35:00+00:00|memory_smoke,queue_smoke,recall_smoke,routing_smoke,search_smoke",
            )
            self.assertEqual(digest_payload["operator_summary"]["expanding_timestamp_cohort_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_cohort_expansion"], 2)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp cohort expansion heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp cohort expansion gate", digest_markdown)
            self.assertIn("- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_expansion_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("expanding_timestamp_cohorts=1", result.stdout)
            self.assertIn("largest_timestamp_cohort_expansion=2", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-expansion-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort_expansion", "missing_fields": ["- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_expansion"]["expanding_cohort_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_expansion"]["largest_cohort_expansion"], 2)
            self.assertEqual(
                digest_payload["probe_evidence_timestamp_cohort_expansion"]["dominant_expanding_cohort"],
                "2026-04-09T12:35:00+00:00|memory_smoke,queue_smoke,recall_smoke,routing_smoke,search_smoke",
            )
            self.assertEqual(digest_payload["operator_summary"]["expanding_timestamp_cohort_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_cohort_expansion"], 2)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp cohort expansion gate", digest_markdown)
            self.assertNotIn("- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp cohort expansion rationale:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_rotation_heading_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-heading-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("rotating_timestamp_cohorts=1", result.stdout)
            self.assertIn("largest_timestamp_cohort_rotation=2", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-rotation-heading-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort_rotation", "missing_fields": ["## Probe evidence timestamp cohort rotation gate"], "reason": "missing_heading"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_rotation"]["rotating_cohort_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_rotation"]["largest_rotation_probe_count"], 2)
            self.assertEqual(
                digest_payload["probe_evidence_timestamp_cohort_rotation"]["dominant_rotating_cohort"],
                "2026-04-09T15:00:00+00:00|queue_smoke,recall_smoke,search_smoke",
            )
            self.assertEqual(digest_payload["operator_summary"]["rotating_timestamp_cohort_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_cohort_rotation"], 2)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Missing probe evidence timestamp cohort rotation heading", digest_markdown)
            self.assertNotIn("## Probe evidence timestamp cohort rotation gate", digest_markdown)
            self.assertIn("- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:", digest_markdown)

    def test_make_verify_scorecard_preamble_probe_evidence_timestamp_cohort_rotation_rationale_missing_failed_renders_failed_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo_root = Path(__file__).resolve().parents[1]
            env = os.environ.copy()
            env["PYTHONPATH"] = str(repo_root)

            result = subprocess.run(
                ["make", "-f", str(repo_root / "Makefile"), "verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-rationale-missing-failed"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(result.returncode, 0, msg=result.stderr)
            self.assertIn("ARW scorecard:", result.stdout)
            self.assertIn("severity=healthy", result.stdout)
            self.assertIn("freshness=fresh", result.stdout)
            self.assertIn("gate=failed", result.stdout)
            self.assertIn("validation=failed", result.stdout)
            self.assertIn("rotating_timestamp_cohorts=1", result.stdout)
            self.assertIn("largest_timestamp_cohort_rotation=2", result.stdout)
            self.assertIn("failed_checks=validation_evidence_present", result.stdout)
            scenario_out_dir = Path(tmp) / "artifacts" / "arw" / "probe-evidence-timestamp-cohort-rotation-rationale-missing-failed"
            validation_paths = list(scenario_out_dir.glob("validation-*.json"))
            self.assertEqual(len(validation_paths), 1)
            digest_json_paths = list(scenario_out_dir.glob("arw-digest-*.json"))
            self.assertEqual(len(digest_json_paths), 1)
            digest_md_paths = list(scenario_out_dir.glob("arw-digest-*.md"))
            self.assertEqual(len(digest_md_paths), 1)
            validation = json.loads(validation_paths[0].read_text(encoding="utf-8"))
            self.assertFalse(validation["passed"])
            self.assertEqual(validation["failed_checks"], ["validation_evidence_present"])
            self.assertFalse(validation["checks"]["validation_evidence_present"])
            self.assertIn(
                {"artifact": "digest_markdown", "gate": "probe_evidence_timestamp_cohort_rotation", "missing_fields": ["- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:"], "reason": "missing_rationale"},
                validation["evidence"]["missing_evidence"],
            )
            digest_payload = json.loads(digest_json_paths[0].read_text(encoding="utf-8"))
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_rotation"]["rotating_cohort_count"], 1)
            self.assertEqual(digest_payload["probe_evidence_timestamp_cohort_rotation"]["largest_rotation_probe_count"], 2)
            self.assertEqual(
                digest_payload["probe_evidence_timestamp_cohort_rotation"]["dominant_rotating_cohort"],
                "2026-04-09T15:00:00+00:00|queue_smoke,recall_smoke,search_smoke",
            )
            self.assertEqual(digest_payload["operator_summary"]["rotating_timestamp_cohort_count"], 1)
            self.assertEqual(digest_payload["operator_summary"]["largest_timestamp_cohort_rotation"], 2)
            digest_markdown = digest_md_paths[0].read_text(encoding="utf-8")
            self.assertIn("## Probe evidence timestamp cohort rotation gate", digest_markdown)
            self.assertNotIn("- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:", digest_markdown)
            self.assertIn("- malformed probe evidence timestamp cohort rotation rationale:", digest_markdown)


if __name__ == "__main__":
    unittest.main()
