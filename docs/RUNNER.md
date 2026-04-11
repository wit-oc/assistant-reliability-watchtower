# ARW Runner

Current runner supports deterministic probe execution and digest artifact generation.

## Capabilities

- Typed probe/run result models (`types.py`)
- Deterministic probe suites (`probes.py`)
- CLI runner entrypoint (`run.py`)
- JSON artifact persistence to `artifacts/arw/`
- Daily digest formatter (`arw/digest.py`) with JSON + Markdown outputs

## Commands

Operator shortcuts:

```bash
make smoke
make digest
make digest-48
make verify
make verify-scorecard-evidence
make verify-scorecard-preamble
make verify-scorecard-preamble-freshness-fresh
make verify-scorecard-preamble-freshness-stale
make verify-scorecard-preamble-freshness-heading-missing-failed
make verify-scorecard-preamble-freshness-rationale-missing-failed
make verify-scorecard-preamble-unstable-probe
make verify-scorecard-preamble-probe-trend-heading-missing-failed
make verify-scorecard-preamble-probe-trend-rationale-missing-failed
make verify-scorecard-preamble-warning-degraded
make verify-scorecard-preamble-no-source
make verify-scorecard-preamble-severe-failure
make verify-scorecard-preamble-validation-failed
make verify-scorecard-preamble-send-evidence-failed
make verify-scorecard-preamble-channel-confirmation-failed
make verify-scorecard-preamble-artifact-missing-failed
make verify-scorecard-preamble-validation-evidence-failed
make verify-scorecard-preamble-operator-summary-heading-missing-failed
make verify-scorecard-preamble-operator-summary-json-missing-fields-failed
make verify-scorecard-preamble-operator-summary-json-missing-block-failed
make verify-scorecard-preamble-alert-dedup-evidence-failed
make verify-scorecard-preamble-alert-dedup-json-missing-fields-failed
make verify-scorecard-preamble-alert-dedup-json-unreadable-failed
make verify-scorecard-preamble-alert-dedup-heading-missing-failed
make verify-scorecard-preamble-suppressed-alert-present
make verify-scorecard-preamble-suppressed-alert-heading-missing-failed
make verify-scorecard-preamble-suppressed-alert-rationale-missing-failed
make verify-scorecard-preamble-probe-runtime-heading-missing-failed
make verify-scorecard-preamble-probe-runtime-rationale-missing-failed
make verify-scorecard-preamble-recovery-loop-heading-missing-failed
make verify-scorecard-preamble-recovery-loop-rationale-missing-failed
make verify-scorecard-preamble-probe-flap-streak-heading-missing-failed
make verify-scorecard-preamble-probe-flap-streak-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-age-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-age-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-freshness-alignment-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-freshness-alignment-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-freshness-regression-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-freshness-regression-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-regression-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-regression-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-churn-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-churn-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-backslide-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-backslide-rationale-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-freeze-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-freeze-rationale-missing-failed
```

Run probes:

```bash
python3 -m arw.run --suite smoke --out-dir artifacts/arw
```

Run probes with severe-regression immediate alert artifacts enabled:

```bash
python3 -m arw.run --suite smoke --immediate-alert --out-dir artifacts/arw
```

Generate daily digest (last 24h by default):

```bash
python3 -m arw.run --daily-digest --out-dir artifacts/arw
```

Custom digest window:

```bash
python3 -m arw.run --daily-digest --window-hours 48 --out-dir artifacts/arw
```

End-to-end scorecard evidence validation dry run:

```bash
make verify-scorecard-evidence
```

This emits a fresh digest pair and immediately runs `--validate-scorecard` against those exact paths so the validation-evidence gate is exercised in the normal operator workflow. If a real severe-alert JSON+Markdown pair already exists in `artifacts/arw/`, the same shortcut auto-attaches it so dedup evidence is validated in the same pass.

End-to-end scorecard validation + final operator-facing preamble dry run:

```bash
make verify-scorecard-preamble
```

