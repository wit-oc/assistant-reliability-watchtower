from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .types import ProbeResult, ProbeStatus, RunSummary


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_suite(suite: str) -> RunSummary:
    """Runner skeleton for ARW v1.

    Probe implementations are added in T4. For now, this emits a deterministic
    scaffold artifact with no probe results.
    """
    started = _now_iso()
    results: list[ProbeResult] = []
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
        "--out-dir",
        default="artifacts/arw",
        help="Artifact output directory (default: artifacts/arw)",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    summary = run_suite(args.suite)
    out_path = persist_summary(summary, Path(args.out_dir))
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
