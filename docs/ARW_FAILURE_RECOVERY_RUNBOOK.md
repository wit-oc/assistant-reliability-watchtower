# ARW Failure Recovery Runbook (v1.1)

Status: active
Owner: Wit
Last Updated: 2026-02-26

## Purpose
Provide a deterministic, fail-closed recovery path when ARW reporting or delivery steps fail (auth drift, transport errors, malformed artifacts, or missed schedule windows).

## Recovery Contract

A recovery run is successful only when all of the following are true:

1. Fresh digest artifacts are generated (`arw-digest-*.json` and `.md`).
2. Validation gate passes (`validation-*.json` with `"ok": true`).
3. Operator confirmation payload is generated with explicit evidence references.
4. Progress is recorded in ARW initiative logs.

If any step fails, stop, log blocker evidence, and rerun from the first failed step.

---

## Failure Classes

### F1: Auth failure (mail/report destination unavailable)
Examples:
- Mail.app send permission denied
- account/session not authenticated
- channel post unauthorized

### F2: Reporting artifact failure
Examples:
- digest generation throws error
- malformed JSON artifact
- digest produced but missing required fields

### F3: Schedule miss / stale output
Examples:
- cron run skipped
- latest digest older than expected reporting window

---

## Deterministic Retry Procedure

Run from repo root:
`/Users/wit/.openclaw/workspace/arw-watchtower`

### Step 0 — Sanity + path scope
```bash
pwd
ls -1 artifacts/arw | tail -n 5
```

### Step 1 — Regenerate digest (idempotent)
```bash
make digest
```
Expected: new `artifacts/arw/arw-digest-<timestamp>.json` and `.md`.

### Step 2 — Run validation gate (fail-closed)
```bash
python3 -m arw.run --validate-scorecard --out-dir artifacts/arw
```
Expected: new `artifacts/arw/validation-<timestamp>.json` with `"ok": true`.

### Step 3 — Smoke-check runner health
```bash
make smoke
```
Expected: new `artifacts/arw/arw-smoke-<timestamp>.json` with no probe failures.

### Step 4 — Prepare delivery confirmation payload
Use the latest validation artifact to produce deterministic operator confirmation text without reopening the digest pair:

```bash
python3 -m arw.run --render-validation-preamble \
  --validation-json-path artifacts/arw/validation-<timestamp>.json
```

Expected: one fail-closed line beginning with `ARW scorecard:` and including the copied-through scorecard status plus digest artifact basenames. For the standard dry-run/operator path, prefer `make verify-scorecard-preamble` so validation-artifact generation and preamble rendering stay chained together. To regression-check specific scorecard branches, use:
- `make verify-scorecard-preamble-freshness-fresh`
- `make verify-scorecard-preamble-freshness-stale`
- `make verify-scorecard-preamble-freshness-heading-missing-failed`
- `make verify-scorecard-preamble-freshness-rationale-missing-failed`
- `make verify-scorecard-preamble-unstable-probe`
- `make verify-scorecard-preamble-probe-trend-heading-missing-failed`
- `make verify-scorecard-preamble-probe-trend-rationale-missing-failed`
- `make verify-scorecard-preamble-warning-degraded`
- `make verify-scorecard-preamble-no-source`
- `make verify-scorecard-preamble-severe-failure`
- `make verify-scorecard-preamble-validation-failed`
- `make verify-scorecard-preamble-send-evidence-failed`
- `make verify-scorecard-preamble-channel-confirmation-failed`
- `make verify-scorecard-preamble-artifact-missing-failed`
- `make verify-scorecard-preamble-validation-evidence-failed`
- `make verify-scorecard-preamble-operator-summary-heading-missing-failed`
- `make verify-scorecard-preamble-operator-summary-json-missing-fields-failed`
- `make verify-scorecard-preamble-operator-summary-json-missing-block-failed`
- `make verify-scorecard-preamble-alert-dedup-evidence-failed`
- `make verify-scorecard-preamble-alert-dedup-json-missing-fields-failed`
- `make verify-scorecard-preamble-alert-dedup-json-unreadable-failed`
- `make verify-scorecard-preamble-alert-dedup-heading-missing-failed`
- `make verify-scorecard-preamble-suppressed-alert-present`
- `make verify-scorecard-preamble-suppressed-alert-heading-missing-failed`
- `make verify-scorecard-preamble-suppressed-alert-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-runtime-heading-missing-failed`
- `make verify-scorecard-preamble-probe-runtime-rationale-missing-failed`
- `make verify-scorecard-preamble-recovery-loop-heading-missing-failed`
- `make verify-scorecard-preamble-recovery-loop-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-age-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-age-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-freshness-alignment-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-freshness-alignment-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-freshness-regression-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-freshness-regression-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-regression-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-regression-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-churn-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-churn-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-backslide-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-backslide-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-freeze-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-freeze-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-rationale-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-heading-missing-failed`
- `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-rationale-missing-failed`

