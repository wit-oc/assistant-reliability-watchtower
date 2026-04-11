from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from arw.digest import build_daily_digest, render_digest_markdown


class DigestTrendGateTests(unittest.TestCase):
    def test_build_daily_digest_marks_unstable_probe_and_surfaces_rationale(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir)
            payloads = [
                {
                    "suite": "smoke",
                    "finished_at": "2026-03-09T15:00:00+00:00",
                    "counts": {"pass": 1, "degraded": 0, "fail": 0},
                    "results": [{"name": "routing_smoke", "status": "pass"}],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-03-09T15:10:00+00:00",
                    "counts": {"pass": 0, "degraded": 0, "fail": 1},
                    "results": [{"name": "routing_smoke", "status": "fail"}],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-03-09T15:20:00+00:00",
                    "counts": {"pass": 1, "degraded": 0, "fail": 0},
                    "results": [{"name": "routing_smoke", "status": "pass"}],
                },
                {
                    "suite": "smoke",
                    "finished_at": "2026-03-09T15:30:00+00:00",
                    "counts": {"pass": 0, "degraded": 0, "fail": 1},
                    "results": [{"name": "routing_smoke", "status": "fail"}],
                },
            ]

            for idx, payload in enumerate(payloads):
                path = out_dir / f"arw-smoke-20260309T153{idx:01d}00Z.json"
                path.write_text(json.dumps(payload) + "\n", encoding="utf-8")

            digest = build_daily_digest(
                out_dir=out_dir,
                window_hours=999999,
                trend_window=10,
                trend_flip_threshold=2,
            )

            self.assertEqual(1, len(digest["unstable_probes"]))
            unstable = digest["unstable_probes"][0]
            self.assertEqual("routing_smoke", unstable["probe_name"])
            self.assertEqual(3, unstable["flips"])
            self.assertEqual(4, unstable["window"])
            self.assertTrue(unstable["unstable"])

            md = render_digest_markdown(digest)
            self.assertIn("## Probe stability trend gate", md)
            self.assertIn("unstable probes: 1", md)
            self.assertIn("smoke/routing_smoke: unstable (flips=3/window=4/threshold=2)", md)


if __name__ == "__main__":
    unittest.main()
