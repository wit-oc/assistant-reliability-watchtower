from __future__ import annotations

import unittest

from arw.trends import compute_probe_trend
from arw.types import ProbeStatus


class ProbeTrendsTests(unittest.TestCase):
    def test_marks_stable_when_flips_do_not_exceed_threshold(self) -> None:
        trend = compute_probe_trend(
            probe_name="routing_smoke",
            statuses=["pass", "pass", "degraded", "degraded"],
            window=10,
            flip_threshold=2,
        )

        self.assertEqual(1, trend["flips"])
        self.assertEqual(4, trend["window"])
        self.assertFalse(trend["unstable"])

    def test_marks_unstable_when_flips_exceed_threshold(self) -> None:
        trend = compute_probe_trend(
            probe_name="routing_smoke",
            statuses=["pass", "fail", "pass", "fail", "pass"],
            window=10,
            flip_threshold=2,
        )

        self.assertEqual(4, trend["flips"])
        self.assertTrue(trend["unstable"])

    def test_applies_window_to_recent_statuses_only(self) -> None:
        trend = compute_probe_trend(
            probe_name="routing_smoke",
            statuses=[
                ProbeStatus.PASS,
                ProbeStatus.FAIL,
                ProbeStatus.PASS,
                ProbeStatus.PASS,
                ProbeStatus.PASS,
            ],
            window=3,
            flip_threshold=0,
        )

        self.assertEqual(0, trend["flips"])
        self.assertEqual(3, trend["window"])
        self.assertFalse(trend["unstable"])

    def test_rejects_invalid_thresholds(self) -> None:
        with self.assertRaises(ValueError):
            compute_probe_trend(probe_name="x", statuses=["pass"], window=0)

        with self.assertRaises(ValueError):
            compute_probe_trend(probe_name="x", statuses=["pass"], flip_threshold=-1)


if __name__ == "__main__":
    unittest.main()