These seed isolated fixed-timestamp artifacts (or, for the no-source path, intentionally seed none) and deterministically exercise fresh, stale, digest-side freshness `missing_heading`, digest-side freshness `missing_rationale`, `unstable_probes>0`, digest-side probe-trend `missing_heading`, digest-side probe-trend `missing_rationale`, degraded-but-not-severe warning, hard-fail `severity=severe`, validation-gate failure via `failed_checks=recipient_verified`, validation-gate failure via `failed_checks=send_evidence_present`, validation-gate failure via `failed_checks=channel_confirmation_present`, validation-gate failure via `failed_checks=artifact_present`, validation-gate failure via `failed_checks=validation_evidence_present` from digest-side operator-summary rationale corruption, digest-side operator-summary heading loss, digest-side operator-summary JSON field loss, digest-side operator-summary JSON block loss, alert-side dedup-rationale corruption, alert-side dedup JSON field loss, unreadable alert JSON parse failure, a green suppressed-alert visibility path with `suppressed_severe_alerts=3`, digest-side suppressed-alert visibility heading loss with `suppressed_severe_alerts=1`, digest-side suppressed-alert visibility rationale loss with `suppressed_severe_alerts=1`, digest-side probe-runtime heading loss, digest-side probe-runtime rationale loss, digest-side recovery-loop heading loss with `recovery_loops=1`, digest-side recovery-loop rationale loss with `recovery_loops=1`, digest-side probe flap streak heading loss with `flapping_probes=1` and `longest_flap_streak=2`, digest-side probe flap streak rationale loss with `flapping_probes=1` and `longest_flap_streak=2`, digest-side probe evidence age heading loss with `stale_probe_evidence=1`, digest-side probe evidence age rationale loss with `stale_probe_evidence=1`, digest-side probe evidence freshness regression heading loss with `regressing_probe_evidence=1`, digest-side probe evidence freshness regression rationale loss with `regressing_probe_evidence=1`, digest-side probe evidence timestamp regression heading loss with `regressing_probe_timestamps=1`, digest-side probe evidence timestamp regression rationale loss with `regressing_probe_timestamps=1`, digest-side probe evidence timestamp cohort recurrence heading loss with `recurring_timestamp_cohorts=1`, digest-side probe evidence timestamp cohort recurrence rationale loss with `recurring_timestamp_cohorts=1`, digest-side probe evidence timestamp cohort expansion heading loss with `expanding_timestamp_cohorts=1` and `largest_timestamp_cohort_expansion=2`, digest-side probe evidence timestamp cohort expansion rationale loss with `expanding_timestamp_cohorts=1` and `largest_timestamp_cohort_expansion=2`, digest-side probe evidence timestamp cohort rotation heading loss with `rotating_timestamp_cohorts=1` and `largest_timestamp_cohort_rotation=2`, digest-side probe evidence timestamp cohort rotation rationale loss with `rotating_timestamp_cohorts=1` and `largest_timestamp_cohort_rotation=2`, and fail-closed `reason=no_source_artifacts` preamble outcomes without depending on organic run history.

### Step 5 — Record outcome
Append one line to ARW initiative progress log with concrete artifact paths and pass/fail summary.

---

## One-Command Catch-Up Recipes

Use these when a scheduled run was missed and you need a bounded catch-up.

### Catch-up: reporting lane only
```bash
make verify-scorecard-preamble
```

### Catch-up: reporting + probe confidence
```bash
make verify-scorecard-preamble && make smoke
```

### Catch-up: full deterministic verification sweep
```bash
make verify && make verify-alert-format && make digest && python3 -m arw.run --validate-scorecard --out-dir artifacts/arw
```

---

## Evidence Checklist (required for closure)

- [ ] Latest digest JSON path captured
- [ ] Latest digest Markdown path captured
- [ ] Latest validation JSON path captured (`ok=true`)
- [ ] Latest smoke artifact path captured (for confidence sweep)
- [ ] Initiative progress log updated with outcome

If any box remains unchecked, recovery is not complete.

---

## Escalation Rule

If two consecutive recovery attempts fail for the same failure class:
1. Mark ARW cycle as `BLOCKED`.
2. Record exact failing command + stderr summary.
3. Keep remediation proposal to the smallest safe next command.