This chains the standard validation shortcut into `--render-validation-preamble`, so one command now emits both the persisted `validation-*.json` gate artifact and the final fail-closed `ARW scorecard: ...` line that delivery/reporting code can reuse directly.

Deterministic freshness-threshold dry runs:

```bash
make verify-scorecard-preamble-freshness-fresh
make verify-scorecard-preamble-freshness-stale
```

These targets seed a fixed smoke run into isolated `artifacts/arw/freshness-{fresh,stale}/` directories, override digest evaluation time with `--digest-as-of`, and render the final scorecard preamble for both sides of the freshness threshold without hand-editing artifact timestamps.

Deterministic freshness-heading-missing preamble dry run:

```bash
make verify-scorecard-preamble-freshness-heading-missing-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/freshness-heading-missing-failed/`, then intentionally replaces the digest Markdown `## Digest freshness gate` heading while keeping the freshness rationale line, digest JSON, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side freshness missing-heading failures separately from missing rationale and no-source freshness outcomes.

Deterministic freshness-rationale-missing preamble dry run:

```bash
make verify-scorecard-preamble-freshness-rationale-missing-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/freshness-rationale-missing-failed/`, then intentionally corrupts the digest Markdown freshness rationale line while keeping the freshness heading, digest JSON, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side freshness missing-rationale failures separately from missing-heading and no-source freshness outcomes.

Deterministic unstable-probe trend dry run:

```bash
make verify-scorecard-preamble-unstable-probe
```

This target seeds four fixed smoke-run artifacts in `artifacts/arw/unstable-probe/` with a pass/fail/pass/fail sequence for `routing_smoke`, then renders the final scorecard preamble from the persisted validation artifact. The resulting digest must report `unstable_probes=1`, giving operators and regression tests a deterministic way to exercise the trend-gate branch without waiting for organic flip-flopping history.

Deterministic probe-trend-heading-missing preamble dry run:

```bash
make verify-scorecard-preamble-probe-trend-heading-missing-failed
```

This target seeds the same unstable-probe scenario in `artifacts/arw/probe-trend-heading-missing-failed/`, then intentionally replaces the digest Markdown `## Probe stability trend gate` heading while keeping the unstable-probe rationale line, digest JSON, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side probe-trend missing-heading failures separately from freshness and operator-summary evidence regressions.

Deterministic probe-trend-rationale-missing preamble dry run:

```bash
make verify-scorecard-preamble-probe-trend-rationale-missing-failed
```

This target seeds the same unstable-probe scenario in `artifacts/arw/probe-trend-rationale-missing-failed/`, then intentionally corrupts the digest Markdown probe-trend rationale line while keeping the probe-trend heading, digest JSON, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side probe-trend missing-rationale failures separately from probe-trend heading loss, freshness evidence regressions, and operator-summary corruption.

Deterministic degraded-but-not-severe warning dry run:

```bash
make verify-scorecard-preamble-warning-degraded
```

This target seeds a fixed degraded smoke run in `artifacts/arw/warning-degraded/`, validates the resulting scorecard, and renders the final preamble. The emitted status must report `severity=warning` with `freshness=fresh`, so operators can regression-check the degraded-warning branch independently of stale data or hard-fail probe outcomes.

Deterministic zero-run / no-source freshness dry run:

```bash
make verify-scorecard-preamble-no-source
```

This target intentionally seeds no run artifacts in `artifacts/arw/no-source/`, then validates and renders the resulting scorecard from the persisted validation artifact. The emitted digest must fail closed on freshness evidence with `reason=no_source_artifacts`, while the final preamble reports `freshness=stale` so operators can distinguish "no data arrived" from "data arrived but is stale."

Deterministic severe-failure preamble dry run:

```bash
make verify-scorecard-preamble-severe-failure
```

This target seeds a fixed failed smoke run in `artifacts/arw/severe-failure/`, validates the resulting scorecard, and renders the final preamble from the persisted validation artifact. The emitted status must report `severity=severe` with `freshness=fresh` and `failed_checks=none`, so operators can regression-check the hard-fail branch independently of stale data, warning-only degradation, or missing-source scenarios.

