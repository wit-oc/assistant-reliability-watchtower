from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .alert import build_immediate_alert, persist_immediate_alert
from .digest import build_daily_digest, persist_daily_digest
from .probes import run_suite_by_name
from .types import RunSummary


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_suite(suite: str) -> RunSummary:
    """Run a deterministic probe suite and return typed summary output."""
    started = _now_iso()
    results = run_suite_by_name(suite)
    finished = _now_iso()
    return RunSummary(suite=suite, started_at=started, finished_at=finished, results=results)


def persist_summary(summary: RunSummary, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = out_dir / f"arw-{summary.suite}-{stamp}.json"
    out_path.write_text(json.dumps(summary.to_dict(), indent=2) + "\n", encoding="utf-8")
    return out_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Assistant Reliability Watchtower runner")
    parser.add_argument("--suite", default="smoke", help="Probe suite name (default: smoke)")
    parser.add_argument(
        "--daily-digest",
        action="store_true",
        help="Generate a daily digest from prior run artifacts instead of running probes",
    )
    parser.add_argument(
        "--window-hours",
        type=int,
        default=24,
        help="Digest lookback window in hours (default: 24)",
    )
    parser.add_argument(
        "--out-dir",
        default="artifacts/arw",
        help="Artifact output directory (default: artifacts/arw)",
    )
    parser.add_argument(
        "--immediate-alert",
        action="store_true",
        help="When probe failures occur, emit immediate alert artifacts (JSON + Markdown)",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    out_dir = Path(args.out_dir)

    if args.daily_digest:
        digest = build_daily_digest(out_dir=out_dir, window_hours=args.window_hours)
        json_path, md_path = persist_daily_digest(digest, out_dir)
        print(f"{json_path} {md_path}")
        return 0

    summary = run_suite(args.suite)
    out_path = persist_summary(summary, out_dir)

    outputs: list[str] = [str(out_path)]
    if args.immediate_alert:
        alert = build_immediate_alert(summary)
        if alert is not None:
            alert_json, alert_md = persist_immediate_alert(alert, out_dir)
            outputs.extend([str(alert_json), str(alert_md)])

    print(" ".join(outputs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
