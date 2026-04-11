from __future__ import annotations

import unittest
from datetime import datetime, timezone

from arw.probes import run_smoke_suite
from arw.run import run_suite


class ProbeEvidenceContractTests(unittest.TestCase):
    def test_run_smoke_suite_persists_runtime_and_evidence_timestamp_per_probe(self) -> None:
        results = run_smoke_suite()

        self.assertGreaterEqual(len(results), 1)
        for result in results:
            self.assertIn("runtime_ms", result.evidence)
            self.assertIsInstance(result.evidence["runtime_ms"], int)
            self.assertGreaterEqual(result.evidence["runtime_ms"], 0)
            self.assertIn("evidence_recorded_at", result.evidence)
            recorded_at = datetime.fromisoformat(result.evidence["evidence_recorded_at"].replace("Z", "+00:00"))
            self.assertIsNotNone(recorded_at.tzinfo)

    def test_run_suite_summary_serializes_evidence_timestamp_for_digest_consumption(self) -> None:
        summary = run_suite("smoke")
        payload = summary.to_dict()

        self.assertEqual(payload["suite"], "smoke")
        self.assertTrue(payload["results"])
        for result in payload["results"]:
            evidence = result["evidence"]
            self.assertIn("evidence_recorded_at", evidence)
            recorded_at = datetime.fromisoformat(evidence["evidence_recorded_at"].replace("Z", "+00:00"))
            self.assertLessEqual(recorded_at.astimezone(timezone.utc), datetime.now(timezone.utc))


if __name__ == "__main__":
    unittest.main()