Deterministic validation-failed preamble dry run:

```bash
make verify-scorecard-preamble-validation-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/validation-failed/`, then intentionally fails the validation gate with a mismatched recipient while keeping artifact generation healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=recipient_verified`, so operators can regression-check the validation-failure branch without corrupting artifacts or waiting for a real delivery incident.

Deterministic send-evidence-failed preamble dry run:

```bash
make verify-scorecard-preamble-send-evidence-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/send-evidence-failed/`, then intentionally omits `--send-ref` while keeping recipient verification and channel confirmation healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=send_evidence_present`, so operators can regression-check transport/send-evidence loss separately from recipient mismatch.

Deterministic channel-confirmation-failed preamble dry run:

```bash
make verify-scorecard-preamble-channel-confirmation-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/channel-confirmation-failed/`, then intentionally omits `--confirmation-ref` while keeping recipient verification and send evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=channel_confirmation_present`, so operators can regression-check operator acknowledgement loss separately from transport/send-evidence loss.

Deterministic artifact-missing preamble dry run:

```bash
make verify-scorecard-preamble-artifact-missing-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/artifact-missing-failed/`, then intentionally deletes the generated digest Markdown artifact before validation while keeping recipient verification, send evidence, and channel confirmation healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=artifact_present`, so operators can regression-check missing-digest-artifact failure separately from delivery-evidence loss.

Deterministic validation-evidence-failed preamble dry run:

```bash
make verify-scorecard-preamble-validation-evidence-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/validation-evidence-failed/`, then intentionally corrupts the digest Markdown operator-summary rationale line while keeping both digest artifacts present and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check malformed-evidence failure separately from missing-artifact or delivery-evidence branches.

Deterministic operator-summary-heading-missing preamble dry run:

```bash
make verify-scorecard-preamble-operator-summary-heading-missing-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/operator-summary-heading-missing-failed/`, then intentionally replaces the digest Markdown `## Operator summary` heading while keeping the `- status:` rationale line, digest JSON, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side operator-summary missing-heading failures separately from operator-summary rationale corruption and freshness/probe evidence regressions.

Deterministic operator-summary-JSON-missing-fields preamble dry run:

```bash
make verify-scorecard-preamble-operator-summary-json-missing-fields-failed
make verify-scorecard-preamble-operator-summary-json-missing-block-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/operator-summary-json-missing-fields-failed/`, then intentionally removes `operator_summary.failed_validation_checks` from the digest JSON while keeping the digest Markdown `## Operator summary` section, `- status:` rationale line, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side operator-summary JSON-field loss separately from Markdown heading/rationale corruption and freshness/probe evidence regressions.

Deterministic operator-summary-JSON-missing-block preamble dry run:

```bash
make verify-scorecard-preamble-operator-summary-json-missing-block-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/operator-summary-json-missing-block-failed/`, then intentionally removes the entire `operator_summary` block from the digest JSON while keeping the digest Markdown `## Operator summary` section, `- status:` rationale line, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check digest-side operator-summary JSON-block loss separately from single-field loss, Markdown heading/rationale corruption, and freshness/probe evidence regressions.

Deterministic alert-dedup-evidence-failed preamble dry run:

```bash
make verify-scorecard-preamble-alert-dedup-evidence-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-evidence-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally corrupts the alert Markdown dedup rationale line while keeping digest artifacts and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check alert-side dedup evidence failures separately from digest-side evidence corruption or missing-artifact branches.

Deterministic alert-dedup-JSON-missing-fields preamble dry run:

```bash
make verify-scorecard-preamble-alert-dedup-json-missing-fields-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-json-missing-fields-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally removes `dedup.reason` from the alert JSON while keeping the alert Markdown rationale, digest artifacts, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check alert-side JSON-field loss separately from Markdown-only evidence corruption.

