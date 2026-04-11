from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from arw.digest import build_daily_digest, compute_digest_freshness, render_digest_markdown


class DigestFreshnessGateTests(unittest.TestCase):
    def test_compute_digest_freshness_marks_recent_run_fresh(self) -> None:
        freshness = compute_digest_freshness(
            runs=[{"finished_at": "2026-03-09T19:00:00+00:00"}],
            as_of=datetime(2026, 3, 9, 20, 0, tzinfo=timezone.utc),
            max_age_seconds=7200,
        )

        self.assertTrue(freshness["fresh"])
        self.assertEqual(3600, freshness["latest_run_age_seconds"])
        self.assertEqual("within_threshold", freshness["reason"])
        self.assertEqual(1, freshness["source_count"])

    def test_compute_digest_freshness_keeps_exact_threshold_fresh(self) -> None:
        freshness = compute_digest_freshness(
            runs=[{"finished_at": "2026-03-09T19:00:00+00:00"}],
            as_of=datetime(2026, 3, 9, 20, 0, tzinfo=timezone.utc),
            max_age_seconds=3600,
        )

        self.assertTrue(freshness["fresh"])
        self.assertEqual(3600, freshness["latest_run_age_seconds"])
        self.assertEqual("within_threshold", freshness["reason"])
        self.assertEqual(1, freshness["source_count"])

    def test_compute_digest_freshness_fails_closed_when_no_runs_exist(self) -> None:
        freshness = compute_digest_freshness(
            runs=[],
            as_of=datetime(2026, 3, 9, 20, 0, tzinfo=timezone.utc),
            max_age_seconds=3600,
        )

        self.assertFalse(freshness["fresh"])
        self.assertIsNone(freshness["latest_run_age_seconds"])
        self.assertEqual("no_source_artifacts", freshness["reason"])
        self.assertEqual(0, freshness["source_count"])

    def test_build_daily_digest_degrades_severity_when_latest_run_is_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            payload = {
                "suite": "smoke",
                "finished_at": "2026-03-08T00:00:00+00:00",
                "counts": {"pass": 1, "degraded": 0, "fail": 0},
                "results": [{"name": "routing_smoke", "status": "pass"}],
            }
            path = out_dir / "arw-smoke-20260308T000000Z.json"
            path.write_text(json.dumps(payload) + "\n", encoding="utf-8")

            digest = build_daily_digest(
                out_dir=out_dir,
                window_hours=999999,
                freshness_max_age_seconds=3600,
            )

            self.assertEqual("warning", digest["severity"])
            self.assertFalse(digest["freshness"]["fresh"])
            self.assertEqual("stale_latest_run", digest["freshness"]["reason"])

            md = render_digest_markdown(digest)
            self.assertIn("## Digest freshness gate", md)
            self.assertIn("- latest_run_age/max_age/source_count: ", md)
            self.assertIn("/3600/1 (stale)", md)


if __name__ == "__main__":
    unittest.main()
