from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from .alert import (
    build_immediate_alert,
    load_latest_severe_alert_metadata,
    persist_immediate_alert,
    persist_suppressed_alert_evidence,
)
from .digest import build_daily_digest, persist_daily_digest
from .probes import run_suite_by_name
from .types import RunSummary
from .validation import (
    build_scorecard_validation_gate,
    persist_scorecard_validation_gate,
    render_validation_delivery_preamble,
)


def _parse_iso8601(value: str) -> datetime:
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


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
        "--trend-window",
        type=int,
        default=10,
        help="Probe trend lookback run-count window (default: 10)",
    )
    parser.add_argument(
        "--trend-flip-threshold",
        type=int,
        default=2,
        help="Flip threshold above which a probe is marked unstable (default: 2)",
    )
    parser.add_argument(
        "--freshness-max-age-seconds",
        type=int,
        default=93600,
        help="Max allowed age for newest source run before digest freshness degrades (default: 93600)",
    )
    parser.add_argument(
        "--probe-runtime-threshold-ms",
        type=int,
        default=250,
        help="Runtime threshold above which a probe is marked slow in digest runtime drift rollups (default: 250)",
    )
    parser.add_argument(
        "--max-delivery-latency-seconds",
        type=int,
        default=900,
        help="Delivery latency threshold above which validation artifacts are marked slow in digest delivery latency rollups (default: 900)",
    )
    parser.add_argument(
        "--digest-as-of",
        default="",
        help="Optional ISO-8601 override for digest window end / freshness evaluation time",
    )
    parser.add_argument(
        "--max-probe-evidence-age-seconds",
        type=int,
        default=21600,
        help="Probe evidence age threshold above which digest evidence is marked stale (default: 21600)",
    )
    parser.add_argument(
        "--max-alignment-gap-seconds",
        type=int,
        default=900,
        help="Probe run-vs-evidence alignment threshold above which digest evidence is marked misaligned (default: 900)",
    )
    parser.add_argument(
        "--out-dir",
        default="artifacts/arw",
        help="Artifact output directory (default: artifacts/arw)",
    )
    parser.add_argument(
        "--alert-cooldown-seconds",
        type=int,
        default=10800,
        help="Cooldown for suppressing unchanged severe immediate alerts (default: 10800)",
    )
    parser.add_argument(
        "--immediate-alert",
        action="store_true",
        help="When probe failures occur, emit immediate alert artifacts (JSON + Markdown)",
    )
    parser.add_argument(
        "--validate-scorecard",
        action="store_true",
        help="Emit a fail-closed scorecard validation artifact (validation-*.json)",
    )
    parser.add_argument(
        "--render-validation-preamble",
        action="store_true",
        help="Render the operator-facing scorecard preamble directly from a persisted validation artifact",
    )
    parser.add_argument("--artifact-json-path", default="", help="Digest JSON artifact path for validation gate")
    parser.add_argument("--artifact-markdown-path", default="", help="Digest Markdown artifact path for validation gate")
    parser.add_argument("--alert-json-path", default="", help="Immediate alert JSON artifact path for validation evidence inspection")
    parser.add_argument("--alert-markdown-path", default="", help="Immediate alert Markdown artifact path for validation evidence inspection")
    parser.add_argument("--validation-json-path", default="", help="Validation JSON artifact path for delivery-preamble rendering")
    parser.add_argument(
        "--expected-recipient",
        default="discord:channel:1470629147201110081",
        help="Expected report recipient for recipient verification",
    )
    parser.add_argument("--actual-recipient", default="", help="Actual recipient used for scorecard delivery")
    parser.add_argument("--send-ref", default="", help="Send evidence reference (message id or log ref)")
    parser.add_argument("--send-started-at", default="", help="Optional ISO-8601 send start time persisted into validation evidence")
    parser.add_argument("--confirmation-ref", default="", help="Channel confirmation reference")
    parser.add_argument("--confirmation-at", default="", help="Optional ISO-8601 confirmation time persisted into validation evidence")
    return parser


def _resolve_scoped_out_dir(raw_out_dir: str) -> Path:
    """Allow artifact writes only under cwd/artifacts/arw (or subdirectories)."""
    scoped_root = (Path.cwd() / "artifacts" / "arw").resolve()
    candidate = Path(raw_out_dir)
    resolved = (candidate if candidate.is_absolute() else (Path.cwd() / candidate)).resolve()
    if resolved != scoped_root and scoped_root not in resolved.parents:
        raise ValueError(f"--out-dir must stay under {scoped_root}")
    return resolved


def main() -> int:
    args = build_parser().parse_args()
    try:
        out_dir = _resolve_scoped_out_dir(args.out_dir)
    except ValueError as exc:
        print(str(exc))
        return 2

    if args.daily_digest:
        digest_now = None
        if args.digest_as_of:
            try:
                digest_now = _parse_iso8601(args.digest_as_of)
            except ValueError:
                return 2
        digest = build_daily_digest(
            out_dir=out_dir,
            window_hours=args.window_hours,
            trend_window=args.trend_window,
            trend_flip_threshold=args.trend_flip_threshold,
            freshness_max_age_seconds=args.freshness_max_age_seconds,
            probe_runtime_threshold_ms=args.probe_runtime_threshold_ms,
            max_delivery_latency_seconds=args.max_delivery_latency_seconds,
            max_probe_evidence_age_seconds=args.max_probe_evidence_age_seconds,
            max_alignment_gap_seconds=args.max_alignment_gap_seconds,
            now=digest_now,
        )
        json_path, md_path = persist_daily_digest(digest, out_dir)
        print(f"{json_path} {md_path}")
        return 0

    if args.validate_scorecard:
        gate = build_scorecard_validation_gate(
            artifact_json_path=args.artifact_json_path,
            artifact_markdown_path=args.artifact_markdown_path,
            expected_recipient=args.expected_recipient,
            actual_recipient=args.actual_recipient,
            send_ref=args.send_ref,
            confirmation_ref=args.confirmation_ref,
            send_started_at=args.send_started_at,
            confirmation_at=args.confirmation_at,
            alert_json_path=args.alert_json_path,
            alert_markdown_path=args.alert_markdown_path,
        )
        out_path = persist_scorecard_validation_gate(gate, out_dir)
        print(out_path)
        return 0

    if args.render_validation_preamble:
        validation_path = Path(args.validation_json_path)
        if not args.validation_json_path or not validation_path.is_file():
            return 2
        try:
            validation_payload = json.loads(validation_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return 2
        if not isinstance(validation_payload, dict):
            return 2
        preamble = render_validation_delivery_preamble(validation_payload)
        if not preamble:
            return 2
        print(preamble)
        return 0

    summary = run_suite(args.suite)
    out_path = persist_summary(summary, out_dir)

    outputs: list[str] = [str(out_path)]
    if args.immediate_alert:
        prior_alert = load_latest_severe_alert_metadata(out_dir)
        alert = build_immediate_alert(
            summary,
            last_alert_at=prior_alert["last_alert_at"],
            last_fingerprint=prior_alert["last_fingerprint"],
            cooldown_seconds=args.alert_cooldown_seconds,
        )
        if alert is not None:
            if alert.get("dedup", {}).get("suppressed"):
                evidence_path = persist_suppressed_alert_evidence(alert, out_dir)
                outputs.append(str(evidence_path))
            else:
                alert_json, alert_md = persist_immediate_alert(alert, out_dir)
                outputs.extend([str(alert_json), str(alert_md)])

    print(" ".join(outputs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