Deterministic alert-dedup-JSON-unreadable preamble dry run:

```bash
make verify-scorecard-preamble-alert-dedup-json-unreadable-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-json-unreadable-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally corrupts the alert JSON into a parse-failure payload while keeping the alert Markdown rationale, digest artifacts, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check unreadable alert-side dedup evidence separately from JSON missing-fields and Markdown-only evidence corruption.

Deterministic alert-dedup-heading-missing preamble dry run:

```bash
make verify-scorecard-preamble-alert-dedup-heading-missing-failed
make verify-scorecard-preamble-suppressed-alert-heading-missing-failed
```

These targets seed healthy fresh smoke runs, then intentionally replace either the alert Markdown `## Deduplication gate` heading or the digest Markdown `## Suppressed severe alert visibility` heading while keeping the corresponding rationale line, artifacts, and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check heading-loss evidence separately from unreadable/malformed JSON and rationale-line corruption.

Deterministic suppressed-alert-rationale-missing preamble dry run:

```bash
make verify-scorecard-preamble-suppressed-alert-rationale-missing-failed
```

This target seeds a healthy fresh smoke run in `artifacts/arw/suppressed-alert-rationale-missing-failed/`, preserves the digest Markdown `## Suppressed severe alert visibility` heading, then intentionally corrupts the `- count/latest_suppressed_at/active_fingerprints:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, `failed_checks=validation_evidence_present`, and `suppressed_severe_alerts=1`, so operators can regression-check suppressed-alert visibility rationale loss separately from heading loss while preserving the copied-through operator summary count.

Deterministic probe-runtime-heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-runtime-heading-missing-failed
make verify-scorecard-preamble-probe-runtime-rationale-missing-failed
```

These targets seed a healthy fresh smoke run in isolated `artifacts/arw/probe-runtime-*/` directories with probe evidence carrying `runtime_ms=1800`, generate the digest with `--probe-runtime-threshold-ms 1000`, then intentionally corrupt either the digest Markdown `## Probe runtime drift gate` heading or the `- slow_probe_count/slow_probes/latest_slow_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check probe-runtime drift evidence loss at the same branch-complete level as the earlier digest gates.

Deterministic recovery-loop-heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-recovery-loop-heading-missing-failed
make verify-scorecard-preamble-recovery-loop-rationale-missing-failed
```

These targets seed repeated failed `validation-*.json` artifacts in isolated `artifacts/arw/recovery-loop-*/` directories so the digest deterministically surfaces `recovery_loops=1` and `looped_checks=1`, then intentionally corrupt either the digest Markdown `## Recovery loop drift gate` heading or the `- recovery_event_count/looped_failed_checks/latest_recovery_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check recovery-loop drift evidence loss without waiting for organic repeated recovery churn.

Deterministic probe-evidence-freshness-regression heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-freshness-regression-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-freshness-regression-rationale-missing-failed
```

These targets seed three fixed smoke runs in isolated `artifacts/arw/probe-evidence-freshness-regression-*/` directories where `queue_smoke` remains green but its `evidence_recorded_at` drifts farther behind the run on each consecutive artifact. ARW therefore surfaces `regressing_probe_evidence=1` and `largest_evidence_regression_s=600` before any absolute stale-age threshold trips, then intentionally corrupts either the digest Markdown `## Probe evidence freshness regression gate` heading or the `- regressing_probe_count/regressing_probes/latest_regression_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 21 operator path end-to-end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-regression heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-regression-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-regression-rationale-missing-failed
```

These targets seed three fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-regression-*/` directories where `queue_smoke` emits valid `evidence_recorded_at` timestamps on the first two runs and then drops that timestamp on the newest run while `routing_smoke` remains healthy. ARW therefore surfaces `regressing_probe_timestamps=1` and `largest_missing_timestamp_streak=1`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp regression gate` heading or the `- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 23 operator path end-to-end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-churn heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-churn-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-churn-rationale-missing-failed
```

These targets seed three fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-churn-*/` directories where `queue_smoke` stays green but its `evidence_recorded_at` jumps by two hours on the newest run while `routing_smoke` remains steady. ARW therefore surfaces `churning_probe_timestamps=1` and `largest_timestamp_delta_s=7200`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp churn gate` heading or the `- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 24 operator path end to end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-backslide heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-backslide-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-backslide-rationale-missing-failed
```

These targets seed three fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-backslide-*/` directories where `queue_smoke` stays green but its `evidence_recorded_at` moves backward by three minutes on the newest run while `routing_smoke` remains steady. ARW therefore surfaces `backsliding_probe_timestamps=1` and `largest_timestamp_backslide_s=180`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp backslide gate` heading or the `- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 25 operator path end to end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-freeze heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-freeze-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-freeze-rationale-missing-failed
```

These targets seed three fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-freeze-*/` directories where `queue_smoke` stays green but its `evidence_recorded_at` repeats unchanged across the newest two run-to-run transitions while `routing_smoke` continues advancing normally. ARW therefore surfaces `frozen_probe_timestamps=1` and `largest_timestamp_freeze_streak=3`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp freeze gate` heading or the `- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 26 operator path end to end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-cohort heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rationale-missing-failed
```

These targets seed three fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-cohort-*/` directories where `routing_smoke`, `queue_smoke`, and `recall_smoke` all go green, but the middle run collapses onto one shared `evidence_recorded_at` timestamp across all three probes. ARW therefore surfaces `largest_timestamp_cohort=3` and `timestamp_cohort_at=2026-04-08T12:35:00+00:00`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp cohort gate` heading or the `- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 28 operator path end to end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-cohort-recurrence heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed
```

These targets seed four fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-cohort-recurrence-*/` directories where `routing_smoke`, `queue_smoke`, and `recall_smoke` first stay unique, then repeat the exact same shared `evidence_recorded_at` cohort across the newest three consecutive runs. ARW therefore surfaces `recurring_timestamp_cohorts=1` and `longest_timestamp_cohort_recurrence=3`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp cohort recurrence gate` heading or the `- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 29 operator path end to end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-cohort-expansion heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-rationale-missing-failed
```

These targets seed two fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-cohort-expansion-*/` directories where `routing_smoke`, `queue_smoke`, and `recall_smoke` first share one `evidence_recorded_at` timestamp, then the newest run widens that same cohort to include `memory_smoke` and `search_smoke`. ARW therefore surfaces `expanding_timestamp_cohorts=1` and `largest_timestamp_cohort_expansion=2`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp cohort expansion gate` heading or the `- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 30 operator path end to end instead of trusting only digest/validation unit coverage.

Deterministic probe-evidence-timestamp-cohort-rotation heading/rationale-missing preamble dry runs:

```bash
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-heading-missing-failed
make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-rationale-missing-failed
```

These targets seed two fixed smoke runs in isolated `artifacts/arw/probe-evidence-timestamp-cohort-rotation-*/` directories where `routing_smoke`, `recall_smoke`, and `queue_smoke` first share one `evidence_recorded_at` timestamp, then the newest run keeps that same timestamp while rotating `routing_smoke` out and `search_smoke` in. ARW therefore surfaces `rotating_timestamp_cohorts=1` and `largest_timestamp_cohort_rotation=2`, then intentionally corrupts either the digest Markdown `## Probe evidence timestamp cohort rotation gate` heading or the `- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:` rationale line while keeping digest JSON and delivery evidence healthy. The emitted preamble must report `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, so operators can regression-check the Item 31 operator path end to end instead of trusting only digest/validation unit coverage.

Render the final operator-facing scorecard preamble directly from a persisted validation artifact:

```bash
python3 -m arw.run --render-validation-preamble \
  --validation-json-path artifacts/arw/validation-<timestamp>.json
```

This prints a single fail-closed line derived only from `validation-*.json`, including the copied-through scorecard status and digest artifact basenames for traceability.
