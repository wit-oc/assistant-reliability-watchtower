# ARW v1.2 Backlog (Roadmap Seed)

Updated: 2026-04-11 (weekend mini-cycle 12:00 ET)

## Improvement Item 1 — Probe Stability Trend Gate

### Problem
ARW currently reports point-in-time pass/fail outcomes, but does not explicitly gate on short-window instability (flip-flopping probe status) that can indicate latent reliability risk.

### Acceptance Criteria
- [x] Add trend computation for each probe over the last N runs (default N=10) with deterministic thresholds.
- [x] Mark probe status as `unstable` when transitions exceed configured threshold (e.g., >2 state flips in window).
- [x] Surface unstable probes in digest JSON and Markdown with concise rationale (`flips/window/threshold`).
- [x] Add deterministic tests covering stable vs unstable classification and digest rendering.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/trends.py` that returns `{probe_name, flips, window, unstable}` from status history.
- [x] Add unit tests for boundary cases in `tests/test_trends.py` (threshold edge, recent-window slicing, input validation).

### Implementation Notes (2026-03-09)
- Added `compute_probe_trend(...)` in `arw/trends.py` with deterministic rules:
  - `window` defaults to 10 and slices only the most recent statuses.
  - `flips` counts status transitions between adjacent runs.
  - `unstable` is true only when `flips > flip_threshold`.
- Integrated trend gate into digest assembly in `arw/digest.py`:
  - emits `probe_trends` and `unstable_probes` in digest JSON,
  - renders Markdown section `Probe stability trend gate` with rationale `flips/window/threshold`.
- Added digest CLI knobs in `arw/run.py`:
  - `--trend-window` (default `10`)
  - `--trend-flip-threshold` (default `2`)
- Added deterministic digest trend coverage in `tests/test_digest_trends.py` (unstable classification + markdown rendering).
- Verified via: `python3 -m unittest tests/test_trends.py tests/test_digest_format.py tests/test_digest_trends.py`.

## Improvement Item 2 — Digest Freshness Gate

### Problem
ARW can currently generate a healthy-looking digest from stale input artifacts. That weakens operator trust because the scorecard does not explicitly fail closed when the newest underlying run is too old for the reporting cadence.

### Acceptance Criteria
- [x] Add deterministic freshness evaluation for digest source artifacts using a bounded max-age threshold.
- [x] Mark digest severity as degraded when the newest included run exceeds the freshness threshold.
- [x] Surface freshness evidence in digest JSON and Markdown with concise rationale (`latest_run_age/max_age/source_count`).
- [x] Add CLI knobs for freshness threshold without weakening current default cadence assumptions.
- [x] Add deterministic tests covering fresh, boundary, stale, and no-source-artifact cases.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that computes `{fresh, latest_run_age_seconds, max_age_seconds, source_count}` from run timestamps.
- [x] Add unit tests for threshold edge and empty-input behavior in `tests/test_digest_freshness.py`.

### Smallest First Step
- [x] Draft the output contract for digest freshness evidence and choose the default `max_age_seconds` aligned with the current weekday/weekend cadence.

### Implementation Notes (2026-03-09)
- Added `compute_digest_freshness(...)` in `arw/digest.py` with fail-closed behavior:
  - returns `fresh=false` with reason `no_source_artifacts` when no source runs exist,
  - computes `latest_run_age_seconds`, `max_age_seconds`, `source_count`, and `latest_run_at`,
  - marks stale when `latest_run_age_seconds > max_age_seconds`.
- Integrated freshness gate into digest assembly and rendering:
  - emits `freshness` block in digest JSON,
  - renders Markdown section `Digest freshness gate` with rationale `latest_run_age/max_age/source_count`.
- Added digest CLI knob in `arw/run.py`:
  - `--freshness-max-age-seconds` (default `93600`, aligned to a 26h buffer for weekday cadence and weekend slack).
- Added deterministic test coverage in `tests/test_digest_freshness.py` for fresh, exact-threshold boundary, stale, and no-source-artifact behavior.
- Boundary rule is now explicit and locked: `latest_run_age_seconds == max_age_seconds` remains fresh (`within_threshold`).

## Improvement Item 3 — Immediate Alert Deduplication Gate

### Problem
ARW can emit repeated severe immediate alerts for the same unchanged failure pattern on consecutive runs. That creates operator noise and weakens trust because the channel looks busy without conveying new information.

### Acceptance Criteria
- [x] Add deterministic alert fingerprinting for severe regressions based on stable evidence fields (`suite`, failing probes, severity, rationale).
- [x] Suppress duplicate immediate alerts when the newest severe regression fingerprint matches the most recent severe alert within a bounded cooldown window.
- [x] Surface deduplication evidence in alert JSON and Markdown with concise rationale (`fingerprint/cooldown/last_alert_at`).
- [x] Add CLI knobs for cooldown seconds without weakening fail-closed alert behavior when evidence is missing.
- [x] Add deterministic tests covering first-alert, duplicate-within-cooldown, duplicate-after-cooldown, and changed-fingerprint cases.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/alert.py` that returns `{fingerprint, duplicate, cooldown_seconds, last_alert_at}` from a candidate alert plus prior severe-alert metadata.
- [x] Add unit tests in `tests/test_alert_dedup.py` for stable fingerprint generation and cooldown boundary behavior.

### Smallest First Step
- [x] Draft the alert deduplication evidence contract and choose the default cooldown window for back-to-back weekday verification/build cycles.

### Output Contract Draft (2026-03-10)
- Candidate severe alerts will carry a deterministic `dedup` block in JSON:
  - `fingerprint`: stable hash input over `{suite, severity, failed_probe_names, what_changed, best_next_action}`
  - `duplicate`: boolean
  - `cooldown_seconds`: integer (default `10800` / 3h)
  - `last_alert_at`: ISO-8601 timestamp or `""` when no prior severe alert exists
  - `suppressed`: boolean (`true` only when `duplicate=true` and within cooldown)
  - `reason`: one of `first_severe_alert`, `changed_fingerprint`, `within_cooldown_duplicate`, `outside_cooldown`
- Markdown immediate alerts will render a compact `Deduplication gate` section with rationale:
  - `fingerprint/cooldown/last_alert_at/reason`
- Fail-closed rule:
  - if prior severe-alert metadata is unreadable or missing required timestamp/fingerprint fields, ARW will not suppress the candidate alert and will emit `duplicate=false`, `suppressed=false`, `reason=metadata_unavailable`.
- Default cooldown choice:
  - `10800` seconds (3h) so back-to-back 2h weekday build cycles suppress unchanged repeats, while still allowing a same-day re-alert after the cooldown if the issue persists.

### Implementation Notes (2026-03-10)
- Added `compute_alert_dedup(...)` in `arw/alert.py` with deterministic rules:
  - fingerprints stable evidence over `{suite, severity, failed_probe_names, what_changed, best_next_action}` using sorted probe names and SHA-256,
  - fails closed when prior metadata is missing/unparseable (`reason=metadata_unavailable`, never suppress),
  - suppresses only exact-fingerprint duplicates where elapsed time is within the cooldown boundary (`<= cooldown_seconds`).
- Extended `build_immediate_alert(...)` to emit a `dedup` block by default for candidate severe alerts, and extended Markdown rendering with a compact `Deduplication gate` rationale line.
- Added deterministic coverage in `tests/test_alert_dedup.py` for first-alert, duplicate-within-cooldown, duplicate-after-cooldown, changed-fingerprint, metadata-unavailable, and probe-order-stability cases.
- Revalidated alert coverage via `python3 -m unittest tests/test_alert_format.py tests/test_alert_dedup.py` (9 tests passed).
- Added runner/persistence integration in `arw/run.py` and `arw/alert.py`:
  - new CLI knob `--alert-cooldown-seconds` (default `10800`),
  - runner loads latest severe alert metadata from prior `arw-alert-*.json` artifacts,
  - suppressed duplicates skip `arw-alert-*` writes and instead persist `arw-dedup-suppressed-*.json` machine-readable evidence.
- Extended deterministic coverage in `tests/test_alert_dedup.py` for prior-metadata integration, latest-alert metadata lookup, and suppressed-evidence persistence.
- Added CLI-level verification in `tests/test_run_alert_dedup_cli.py` that:
  - duplicate severe runs within cooldown emit only `arw-dedup-suppressed-*.json` (no new `arw-alert-*` artifacts),
  - changed fingerprints within cooldown still persist fresh `arw-alert-*.json/.md` artifacts,
  - duplicate fingerprints outside cooldown still persist fresh `arw-alert-*.json/.md` artifacts.
- Revalidated via: `python3 -m unittest tests/test_alert_dedup.py tests/test_run_alert_dedup_cli.py`.

## Improvement Item 4 — Validation Evidence Coverage Gate

### Problem
ARW validation currently reports whether required artifacts exist, but does not explicitly fail closed when a digest omits expected evidence sections for active gates. That leaves room for partial regressions where the pipeline produces files that look structurally valid while silently dropping operator-facing rationale.

### Acceptance Criteria
- [x] Add deterministic validation checks that required digest evidence blocks are present for each enabled gate (`validation_gate`, `freshness`, `probe_trends`, and severe-alert `dedup` when immediate alerts fire).
- [x] Mark validation `ok=false` with a compact missing-evidence reason when any required evidence block is absent or malformed.
- [x] Surface missing-evidence details in validation JSON and Markdown with concise rationale (`artifact/gate/missing_fields`).
- [x] Add deterministic tests covering complete evidence, missing freshness evidence, missing trend evidence, and malformed dedup evidence cases.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Extend `arw/validation.py` with a pure helper that inspects digest/alert payloads and returns `{ok, missing_evidence}` for required gate sections.
- [x] Add unit tests in `tests/test_validation_gate.py` for absent and malformed evidence-block behavior.

### Smallest First Step
- [x] Draft the validation evidence contract mapping each ARW gate to the exact required JSON fields and Markdown rationale line.

### Validation Evidence Contract Draft (2026-03-11)

#### Digest JSON gate requirements
- `validation_gate`
  - required top-level block: `validation_gate`
  - required fields: `passed`, `failed_checks`, `checks`, `artifact`, `evidence`
  - fail reason when absent/malformed: `missing_block` or `missing_fields`
- `freshness`
  - required top-level block: `freshness`
  - required fields: `fresh`, `latest_run_age_seconds`, `max_age_seconds`, `source_count`, `reason`
  - fail reason when absent/malformed: `missing_block` or `missing_fields`
- `probe_trends`
  - required top-level fields: `probe_trends`, `unstable_probes`
  - required types: both must be JSON arrays
  - fail reason when absent/malformed: `missing_fields`

#### Digest Markdown gate requirements
- `freshness`
  - required heading: `## Digest freshness gate`
  - required rationale line prefix: `- latest_run_age/max_age/source_count:`
- `probe_trends`
  - required heading: `## Probe stability trend gate`
  - required rationale line prefix: `- unstable probes:`

#### Immediate alert JSON gate requirements
- `dedup`
  - required top-level block: `dedup`
  - required fields: `fingerprint`, `duplicate`, `cooldown_seconds`, `last_alert_at`, `suppressed`, `reason`
  - fail reason when absent/malformed: `missing_block` or `missing_fields`

#### Immediate alert Markdown gate requirements
- `dedup`
  - required heading: `## Deduplication gate`
  - required rationale line prefix: `- fingerprint/cooldown/last_alert_at/reason:`

#### Implementation Notes (2026-03-11, build cycle 12:15 ET)
- Extended `inspect_validation_evidence(...)` in `arw/validation.py` to validate required Markdown rationale-line prefixes alongside headings for digest freshness, probe trends, and immediate-alert dedup evidence.
- Updated emitted artifact Markdown contracts to match the locked validation prefixes:
  - `arw/digest.py` now renders `- latest_run_age/max_age/source_count: ...`
  - `arw/alert.py` now renders `- fingerprint/cooldown/last_alert_at/reason: ...`
- Added deterministic coverage in `tests/test_validation_gate.py` proving missing-heading vs missing-rationale failures stay distinguishable, and refreshed `tests/test_digest_freshness.py` expectations to the new contract.
- Revalidated via: `python3 -m unittest tests/test_validation_gate.py tests/test_digest_freshness.py tests/test_alert_format.py`.

#### Implementation Notes (2026-03-11, build cycle 14:15 ET)
- Threaded `inspect_validation_evidence(...)` through the real scorecard validation path in `arw/validation.py` so `build_scorecard_validation_gate(...)` now reads emitted digest/alert artifacts, fails closed on missing gate evidence, and persists `evidence.missing_evidence` alongside a new `validation_evidence_present` check.
- Extended `arw/run.py` validation CLI with optional `--alert-json-path` and `--alert-markdown-path` inputs so the same persisted gate can inspect severe-alert dedup evidence when present.
- Added regression coverage in `tests/test_validation_gate.py` proving valid emitted digest artifacts pass cleanly while missing rationale lines fail closed with persisted `missing_evidence` detail.
- Revalidated via: `python3 -m unittest tests/test_validation_gate.py tests/test_digest_freshness.py tests/test_alert_format.py`.

#### Implementation Notes (2026-03-11, build cycle 16:15 ET)
- Added operator shortcut `make verify-scorecard-evidence` in `Makefile` to emit a fresh digest pair and immediately run `--validate-scorecard` against those exact artifact paths with deterministic dry-run delivery refs.
- Added a deterministic `validation_gate` block to emitted digest JSON in `arw/digest.py` so the evidence-coverage gate can validate the digest contract end-to-end instead of failing on its own freshly generated artifacts.
- Updated `docs/OPERATOR_RUNBOOK.md` weekly maintenance recipe to use the new shortcut and explicitly confirm `passed=true` plus `checks.validation_evidence_present=true` in the emitted `validation-*.json` artifact.
- Updated `docs/RUNNER.md` to document the end-to-end evidence-validation dry run as the normal operator path for exercising the new gate.
- Revalidated via: `python3 -m unittest tests/test_validation_gate.py tests/test_digest_freshness.py tests/test_digest_format.py` and `make verify-scorecard-evidence` (`validation-20260311T201707Z.json` passed).

#### Implementation Notes (2026-03-11, build cycle 18:15 ET)
- Added `load_latest_severe_alert_artifacts(...)` in `arw/alert.py` so operator flows can resolve the newest severe alert only when both JSON and Markdown artifacts exist, failing closed otherwise.
- Upgraded `make verify-scorecard-evidence` to auto-attach that latest real alert pair into `--validate-scorecard`, which means the same dry run now exercises severe-alert dedup evidence whenever alerts have fired.
- Added deterministic coverage in `tests/test_alert_dedup.py` for latest-alert artifact-pair selection and fail-closed behavior when the Markdown companion is missing.

## Improvement Item 5 — Operator Summary Block

### Problem
ARW now emits richer freshness, probe-trend, and validation evidence, but operators still need to scan multiple sections to answer the first question that matters: is the scorecard healthy enough to trust at a glance?

### Acceptance Criteria
- [x] Add deterministic `operator_summary` JSON to emitted digests with top-line status, freshness state, validation state, unstable-probe count, and failed validation checks.
- [x] Render a compact `## Operator summary` Markdown section with a single status line plus gate-coverage evidence.
- [x] Extend validation-evidence inspection so missing operator-summary JSON or Markdown fails closed.
- [x] Add deterministic tests covering digest Markdown rendering and validation-evidence enforcement for the new summary block.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that derives the summary block from digest severity, freshness, validation-gate state, and unstable probe count.
- [x] Extend `tests/test_digest_format.py` and `tests/test_validation_gate.py` with stable summary-contract coverage.

### Smallest First Step
- [x] Lock the operator-summary status-line contract so future digest/validation changes preserve one-glance scanability.

### Implementation Notes (2026-03-11, build cycle 20:15 ET)
- Added `build_operator_summary(...)` in `arw/digest.py` to derive a deterministic top-line summary from severity, freshness, validation-gate state, and unstable-probe count.
- Emitted the new `operator_summary` JSON block in daily digests and rendered a compact `## Operator summary` Markdown section with:
  - `- status: severity=<...>; freshness=<...>; validation=<...>; unstable_probes=<...>`
  - `- validation failed checks: ...`
  - `- gate coverage: freshness_present=.../probe_trends_present=.../unstable_probes_present=...`
- Extended `arw/validation.py` so evidence inspection now fails closed when digest JSON omits `operator_summary` or digest Markdown omits the `## Operator summary` heading / `- status:` rationale line.
- Added deterministic coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py`, including missing-summary fail-closed behavior.
- Revalidated via: `python3 -m unittest tests.test_digest_format tests.test_validation_gate`.

#### Implementation Notes (2026-03-12, build cycle 10:15 ET)
- Promoted digest `operator_summary` into persisted validation-gate evidence in `arw/validation.py`, so downstream delivery/reporting can read a single fail-closed status snapshot directly from `validation-*.json` without reopening the digest.
- Added deterministic regression coverage in `tests/test_validation_gate.py` for both the happy path (summary copied through exactly) and the fail-closed path (missing digest summary persists `present=false` with empty fields).
- Revalidated via: `python3 -m unittest tests/test_validation_gate.py`.

#### Implementation Notes (2026-03-12, build cycle 12:15 ET)
- Added `_validation_artifact_status_line(...)` in `arw/validation.py` so persisted `validation-*.json` artifacts now expose a compact top-level `status_line` derived directly from copied-through `operator_summary` evidence plus gate pass/fail state.
- Locked regression coverage in `tests/test_validation_gate.py` for passed, failed-but-summary-present, and missing-summary fail-closed cases, revalidating with `python3 -m unittest tests/test_validation_gate.py`.
- Downstream delivery/reporting can now render one-glance validation state from a single persisted field instead of rejoining summary subfields.

#### Implementation Notes (2026-03-12, build cycle 14:15 ET)
- Added `render_validation_delivery_preamble(...)` in `arw/validation.py` so delivery/reporting code can consume a single persisted `validation-*.json` payload and emit a deterministic one-line operator preamble without reopening digest artifacts.
- The formatter fails closed on missing/blank `status_line` and, when present, appends the digest JSON/Markdown artifact basenames so the operator-facing line stays traceable to the exact scorecard pair.
- Added deterministic regression coverage in `tests/test_validation_gate.py` for the happy path (single-line preamble with artifact basenames) and the fail-closed path (missing status line returns an empty string).
- Revalidated via: `python3 -m unittest tests/test_validation_gate.py`.

#### Implementation Notes (2026-03-12, build cycle 16:15 ET)
- Wired `render_validation_delivery_preamble(...)` into the runner via `python3 -m arw.run --render-validation-preamble --validation-json-path <validation-*.json>`, giving ARW a deterministic CLI/reporting path that emits the final operator-facing scorecard line directly from persisted validation artifacts.
- Added CLI regression coverage in `tests/test_run_alert_dedup_cli.py` for the happy path (single rendered operator line with digest artifact basenames) and the fail-closed path (missing `status_line` returns exit code `2`).
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operator dry runs and recovery flows now use the persisted validation artifact as the single source for scorecard confirmation text.

#### Implementation Notes (2026-03-12, build cycle 18:15 ET)
- Added `make verify-scorecard-preamble` in `Makefile` as the deterministic operator shortcut that chains `make verify-scorecard-evidence` into `python3 -m arw.run --render-validation-preamble --validation-json-path <validation-*.json>`.
- Verified the chained dry run end-to-end, confirming one command now emits both the persisted validation artifact and the final fail-closed `ARW scorecard: ...` line.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the standard operator and recovery recipes now prefer the chained shortcut over separate validate/render steps.

#### Implementation Notes (2026-03-12, build cycle 20:15 ET)
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` for `make verify-scorecard-preamble`, proving the default chained recovery command emits a validation artifact plus final operator preamble from a seeded ARW run artifact in an isolated temp workspace.
- Hardened `Makefile` so the chained target invokes the same checked-in makefile during nested execution (`$(MAKE) -f $(lastword $(MAKEFILE_LIST)) ...`), fixing fail-closed behavior when operators run the shortcut from outside the repo root.
- Revalidated via: `python3 -m unittest tests/test_run_alert_dedup_cli.py tests/test_validation_gate.py`.

#### Implementation Notes (2026-03-13, build cycle 10:15 ET)
- Added digest CLI knob `--digest-as-of` in `arw/run.py` so ARW can evaluate digest freshness against an explicit ISO-8601 reference time instead of only wall-clock now.
- Threaded the override into `build_daily_digest(..., now=...)` in `arw/digest.py`, keeping the existing default behavior unchanged when no override is provided.
- Added deterministic operator shortcuts in `Makefile`:
  - `make verify-scorecard-preamble-freshness-fresh`
  - `make verify-scorecard-preamble-freshness-stale`
- Each target seeds a fixed smoke run in an isolated ARW-scoped subdirectory, generates a digest with a fixed `--digest-as-of`, validates the scorecard, and renders the final `ARW scorecard: ...` preamble so both sides of the freshness threshold are regression-checkable without hand-editing timestamps.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` for both fresh and stale targets, and revalidated with `python3 -m unittest tests/test_digest_freshness.py tests/test_run_alert_dedup_cli.py` plus both make targets.

#### Implementation Notes (2026-03-13, build cycle 12:15 ET)
- Added `make verify-scorecard-preamble-unstable-probe` in `Makefile`, which seeds four fixed smoke-run artifacts in `artifacts/arw/unstable-probe/` with a deterministic pass/fail/pass/fail sequence for `routing_smoke`, then validates and renders the final scorecard preamble from the persisted validation artifact.
- Locked the unstable-trend branch to a deterministic contract by generating the digest with `--trend-window 4`, `--trend-flip-threshold 2`, and `--digest-as-of 2026-03-12T13:30:00+00:00`, ensuring the emitted preamble reports `unstable_probes=1` without relying on organic history.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` that asserts the chained target returns `ARW scorecard:` with `freshness=fresh` and `unstable_probes=1`, and inspects the emitted digest JSON to confirm exactly one unstable probe (`routing_smoke`) is present.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators have a documented deterministic recipe for exercising the trend-gate/preamble branch during dry runs and recovery.

#### Implementation Notes (2026-03-13, build cycle 14:15 ET)
- Added `make verify-scorecard-preamble-warning-degraded` in `Makefile`, which seeds a fixed degraded smoke-run artifact in `artifacts/arw/warning-degraded/` with `counts.degraded=1` / `counts.fail=0`, then validates and renders the final scorecard preamble from the persisted validation artifact.
- Locked the degraded-warning branch to a deterministic contract by generating the digest with `--freshness-max-age-seconds 3600` and `--digest-as-of 2026-03-12T19:30:00+00:00`, ensuring the emitted preamble reports `severity=warning` with `freshness=fresh` instead of depending on stale-artifact degradation.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` that asserts the chained target returns `ARW scorecard:` with `severity=warning`, `freshness=fresh`, and `unstable_probes=0`, then inspects the emitted digest JSON to confirm `totals.degraded=1` and `totals.fail=0`.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators have a documented deterministic recipe for exercising the degraded-but-not-severe warning branch during dry runs and recovery.

#### Implementation Notes (2026-03-13, build cycle 16:15 ET)
- Added `make verify-scorecard-preamble-no-source` in `Makefile`, which creates an isolated `artifacts/arw/no-source/` scenario with no seeded run artifacts, then generates a digest, validates the scorecard, and renders the final preamble from the persisted validation artifact.
- Locked the zero-run branch to a deterministic contract by generating the digest with `--freshness-max-age-seconds 3600` and `--digest-as-of 2026-03-12T19:30:00+00:00`, ensuring the emitted digest carries fail-closed freshness evidence with `fresh=false`, `source_count=0`, and `reason=no_source_artifacts`.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` that asserts the chained target returns `ARW scorecard:` with `freshness=stale`, then inspects the emitted digest JSON to confirm `run_count=0`, `source_count=0`, and `reason=no_source_artifacts`.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators have a documented deterministic recipe for exercising the no-source freshness failure path separately from stale-but-present source artifacts.

#### Implementation Notes (2026-03-13, build cycle 18:15 ET)
- Added `make verify-scorecard-preamble-severe-failure` in `Makefile`, which seeds a fixed failed smoke-run artifact in `artifacts/arw/severe-failure/`, then generates a digest, validates the scorecard, and renders the final preamble from the persisted validation artifact.
- Locked the hard-fail branch to a deterministic contract by generating the digest with `--freshness-max-age-seconds 3600` and `--digest-as-of 2026-03-12T21:30:00+00:00`, ensuring the emitted preamble reports `severity=severe` with `freshness=fresh` and `failed_checks=none` without depending on stale artifacts or warning-only degradation.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` that asserts the chained target returns `ARW scorecard:` with `severity=severe`, then inspects the emitted digest JSON to confirm `totals.fail=1`, `totals.degraded=0`, and `operator_summary.severity=severe`.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators have a documented deterministic recipe for exercising the severe-failure preamble branch during dry runs and recovery.

#### Implementation Notes (2026-03-13, build cycle 20:15 ET)
- Corrected `arw/validation.py` so persisted validation-artifact `status_line` now reflects the actual validation-gate outcome instead of replaying the digest's embedded validation state. This closes the false-green hole where a failed scorecard gate could still render `validation=passed` in the final preamble.
- Added `make verify-scorecard-preamble-validation-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/validation-failed/` and then intentionally fails `--validate-scorecard` with a mismatched recipient to deterministically produce `failed_checks=recipient_verified`.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=recipient_verified`, while the persisted `validation-*.json` artifact records the same failure contract.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators can exercise the validation-failure branch on demand without corrupting real artifacts or waiting for a delivery incident.

#### Implementation Notes (2026-03-14, weekend mini-cycle 12:00 ET)
- Added deterministic operator shortcut `make verify-scorecard-preamble-send-evidence-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/send-evidence-failed/`, intentionally omits `--send-ref`, then validates and renders the final preamble from the persisted validation artifact.
- Locked the transport-evidence-loss branch to a deterministic contract by keeping recipient verification + channel confirmation healthy while forcing only `failed_checks=send_evidence_present`, so operators can distinguish send-proof loss from recipient mismatch.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=send_evidence_present`, while the persisted `validation-*.json` artifact records the same failure contract.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for send-evidence failure.

#### Implementation Notes (2026-03-15, weekend mini-cycle 12:00 ET)
- Added deterministic operator shortcut `make verify-scorecard-preamble-channel-confirmation-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/channel-confirmation-failed/`, intentionally omits `--confirmation-ref`, then validates and renders the final preamble from the persisted validation artifact.
- Locked the operator-acknowledgement-loss branch to a deterministic contract by keeping recipient verification + send evidence healthy while forcing only `failed_checks=channel_confirmation_present`, so operators can distinguish missing channel confirmation from transport/send-proof loss.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=channel_confirmation_present`, while the persisted `validation-*.json` artifact records the same failure contract.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for channel-confirmation failure.

#### Implementation Notes (2026-03-16, build cycle 10:15 ET)
- Added deterministic operator shortcut `make verify-scorecard-preamble-artifact-missing-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/artifact-missing-failed/`, intentionally deletes the generated digest Markdown artifact, then validates and renders the final preamble from the persisted validation artifact.
- Locked the missing-artifact branch to a deterministic contract by keeping recipient verification + send evidence + channel confirmation healthy while forcing only `failed_checks=artifact_present`, so operators can distinguish missing digest outputs from delivery-evidence loss.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=artifact_present`, while the persisted `validation-*.json` artifact records the same failure contract and the scenario directory contains no digest Markdown companion.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for artifact-presence failure.

#### Implementation Notes (2026-03-16, build cycle 12:15 ET)
- Added deterministic operator shortcut `make verify-scorecard-preamble-validation-evidence-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/validation-evidence-failed/`, then intentionally corrupts the digest Markdown operator-summary rationale line while keeping both digest artifacts present.
- Locked the malformed-evidence branch to a deterministic contract by keeping recipient verification, send evidence, channel confirmation, and artifact presence healthy while forcing only `failed_checks=validation_evidence_present`, so operators can distinguish missing proof inside artifacts from missing artifacts themselves.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records the same failure contract plus precise `digest_markdown/operator_summary/- status:` missing-evidence detail.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for malformed validation-evidence failure.

#### Implementation Notes (2026-03-16, build cycle 14:15 ET)
- Added `make verify-scorecard-preamble-alert-dedup-evidence-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-evidence-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally corrupts the alert Markdown dedup rationale line while keeping digest artifacts and delivery evidence healthy.
- Locked the alert-side malformed-evidence branch to a deterministic contract by passing explicit `--alert-json-path` and `--alert-markdown-path` into `--validate-scorecard`, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by severe-alert `dedup` proof loss instead of digest-side evidence corruption.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `alert_markdown/dedup/- fingerprint/cooldown/last_alert_at/reason:` missing-evidence detail.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for alert dedup evidence failure.

#### Implementation Notes (2026-03-16, build cycle 16:15 ET)
- Added `make verify-scorecard-preamble-alert-dedup-json-missing-fields-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-json-missing-fields-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally removes `dedup.reason` from the alert JSON while keeping digest artifacts, alert Markdown, and delivery evidence healthy.
- Locked the alert-side JSON-missing-fields branch to a deterministic contract by passing explicit `--alert-json-path` and `--alert-markdown-path` into `--validate-scorecard`, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by malformed severe-alert `dedup` JSON instead of Markdown rationale loss.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `alert_json/dedup/reason` missing-fields evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for alert dedup JSON field loss.

#### Implementation Notes (2026-03-16, build cycle 18:15 ET)
- Added `make verify-scorecard-preamble-alert-dedup-json-unreadable-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-json-unreadable-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally corrupts the alert JSON into a parse-failure payload while keeping digest artifacts, alert Markdown, and delivery evidence healthy.
- Locked the alert-side unreadable-artifact branch to a deterministic contract by passing explicit `--alert-json-path` and `--alert-markdown-path` into `--validate-scorecard`, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by unreadable severe-alert `dedup` JSON instead of JSON missing-fields or Markdown rationale loss.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `alert_json/dedup/*` missing-block evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for unreadable alert dedup JSON.

#### Implementation Notes (2026-03-16, build cycle 20:15 ET)
- Added `make verify-scorecard-preamble-alert-dedup-heading-missing-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/alert-dedup-heading-missing-failed/`, persists a severe immediate-alert JSON+Markdown pair, then intentionally replaces the alert Markdown `## Deduplication gate` heading while keeping the dedup rationale line, digest artifacts, and delivery evidence healthy.
- Locked the alert-side missing-heading branch to a deterministic contract by passing explicit `--alert-json-path` and `--alert-markdown-path` into `--validate-scorecard`, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by severe-alert dedup heading loss instead of JSON unreadable/missing-fields failures or Markdown rationale corruption.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `alert_markdown/dedup/## Deduplication gate` missing-heading evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for missing alert dedup headings.

#### Implementation Notes (2026-03-17, build cycle 10:15 ET)
- Added `make verify-scorecard-preamble-freshness-heading-missing-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/freshness-heading-missing-failed/`, then intentionally replaces the digest Markdown `## Digest freshness gate` heading while keeping the freshness rationale line, digest JSON, and delivery evidence healthy.
- Locked the digest-side freshness missing-heading branch to a deterministic contract by validating the corrupted digest through the normal `--validate-scorecard` + `--render-validation-preamble` path, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by freshness heading loss instead of missing rationale or no-source freshness outcomes.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `digest_markdown/freshness/## Digest freshness gate` missing-heading evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for digest freshness heading loss.

#### Implementation Notes (2026-03-17, build cycle 12:15 ET)
- Added `make verify-scorecard-preamble-freshness-rationale-missing-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/freshness-rationale-missing-failed/`, then intentionally corrupts the digest Markdown freshness rationale line while keeping the freshness heading, digest JSON, and delivery evidence healthy.
- Locked the digest-side freshness missing-rationale branch to a deterministic contract by validating the corrupted digest through the normal `--validate-scorecard` + `--render-validation-preamble` path, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by freshness rationale loss instead of missing-heading or no-source freshness outcomes.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `digest_markdown/freshness/- latest_run_age/max_age/source_count:` missing-rationale evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for digest freshness rationale loss.

#### Implementation Notes (2026-03-17, build cycle 14:15 ET)
- Added `make verify-scorecard-preamble-probe-trend-heading-missing-failed` in `Makefile`, which seeds the same deterministic unstable-probe scenario used by `verify-scorecard-preamble-unstable-probe` in `artifacts/arw/probe-trend-heading-missing-failed/`, then intentionally replaces the digest Markdown `## Probe stability trend gate` heading while keeping the trend rationale line, digest JSON, and delivery evidence healthy.
- Locked the digest-side probe-trend missing-heading branch to a deterministic contract by validating the corrupted digest through the normal `--validate-scorecard` + `--render-validation-preamble` path, so operators can isolate `failed_checks=validation_evidence_present` caused specifically by probe-trend heading loss instead of freshness or operator-summary evidence regressions.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, `failed_checks=validation_evidence_present`, and `unstable_probes=1`, while the persisted `validation-*.json` artifact records precise `digest_markdown/probe_trends/## Probe stability trend gate` missing-heading evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for digest probe-trend heading loss.

#### Implementation Notes (2026-03-22, build cycle 23:54 ET)
- Added deterministic operator shortcut `make verify-scorecard-preamble-probe-trend-rationale-missing-failed` in `Makefile`, which seeds the same unstable-probe scenario used by the existing probe-trend branch checks in `artifacts/arw/probe-trend-rationale-missing-failed/`, then intentionally corrupts the digest Markdown `- unstable probes:` rationale line while keeping the probe-trend heading, digest JSON, and delivery evidence healthy.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, `failed_checks=validation_evidence_present`, and `unstable_probes=1`, while the persisted `validation-*.json` artifact records precise `digest_markdown/probe_trends/- unstable probes:` missing-rationale evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for digest probe-trend rationale loss.

#### Implementation Notes (2026-03-16, build cycle 12:15 ET)
- Added `make verify-scorecard-preamble-validation-evidence-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/validation-evidence-failed/`, then intentionally corrupts the digest Markdown operator-summary `- status:` rationale line while keeping both digest artifacts present and delivery evidence healthy.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `digest_markdown/operator_summary/- status:` missing-rationale evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path documents a dedicated dry run for digest operator-summary rationale corruption separately from missing-artifact and delivery-evidence failures.

#### Implementation Notes (2026-03-22, weekend mini-cycle 00:08 ET)
- Added `make verify-scorecard-preamble-operator-summary-heading-missing-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/operator-summary-heading-missing-failed/`, then intentionally replaces the digest Markdown `## Operator summary` heading while keeping the `- status:` rationale line, digest JSON, and delivery evidence healthy.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `digest_markdown/operator_summary/## Operator summary` missing-heading evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so the validation-artifact-first operator path now documents a dedicated dry run for digest operator-summary heading loss.

#### Implementation Notes (2026-03-23, build cycle 10:15 ET)
- Added `make verify-scorecard-preamble-operator-summary-json-missing-fields-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/operator-summary-json-missing-fields-failed/`, then intentionally removes `operator_summary.failed_validation_checks` from the digest JSON while keeping the digest Markdown operator-summary section and delivery evidence healthy.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `digest_json/operator_summary/failed_validation_checks` missing-fields evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators can regression-check digest-side operator-summary JSON field loss separately from Markdown heading/rationale corruption and freshness/probe evidence regressions.

#### Implementation Notes (2026-03-23, build cycle 12:15 ET)
- Added `make verify-scorecard-preamble-operator-summary-json-missing-block-failed` in `Makefile`, which seeds a healthy fresh smoke run in `artifacts/arw/operator-summary-json-missing-block-failed/`, then intentionally removes the entire `operator_summary` block from the digest JSON while keeping the digest Markdown operator-summary section and delivery evidence healthy.
- Added make-level regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `digest_json/operator_summary/operator_summary` missing-block evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators can regression-check digest-side operator-summary JSON block loss separately from single-field loss, Markdown heading/rationale corruption, and freshness/probe evidence regressions.

## Improvement Item 6 — Suppressed Severe Alert Visibility Gate

### Problem
ARW correctly suppresses duplicate severe alerts inside the cooldown window, but the daily digest and operator summary do not currently surface that suppression history as explicit evidence. Operators can miss the fact that a severe condition is persisting quietly under dedup, which weakens at-a-glance trust in the scorecard.

### Acceptance Criteria
- [x] Add deterministic suppressed-alert rollup for the digest window from persisted `arw-dedup-suppressed-*.json` artifacts.
- [x] Emit a `suppressed_alerts` JSON block in the digest containing `count`, `latest_suppressed_at`, `active_fingerprints`, and compact per-alert reasons.
- [x] Render a Markdown section `## Suppressed severe alert visibility` with concise rationale (`count/latest_suppressed_at/active_fingerprints`).
- [x] Promote suppressed-alert visibility into `operator_summary` so the one-line status can report whether severe issues are currently being dedup-suppressed.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown suppressed-alert evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no suppressed alerts, one suppressed severe alert inside window, multiple suppressed alerts with stable fingerprint collapsing, and missing-heading / missing-rationale evidence failures.
  - 2026-03-24 status: covered no-suppressed and repeated-fingerprint rollup behavior in `tests/test_digest_format.py`, plus validation-gate fail-closed coverage for missing suppressed-alert JSON block and missing-rationale markdown evidence in `tests/test_validation_gate.py`; missing-heading CLI-path coverage remained open until the follow-on make-level branch check landed.
  - 2026-03-24 build cycle 16:15 ET: closed the remaining happy-path rollup coverage gap in `tests/test_digest_format.py` by locking both the empty-window contract (`reason=no_suppressed_alerts`) and the single in-window suppressed severe alert contract (`count=1`, `latest_suppressed_at`, fingerprint preservation) directly against `load_suppressed_alert_rollup(...)`.
  - 2026-03-24 build cycle 12:15 ET: added make-level CLI regression coverage in `tests/test_run_alert_dedup_cli.py` plus `make verify-scorecard-preamble-suppressed-alert-heading-missing-failed`, proving the final preamble fails closed on digest-side `## Suppressed severe alert visibility` heading loss while preserving `suppressed_severe_alerts=1` in the copied-through status line.
  - 2026-03-24 build cycle 14:15 ET: added the matching make-level rationale-loss branch via `make verify-scorecard-preamble-suppressed-alert-rationale-missing-failed`, extended `tests/test_run_alert_dedup_cli.py` to assert precise `missing_rationale` evidence for `- count/latest_suppressed_at/active_fingerprints:`, and documented the operator recovery path in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`.
  - 2026-03-24 build cycle 18:15 ET: added the missing happy-path CLI branch via `make verify-scorecard-preamble-suppressed-alert-present`, then locked `tests/test_run_alert_dedup_cli.py` to prove the rendered preamble stays green while surfacing `suppressed_severe_alerts=3`, raw suppressed count `3`, collapsed active fingerprints `2`, and the digest Markdown visibility section.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent `arw-dedup-suppressed-*.json` artifacts and returns `{count, latest_suppressed_at, active_fingerprints, suppressed_alerts}` for the digest window.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_run_alert_dedup_cli.py` for empty vs populated suppressed-alert rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `suppressed_alerts` evidence block and decide whether operator-summary status should expose a count (`suppressed_severe_alerts=N`) or a binary state (`suppressed_severe_alerts=present`).

### Output Contract Draft (2026-03-23)
- Daily digests will emit a deterministic top-level `suppressed_alerts` JSON block:
  - `count`: integer count of suppressed severe-alert artifacts inside the digest window
  - `latest_suppressed_at`: ISO-8601 timestamp of the newest suppressed artifact, or `""` when none exist
  - `active_fingerprints`: sorted list of unique alert fingerprints still represented by suppressed artifacts in-window
  - `suppressed_alerts`: compact per-artifact list containing `{fingerprint, suppressed_at, reason}`
  - `reason`: `no_suppressed_alerts` when `count=0`, otherwise `suppressed_alerts_present`
- Digest Markdown will render a new section `## Suppressed severe alert visibility` with rationale line prefix:
  - `- count/latest_suppressed_at/active_fingerprints:`
- Operator summary will expose a count, not a binary flag, so the one-line status becomes strictly more informative without opening another section:
  - append `; suppressed_severe_alerts=<count>` to `operator_summary.status_line`
  - persist `suppressed_severe_alert_count` in `operator_summary`
  - persist `suppressed_alert_visibility_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `suppressed_alerts` is required but missing any of `count`, `latest_suppressed_at`, `active_fingerprints`, `suppressed_alerts`, or `reason`
  - digest Markdown must fail closed when either `## Suppressed severe alert visibility` or `- count/latest_suppressed_at/active_fingerprints:` is missing
- Collapse rule for repeated identical suppressions:
  - `count` reflects raw suppressed artifacts in-window
  - `active_fingerprints` reflects unique fingerprints only
  - `suppressed_alerts` preserves one compact entry per artifact so operators can still inspect repeated suppressions without losing recency evidence

### Next Implementation Step (2026-03-23, build cycle 18:15 ET)
- [x] Extend `arw/digest.py` with a pure helper that loads `arw-dedup-suppressed-*.json` artifacts inside the digest window and returns the locked `suppressed_alerts` block before wiring it into digest JSON/Markdown rendering.

### Implementation Notes (2026-03-23, build cycle 20:15 ET)
- Added `load_suppressed_alert_rollup(...)` in `arw/digest.py` to load in-window `arw-dedup-suppressed-*.json` artifacts, ignore malformed/out-of-window records, preserve raw suppressed-artifact count, and collapse `active_fingerprints` to a sorted unique set.
- Wired the resulting `suppressed_alerts` block into emitted digest JSON plus a new Markdown section `## Suppressed severe alert visibility`, including the locked rationale prefix `- count/latest_suppressed_at/active_fingerprints:` and compact per-artifact fingerprint/reason lines.
- Promoted suppressed-alert visibility into `operator_summary` by appending `suppressed_severe_alerts=<count>` to the one-line status and persisting `suppressed_severe_alert_count` / `suppressed_alert_visibility_present` for downstream consumers.
- Added focused regression coverage in `tests/test_digest_format.py` for populated suppressed-alert markdown rendering and rollup behavior that keeps raw count while collapsing repeated fingerprints.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py`.

### Implementation Notes (2026-03-24, build cycle 10:15 ET)
- Extended `inspect_validation_evidence(...)` in `arw/validation.py` to fail closed when digest JSON omits `suppressed_alerts` or digest Markdown omits either `## Suppressed severe alert visibility` or `- count/latest_suppressed_at/active_fingerprints:`.
- Updated `tests/test_validation_gate.py` fixture digests to include the new suppressed-alert visibility contract so validation coverage now exercises the normal pass path with Item 6 enabled.
- Added focused regression coverage for two new fail-closed branches: missing digest `suppressed_alerts` JSON block and missing suppressed-alert visibility rationale line.
- Revalidated via: `python3 -m unittest tests/test_validation_gate.py tests/test_digest_format.py`.

## Improvement Item 7 — Validation Drift Visibility Gate

### Problem
ARW fails closed when a scorecard validation check is missing, but it still treats each run in isolation. Operators cannot quickly tell when the same validation failure keeps reappearing across consecutive build cycles, which weakens triage because chronic proof loss looks the same as a one-off incident.

### Acceptance Criteria
- [x] Add deterministic validation-drift rollup for the recent scorecard window from persisted `validation-*.json` artifacts.
- [x] Emit a `validation_drift` JSON block in the digest containing `count`, `latest_failed_at`, `active_failed_checks`, and compact per-artifact failure reasons.
- [x] Render a Markdown section `## Validation drift visibility` with concise rationale (`count/latest_failed_at/active_failed_checks`).
- [x] Promote validation drift into `operator_summary` so the one-line status can report `validation_drift_failures=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown validation-drift evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no failed validation artifacts in-window, one failed validation artifact, repeated failures collapsing to unique `active_failed_checks`, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Implementation Notes (2026-03-25, build cycle 10:15 ET)
- Added `load_validation_drift_rollup(...)` in `arw/digest.py` to load failed `validation-*.json` artifacts inside the digest window, preserve raw failure count, collapse repeated `failed_checks` into sorted `active_failed_checks`, and ignore passed/out-of-window artifacts.
- Wired the resulting `validation_drift` block into emitted digest JSON plus a new Markdown section `## Validation drift visibility`, including the locked rationale prefix `- count/latest_failed_at/active_failed_checks:` and compact per-artifact failure lines.
- Promoted validation drift into `operator_summary` by appending `validation_drift_failures=<count>` to the one-line status and persisting `validation_drift_failure_count` / `validation_drift_present` for downstream consumers.
- Extended `arw/validation.py` so evidence inspection now fails closed when digest JSON omits `validation_drift` or digest Markdown omits either `## Validation drift visibility` or `- count/latest_failed_at/active_failed_checks:`.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated validation-drift rendering, repeated-failure collapse behavior, and missing-block / missing-rationale fail-closed branches.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent `validation-*.json` artifacts and returns `{count, latest_failed_at, active_failed_checks, failures}` for the digest window.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for empty vs populated validation-drift rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `validation_drift` evidence block and decide whether operator-summary status should expose a count (`validation_drift_failures=N`) or a binary state (`validation_drift_failures=present`).

### Output Contract Draft (2026-03-25)
- Daily digests will emit a deterministic top-level `validation_drift` JSON block:
  - `count`: integer count of failed `validation-*.json` artifacts inside the digest window
  - `latest_failed_at`: ISO-8601 timestamp of the newest failed validation artifact, or `""` when none exist
  - `active_failed_checks`: sorted list of unique failed validation checks still represented in-window
  - `failures`: compact per-artifact list containing `{failed_at, failed_checks, reason, status_line}`
  - `reason`: `no_validation_failures` when `count=0`, otherwise `validation_failures_present`
- Digest Markdown will render a new section `## Validation drift visibility` with rationale line prefix:
  - `- count/latest_failed_at/active_failed_checks:`
- Operator summary will expose a count, not a binary flag, so the one-line status stays scan-friendly while surfacing chronic proof loss:
  - append `; validation_drift_failures=<count>` to `operator_summary.status_line`
  - persist `validation_drift_failure_count` in `operator_summary`
  - persist `validation_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `validation_drift` is missing any of `count`, `latest_failed_at`, `active_failed_checks`, `failures`, or `reason`
  - digest Markdown must fail closed when either `## Validation drift visibility` or `- count/latest_failed_at/active_failed_checks:` is missing
- Collapse rule for repeated chronic failures:
  - `count` reflects raw failed validation artifacts in-window
  - `active_failed_checks` reflects unique failed checks only
  - `failures` preserves one compact entry per artifact so operators can still inspect repeated proof loss without losing recency evidence

## Improvement Item 8 — Alert Escalation Streak Gate

### Problem
ARW surfaces duplicate severe-alert suppression and validation drift, but it still does not explicitly show when the same severe condition has persisted across multiple consecutive build cycles. Operators can see that alerts were suppressed, yet still miss when a chronic severe incident has crossed from noise-reduction territory into escalation territory.

### Acceptance Criteria
- [x] Add deterministic severe-alert streak computation over recent `arw-alert-*.json` and `arw-dedup-suppressed-*.json` artifacts using stable alert fingerprints.
- [x] Emit an `alert_escalation` JSON block in the digest containing `longest_active_streak`, `active_fingerprints`, `latest_severe_at`, and compact per-fingerprint streak details.
- [x] Render a Markdown section `## Alert escalation streak gate` with concise rationale (`longest_active_streak/latest_severe_at/active_fingerprints`).
- [x] Promote alert escalation into `operator_summary` so the one-line status can report `alert_escalation_streak=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown alert-escalation evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no active severe streak, one repeated severe fingerprint spanning alert+suppressed artifacts, multiple fingerprints with longest-streak selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent severe alert + suppressed-alert artifacts and returns `{longest_active_streak, latest_severe_at, active_fingerprints, streaks}` for the digest window.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for empty vs populated alert-escalation rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `alert_escalation` evidence block and decide whether operator-summary status should expose the longest streak count (`alert_escalation_streak=N`) or a binary state (`alert_escalation_streak=present`).

### Output Contract Draft (2026-03-25, build cycle 14:15 ET)
- Daily digests emit a deterministic top-level `alert_escalation` JSON block:
  - `longest_active_streak`: integer longest in-window severe-artifact streak for any active fingerprint
  - `latest_severe_at`: ISO-8601 timestamp of the newest severe alert/suppressed artifact, or `""` when none exist
  - `active_fingerprints`: sorted list of unique severe fingerprints still active in-window
  - `streaks`: compact per-fingerprint list containing `{fingerprint, streak_count, latest_severe_at, sources, events}`
  - `reason`: `no_active_severe_streaks` when no severe artifacts are in-window, otherwise `active_severe_streaks_present`
- Digest Markdown renders `## Alert escalation streak gate` with rationale prefix:
  - `- longest_active_streak/latest_severe_at/active_fingerprints:`
- Operator summary exposes the longest streak count, not a binary flag:
  - append `; alert_escalation_streak=<count>` to `operator_summary.status_line`
  - persist `alert_escalation_streak` in `operator_summary`
  - persist `alert_escalation_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON fails closed when `alert_escalation` is missing any of `longest_active_streak`, `latest_severe_at`, `active_fingerprints`, `streaks`, or `reason`
  - digest Markdown fails closed when either `## Alert escalation streak gate` or `- longest_active_streak/latest_severe_at/active_fingerprints:` is missing

### Implementation Notes (2026-03-25, build cycle 14:15 ET)
- Added `load_alert_escalation_rollup(...)` in `arw/digest.py` to combine in-window `arw-alert-*.json` and `arw-dedup-suppressed-*.json` artifacts into per-fingerprint severe streaks, longest-streak selection, and latest severe-event timestamps.
- Wired the resulting `alert_escalation` block into digest JSON plus a new Markdown section `## Alert escalation streak gate`, including the locked rationale prefix `- longest_active_streak/latest_severe_at/active_fingerprints:` and compact per-fingerprint streak lines.
- Promoted alert escalation into `operator_summary` by appending `alert_escalation_streak=<count>` to the one-line status and persisting `alert_escalation_streak` / `alert_escalation_present` for downstream consumers.
- Extended `arw/validation.py` so evidence inspection now fails closed when digest JSON omits `alert_escalation` or digest Markdown omits either the alert-escalation heading or rationale line.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated alert-escalation rendering, alert+suppressed streak rollups, and missing-block / missing-rationale fail-closed branches.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

## Improvement Item 9 — Missing Probe Coverage Drift Gate

### Problem
ARW summarizes probe outcomes that did run, but it still does not explicitly surface when an expected probe disappears from recent artifacts altogether. That leaves a blind spot where reliability coverage can silently shrink while the digest still looks clean because absent probes never contribute failures, instability, or severe-alert evidence.

### Acceptance Criteria
- [x] Add deterministic expected-probe coverage evaluation over recent run artifacts using a locked set of expected probe names.
- [x] Emit a `probe_coverage_drift` JSON block in the digest containing `missing_probe_count`, `missing_probes`, `latest_seen_at_by_probe`, and compact per-probe absence reasons.
- [x] Render a Markdown section `## Missing probe coverage drift gate` with concise rationale (`missing_probe_count/missing_probes/latest_seen_at`).
- [x] Promote probe coverage drift into `operator_summary` so the one-line status can report `missing_probes=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown probe-coverage evidence is required but missing or malformed.
- [x] Add deterministic tests covering: full expected coverage, one missing expected probe, multiple missing probes with mixed recency, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{missing_probe_count, missing_probes, latest_seen_at_by_probe, probes}` for a supplied expected-probe set.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for full-vs-missing probe coverage drift.

### Smallest First Step
- [x] Lock the expected-probe source of truth and the output contract for the digest-side `probe_coverage_drift` evidence block so ARW can distinguish a genuinely quiet probe from a silently missing one.

### Output Contract Draft (2026-03-25, build cycle 16:15 ET)
- Daily digests emit a deterministic top-level `probe_coverage_drift` JSON block:
  - `missing_probe_count`: integer count of expected probes not seen in-window
  - `missing_probes`: sorted list of expected probe names absent from all in-window run artifacts
  - `latest_seen_at_by_probe`: object mapping each expected probe name to its newest observed run timestamp or `""` when never seen in-window
  - `probes`: compact per-probe list containing `{probe_name, seen, latest_seen_at, reason}`
  - `reason`: `full_probe_coverage` when `missing_probe_count=0`, otherwise `missing_probe_coverage_detected`
- Digest Markdown renders `## Missing probe coverage drift gate` with rationale prefix:
  - `- missing_probe_count/missing_probes/latest_seen_at:`
- Operator summary exposes the missing-probe count, not a binary flag:
  - append `; missing_probes=<count>` to `operator_summary.status_line`
  - persist `missing_probe_count` in `operator_summary`
  - persist `probe_coverage_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON fails closed when `probe_coverage_drift` is missing any of `missing_probe_count`, `missing_probes`, `latest_seen_at_by_probe`, `probes`, or `reason`
  - digest Markdown fails closed when either `## Missing probe coverage drift gate` or `- missing_probe_count/missing_probes/latest_seen_at:` is missing

### Implementation Notes (2026-03-25, build cycle 18:15 ET)
- Locked `EXPECTED_PROBE_NAMES` in `arw/digest.py` from the current ARW probe registry and added `load_probe_coverage_drift_rollup(...)` to evaluate in-window run artifacts, preserving `latest_seen_at_by_probe` while fail-closing on any expected probe absent from the digest window.
- Wired the resulting `probe_coverage_drift` block into emitted digest JSON plus a new Markdown section `## Missing probe coverage drift gate`, including the rationale prefix `- missing_probe_count/missing_probes/latest_seen_at:` and per-probe `seen/latest_seen_at/reason` lines for operator triage.
- Promoted probe coverage drift into `operator_summary` by appending `missing_probes=<count>` to the one-line status and persisting `missing_probe_count` / `probe_coverage_drift_present` for downstream consumers.
- Extended `arw/validation.py` so evidence inspection now fails closed when digest JSON omits `probe_coverage_drift` or digest Markdown omits either the probe-coverage heading or rationale line, and propagated `missing_probe_count` into copied-through operator-summary evidence.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for missing-probe rollups, markdown rendering, missing-block fail-closed behavior, and missing-rationale validation failures.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

## Improvement Item 10 — Severity Mix Drift Gate

### Problem
ARW surfaces severe streaks, validation drift, and missing probe coverage, but it still does not explicitly show when the digest window is filling up with repeated `warning` / degraded outcomes that never cross the severe-alert threshold. That leaves a blind spot where operator trust can erode through chronic degraded churn while the scorecard still looks less urgent than it really is.

### Acceptance Criteria
- [x] Add deterministic severity-mix rollup for recent run artifacts covering healthy, warning, and severe outcomes in the digest window.
- [x] Emit a `severity_mix_drift` JSON block in the digest containing `run_count`, `healthy_count`, `warning_count`, `severe_count`, `warning_ratio`, and compact per-run severity evidence.
- [x] Render a Markdown section `## Severity mix drift gate` with concise rationale (`warning_count/severe_count/run_count/warning_ratio`).
- [x] Promote severity-mix drift into `operator_summary` so the one-line status can report `warning_runs=<count>` and `warning_ratio=<ratio>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown severity-mix evidence is required but missing or malformed.
- [x] Add deterministic tests covering: all-healthy window, warning-heavy window, mixed warning+severe window, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{run_count, healthy_count, warning_count, severe_count, warning_ratio, runs}` for the digest window.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for all-healthy vs warning-heavy severity-mix rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `severity_mix_drift` evidence block and decide whether operator-summary status should expose only raw warning count or both count + ratio.

### Output Contract Draft (2026-03-26, build cycle 10:15 ET)
- Daily digests emit a deterministic top-level `severity_mix_drift` JSON block:
  - `run_count`: integer number of in-window run artifacts included in the digest
  - `healthy_count`: integer count of runs with `fail=0` and `degraded=0`
  - `warning_count`: integer count of runs with `degraded>0` and `fail=0`
  - `severe_count`: integer count of runs with `fail>0`
  - `warning_ratio`: rounded warning share of the window (`warning_count / run_count`, 3 decimals, `0.0` when empty)
  - `runs`: compact per-run list containing `{finished_at, suite, severity, pass_count, warning_count, severe_count, reason}`
  - `reason`: `warning_heavy_window` when warning runs are present, otherwise `all_healthy_or_severe_only_window`
- Digest Markdown renders `## Severity mix drift gate` with rationale prefix:
  - `- warning_count/severe_count/run_count/warning_ratio:`
- Operator summary exposes both warning count and ratio:
  - append `; warning_runs=<count>; warning_ratio=<ratio>` to `operator_summary.status_line`
  - persist `warning_run_count` and `warning_ratio` in `operator_summary`
  - persist `severity_mix_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON fails closed when `severity_mix_drift` is missing any of `run_count`, `healthy_count`, `warning_count`, `severe_count`, `warning_ratio`, `runs`, or `reason`
  - digest Markdown fails closed when either `## Severity mix drift gate` or `- warning_count/severe_count/run_count/warning_ratio:` is missing

### Implementation Notes (2026-03-26, build cycle 10:15 ET)
- Added `load_severity_mix_drift_rollup(...)` in `arw/digest.py` to classify each in-window run as `healthy`, `warning`, or `severe` from persisted run `counts`, compute a 3-decimal `warning_ratio`, and preserve compact per-run evidence for operator triage.
- Wired the resulting `severity_mix_drift` block into emitted digest JSON plus a new Markdown section `## Severity mix drift gate`, including the locked rationale prefix `- warning_count/severe_count/run_count/warning_ratio:` and per-run severity evidence lines.
- Promoted severity-mix drift into `operator_summary` by appending `warning_runs=<count>; warning_ratio=<ratio>` to the one-line status and persisting `warning_run_count` / `warning_ratio` / `severity_mix_drift_present` for downstream consumers.
- Extended `arw/validation.py` so evidence inspection now fails closed when digest JSON omits `severity_mix_drift`, digest `operator_summary` omits its warning fields, or digest Markdown omits either the severity-mix heading or rationale line.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for warning-heavy markdown rendering, mixed healthy/warning/severe rollups, missing-block validation failure, and missing-rationale validation failure.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

## Improvement Item 11 — Unknown Outcome Drift Gate

### Problem
ARW currently summarizes healthy, warning, and severe runs, but it still does not explicitly surface when probe artifacts start carrying `unknown` outcomes or malformed counts that prevent clean severity classification. That creates a blind spot where reliability coverage can quietly degrade while the digest still looks cleaner than it should because unknown probe states are neither counted as warning/severe nor highlighted as validation evidence drift.

### Acceptance Criteria
- [x] Add deterministic unknown-outcome rollup for recent run artifacts covering per-run `unknown` totals and affected probes in the digest window.
- [x] Emit an `unknown_outcome_drift` JSON block in the digest containing `run_count`, `unknown_run_count`, `unknown_probe_count`, `latest_unknown_at`, and compact per-run evidence.
- [x] Render a Markdown section `## Unknown outcome drift gate` with concise rationale (`unknown_run_count/unknown_probe_count/latest_unknown_at`).
- [x] Promote unknown-outcome drift into `operator_summary` so the one-line status can report `unknown_runs=<count>` and `unknown_probes=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown unknown-outcome evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no unknown outcomes, one run with a single unknown probe, repeated unknowns across runs, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{run_count, unknown_run_count, unknown_probe_count, latest_unknown_at, runs}` for the digest window.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for empty vs populated unknown-outcome drift rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `unknown_outcome_drift` evidence block and decide whether operator-summary status should expose just unknown-run count or both unknown runs and distinct unknown probes.

### Output Contract Draft (2026-03-26, build cycle 12:15 ET)
- Daily digests emit a deterministic top-level `unknown_outcome_drift` JSON block:
  - `run_count`: integer number of in-window run artifacts included in the digest
  - `unknown_run_count`: integer number of runs containing at least one probe with `unknown > 0`
  - `unknown_probe_count`: integer number of distinct probe names that showed `unknown > 0` in-window
  - `latest_unknown_at`: ISO-8601 timestamp of the newest run containing unknown outcomes, or `""` when none exist
  - `runs`: compact per-run list containing `{finished_at, suite, unknown_count, unknown_probes, reason}`
  - `reason`: `unknown_outcomes_present` when any run contains unknown outcomes, otherwise `no_unknown_outcomes`
- Digest Markdown renders `## Unknown outcome drift gate` with rationale prefix:
  - `- unknown_run_count/unknown_probe_count/latest_unknown_at:`
- Operator summary exposes both unknown-run and unknown-probe counts:
  - append `; unknown_runs=<count>; unknown_probes=<count>` to `operator_summary.status_line`
  - persist `unknown_run_count` and `unknown_probe_count` in `operator_summary`
  - persist `unknown_outcome_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON fails closed when `unknown_outcome_drift` is missing any of `run_count`, `unknown_run_count`, `unknown_probe_count`, `latest_unknown_at`, `runs`, or `reason`
  - digest `operator_summary` fails closed when the new unknown-run/probe fields are missing
  - digest Markdown fails closed when either `## Unknown outcome drift gate` or `- unknown_run_count/unknown_probe_count/latest_unknown_at:` is missing

### Implementation Notes (2026-03-26, build cycle 14:15 ET)
- Added `load_unknown_outcome_drift_rollup(...)` in `arw/digest.py` to scan in-window run artifacts for probe-level `status=unknown` evidence, preserve compact per-run unknown probe details, and roll distinct unknown probe names into `unknown_probe_count`.
- Wired the resulting `unknown_outcome_drift` block into emitted digest JSON plus a new Markdown section `## Unknown outcome drift gate`, including the locked rationale prefix `- unknown_run_count/unknown_probe_count/latest_unknown_at:` and per-run unknown probe evidence lines.
- Promoted unknown-outcome drift into `operator_summary` by appending `unknown_runs=<count>; unknown_probes=<count>` to the one-line status and persisting `unknown_run_count` / `unknown_probe_count` / `unknown_outcome_drift_present` for downstream consumers.
- Extended `arw/validation.py` so evidence inspection now fails closed when digest JSON omits `unknown_outcome_drift`, digest `operator_summary` omits its unknown-run/probe fields, or digest Markdown omits either the unknown-outcome heading or rationale line.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated unknown-outcome rendering, unknown-run/probe rollups, missing-block validation failure, and missing-rationale validation failure.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

## Improvement Item 12 — Probe Runtime Drift Gate

### Problem
ARW now highlights outcome drift, missing coverage, and unknown probe states, but it still does not explicitly surface when probes remain green while their runtime keeps climbing. That leaves a blind spot where reliability can degrade through chronic latency inflation before failures or degraded counts trip any existing gate.

### Acceptance Criteria
- [x] Add deterministic probe-runtime rollup for recent run artifacts using per-probe duration evidence already persisted by ARW runs.
- [x] Emit a `probe_runtime_drift` JSON block in the digest containing `slow_probe_count`, `slow_probes`, `latest_slow_at`, and compact per-probe/runtime evidence.
- [x] Render a Markdown section `## Probe runtime drift gate` with concise rationale (`slow_probe_count/slow_probes/latest_slow_at`).
- [x] Promote runtime drift into `operator_summary` so the one-line status can report `slow_probes=<count>` and `slowest_probe_ms=<duration>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown runtime-drift evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no slow probes, one slow probe, repeated slow probes with stable threshold handling, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Inspect the current run-artifact contract in `arw/run.py` / fixture artifacts to lock which per-probe duration field is already stable enough for digest consumption.
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{slow_probe_count, slow_probes, latest_slow_at, probes}` for a supplied runtime threshold.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_runtime_drift` evidence block and choose whether the default threshold should be a single global runtime ceiling or a per-probe threshold map.

### Output Contract Draft (2026-03-26, build cycle 16:15 ET)
- Daily digests will emit a deterministic top-level `probe_runtime_drift` JSON block:
  - `slow_probe_count`: integer count of distinct probes exceeding the runtime threshold in-window
  - `slow_probes`: sorted list of probe names that crossed the threshold in-window
  - `latest_slow_at`: ISO-8601 timestamp of the newest run containing a slow probe, or `""` when none exist
  - `slowest_probe_ms`: integer highest observed runtime among in-window slow probes, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, latest_slow_at, slowest_runtime_ms, threshold_ms, run_count, reason}`
  - `reason`: `slow_probes_present` when any probe crosses threshold, otherwise `no_slow_probes`
- Digest Markdown will render a new section `## Probe runtime drift gate` with rationale line prefix:
  - `- slow_probe_count/slow_probes/latest_slow_at:`
- Operator summary will expose both count and worst-case runtime:
  - append `; slow_probes=<count>; slowest_probe_ms=<duration>` to `operator_summary.status_line`
  - persist `slow_probe_count` and `slowest_probe_ms` in `operator_summary`
  - persist `probe_runtime_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_runtime_drift` is missing any of `slow_probe_count`, `slow_probes`, `latest_slow_at`, `slowest_probe_ms`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new runtime-drift summary fields are missing
  - digest Markdown must fail closed when either `## Probe runtime drift gate` or `- slow_probe_count/slow_probes/latest_slow_at:` is missing

### Implementation Notes (2026-03-26, build cycle 18:15 ET)
- Closed the contract gap by persisting stable per-probe `evidence.runtime_ms` in live ARW run artifacts via timed probe execution in `arw/probes.py`, so runtime drift now reads a real artifact field instead of depending on ad hoc latency strings.
- Added `--probe-runtime-threshold-ms` to `arw/run.py` and implemented `load_probe_runtime_drift_rollup(...)` in `arw/digest.py`, which scans in-window run artifacts for `runtime_ms`/`duration_ms`, emits deterministic `probe_runtime_drift` JSON, and preserves per-probe `latest_slow_at`, `slowest_runtime_ms`, `threshold_ms`, and `run_count` evidence.
- Wired the new rollup into digest Markdown (`## Probe runtime drift gate`) and `operator_summary` so the one-line status now reports `slow_probes=<count>` and `slowest_probe_ms=<duration>` alongside the existing drift gates.
- Extended `arw/validation.py` so digest JSON, digest Markdown, and digest `operator_summary` all fail closed when probe-runtime drift evidence is missing.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated runtime-drift rendering, rollup behavior, and missing-block validation failures, then revalidated with `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.
### Implementation Notes (2026-03-26, build cycle 20:15 ET)
- Added deterministic operator shortcuts `make verify-scorecard-preamble-probe-runtime-heading-missing-failed` and `make verify-scorecard-preamble-probe-runtime-rationale-missing-failed`, each seeding a healthy smoke run with `runtime_ms=1800`, generating the digest with `--probe-runtime-threshold-ms 1000`, and then corrupting exactly one runtime-drift Markdown contract branch while keeping digest JSON and delivery evidence healthy.
- Added make-level CLI regression coverage in `tests/test_run_alert_dedup_cli.py` asserting the rendered preamble reports `gate=failed`, `validation=failed`, and `failed_checks=validation_evidence_present`, while the persisted `validation-*.json` artifact records precise `probe_runtime_drift` missing-heading vs missing-rationale evidence.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators now have documented deterministic recipes for exercising probe-runtime drift evidence loss during dry runs and recovery.
- Revalidated via: `python3 -m unittest tests/test_run_alert_dedup_cli.py`.

## Improvement Item 14 — Delivery Latency Drift Gate

### Problem
ARW validates that scorecard artifacts, send evidence, and channel confirmations exist, but it still does not explicitly surface when the end-to-end delivery path is getting slower across recent build cycles. That leaves a blind spot where operators can technically satisfy the validation gate while still missing that scorecards are arriving later and later, which weakens trust in the watchtower's usefulness during active incidents.

### Acceptance Criteria
- [x] Add deterministic delivery-latency rollup for recent `validation-*.json` artifacts using persisted send and confirmation timestamps where available.
- [x] Emit a `delivery_latency_drift` JSON block in the digest containing `slow_delivery_count`, `latest_slow_delivery_at`, `max_delivery_latency_seconds`, `slowest_delivery_seconds`, and compact per-artifact evidence.
- [x] Render a Markdown section `## Delivery latency drift gate` with concise rationale (`slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds`).
- [x] Promote delivery latency drift into `operator_summary` so the one-line status can report `slow_deliveries=<count>` and `slowest_delivery_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown delivery-latency evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no slow deliveries, one slow delivery, repeated slow deliveries with threshold-edge handling, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Inspect the current `validation-*.json` contract in `arw/validation.py` and fixture artifacts to lock which delivery timestamps are already stable enough for digest consumption.
- [x] Implement a pure helper in `arw/digest.py` that loads recent validation artifacts and returns `{slow_delivery_count, latest_slow_delivery_at, max_delivery_latency_seconds, slowest_delivery_seconds, deliveries}` for a supplied latency threshold.

### Smallest First Step
- [x] Lock the output contract for the digest-side `delivery_latency_drift` evidence block and choose whether the default threshold should measure artifact-to-send time only or full artifact-to-confirmation latency.

### Output Contract Draft (2026-03-27, build cycle 16:15 ET)
- Daily digests will emit a deterministic top-level `delivery_latency_drift` JSON block:
  - `slow_delivery_count`: integer count of validation artifacts whose delivery latency exceeds the configured threshold in-window
  - `latest_slow_delivery_at`: ISO-8601 timestamp of the newest slow-delivery validation artifact, or `""` when none exist
  - `max_delivery_latency_seconds`: integer configured latency threshold used for evaluation
  - `slowest_delivery_seconds`: integer worst observed in-window latency above the threshold, or `0` when none exist
  - `deliveries`: compact per-artifact list containing `{validated_at, send_started_at, confirmation_at, delivery_latency_seconds, reason}`
  - `reason`: `slow_deliveries_present` when any validation artifact exceeds threshold, otherwise `no_slow_deliveries`
- Digest Markdown will render a new section `## Delivery latency drift gate` with rationale line prefix:
  - `- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:`
- Operator summary will expose both count and worst-case latency:
  - append `; slow_deliveries=<count>; slowest_delivery_s=<seconds>` to `operator_summary.status_line`
  - persist `slow_delivery_count` and `slowest_delivery_seconds` in `operator_summary`
  - persist `delivery_latency_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `delivery_latency_drift` is missing any of `slow_delivery_count`, `latest_slow_delivery_at`, `max_delivery_latency_seconds`, `slowest_delivery_seconds`, `deliveries`, or `reason`
  - digest `operator_summary` must fail closed when the new delivery-latency summary fields are missing
  - digest Markdown must fail closed when either `## Delivery latency drift gate` or `- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:` is missing

### Implementation Notes (2026-03-27, build cycle 18:15 ET)
- Added `load_delivery_latency_drift_rollup(...)` in `arw/digest.py` so ARW now scans in-window `validation-*.json` artifacts, measures delivery latency from persisted `generated_at` to `confirmation_at` when available (falling back to `send_started_at`), and ignores artifacts without usable timestamps instead of inventing latency.
- Wired deterministic `delivery_latency_drift` JSON/Markdown plus `slow_deliveries=<count>` / `slowest_delivery_s=<seconds>` into `operator_summary`, and exposed the digest CLI knob `--max-delivery-latency-seconds` in `arw/run.py`.
- Extended `arw/validation.py` so digest JSON, digest Markdown, and digest `operator_summary` all fail closed when delivery-latency evidence is missing, while `build_scorecard_validation_gate(...)` now persists optional `send_started_at` / `confirmation_at` fields for future real validation artifacts.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated delivery-latency rendering, slow-confirmation vs slow-send rollups, and missing-block validation failure.

### Implementation Notes (2026-03-27, build cycle 20:15 ET)
- Closed the remaining Item 14 operator-path gap by adding deterministic `make verify-scorecard-preamble-delivery-latency-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, each seeding delivery-timestamped `validation-*.json` artifacts before corrupting exactly one delivery-latency Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage for both delivery-latency Markdown failures, and added a focused `tests/test_digest_format.py` no-slow-deliveries rollup test so the helper now explicitly locks threshold-edge `== max_delivery_latency_seconds` behavior as non-slow.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_run_alert_dedup_cli.py`.

## Improvement Item 15 — Probe Flap Streak Gate

### Problem
ARW already surfaces short-window instability (`probe_trends.unstable`) and digest-level drift signals, but it still does not explicitly show when the same probe keeps re-entering instability across consecutive digest windows. That leaves a blind spot where chronic flap-prone probes can look like isolated short-window noise instead of an ongoing reliability pattern operators should treat as a roadmap issue.

### Acceptance Criteria
- [x] Add deterministic flap-streak rollup for recent digest/run artifacts keyed by probe name and instability evidence.
- [x] Emit a `probe_flap_streak` JSON block in the digest containing `flapping_probe_count`, `longest_flap_streak`, `latest_flap_at`, and compact per-probe streak evidence.
- [x] Render a Markdown section `## Probe flap streak gate` with concise rationale (`flapping_probe_count/longest_flap_streak/latest_flap_at`).
- [x] Promote flap-streak visibility into `operator_summary` so the one-line status can report `flapping_probes=<count>` and `longest_flap_streak=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown flap-streak evidence is missing or malformed.
- [x] Add deterministic tests covering: no recurring flap streaks, one chronically flapping probe across multiple in-window runs, multiple probes with longest-streak selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{flapping_probe_count, longest_flap_streak, latest_flap_at, probes}` using existing per-run probe outcome history.
- [x] Add focused regression coverage in `tests/test_digest_format.py` for empty vs populated flap-streak rollups.
- [x] Add focused regression coverage in `tests/test_validation_gate.py` for empty vs populated flap-streak rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_flap_streak` evidence block and decide whether streaks should count consecutive unstable digest windows only or consecutive in-window runs with repeated instability.

### Output Contract Draft (2026-03-28, weekend mini-cycle 12:00 ET)
- Daily digests will emit a deterministic top-level `probe_flap_streak` JSON block:
  - `flapping_probe_count`: integer count of distinct probes with repeated instability streaks in-window
  - `longest_flap_streak`: integer largest consecutive instability streak observed for any probe in-window
  - `latest_flap_at`: ISO-8601 timestamp of the newest run contributing to an active flap streak, or `""` when none exist
  - `probes`: compact per-probe list containing `{probe_name, streak_count, latest_flap_at, flip_count, window, reason}`
  - `reason`: `flap_streaks_present` when recurring instability exists, otherwise `no_flap_streaks`
- Digest Markdown will render a new section `## Probe flap streak gate` with rationale line prefix:
  - `- flapping_probe_count/longest_flap_streak/latest_flap_at:`
- Operator summary will expose both flapping-probe count and longest streak:
  - append `; flapping_probes=<count>; longest_flap_streak=<count>` to `operator_summary.status_line`
  - persist `flapping_probe_count` and `longest_flap_streak` in `operator_summary`
  - persist `probe_flap_streak_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_flap_streak` is missing any of `flapping_probe_count`, `longest_flap_streak`, `latest_flap_at`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new flap-streak summary fields are missing
  - digest Markdown must fail closed when either `## Probe flap streak gate` or `- flapping_probe_count/longest_flap_streak/latest_flap_at:` is missing

### Implementation Notes (2026-03-29, weekend mini-cycle 12:00 ET)
- Added `load_probe_flap_streak_rollup(...)` in `arw/digest.py` to scan ordered run artifacts per probe, reuse `compute_probe_trend(...)`, and keep only active recurring instability streaks instead of one-off unstable windows.
- Wired deterministic `probe_flap_streak` JSON/Markdown plus `flapping_probes=<count>` / `longest_flap_streak=<count>` into digest rendering and `operator_summary` so the roadmap item now has a visible output contract, not just a backlog draft.
- Added focused regression coverage in `tests/test_digest_format.py` for the happy-path markdown contract, an active repeated flap streak (`streak_count=2`), and the no-streak branch where instability does not persist into the latest run.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py`.
- 2026-03-30 build cycle 10:15 ET: extended `arw/validation.py` so digest JSON, digest Markdown, and digest `operator_summary` now fail closed when `probe_flap_streak` evidence is missing, then added focused `tests/test_validation_gate.py` coverage for missing block/rationale handling and flap-streak operator-summary passthrough; revalidated with `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.
- 2026-03-30 build cycle 12:15 ET: closed the remaining Item 15 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-flap-streak-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, documenting both recovery recipes in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, and extending `tests/test_run_alert_dedup_cli.py` with make-level regression coverage so flap-streak Markdown failures now fail closed while preserving `flapping_probes=1` / `longest_flap_streak=1` in the copied-through status line.
- 2026-03-30 build cycle 14:15 ET: marked Improvement Item 15 complete in the roadmap now that digest rollup, operator-summary visibility, fail-closed validation enforcement, operator recovery targets, and deterministic digest/validation/CLI regression coverage are all landed across `arw/digest.py`, `arw/validation.py`, `Makefile`, and `tests/test_digest_format.py` + `tests/test_validation_gate.py` + `tests/test_run_alert_dedup_cli.py`.

## Improvement Item 16 — Probe Failure Streak Gate

### Problem
ARW now surfaces recurring instability, warning-heavy churn, unknown outcomes, and severe-alert streaks, but it still does not explicitly show when a specific probe stays in a hard failing state across consecutive runs without flapping. That leaves a blind spot where chronic red-state probes can disappear into the aggregate severe count even though operators need a first-class signal for “this exact probe has been failing run after run and needs roadmap attention.”

### Acceptance Criteria
- [x] Add deterministic probe-failure streak rollup for recent run artifacts keyed by probe name and consecutive `fail` outcomes.
- [x] Emit a `probe_failure_streak` JSON block in the digest containing `failing_probe_count`, `longest_failure_streak`, `latest_failure_at`, and compact per-probe streak evidence.
- [x] Render a Markdown section `## Probe failure streak gate` with concise rationale (`failing_probe_count/longest_failure_streak/latest_failure_at`).
- [x] Promote failure-streak visibility into `operator_summary` so the one-line status can report `failing_probes=<count>` and `longest_failure_streak=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown failure-streak evidence is missing or malformed.
- [x] Add deterministic tests covering: no active failure streaks, one chronically failing probe across multiple in-window runs, multiple probes with longest-streak selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{failing_probe_count, longest_failure_streak, latest_failure_at, probes}` using existing per-run probe outcome history.
- [x] Add focused regression coverage in `tests/test_digest_format.py` for empty vs populated failure-streak rollups.
- [x] Add focused regression coverage in `tests/test_validation_gate.py` for empty vs populated failure-streak rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_failure_streak` evidence block and decide whether streaks should count only consecutive `fail` outcomes or also treat `degraded` as streak-preserving noise.

### Output Contract Draft (2026-03-30, build cycle 16:15 ET)
- Daily digests will emit a deterministic top-level `probe_failure_streak` JSON block:
  - `failing_probe_count`: integer count of distinct probes with an active consecutive failure streak in-window
  - `longest_failure_streak`: integer largest consecutive failure streak observed for any probe in-window
  - `latest_failure_at`: ISO-8601 timestamp of the newest run contributing to an active failure streak, or `""` when none exist
  - `probes`: compact per-probe list containing `{probe_name, streak_count, latest_failure_at, failed_run_count, reason}`
  - `reason`: `failure_streaks_present` when recurring hard failures exist, otherwise `no_failure_streaks`
- Digest Markdown will render a new section `## Probe failure streak gate` with rationale line prefix:
  - `- failing_probe_count/longest_failure_streak/latest_failure_at:`
- Operator summary will expose both failing-probe count and longest streak:
  - append `; failing_probes=<count>; longest_failure_streak=<count>` to `operator_summary.status_line`
  - persist `failing_probe_count` and `longest_failure_streak` in `operator_summary`
  - persist `probe_failure_streak_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_failure_streak` is missing any of `failing_probe_count`, `longest_failure_streak`, `latest_failure_at`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new failure-streak summary fields are missing
  - digest Markdown must fail closed when either `## Probe failure streak gate` or `- failing_probe_count/longest_failure_streak/latest_failure_at:` is missing
- Initial streak rule choice:
  - count only consecutive `fail` outcomes as streak-preserving
  - treat `pass`, `degraded`, `unknown`, or missing probe appearances as streak-breaking so the signal stays distinct from flap, warning-mix, and unknown-outcome gates already on the roadmap
- 2026-03-30 build cycle 20:15 ET: finished the proof pass for Item 16 by (1) restoring failure-streak and flap-streak tests that had been stranded below `if __name__ == "__main__"` and therefore skipped by unittest discovery, (2) updating stale validation-gate fixtures so the expected passing path includes the shipped `probe_failure_streak` contract, and (3) revalidating the combined digest + validation suite with `python3 -m unittest tests.test_digest_format tests.test_validation_gate`.

## Improvement Item 17 — Probe Remediation Staleness Gate

### Problem
ARW can now tell operators which probes are flapping, failing, missing, slow, warning-heavy, or delivery-latent, but it still does not show when the same remediation guidance keeps repeating without any visible evidence that the probe moved toward resolution. That creates a roadmap blind spot where chronic failures stay noisy-but-familiar instead of surfacing as “this probe has carried the same suggested fix for too long and likely needs feature-level intervention.”

### Acceptance Criteria
- [x] Add deterministic remediation-staleness rollup for recent run artifacts keyed by probe name plus normalized `suggested_remediation` text across consecutive degraded/fail outcomes.
- [x] Emit a `probe_remediation_staleness` JSON block in the digest containing `stale_probe_count`, `longest_stale_run_span`, `latest_stale_at`, and compact per-probe stale-remediation evidence.
- [x] Render a Markdown section `## Probe remediation staleness gate` with concise rationale (`stale_probe_count/longest_stale_run_span/latest_stale_at`).
- [x] Promote remediation staleness into `operator_summary` so the one-line status can report `stale_remediations=<count>` and `longest_stale_span=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown remediation-staleness evidence is missing or malformed.
- [x] Add deterministic tests covering: no stale remediation evidence in-window, one probe repeating the same remediation across multiple degraded/fail runs, multiple probes with longest-span selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{stale_probe_count, longest_stale_run_span, latest_stale_at, probes}` using probe status plus normalized remediation text.
- [x] Add focused regression coverage in `tests/test_digest_format.py` for empty vs populated remediation-staleness rollups.
- [x] Add focused regression coverage in `tests/test_validation_gate.py` for empty vs populated remediation-staleness rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_remediation_staleness` evidence block and decide whether repeated remediation text should count only for `fail` outcomes or for both `fail` + `degraded` outcomes.

### Output Contract Draft (2026-03-31, build cycle 10:15 ET)
- Daily digests will emit a deterministic top-level `probe_remediation_staleness` JSON block:
  - `stale_probe_count`: integer count of distinct probes whose remediation text repeated across a stale run span in-window
  - `longest_stale_run_span`: integer largest consecutive run span observed for the same probe/remediation pair in-window
  - `latest_stale_at`: ISO-8601 timestamp of the newest run contributing to a stale remediation span, or `""` when none exist
  - `probes`: compact per-probe list containing `{probe_name, remediation, stale_run_span, latest_stale_at, statuses, reason}`
  - `reason`: `stale_remediations_present` when repeated remediation evidence exists, otherwise `no_stale_remediations`
- Digest Markdown will render a new section `## Probe remediation staleness gate` with rationale line prefix:
  - `- stale_probe_count/longest_stale_run_span/latest_stale_at:`
- Operator summary will expose both raw stale-remediation count and longest repeated span:
  - append `; stale_remediations=<count>; longest_stale_span=<count>` to `operator_summary.status_line`
  - persist `stale_remediation_count` and `longest_stale_run_span` in `operator_summary`
  - persist `probe_remediation_staleness_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_remediation_staleness` is missing any of `stale_probe_count`, `longest_stale_run_span`, `latest_stale_at`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new remediation-staleness summary fields are missing
  - digest Markdown must fail closed when either `## Probe remediation staleness gate` or `- stale_probe_count/longest_stale_run_span/latest_stale_at:` is missing
- Initial span rule choice:
  - count repeated remediation text for both `fail` and `degraded` outcomes so ARW can catch “stuck but not yet fully red” probes before they disappear into warning-mix or hard-failure streak reporting
  - treat `pass`, `unknown`, or changed remediation text as span-breaking so the gate stays focused on stale operator guidance rather than generic instability

## Improvement Item 18 — Probe Evidence Age Drift Gate

### Problem
ARW now tracks stale source artifacts, delivery latency, repeated remediation text, and chronic failure patterns, but it still does not explicitly surface when a probe keeps appearing in-window with increasingly old underlying evidence timestamps. That leaves a blind spot where a probe can stay green or degraded while quietly reporting stale per-probe evidence, which weakens trust because operators cannot distinguish a fresh observation from a recycled last-known state.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-age rollup for recent run artifacts keyed by probe name using persisted per-probe evidence timestamps when available.
- [x] Emit a `probe_evidence_age_drift` JSON block in the digest containing `stale_evidence_probe_count`, `stale_evidence_probes`, `latest_stale_evidence_at`, `max_probe_evidence_age_seconds`, and compact per-probe age evidence.
- [x] Render a Markdown section `## Probe evidence age drift gate` with concise rationale (`stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at`).
- [x] Promote evidence-age drift into `operator_summary` so the one-line status can report `stale_probe_evidence=<count>` and `oldest_probe_evidence_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown evidence-age drift evidence is missing or malformed.
- [x] Add deterministic tests covering: no stale probe evidence, one probe with stale evidence despite a recent run artifact, multiple probes with oldest-age selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Inspect the current run-artifact probe contract in `arw/run.py`, `arw/probes.py`, and fixture artifacts to lock which per-probe evidence timestamp field is stable enough for digest consumption.
  - 2026-03-31 build cycle 18:15 ET: locked `results[*].evidence.evidence_recorded_at` as the stable per-probe timestamp field for digest consumption, emitted automatically by timed probe execution alongside `runtime_ms`, and covered the serialized contract in `tests/test_probe_evidence_contract.py`.
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{stale_evidence_probe_count, stale_evidence_probes, latest_stale_evidence_at, oldest_probe_evidence_seconds, probes}` for a supplied evidence-age threshold.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_age_drift` block and decide whether the default threshold should compare probe evidence age against digest generation time or per-run finish time.

### Output Contract Draft (2026-03-31, build cycle 16:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_age_drift` JSON block:
  - `stale_evidence_probe_count`: integer count of distinct probes whose freshest in-window evidence exceeds the configured age threshold
  - `stale_evidence_probes`: sorted list of probe names whose evidence is too old
  - `latest_stale_evidence_at`: ISO-8601 timestamp of the newest run contributing stale probe evidence, or `""` when none exist
  - `max_probe_evidence_age_seconds`: integer configured threshold used for evaluation
  - `oldest_probe_evidence_seconds`: integer worst observed probe-evidence age in-window, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, evidence_recorded_at, evidence_age_seconds, threshold_seconds, run_count, reason}`
  - `reason`: `stale_probe_evidence_present` when any probe exceeds threshold, otherwise `no_stale_probe_evidence`
- Digest Markdown will render a new section `## Probe evidence age drift gate` with rationale line prefix:
  - `- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:`
- Operator summary will expose both count and worst-case age:
  - append `; stale_probe_evidence=<count>; oldest_probe_evidence_s=<seconds>` to `operator_summary.status_line`
  - persist `stale_probe_evidence_count` and `oldest_probe_evidence_seconds` in `operator_summary`
  - persist `probe_evidence_age_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_age_drift` is missing any of `stale_evidence_probe_count`, `stale_evidence_probes`, `latest_stale_evidence_at`, `max_probe_evidence_age_seconds`, `oldest_probe_evidence_seconds`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new evidence-age summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence age drift gate` or `- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:` is missing
- Initial threshold choice to validate next:
  - compare per-probe evidence age against digest generation time, not run finish time, so ARW can catch probes that keep replaying stale upstream facts even when the runner itself is executing on schedule
  - treat missing per-probe evidence timestamps as non-qualifying until the first implementation pass decides whether to surface them here or under a separate evidence-contract gate

### Implementation Notes (2026-03-31, build cycle 20:15 ET)
- Added `load_probe_evidence_age_drift_rollup(...)` in `arw/digest.py`, evaluating `results[*].evidence.evidence_recorded_at` against digest generation time with a default `21600` second threshold and surfacing distinct stale probes with worst-case age, newest stale run, and per-probe run counts.
- Wired `probe_evidence_age_drift` into emitted digest JSON, Markdown, and `operator_summary`, appending `stale_probe_evidence=<count>` and `oldest_probe_evidence_s=<seconds>` to the one-line status while persisting `probe_evidence_age_drift_present` for downstream validation.
- Extended `arw/validation.py` to fail closed on missing or malformed probe-evidence-age drift JSON/Markdown contracts and to preserve the new operator-summary fields in persisted validation evidence.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stale-vs-fresh evidence rollups, oldest-age selection, digest Markdown rendering, and missing-rationale validation failures.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py tests/test_probe_evidence_contract.py`.
- 2026-04-01 build cycle 10:15 ET: closed the remaining Item 18 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-age-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, extending `tests/test_run_alert_dedup_cli.py` with make-level regression coverage for both Markdown failure branches, and documenting the recovery path in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`.

## Improvement Item 19 — Probe Evidence Timestamp Coverage Gate

### Problem
ARW now surfaces stale probe evidence age when `results[*].evidence.evidence_recorded_at` is present, but it still does not explicitly show when probes omit that timestamp altogether. That leaves a blind spot where evidence-age drift can look artificially clean because missing per-probe timestamps are currently treated as non-qualifying instead of becoming a first-class contract failure signal.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp coverage rollup for recent run artifacts keyed by probe name and missing `evidence_recorded_at` occurrences.
- [x] Emit a `probe_evidence_timestamp_coverage` JSON block in the digest containing `missing_timestamp_probe_count`, `missing_timestamp_probes`, `latest_missing_timestamp_at`, and compact per-probe coverage evidence.
- [x] Render a Markdown section `## Probe evidence timestamp coverage gate` with concise rationale (`missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at`).
- [x] Promote timestamp-coverage visibility into `operator_summary` so the one-line status can report `missing_probe_timestamps=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown timestamp-coverage evidence is missing or malformed.
- [x] Add deterministic tests covering: full timestamp coverage, one probe missing timestamps across multiple runs, multiple probes with latest-missing selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{missing_timestamp_probe_count, missing_timestamp_probes, latest_missing_timestamp_at, probes}` by inspecting `results[*].evidence.evidence_recorded_at`.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for full-vs-missing timestamp coverage rollups.

### Implementation Notes (2026-04-01, build cycle 14:15 ET)
- Added `load_probe_evidence_timestamp_coverage_rollup(...)` in `arw/digest.py`, classifying both absent `evidence` objects and blank/missing `evidence_recorded_at` values as the same contract failure so ARW surfaces timestamp-loss directly instead of letting evidence-age drift look artificially clean.
- Wired the resulting `probe_evidence_timestamp_coverage` block into emitted digest JSON/Markdown plus `operator_summary`, so daily digests now persist `missing_timestamp_probe_count`, render the new timestamp-coverage gate, and append `missing_probe_timestamps=<count>` to the one-line status.
- Extended `arw/validation.py` so digest JSON, digest Markdown, and digest `operator_summary` all fail closed when timestamp-coverage evidence is missing or malformed.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated-vs-full-coverage rollups plus missing-block and missing-rationale failures.

### Implementation Notes (2026-04-01, build cycle 16:15 ET)
- Closed the Item 19 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, each seeding a green scorecard with one probe missing `evidence_recorded_at` before corrupting exactly one timestamp-coverage Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage proving the rendered preamble fails closed on timestamp-coverage heading loss vs rationale loss while preserving `missing_probe_timestamps=1` in the copied-through status line.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators now have documented deterministic recipes for exercising probe-evidence-timestamp coverage evidence loss without waiting for organic contract drift.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_coverage` block and decide whether probes with entirely absent `evidence` objects should count the same as probes with present `evidence` but blank `evidence_recorded_at`.

### Output Contract Draft (2026-04-01, build cycle 12:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_timestamp_coverage` JSON block:
  - `missing_timestamp_probe_count`: integer count of distinct probes missing `evidence_recorded_at` in-window
  - `missing_timestamp_probes`: sorted list of probe names whose freshest in-window entries still lack `evidence_recorded_at`
  - `latest_missing_timestamp_at`: ISO-8601 timestamp of the newest run containing missing timestamp coverage, or `""` when none exist
  - `probes`: compact per-probe list containing `{probe_name, missing_run_count, latest_missing_timestamp_at, latest_seen_at, reason}`
  - `reason`: `missing_probe_evidence_timestamps_present` when any probe lacks timestamps, otherwise `full_probe_evidence_timestamp_coverage`
- Digest Markdown will render a new section `## Probe evidence timestamp coverage gate` with rationale line prefix:
  - `- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:`
- Operator summary will expose the missing-timestamp probe count:
  - append `; missing_probe_timestamps=<count>` to `operator_summary.status_line`
  - persist `missing_timestamp_probe_count` in `operator_summary`
  - persist `probe_evidence_timestamp_coverage_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_timestamp_coverage` is missing any of `missing_timestamp_probe_count`, `missing_timestamp_probes`, `latest_missing_timestamp_at`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new timestamp-coverage summary field is missing
  - digest Markdown must fail closed when either `## Probe evidence timestamp coverage gate` or `- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:` is missing
- Initial classification rule to validate next:
  - treat missing `evidence` objects and blank/missing `evidence_recorded_at` fields as the same contract failure so ARW catches both serialization loss and partial probe evidence loss
  - treat probes absent from a run as non-events here so this gate stays distinct from the existing missing-probe coverage drift gate

## Improvement Item 20 — Probe Evidence Freshness Alignment Gate

### Problem
ARW now catches stale per-probe evidence age and missing `evidence_recorded_at` coverage, but it still does not explicitly surface when a probe’s evidence timestamp is present yet newer digest windows keep reusing an increasingly old run-relative timestamp gap. That leaves a blind spot where a probe can technically satisfy timestamp coverage while still looking suspiciously detached from the run that reported it, which weakens trust because operators cannot quickly distinguish “fresh run, fresh evidence” from “fresh run, evidence copied forward minutes or hours behind execution.”

### Acceptance Criteria
- [x] Add deterministic probe-evidence freshness-alignment rollup for recent run artifacts keyed by probe name using `finished_at` versus `results[*].evidence.evidence_recorded_at`.
- [x] Emit a `probe_evidence_freshness_alignment` JSON block in the digest containing `misaligned_probe_count`, `misaligned_probes`, `latest_misaligned_at`, `max_alignment_gap_seconds`, and compact per-probe alignment evidence.
- [x] Render a Markdown section `## Probe evidence freshness alignment gate` with concise rationale (`misaligned_probe_count/misaligned_probes/latest_misaligned_at`).
- [x] Promote alignment visibility into `operator_summary` so the one-line status can report `misaligned_probe_evidence=<count>` and `largest_alignment_gap_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown alignment evidence is missing or malformed.
- [x] Add deterministic tests covering: fully aligned evidence timestamps, one probe with a large run-vs-evidence gap, multiple probes with largest-gap selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{misaligned_probe_count, misaligned_probes, latest_misaligned_at, largest_alignment_gap_seconds, probes}` by comparing `finished_at` to `results[*].evidence.evidence_recorded_at`.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for aligned-vs-misaligned probe evidence rollups.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_freshness_alignment` block and choose whether the default threshold should be a single global alignment-gap ceiling or a per-probe threshold map.

### Output Contract Draft (2026-04-01, build cycle 18:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_freshness_alignment` JSON block:
  - `misaligned_probe_count`: integer count of distinct probes whose freshest in-window evidence timestamp lags its reporting run by more than the configured threshold
  - `misaligned_probes`: sorted list of probe names whose run-to-evidence gap exceeds threshold
  - `latest_misaligned_at`: ISO-8601 timestamp of the newest run containing misaligned probe evidence, or `""` when none exist
  - `max_alignment_gap_seconds`: integer configured threshold used for evaluation
  - `largest_alignment_gap_seconds`: integer worst observed run-to-evidence gap in-window, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, finished_at, evidence_recorded_at, alignment_gap_seconds, threshold_seconds, run_count, reason}`
  - `reason`: `misaligned_probe_evidence_present` when any probe exceeds threshold, otherwise `aligned_probe_evidence`
- Digest Markdown will render a new section `## Probe evidence freshness alignment gate` with rationale line prefix:
  - `- misaligned_probe_count/misaligned_probes/latest_misaligned_at:`
- Operator summary will expose both the misaligned-probe count and worst-case gap:
  - append `; misaligned_probe_evidence=<count>; largest_alignment_gap_s=<seconds>` to `operator_summary.status_line`
  - persist `misaligned_probe_evidence_count` and `largest_alignment_gap_seconds` in `operator_summary`
  - persist `probe_evidence_freshness_alignment_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_freshness_alignment` is missing any of `misaligned_probe_count`, `misaligned_probes`, `latest_misaligned_at`, `max_alignment_gap_seconds`, `largest_alignment_gap_seconds`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new alignment summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence freshness alignment gate` or `- misaligned_probe_count/misaligned_probes/latest_misaligned_at:` is missing
- Locked threshold choice (2026-04-02, build cycle 12:15 ET):
  - compare each probe’s `finished_at - evidence_recorded_at` gap against a single global threshold first so the feature lands deterministically before any per-probe tuning
  - default to `--max-alignment-gap-seconds 900` as the shared ceiling for all probes until ARW has evidence for probe-specific tuning
  - treat missing `evidence_recorded_at` as out of scope for this gate because Item 19 already owns missing timestamp coverage

### Implementation Notes (2026-04-02, build cycle 12:15 ET)
- Closed the remaining Item 20 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-freshness-alignment-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, each seeding a green scorecard with one probe whose `finished_at - evidence_recorded_at` gap exceeds the locked 900-second global threshold before corrupting exactly one alignment Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage proving the rendered preamble fails closed on probe-evidence-alignment heading loss vs rationale loss while preserving `misaligned_probe_evidence=1` and `largest_alignment_gap_s=5400` in the copied-through status line.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators now have documented deterministic recipes for exercising probe-evidence freshness-alignment evidence loss without waiting for organic drift.

## Improvement Item 21 — Probe Evidence Freshness Regression Gate

### Problem
ARW now surfaces stale probe evidence age, missing timestamp coverage, and run-to-evidence alignment gaps, but it still does not explicitly show when a probe’s evidence freshness is getting worse across consecutive runs even before it crosses the absolute stale-age threshold. That leaves a blind spot where operators only see the final threshold breach instead of the trend that a probe is steadily drifting toward stale evidence and likely needs roadmap intervention.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-freshness regression rollup for recent run artifacts keyed by probe name using `results[*].evidence.evidence_recorded_at` compared across consecutive runs.
- [x] Emit a `probe_evidence_freshness_regression` JSON block in the digest containing `regressing_probe_count`, `regressing_probes`, `latest_regression_at`, `largest_regression_delta_seconds`, and compact per-probe regression evidence.
- [x] Render a Markdown section `## Probe evidence freshness regression gate` with concise rationale (`regressing_probe_count/regressing_probes/latest_regression_at`).
- [x] Promote regression visibility into `operator_summary` so the one-line status can report `regressing_probe_evidence=<count>` and `largest_evidence_regression_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown regression evidence is missing or malformed.
- [x] Add deterministic tests covering: no regression, one probe whose evidence age worsens across consecutive runs, multiple probes with largest-delta selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{regressing_probe_count, regressing_probes, latest_regression_at, largest_regression_delta_seconds, probes}` by comparing per-probe evidence age across consecutive runs.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stable-vs-regressing probe evidence freshness windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_freshness_regression` block and decide whether regression should require monotonic worsening across all consecutive runs or just a net-worse newest run versus the prior observed run.

### Output Contract Draft (2026-04-02, build cycle 14:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_freshness_regression` JSON block:
  - `regressing_probe_count`: integer count of distinct probes whose evidence age worsened by more than the configured regression delta in the newest observed step
  - `regressing_probes`: sorted list of probe names whose newest evidence age trend regressed in-window
  - `latest_regression_at`: ISO-8601 timestamp of the newest run contributing to a freshness regression, or `""` when none exist
  - `largest_regression_delta_seconds`: integer worst observed increase in evidence age between consecutive runs for any probe, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, previous_evidence_age_seconds, current_evidence_age_seconds, regression_delta_seconds, finished_at, evidence_recorded_at, reason}`
  - `reason`: `probe_evidence_regressions_present` when any probe regresses, otherwise `no_probe_evidence_regressions`
- Digest Markdown will render a new section `## Probe evidence freshness regression gate` with rationale line prefix:
  - `- regressing_probe_count/regressing_probes/latest_regression_at:`
- Operator summary will expose both raw regressing-probe count and worst-case regression delta:
  - append `; regressing_probe_evidence=<count>; largest_evidence_regression_s=<seconds>` to `operator_summary.status_line`
  - persist `regressing_probe_evidence_count` and `largest_evidence_regression_delta_seconds` in `operator_summary`
  - persist `probe_evidence_freshness_regression_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_freshness_regression` is missing any of `regressing_probe_count`, `regressing_probes`, `latest_regression_at`, `largest_regression_delta_seconds`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new regression summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence freshness regression gate` or `- regressing_probe_count/regressing_probes/latest_regression_at:` is missing
- Initial rule choice to validate next:
  - classify regression from the newest consecutive step first (`current_evidence_age_seconds - previous_evidence_age_seconds`) so ARW detects worsening freshness before absolute stale-age thresholds trigger
  - treat missing `evidence_recorded_at` as out of scope for this gate because Item 19 already owns missing timestamp coverage

### Progress Notes
- 2026-04-02 build cycle 18:44 ET: landed the Item 21 vertical slice in `arw/digest.py` + `arw/validation.py` by adding `load_probe_evidence_freshness_regression_rollup(...)`, wiring `probe_evidence_freshness_regression` through digest JSON/Markdown and operator-summary status, and extending validation fail-closed checks for the new regression gate.
- 2026-04-02 build cycle 18:44 ET: locked deterministic proof in `tests/test_digest_format.py` + `tests/test_validation_gate.py` for regressing-vs-stable evidence freshness windows plus missing-block / missing-rationale validation failures (`python3 -m unittest tests.test_digest_format tests.test_validation_gate`).
- 2026-04-02 build cycle 20:15 ET: closed the remaining Item 21 operator-path gap by adding deterministic make targets for probe-evidence-freshness-regression heading/rationale failures, extending `tests/test_run_alert_dedup_cli.py` to prove the preamble fails closed while preserving `regressing_probe_evidence=1`, and updating `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators have a documented end-to-end drill.

## Improvement Item 22 — Probe Evidence Future Timestamp Gate

### Problem
ARW now checks probe evidence age, timestamp coverage, run-to-evidence alignment, and freshness regression, but it still does not explicitly surface when a probe reports an `evidence_recorded_at` timestamp that is *after* the run that emitted it. That leaves a contract blind spot where clock skew, bad fixture data, or serialization bugs can make evidence look fresher than reality and quietly distort every downstream evidence-age/alignment gate.

### Acceptance Criteria
- [x] Add deterministic future-timestamp rollup for recent run artifacts keyed by probe name using `finished_at` versus `results[*].evidence.evidence_recorded_at`.
- [x] Emit a `probe_evidence_future_timestamp` JSON block in the digest containing `future_timestamp_probe_count`, `future_timestamp_probes`, `latest_future_timestamp_at`, `largest_future_gap_seconds`, and compact per-probe evidence.
- [x] Render a Markdown section `## Probe evidence future timestamp gate` with concise rationale (`future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at`).
- [x] Promote future-timestamp visibility into `operator_summary` so the one-line status can report `future_probe_evidence=<count>` and `largest_future_gap_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown future-timestamp evidence is missing or malformed.
- [x] Add deterministic tests covering: no future timestamps, one probe with `evidence_recorded_at > finished_at`, multiple probes with largest-gap selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{future_timestamp_probe_count, future_timestamp_probes, latest_future_timestamp_at, largest_future_gap_seconds, probes}` by comparing `results[*].evidence.evidence_recorded_at` against `finished_at`.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for clean-vs-future-timestamp windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_future_timestamp` block and decide whether tiny positive gaps should be tolerated via a global skew threshold or fail immediately at `>0` seconds.

### Implementation Notes (2026-04-03, build cycle 12:15 ET)
- Added `load_probe_evidence_future_timestamp_rollup(...)` in `arw/digest.py`, scanning in-window probe results for `evidence_recorded_at > finished_at` and preserving per-probe worst future gap, newest offending run, and run-count evidence with a default zero-second tolerance so ARW fails closed on impossible freshness.
- Wired deterministic `probe_evidence_future_timestamp` JSON/Markdown plus `future_probe_evidence=<count>` / `largest_future_gap_s=<seconds>` into digest rendering and `operator_summary`, and extended digest gate coverage/status metadata so the new future-timestamp contract participates in the same fail-closed validation path as the adjacent evidence-age/alignment/regression gates.
- Extended `arw/validation.py` to require the new future-timestamp JSON block, Markdown heading, Markdown rationale prefix, and operator-summary fields, then added focused regression coverage in `tests/test_digest_format.py` + `tests/test_validation_gate.py` for clean-vs-future evidence windows and missing-block / missing-rationale validation failures.

### Output Contract Draft (2026-04-03, build cycle 10:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_future_timestamp` JSON block:
  - `future_timestamp_probe_count`: integer count of distinct probes whose freshest in-window `evidence_recorded_at` is later than its reporting run (or later than `finished_at + skew_tolerance_seconds` if a tolerance is adopted)
  - `future_timestamp_probes`: sorted list of probe names with future-dated evidence timestamps
  - `latest_future_timestamp_at`: ISO-8601 timestamp of the newest run containing future-dated probe evidence, or `""` when none exist
  - `largest_future_gap_seconds`: integer largest observed positive `evidence_recorded_at - finished_at` gap in-window, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, finished_at, evidence_recorded_at, future_gap_seconds, threshold_seconds, run_count, reason}`
  - `reason`: `future_probe_evidence_present` when any probe has future-dated evidence, otherwise `no_future_probe_evidence`
- Digest Markdown will render a new section `## Probe evidence future timestamp gate` with rationale line prefix:
  - `- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at:`
- Operator summary will expose both the affected-probe count and worst future gap:
  - append `; future_probe_evidence=<count>; largest_future_gap_s=<seconds>` to `operator_summary.status_line`
  - persist `future_probe_evidence_count` and `largest_future_gap_seconds` in `operator_summary`
  - persist `probe_evidence_future_timestamp_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_future_timestamp` is missing any of `future_timestamp_probe_count`, `future_timestamp_probes`, `latest_future_timestamp_at`, `largest_future_gap_seconds`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new future-timestamp summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence future timestamp gate` or `- future_timestamp_probe_count/future_timestamp_probes/latest_future_timestamp_at:` is missing
- Initial rule choice to validate next:
  - start fail-closed at `>0` seconds so ARW detects clock-skew/serialization bugs immediately before adding any tolerance knob
  - keep missing `evidence_recorded_at` out of scope here because Item 19 already owns missing timestamp coverage

## Improvement Item 23 — Probe Evidence Timestamp Regression Gate

### Problem
ARW now catches missing probe evidence timestamps, stale evidence age, future-dated evidence, and worsening freshness gaps, but it still does not explicitly surface when a probe that previously emitted valid `evidence_recorded_at` values starts intermittently dropping that timestamp across consecutive runs. That leaves a blind spot where timestamp coverage can erode gradually instead of failing all at once, which weakens trust because operators only see the raw missing-count snapshot instead of the regression pattern that a probe’s evidence contract is backsliding.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp regression rollup for recent run artifacts keyed by probe name using consecutive `results[*].evidence.evidence_recorded_at` presence/absence transitions.
- [x] Emit a `probe_evidence_timestamp_regression` JSON block in the digest containing `regressing_timestamp_probe_count`, `regressing_timestamp_probes`, `latest_timestamp_regression_at`, `largest_missing_run_streak`, and compact per-probe regression evidence.
- [x] Render a Markdown section `## Probe evidence timestamp regression gate` with concise rationale (`regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at`).
- [x] Promote timestamp-regression visibility into `operator_summary` so the one-line status can report `regressing_probe_timestamps=<count>` and `largest_missing_timestamp_streak=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown timestamp-regression evidence is missing or malformed.
- [x] Add deterministic tests covering: no regression, one probe that drops timestamps after previously emitting them, multiple probes with longest-streak selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{regressing_timestamp_probe_count, regressing_timestamp_probes, latest_timestamp_regression_at, largest_missing_run_streak, probes}` by comparing consecutive timestamp-presence states per probe.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stable-vs-regressing timestamp coverage windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_regression` block and decide whether regression should trigger on any newest-run drop after a previously present timestamp or only after a minimum consecutive missing-timestamp streak.

### Rule Lock (2026-04-03, build cycle 20:15 ET)
- Timestamp regression now treats **any newest-run drop from present -> missing** as a first-class regression so ARW surfaces evidence-contract backsliding on the very first miss instead of waiting for a longer streak.
- `largest_missing_run_streak` remains part of the payload and operator summary as severity/context evidence, not as a gating precondition, so later builds can tighten noise handling without changing the emitted contract.
- Recovered probes (`missing -> present`) and probes that were already missing on the prior observed run remain out of scope for this gate because Item 19 already covers static missing coverage and this gate is specifically about detecting a fresh regression step.

### Next Implementation Step (2026-04-03, build cycle 20:15 ET)
- [x] Add deterministic operator-path coverage for Item 23 by introducing `make verify-scorecard-preamble-probe-evidence-timestamp-regression-{heading,rationale}-missing-failed`, document the recovery drill in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, and extend `tests/test_run_alert_dedup_cli.py` so copied-through scorecard status preserves `regressing_probe_timestamps=<count>` and `largest_missing_timestamp_streak=<count>` when the markdown contract is intentionally broken.

### Implementation Notes (2026-04-04, weekend mini-cycle 12:34 ET)
- Added deterministic operator-path make targets for timestamp-regression heading/rationale corruption (`verify-scorecard-preamble-probe-evidence-timestamp-regression-{heading,rationale}-missing-failed`) and wired both into `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` command inventories/recovery guidance.
- Extended `tests/test_run_alert_dedup_cli.py` with dedicated Item 23 make/validation assertions for both new targets.
- Follow-up landed on 2026-04-05: patched `arw/validation.py` so validation-artifact scorecard status lines preserve `regressing_probe_timestamps=<count>` and `largest_missing_timestamp_streak=<count>` from digest operator-summary evidence, then revalidated the two Item 23 make-path drills plus focused CLI regression coverage.

### Output Contract Draft (2026-04-03, build cycle 14:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_timestamp_regression` JSON block:
  - `regressing_timestamp_probe_count`: integer count of distinct probes whose newest observed timestamp-coverage step regressed from present to missing in-window
  - `regressing_timestamp_probes`: sorted list of probe names whose timestamp coverage regressed in-window
  - `latest_timestamp_regression_at`: ISO-8601 timestamp of the newest run contributing to a timestamp regression, or `""` when none exist
  - `largest_missing_run_streak`: integer longest active consecutive missing-timestamp streak among regressing probes, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, previous_timestamp_present, current_timestamp_present, missing_run_streak, latest_timestamp_regression_at, latest_seen_at, reason}`
  - `reason`: `probe_evidence_timestamp_regressions_present` when any probe regresses, otherwise `no_probe_evidence_timestamp_regressions`
- Digest Markdown will render a new section `## Probe evidence timestamp regression gate` with rationale line prefix:
  - `- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:`
- Operator summary will expose both the regressing-probe count and worst active missing streak:
  - append `; regressing_probe_timestamps=<count>; largest_missing_timestamp_streak=<count>` to `operator_summary.status_line`
  - persist `regressing_timestamp_probe_count` and `largest_missing_run_streak` in `operator_summary`
  - persist `probe_evidence_timestamp_regression_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_timestamp_regression` is missing any of `regressing_timestamp_probe_count`, `regressing_timestamp_probes`, `latest_timestamp_regression_at`, `largest_missing_run_streak`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new timestamp-regression summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence timestamp regression gate` or `- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:` is missing
- Locked rule choice (2026-04-03, build cycle 20:15 ET):
  - classify regression from the newest consecutive step where timestamp coverage changed from present to missing so ARW spots contract backsliding immediately on the first miss
  - preserve `largest_missing_run_streak` as severity context so later builds can tighten noise handling without changing the core regression trigger

## Improvement Item 24 — Probe Evidence Timestamp Churn Gate

### Problem
ARW now catches missing probe evidence timestamps, future-dated timestamps, and present→missing regressions, but it still does not explicitly surface probes whose `evidence_recorded_at` keeps changing by unusually large amounts between otherwise healthy consecutive runs. That leaves a blind spot where timestamp serialization can jitter, jump backward, or drift wildly without going fully missing or future-dated, which weakens trust because operators only see the latest timestamp snapshot instead of the instability pattern inside the evidence stream.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp churn rollup for recent run artifacts keyed by probe name using consecutive non-empty `results[*].evidence.evidence_recorded_at` deltas.
- [x] Emit a `probe_evidence_timestamp_churn` JSON block in the digest containing `churning_timestamp_probe_count`, `churning_timestamp_probes`, `latest_timestamp_churn_at`, `largest_timestamp_delta_seconds`, and compact per-probe churn evidence.
- [x] Render a Markdown section `## Probe evidence timestamp churn gate` with concise rationale (`churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at`).
- [x] Promote timestamp-churn visibility into `operator_summary` so the one-line status can report `churning_probe_timestamps=<count>` and `largest_timestamp_delta_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown timestamp-churn evidence is missing or malformed.
- [x] Add deterministic tests covering: no churn, one probe with a large timestamp jump between consecutive healthy runs, multiple probes with largest-delta selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{churning_timestamp_probe_count, churning_timestamp_probes, latest_timestamp_churn_at, largest_timestamp_delta_seconds, probes}` by comparing consecutive non-empty `evidence_recorded_at` values per probe.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stable-vs-churning timestamp windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_churn` block and decide whether churn should trigger on any delta above a single global threshold or on per-probe relative jumps.

### Output Contract Draft (2026-04-06, build cycle 10:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_timestamp_churn` JSON block:
  - `churning_timestamp_probe_count`: integer count of distinct probes whose consecutive non-empty evidence timestamps differ by more than the configured churn threshold in-window
  - `churning_timestamp_probes`: sorted list of probe names whose evidence timestamps churned in-window
  - `latest_timestamp_churn_at`: ISO-8601 timestamp of the newest run contributing to timestamp churn, or `""` when none exist
  - `largest_timestamp_delta_seconds`: integer largest absolute consecutive timestamp delta observed among churning probes, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, previous_evidence_recorded_at, current_evidence_recorded_at, timestamp_delta_seconds, threshold_seconds, latest_timestamp_churn_at, reason}`
  - `reason`: `probe_evidence_timestamp_churn_present` when any probe churns, otherwise `no_probe_evidence_timestamp_churn`
- Digest Markdown will render a new section `## Probe evidence timestamp churn gate` with rationale line prefix:
  - `- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:`
- Operator summary will expose both the churning-probe count and worst observed timestamp delta:
  - append `; churning_probe_timestamps=<count>; largest_timestamp_delta_s=<seconds>` to `operator_summary.status_line`
  - persist `churning_timestamp_probe_count` and `largest_timestamp_delta_seconds` in `operator_summary`
  - persist `probe_evidence_timestamp_churn_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_timestamp_churn` is missing any of `churning_timestamp_probe_count`, `churning_timestamp_probes`, `latest_timestamp_churn_at`, `largest_timestamp_delta_seconds`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new timestamp-churn summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence timestamp churn gate` or `- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:` is missing
- Initial rule choice to validate next:
  - start with a single global absolute threshold so ARW can detect obvious timestamp instability without introducing per-probe tuning yet
  - keep missing and future-dated timestamps out of scope here because Items 19 and 22 already own those fail-closed contracts

### Implementation Notes (2026-04-06, build cycle 12:15 ET)
- Added `load_probe_evidence_timestamp_churn_rollup(...)` in `arw/digest.py`, comparing consecutive non-empty `evidence_recorded_at` values per probe and surfacing deterministic `probe_evidence_timestamp_churn` JSON/Markdown evidence with the strongest in-window delta per probe.
- Promoted the new gate into `operator_summary` so digests now carry `churning_probe_timestamps=<count>` and `largest_timestamp_delta_s=<seconds>` in the one-line status plus matching structured summary fields and gate-presence checks.
- Extended `arw/validation.py` to fail closed when the digest JSON block, Markdown heading, or Markdown rationale for timestamp churn is missing, keeping the new gate aligned with the existing ARW evidence-contract pattern.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-churn vs multi-probe churn windows plus missing-heading and missing-rationale validation failures, revalidating with `PYTHONPATH=/Users/wit/.openclaw/workspace/arw-watchtower python3 -m pytest tests/test_digest_format.py tests/test_validation_gate.py -q` (`105 passed`).
- 2026-04-06 build cycle 16:22 ET: closed the remaining Item 24 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-churn-{heading,rationale}-missing-failed` targets in `Makefile`, documenting the drills in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, and extending `tests/test_run_alert_dedup_cli.py` with make-level regression coverage so churn markdown failures now fail closed while preserving `churning_probe_timestamps=1` and `largest_timestamp_delta_s=7200` in the copied-through status line.

## Improvement Item 25 — Probe Evidence Timestamp Backslide Gate

### Problem
ARW now catches missing timestamps, future-dated timestamps, timestamp regressions from present→missing coverage, and large churn jumps, but it still does not explicitly flag probes whose `evidence_recorded_at` moves backward across consecutive healthy runs while staying within the general churn threshold. That leaves a blind spot where clock skew, replayed upstream evidence, or serializer ordering bugs can quietly make evidence look older run over run without ever going missing or exceeding a coarse absolute delta threshold.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp backslide rollup for recent run artifacts keyed by probe name using consecutive non-empty `results[*].evidence.evidence_recorded_at` comparisons.
- [x] Emit a `probe_evidence_timestamp_backslide` JSON block in the digest containing `backsliding_timestamp_probe_count`, `backsliding_timestamp_probes`, `latest_timestamp_backslide_at`, `largest_timestamp_backslide_seconds`, and compact per-probe backslide evidence.
- [x] Render a Markdown section `## Probe evidence timestamp backslide gate` with concise rationale (`backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at`).
- [x] Promote timestamp-backslide visibility into `operator_summary` so the one-line status can report `backsliding_probe_timestamps=<count>` and `largest_timestamp_backslide_s=<seconds>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown timestamp-backslide evidence is missing or malformed.
- [x] Add deterministic tests covering: no backslides, one probe whose evidence timestamp moves backward between consecutive healthy runs, multiple probes with largest-backslide selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{backsliding_timestamp_probe_count, backsliding_timestamp_probes, latest_timestamp_backslide_at, largest_timestamp_backslide_seconds, probes}` by comparing consecutive non-empty `evidence_recorded_at` values per probe and keeping only negative deltas.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stable-vs-backsliding timestamp windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_backslide` block and decide whether the initial rule should trigger on any negative delta or require a minimum absolute backslide threshold.

### Output Contract Draft (2026-04-06, build cycle 14:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_timestamp_backslide` JSON block:
  - `backsliding_timestamp_probe_count`: integer count of distinct probes whose consecutive non-empty evidence timestamps move backward in-window
  - `backsliding_timestamp_probes`: sorted list of probe names whose evidence timestamps backslid in-window
  - `latest_timestamp_backslide_at`: ISO-8601 timestamp of the newest run contributing to a backslide, or `""` when none exist
  - `largest_timestamp_backslide_seconds`: integer largest absolute backward timestamp delta observed among backsliding probes, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, previous_evidence_recorded_at, current_evidence_recorded_at, timestamp_backslide_seconds, latest_timestamp_backslide_at, reason}`
  - `reason`: `probe_evidence_timestamp_backslide_present` when any probe backslides, otherwise `no_probe_evidence_timestamp_backslide`
- Digest Markdown will render a new section `## Probe evidence timestamp backslide gate` with rationale line prefix:
  - `- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:`
- Operator summary will expose both the backsliding-probe count and worst observed backward delta:
  - append `; backsliding_probe_timestamps=<count>; largest_timestamp_backslide_s=<seconds>` to `operator_summary.status_line`
  - persist `backsliding_timestamp_probe_count` and `largest_timestamp_backslide_seconds` in `operator_summary`
  - persist `probe_evidence_timestamp_backslide_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_timestamp_backslide` is missing any of `backsliding_timestamp_probe_count`, `backsliding_timestamp_probes`, `latest_timestamp_backslide_at`, `largest_timestamp_backslide_seconds`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new timestamp-backslide summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence timestamp backslide gate` or `- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:` is missing
- Initial rule choice to validate next:
  - trigger on any negative consecutive delta so ARW catches impossible backward evidence movement immediately, even when the absolute jump is small
  - keep future-dated and missing timestamps out of scope here because Items 22 and 19 already own those fail-closed contracts

### Implementation Notes (2026-04-06, build cycle 16:15 ET)
- Added `load_probe_evidence_timestamp_backslide_rollup(...)` in `arw/digest.py`, comparing consecutive non-empty `evidence_recorded_at` values per probe and persisting only negative deltas as deterministic `probe_evidence_timestamp_backslide` JSON/Markdown evidence.
- Promoted the new gate into `operator_summary` so digests now carry `backsliding_probe_timestamps=<count>` and `largest_timestamp_backslide_s=<seconds>` in the one-line status plus matching structured summary fields and gate-presence checks.
- Extended `arw/validation.py` to fail closed when the digest JSON block, Markdown heading, or Markdown rationale for timestamp backslide is missing, keeping the new gate aligned with the existing ARW evidence-contract pattern.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-backslide vs multi-probe backslide windows plus missing-heading and missing-rationale validation failures, revalidating with `PYTHONPATH=/Users/wit/.openclaw/workspace/arw-watchtower python3 -m pytest tests/test_digest_format.py tests/test_validation_gate.py -q` (`111 passed`).
- 2026-04-06 build cycle 16:22 ET: closed the remaining Item 25 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-backslide-{heading,rationale}-missing-failed` targets in `Makefile`, documenting the drills in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, patching `arw/validation.py` to preserve the new backslide summary fields in copied-through validation evidence, and extending `tests/test_run_alert_dedup_cli.py` with make-level regression coverage so backslide markdown failures now fail closed while preserving `backsliding_probe_timestamps=1` and `largest_timestamp_backslide_s=180` in the copied-through status line.

## Improvement Item 26 — Probe Evidence Timestamp Freeze Gate

### Problem
ARW now catches missing timestamps, future-dated timestamps, churn, and backward movement, but it still does not explicitly surface probes whose `evidence_recorded_at` stays exactly unchanged across consecutive otherwise healthy runs. That leaves a blind spot where upstream evidence can silently freeze and get replayed run after run without ever tripping missing/backslide/churn thresholds, which weakens trust because operators only see that a timestamp exists, not that it has stopped moving entirely.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp freeze rollup for recent run artifacts keyed by probe name using consecutive non-empty `results[*].evidence.evidence_recorded_at` comparisons.
- [x] Emit a `probe_evidence_timestamp_freeze` JSON block in the digest containing `frozen_timestamp_probe_count`, `frozen_timestamp_probes`, `latest_timestamp_freeze_at`, `largest_timestamp_freeze_streak`, and compact per-probe freeze evidence.
- [x] Render a Markdown section `## Probe evidence timestamp freeze gate` with concise rationale (`frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at`).
- [x] Promote timestamp-freeze visibility into `operator_summary` so the one-line status can report `frozen_probe_timestamps=<count>` and `largest_timestamp_freeze_streak=<runs>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown timestamp-freeze evidence is missing or malformed.
- [x] Add deterministic tests covering: no frozen timestamps, one probe whose evidence timestamp repeats across consecutive healthy runs, multiple probes with largest-streak selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{frozen_timestamp_probe_count, frozen_timestamp_probes, latest_timestamp_freeze_at, largest_timestamp_freeze_streak, probes}` by comparing consecutive non-empty `evidence_recorded_at` values per probe and collapsing repeated equal timestamps into streaks.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stable-vs-frozen timestamp windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_freeze` block and decide whether the first version should trigger on any repeated equal timestamp pair or require a minimum streak length of 2 consecutive repeated steps.

### Output Contract Draft (2026-04-06, build cycle 18:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_timestamp_freeze` JSON block:
  - `frozen_timestamp_probe_count`: integer count of distinct probes whose consecutive non-empty evidence timestamps repeat unchanged in-window
  - `frozen_timestamp_probes`: sorted list of probe names whose evidence timestamps froze in-window
  - `latest_timestamp_freeze_at`: ISO-8601 timestamp of the newest run contributing to a freeze streak, or `""` when none exist
  - `largest_timestamp_freeze_streak`: integer largest consecutive repeated-timestamp streak observed among frozen probes, or `0` when none exist
  - `probes`: compact per-probe list containing `{probe_name, evidence_recorded_at, freeze_streak, latest_timestamp_freeze_at, reason}`
  - `reason`: `probe_evidence_timestamp_freeze_present` when any probe freezes, otherwise `no_probe_evidence_timestamp_freeze`
- Digest Markdown will render a new section `## Probe evidence timestamp freeze gate` with rationale line prefix:
  - `- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:`
- Operator summary will expose both the frozen-probe count and worst repeated-timestamp streak:
  - append `; frozen_probe_timestamps=<count>; largest_timestamp_freeze_streak=<runs>` to `operator_summary.status_line`
  - persist `frozen_timestamp_probe_count` and `largest_timestamp_freeze_streak` in `operator_summary`
  - persist `probe_evidence_timestamp_freeze_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_timestamp_freeze` is missing any of `frozen_timestamp_probe_count`, `frozen_timestamp_probes`, `latest_timestamp_freeze_at`, `largest_timestamp_freeze_streak`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new timestamp-freeze summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence timestamp freeze gate` or `- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:` is missing
- Initial rule choice to validate next:
  - trigger only when the same non-empty timestamp repeats across at least 2 consecutive newest-run transitions so ARW avoids flagging a single incidental duplicate write
  - keep stale-age evaluation out of scope here because Items 18, 20, and 21 already own age/freshness behavior

### Implementation Notes (2026-04-07, build cycle 20:15 ET)
- Added `load_probe_evidence_timestamp_freeze_rollup(...)` in `arw/digest.py`, collapsing consecutive equal non-empty `evidence_recorded_at` values into deterministic per-probe freeze streaks and surfacing `probe_evidence_timestamp_freeze` JSON/Markdown evidence.
- Promoted the new gate into `operator_summary` so digests now carry `frozen_probe_timestamps=<count>` and `largest_timestamp_freeze_streak=<runs>` in the one-line status plus matching structured summary fields and gate-presence checks.
- Extended `arw/validation.py` to fail closed when the digest JSON block, Markdown heading, or Markdown rationale for timestamp freeze is missing, keeping the new gate aligned with the existing ARW evidence-contract pattern.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-freeze vs multi-probe freeze windows plus missing-heading and missing-rationale validation failures.
- 2026-04-07 build cycle 10:15 ET: closed the remaining Item 26 proof gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-freeze-{heading,rationale}-missing-failed` drills, documenting the recovery path in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, and extending `tests/test_run_alert_dedup_cli.py` so freeze markdown failures now fail closed while preserving `frozen_probe_timestamps=1` and `largest_timestamp_freeze_streak=3` in the copied-through status line.

## Improvement Item 27 — Probe Evidence Timestamp Jump Concentration Gate

### Problem
ARW now catches missing timestamps, future-dated timestamps, churn, backslides, and total freezes, but it still does not explicitly surface when one probe accounts for most of the timestamp volatility in the digest window. That leaves a blind spot where broad timestamp churn can look evenly distributed even when a single probe is responsible for nearly all suspicious jumps and should become the roadmap focus.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp jump concentration rollup for recent run artifacts keyed by probe name using absolute consecutive `results[*].evidence.evidence_recorded_at` deltas already surfaced by Item 24.
- [x] Emit a `probe_evidence_timestamp_jump_concentration` JSON block in the digest containing `dominant_probe_name`, `dominant_probe_jump_count`, `dominant_probe_jump_ratio`, `latest_dominant_jump_at`, and compact per-probe jump evidence.
- [x] Render a Markdown section `## Probe evidence timestamp jump concentration gate` with concise rationale (`dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at`).
- [x] Promote jump-concentration visibility into `operator_summary` so the one-line status can report `dominant_timestamp_jump_probe=<name|none>` and `dominant_timestamp_jump_ratio=<ratio>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown jump-concentration evidence is missing or malformed.
- [x] Add deterministic tests covering: no timestamp jumps, evenly distributed jumps with no dominant probe, one probe responsible for the majority of in-window jumps, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{dominant_probe_name, dominant_probe_jump_count, dominant_probe_jump_ratio, latest_dominant_jump_at, probes}` by reusing consecutive timestamp-delta logic from the existing churn/backslide helpers.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-dominance vs dominant-probe jump windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_jump_concentration` block and decide whether the first version should require a strict majority of in-window jumps (`> 0.5`) or a configurable dominance threshold.

### Rule Lock (2026-04-07, build cycle 14:15 ET)
- The first ARW version of jump concentration now triggers only when one probe owns a strict majority of in-window non-zero timestamp jumps (`dominant_probe_jump_ratio > 0.5`), keeping the signal focused on obvious single-probe volatility instead of mixed cross-probe churn.
- Ties and exactly-half splits intentionally resolve to `no_dominant_timestamp_jump_probe`, so operators do not get a misleading winner when volatility is broadly distributed.
- `largest_timestamp_delta_seconds` remains probe-local supporting evidence inside each per-probe entry, but does not override the majority rule, because Item 24 already owns broad absolute churn severity.

### Next Implementation Step (2026-04-07, build cycle 14:15 ET)
- [x] Implement the digest/validation vertical slice for Item 27 by adding `load_probe_evidence_timestamp_jump_concentration_rollup(...)` in `arw/digest.py`, surfacing `probe_evidence_timestamp_jump_concentration` JSON/Markdown plus `dominant_timestamp_jump_probe` / `dominant_timestamp_jump_ratio` in `operator_summary`, and locking no-dominance vs dominant-probe coverage in `tests/test_digest_format.py` + `tests/test_validation_gate.py` before operator-path drills.

### Implementation Notes (2026-04-07, build cycle 20:15 ET)
- Added `load_probe_evidence_timestamp_jump_concentration_rollup(...)` in `arw/digest.py` to count per-probe non-zero consecutive `evidence_recorded_at` jumps, compute per-probe jump ratios, and trigger only when one probe owns a strict majority of in-window jumps.
- Surfaced deterministic `probe_evidence_timestamp_jump_concentration` JSON/Markdown plus `dominant_timestamp_jump_probe` and `dominant_timestamp_jump_ratio` in `operator_summary`, preserving `none/0.000` output when volatility is evenly distributed.
- Extended `arw/validation.py` to fail closed on missing jump-concentration digest JSON, operator-summary fields, Markdown heading, and Markdown rationale.
- Locked focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-dominance vs dominant-probe windows plus missing-block, missing-heading, and missing-rationale validation failures (`python3 -m pytest tests/test_digest_format.py tests/test_validation_gate.py -q`).
- 2026-04-07 build cycle 18:15 ET: closed the remaining Item 27 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-{heading,rationale}-missing-failed` drills, seeding a `queue_smoke`-dominant jump window that preserves `dominant_timestamp_jump_probe=queue_smoke` and `dominant_timestamp_jump_ratio=0.750` in the copied-through status line, and extending `tests/test_run_alert_dedup_cli.py` so both Markdown failure branches now fail closed with exact missing-evidence proof.

### Output Contract Draft (2026-04-07, build cycle 12:15 ET)
- Daily digests will emit a deterministic top-level `probe_evidence_timestamp_jump_concentration` JSON block:
  - `dominant_probe_name`: probe name responsible for the largest share of in-window non-zero timestamp jumps, or `""` when no dominant probe exists
  - `dominant_probe_jump_count`: integer count of qualifying jumps attributed to the dominant probe, or `0` when none exist
  - `dominant_probe_jump_ratio`: rounded share of all in-window non-zero timestamp jumps attributed to the dominant probe (`0.0` when none exist)
  - `latest_dominant_jump_at`: ISO-8601 timestamp of the newest run contributing to the dominant probe's jump concentration, or `""` when none exist
  - `probes`: compact per-probe list containing `{probe_name, jump_count, jump_ratio, latest_jump_at, largest_timestamp_delta_seconds, reason}`
  - `reason`: `dominant_timestamp_jump_probe_present` when one probe crosses the dominance threshold, otherwise `no_dominant_timestamp_jump_probe`
- Digest Markdown will render a new section `## Probe evidence timestamp jump concentration gate` with rationale line prefix:
  - `- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:`
- Operator summary will expose both the dominant probe identity and its share of timestamp jumps:
  - append `; dominant_timestamp_jump_probe=<name|none>; dominant_timestamp_jump_ratio=<ratio>` to `operator_summary.status_line`
  - persist `dominant_timestamp_jump_probe` and `dominant_timestamp_jump_ratio` in `operator_summary`
  - persist `probe_evidence_timestamp_jump_concentration_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `probe_evidence_timestamp_jump_concentration` is missing any of `dominant_probe_name`, `dominant_probe_jump_count`, `dominant_probe_jump_ratio`, `latest_dominant_jump_at`, `probes`, or `reason`
  - digest `operator_summary` must fail closed when the new jump-concentration summary fields are missing
  - digest Markdown must fail closed when either `## Probe evidence timestamp jump concentration gate` or `- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:` is missing
- Initial rule choice to validate next:
  - require a strict majority of in-window non-zero timestamp jumps (`dominant_probe_jump_ratio > 0.5`) so the first version only flags clear single-probe concentration instead of ordinary mixed churn
  - treat zero-jump and fully frozen windows as out of scope here because Item 26 already owns freeze detection and Item 24 owns broad churn detection

## Improvement Item 28 — Probe Evidence Timestamp Cohort Gate

### Problem
ARW now catches missing timestamps, future-dated timestamps, churn, backslides, freezes, and single-probe jump concentration, but it still does not explicitly surface when multiple probes suddenly share the exact same `evidence_recorded_at` in one run window. That leaves a blind spot where a shared upstream cache, fan-out copier, or stale bundle can make timestamp signals look individually healthy while many probes are actually replaying one common evidence snapshot.

### Acceptance Criteria
- [x] Add deterministic probe-evidence-timestamp cohort rollup for recent run artifacts keyed by `evidence_recorded_at`, counting same-timestamp clusters across distinct probes within each run.
- [x] Emit a `probe_evidence_timestamp_cohort` JSON block in the digest containing `largest_timestamp_cohort_size`, `largest_timestamp_cohort_at`, `largest_timestamp_cohort_run_at`, `cohort_probe_names`, and compact per-cohort evidence.
- [x] Render a Markdown section `## Probe evidence timestamp cohort gate` with concise rationale (`largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at`).
- [x] Promote cohort visibility into `operator_summary` so the one-line status can report `largest_timestamp_cohort=<count>` and `timestamp_cohort_at=<timestamp|none>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown cohort evidence is missing or malformed.
- [x] Add deterministic tests covering: no shared timestamp cohorts, a benign two-probe cohort below threshold, a multi-probe dominant cohort, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Implementation Notes (2026-04-08, build cycle 12:15 ET)
- Closed the remaining Item 28 operator-path gap by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, each seeding a three-probe shared-timestamp cohort while preserving a copied-through green status line with `largest_timestamp_cohort=3` and `timestamp_cohort_at=2026-04-08T12:35:00+00:00`.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage for both Markdown failure branches, proving cohort heading/rationale loss now fails closed with exact `validation_evidence_present` evidence instead of relying only on digest/validation unit tests.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators have a documented deterministic recovery drill for Item 28 cohort-proof loss.

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{largest_timestamp_cohort_size, largest_timestamp_cohort_at, largest_timestamp_cohort_run_at, cohort_probe_names, cohorts}` by grouping non-empty `results[*].evidence.evidence_recorded_at` values per run across probes.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for below-threshold vs above-threshold cohort windows.

### Smallest First Step
- [x] Lock the output contract for the digest-side `probe_evidence_timestamp_cohort` block and decide whether the first version should trigger at `>=3` probes sharing one timestamp or use a ratio of timestamped probes in the run.

### Draft Direction (2026-04-08, build cycle 00:15 UTC)
- First version should prefer a fixed minimum cohort size of `3` probes sharing the same non-empty `evidence_recorded_at` within a single run so ARW catches suspicious broad replay without overreacting to normal paired probes.
- Per-cohort evidence should preserve `{run_finished_at, evidence_recorded_at, probe_names, probe_count, reason}` so future operator-path drills can prove copied-through status-line behavior.
- Validation should require both the digest JSON block and a Markdown rationale line prefix `- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:` before this gate counts as present.

### Implementation Notes (2026-04-08, build cycle 10:15 ET)
- Added `load_probe_evidence_timestamp_cohort_rollup(...)` in `arw/digest.py` with a fixed minimum cohort size of `3`, per-run grouping by `evidence_recorded_at`, deterministic latest-wins tie handling, and compact persisted cohort evidence `{run_finished_at, evidence_recorded_at, probe_names, probe_count, reason}`.
- Wired `probe_evidence_timestamp_cohort` into emitted digest JSON/Markdown and `operator_summary`, so ARW now surfaces `largest_timestamp_cohort=<count>` and `timestamp_cohort_at=<timestamp|none>` alongside the existing timestamp anomaly gates.
- Extended `arw/validation.py` to require the new digest JSON block, the `## Probe evidence timestamp cohort gate` Markdown heading, and the cohort rationale line prefix before validation evidence passes.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-cohort, below-threshold pair, dominant multi-probe cohort, and missing heading/rationale failures.
- Revalidated via: `python3 -m pytest tests/test_digest_format.py tests/test_validation_gate.py -q`.

## Improvement Item 29 — Probe Evidence Timestamp Cohort Recurrence Gate

### Problem
ARW can now catch a suspicious same-timestamp probe cohort inside a single run, but it still does not explicitly surface when the same cohort keeps reappearing across consecutive runs. That leaves a blind spot where a shared stale bundle or cache fan-out can look like an isolated anomaly in each digest even though the real reliability problem is that the exact timestamp cohort is persisting run after run.

### Acceptance Criteria
- [x] Add deterministic cohort-recurrence rollup for recent run artifacts keyed by repeated `evidence_recorded_at` cohort membership across consecutive runs.
- [x] Emit a `probe_evidence_timestamp_cohort_recurrence` JSON block in the digest containing `recurring_cohort_count`, `longest_cohort_recurrence`, `latest_recurring_cohort_at`, `dominant_recurring_cohort`, and compact per-cohort evidence.
- [x] Render a Markdown section `## Probe evidence timestamp cohort recurrence gate` with concise rationale (`recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at`).
- [x] Promote cohort recurrence into `operator_summary` so the one-line status can report `recurring_timestamp_cohorts=<count>` and `longest_timestamp_cohort_recurrence=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown recurrence evidence is missing or malformed.
- [x] Add deterministic tests covering: no recurring cohorts, one cohort that repeats across consecutive runs, multiple recurring cohorts with longest-streak selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{recurring_cohort_count, longest_cohort_recurrence, latest_recurring_cohort_at, dominant_recurring_cohort, cohorts}` by reusing the shipped per-run timestamp cohort grouping and then counting consecutive repeated cohort signatures.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for one-off vs recurring cohort signatures.

### Smallest First Step
- [x] Lock the cohort signature contract for recurrence counting, deciding whether the first version keys recurrence by exact `{evidence_recorded_at, sorted probe_names}` or allows partial-overlap probe sets.

### Draft Direction (2026-04-08, build cycle 14:15 ET)
- First version should key recurrence by exact `{evidence_recorded_at, sorted probe_names}` so ARW lands a deterministic chronic-cohort signal before attempting fuzzier overlap heuristics.
- A cohort recurrence should count only consecutive in-window runs so the signal stays distinct from broader timestamp churn and single-run cohort detection.
- Validation should require both the digest JSON block and a Markdown rationale line prefix `- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:` before this gate counts as present.

### Implementation Notes (2026-04-08, build cycle 18:15 ET)
- Closed the remaining proof gap for Item 29 by updating stale `tests/test_validation_gate.py` digest fixtures and gate expectations so they include the already-landed `probe_evidence_timestamp_cohort_recurrence` JSON block plus `recurring_timestamp_cohort_count` / `longest_timestamp_cohort_recurrence` operator-summary fields.
- Added fail-closed validation coverage for missing recurrence JSON, missing `## Probe evidence timestamp cohort recurrence gate` heading, and missing `- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:` rationale line.
- Revalidated the shipped digest + validation slice with `python3 -m pytest -q tests/test_digest_format.py tests/test_validation_gate.py`.

### Implementation Notes (2026-04-08, build cycle 20:15 ET)
- Closed the remaining operator-path gap for Item 29 by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-{heading,rationale}-missing-failed` drills in `Makefile`, each seeding a recurring three-run shared-timestamp cohort before corrupting exactly one recurrence Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage proving both recurrence Markdown failure branches fail closed while copied-through scorecard status preserves `recurring_timestamp_cohorts=1` and `longest_timestamp_cohort_recurrence=3`.
- Documented the deterministic recovery drill in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, then revalidated with `python3 -m pytest -q tests/test_run_alert_dedup_cli.py -k cohort_recurrence`.

## Improvement Item 30 — Probe Evidence Timestamp Cohort Expansion Gate

### Problem
ARW can now catch a suspicious same-timestamp probe cohort inside one run and detect exact cohort recurrence across consecutive runs, but it still does not explicitly surface when the same timestamp cohort keeps returning with a changing, widening probe set. That leaves a blind spot where a shared stale bundle can spread from a small cohort to a broader blast radius while the exact-signature recurrence gate stays quiet because membership changed.

### Acceptance Criteria
- [x] Add deterministic cohort-expansion rollup for recent run artifacts keyed by repeated `evidence_recorded_at` cohorts across consecutive runs with overlapping probe membership.
- [x] Emit a `probe_evidence_timestamp_cohort_expansion` JSON block in the digest containing `expanding_cohort_count`, `largest_cohort_expansion`, `latest_expanding_cohort_at`, `dominant_expanding_cohort`, and compact per-cohort evidence.
- [x] Render a Markdown section `## Probe evidence timestamp cohort expansion gate` with concise rationale (`expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at`).
- [x] Promote cohort expansion into `operator_summary` so the one-line status can report `expanding_timestamp_cohorts=<count>` and `largest_timestamp_cohort_expansion=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown expansion evidence is missing or malformed.
- [x] Add deterministic tests covering: no expansions, an exact recurring same-size cohort, one cohort that grows across consecutive runs, multiple expanding cohorts with largest-growth selection, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{expanding_cohort_count, largest_cohort_expansion, latest_expanding_cohort_at, dominant_expanding_cohort, cohorts}` by reusing the shipped per-run timestamp cohort grouping and comparing consecutive runs for the same timestamp with overlapping probe sets.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for stable-vs-expanding cohort windows.

### Smallest First Step
- [x] Lock the cohort linkage contract for expansion counting, deciding whether the first version keys expansion by exact `evidence_recorded_at` only or allows near-match timestamp buckets.

### Draft Direction (2026-04-09, build cycle 10:15 ET)
- First version should link cohort expansion only when consecutive runs share the exact same non-empty `evidence_recorded_at`, so ARW stays deterministic and does not guess across near-match timestamps.
- Require both probe-set overlap and a positive net size increase (`current_probe_count > previous_probe_count`) before counting an expansion, so exact repeats stay owned by Item 29 and shrinking cohorts stay out of scope for now.
- Validation should require both the digest JSON block and a Markdown rationale line prefix `- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:` before this gate counts as present.

### Implementation Notes (2026-04-09, build cycle 12:15 ET)
- Added `load_probe_evidence_timestamp_cohort_expansion_rollup(...)` in `arw/digest.py` with the locked deterministic linkage rule: only consecutive runs sharing the exact same non-empty `evidence_recorded_at` can expand, and the newer cohort must both overlap and grow.
- Extended emitted digest JSON, Markdown, and `operator_summary` status output so ARW now persists `probe_evidence_timestamp_cohort_expansion` plus `expanding_timestamp_cohorts=<count>` and `largest_timestamp_cohort_expansion=<count>` in the one-line operator snapshot.
- Hardened `arw/validation.py` so missing cohort-expansion JSON, heading, or rationale evidence fails closed and copied-through validation operator summaries now preserve the new expansion counters.
- Added deterministic regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for no-expansion windows, same-size recurrence, cohort growth, largest-growth selection, and missing-heading / missing-rationale failures.
- Revalidated via: `python3 -m pytest -q tests/test_digest_format.py tests/test_validation_gate.py`.

### Implementation Notes (2026-04-09, build cycle 14:15 ET)
- Closed the remaining operator-path gap for Item 30 by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-{heading,rationale}-missing-failed` drills in `Makefile`, each seeding a widening same-timestamp cohort before corrupting exactly one expansion Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage proving both expansion Markdown failure branches fail closed while copied-through scorecard status preserves `expanding_timestamp_cohorts=1` and `largest_timestamp_cohort_expansion=2`.
- Documented the deterministic recovery drill in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, then revalidated with `python3 -m pytest -q tests/test_run_alert_dedup_cli.py -k cohort_expansion`.

## Improvement Item 31 — Probe Evidence Timestamp Cohort Rotation Gate

### Problem
ARW can now detect same-timestamp probe cohorts, exact cohort recurrence, and widening cohort blast radius, but it still does not explicitly surface when a shared `evidence_recorded_at` cohort keeps coming back with overlapping, rotated membership. That leaves a blind spot where stale bundled evidence can walk across the probe set without triggering the recurrence gate (membership changed) or the expansion gate (size stayed flat or partly swapped).

### Acceptance Criteria
- [x] Add deterministic cohort-rotation rollup for recent run artifacts keyed by repeated non-empty `evidence_recorded_at` cohorts across consecutive runs with overlapping but changed probe membership.
- [x] Emit a `probe_evidence_timestamp_cohort_rotation` JSON block in the digest containing `rotating_cohort_count`, `largest_rotation_probe_count`, `latest_rotating_cohort_at`, `dominant_rotating_cohort`, and compact per-cohort evidence.
- [x] Render a Markdown section `## Probe evidence timestamp cohort rotation gate` with concise rationale (`rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at`).
- [x] Promote cohort rotation into `operator_summary` so the one-line status can report `rotating_timestamp_cohorts=<count>` and `largest_timestamp_cohort_rotation=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown rotation evidence is missing or malformed.
- [x] Add deterministic tests covering: no rotation, exact same-membership recurrence, pure expansion without exits, and one cohort with both entering and exiting probes across consecutive runs.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{rotating_cohort_count, largest_rotation_probe_count, latest_rotating_cohort_at, dominant_rotating_cohort, cohorts}` by comparing consecutive exact-timestamp cohorts for overlap plus membership swaps.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for recurrence-vs-expansion-vs-rotation windows.

### Smallest First Step
- [x] Lock the rotation contract, requiring both at least one entering probe and at least one exiting probe so the gate stays distinct from Item 30 expansion.

### Draft Direction (2026-04-09, build cycle 16:15 ET)
- First version should key cohort rotation only on consecutive runs sharing the exact same non-empty `evidence_recorded_at`, so ARW stays deterministic and does not guess across near-match timestamps.
- Require both probe-set overlap and at least one entering probe plus at least one exiting probe before counting rotation, so exact repeats stay owned by Item 29 and join-only growth stays owned by Item 30.
- Measure `largest_rotation_probe_count` as the symmetric-difference size of the rotated cohort membership, and persist `dominant_rotating_cohort` as the timestamp plus sorted probe names from the newest rotating cohort.
- Validation should require both the digest JSON block and a Markdown rationale line prefix `- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:` before this gate counts as present.

### Implementation Notes (2026-04-09, build cycle 20:15 ET)
- Closed the remaining operator-path gap for Item 31 by adding deterministic `make verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-{heading,rationale}-missing-failed` drills in `Makefile`, each seeding a same-timestamp cohort that rotates from `routing_smoke,recall_smoke,queue_smoke` to `recall_smoke,queue_smoke,search_smoke` before corrupting exactly one rotation Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level regression coverage proving both rotation Markdown failure branches fail closed while copied-through scorecard status preserves `rotating_timestamp_cohorts=1` and `largest_timestamp_cohort_rotation=2`.
- Documented the deterministic recovery drill in `docs/RUNNER.md` + `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`, then revalidated with `python3 -m pytest -q tests/test_run_alert_dedup_cli.py -k cohort_rotation`.

## Improvement Item 32 — Probe Evidence Timestamp Cohort Contraction Gate

### Problem
ARW can now detect same-timestamp probe cohorts, exact cohort recurrence, join-only expansion, and overlap-plus-swap rotation, but it still does not explicitly surface when a shared `evidence_recorded_at` cohort keeps coming back with fewer probes and no replacements. That leaves a blind spot where stale bundled evidence can quietly shrink across the probe set without triggering the recurrence gate (membership unchanged), the expansion gate (new probes joined), or the rotation gate (no entering probes).

### Acceptance Criteria
- [x] Add deterministic cohort-contraction rollup for recent run artifacts keyed by repeated non-empty `evidence_recorded_at` cohorts across consecutive runs where the newer cohort is a strict subset of the prior cohort.
- [x] Emit a `probe_evidence_timestamp_cohort_contraction` JSON block in the digest containing `contracting_cohort_count`, `largest_contraction_probe_count`, `latest_contracting_cohort_at`, `dominant_contracting_cohort`, and compact per-cohort evidence.
- [x] Render a Markdown section `## Probe evidence timestamp cohort contraction gate` with concise rationale (`contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at`).
- [x] Promote cohort contraction into `operator_summary` so the one-line status can report `contracting_timestamp_cohorts=<count>` and `largest_timestamp_cohort_contraction=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown contraction evidence is missing or malformed.
- [x] Add deterministic tests covering: no contraction, exact same-membership recurrence, pure expansion without exits, pure rotation with entering probes, and one cohort with exits-only shrinkage across consecutive runs.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent run artifacts and returns `{contracting_cohort_count, largest_contraction_probe_count, latest_contracting_cohort_at, dominant_contracting_cohort, cohorts}` by comparing consecutive exact-timestamp cohorts for exits-only shrinkage.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for recurrence-vs-expansion-vs-rotation-vs-contraction windows.

### Smallest First Step
- [x] Lock the contraction contract, requiring one or more exiting probes and zero entering probes so the gate stays distinct from Item 30 expansion and Item 31 rotation.

### Draft Direction (2026-04-10, build cycle 10:30 ET)
- First version should key cohort contraction only on consecutive runs sharing the exact same non-empty `evidence_recorded_at`, so ARW stays deterministic and does not guess across near-match timestamps.
- Require the newer probe set to be a strict subset of the previous cohort, with at least one exiting probe and no entering probes, so exact repeats stay owned by Item 29 and overlap-plus-swap cases stay owned by Item 31.
- Measure `largest_contraction_probe_count` as the number of exited probes between the prior cohort and the newer contracted cohort, and persist `dominant_contracting_cohort` as the timestamp plus sorted probe names from the newest contracted cohort.
- Validation should require both the digest JSON block and a Markdown rationale line prefix `- contracting_cohort_count/largest_contraction_probe_count/latest_contracting_cohort_at:` before this gate counts as present.

### Implementation Note (2026-04-10, build cycle 11:44 ET)
- Landed `probe_evidence_timestamp_cohort_contraction` end to end in `arw/digest.py` and `arw/validation.py`, including operator-summary/status-line propagation and fail-closed evidence inspection for the new JSON and Markdown contract.
- Added deterministic regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py`, then revalidated with `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

## Improvement Item 33 — Cron Fire Smoke Probe

### Problem
ARW’s product story explicitly says it should catch scheduled workflows that silently break, and the spec’s MVP scope already names `cron fire` as a target probe scenario. But the current smoke suite still only covers routing, think-state consistency, and recall. That leaves a practical blind spot where schedule/cadence regressions can exist while ARW still reports a healthy probe surface.

### Acceptance Criteria
- [ ] Add a deterministic `cron_fire_smoke` probe in `arw/probes.py` using public-safe synthetic schedule fixtures instead of live host cron state.
- [ ] Classify at least three schedule outcomes with stable rules: on-time, late/degraded, and missing/fail.
- [ ] Persist compact schedule evidence in run artifacts (`job_name`, `expected_fire_at`, `observed_fire_at`, `lateness_seconds`, `reason`) so operators can inspect exactly why the probe passed or failed.
- [ ] Include the new probe in the default smoke suite and document it in the operator-facing probe catalog / release surface.
- [ ] Add deterministic regression coverage for healthy, degraded-late, missing-fire, and mixed-fixture windows.
- [ ] Keep ARW scope boundaries unchanged (synthetic fixtures only, ARW-only writes).

### Suggested First Task
- [ ] Lock the synthetic schedule fixture contract in `arw/probes.py` and add focused unit coverage for the pass/degraded/fail classification helper before wiring it into `run_smoke_suite()`.
- [ ] Update `skills/assistant-reliability-watchtower/references/probe-catalog.md` so the release surface reflects the new cron/schedule coverage once the probe lands.

### Smallest First Step
- [ ] Freeze the lateness contract first: decide the exact threshold where a scheduled job becomes `degraded` versus `fail`, so the probe stays deterministic and does not depend on host timing quirks.

### Draft Direction (2026-04-11, weekend mini-cycle 12:00 ET)
- First version should stay entirely synthetic and repo-backed: model a few expected ARW job firings with fixed timestamps and compare them against fixed observed timestamps in fixtures, rather than reading host cron state or gateway job metadata directly.
- Treat missing scheduled firings as `fail`, late-but-present firings as `degraded`, and on-time firings as `pass`, with evidence compact enough to show the exact offending jobs in a one-line logic snippet later.
- Wire the probe into the existing smoke suite so ARW’s default health signal covers the same scheduled-workflow story promised in `README.md` and `docs/SPEC.md`.
- Keep the initial surface small: one deterministic helper, one probe result, one smoke-suite addition, one probe-catalog update, and focused tests.

## Improvement Item 13 — Recovery Loop Drift Gate

### Problem
ARW now fails closed on missing evidence and surfaces multiple drift patterns, but it still does not explicitly show when operators are stuck replaying the same recovery path across consecutive build cycles. That leaves a blind spot where repeated reruns, copied-forward validation failures, or recurring make-level recovery drills can quietly normalize without appearing as a first-class reliability signal.

### Acceptance Criteria
- [x] Add deterministic recovery-loop rollup for recent ARW validation and recovery artifacts covering repeated failed checks and repeated recovery scenario usage in the digest window.
- [x] Emit a `recovery_loop_drift` JSON block in the digest containing `recovery_event_count`, `looped_failed_checks`, `latest_recovery_at`, and compact per-event evidence.
- [x] Render a Markdown section `## Recovery loop drift gate` with concise rationale (`recovery_event_count/looped_failed_checks/latest_recovery_at`).
- [x] Promote recovery-loop drift into `operator_summary` so the one-line status can report `recovery_loops=<count>` and `looped_checks=<count>`.
- [x] Extend validation evidence inspection to fail closed when the new digest JSON/Markdown recovery-loop evidence is required but missing or malformed.
- [x] Add deterministic tests covering: no recovery-loop evidence in-window, one repeated failed-check recovery pattern, multiple recovery events collapsing to unique `looped_failed_checks`, and missing-heading / missing-rationale evidence failures.
- [x] Keep ARW scope boundaries unchanged (read/write remains ARW-scoped only).

### Suggested First Task
- [x] Implement a pure helper in `arw/digest.py` that loads recent `validation-*.json` artifacts plus deterministic recovery-scenario outputs and returns `{recovery_event_count, looped_failed_checks, latest_recovery_at, events}` for the digest window.
- [x] Add focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for empty vs populated recovery-loop drift rollups.

### Implementation Notes (2026-03-27, build cycle 12:15 ET)
- Added `load_recovery_loop_drift_rollup(...)` in `arw/digest.py` to scan in-window `validation-*.json` artifacts, ignore first-seen one-off failures, and persist only repeated failed-check events as deterministic recovery-loop evidence with `recovered_at`, `source`, `failed_checks`, `status_line`, and `reason`.
- Wired the resulting `recovery_loop_drift` block into emitted digest JSON/Markdown plus `operator_summary`, so ARW now surfaces `recovery_loops=<count>` and `looped_checks=<count>` alongside the existing drift gates.
- Extended `arw/validation.py` so digest JSON, digest Markdown, and digest `operator_summary` all fail closed when recovery-loop drift evidence is missing.
- Added focused regression coverage in `tests/test_digest_format.py` and `tests/test_validation_gate.py` for populated recovery-loop rendering, repeated-check rollups, missing-block validation failure, and missing-rationale validation failure.
- Revalidated via: `python3 -m unittest tests/test_digest_format.py tests/test_validation_gate.py`.

### Implementation Notes (2026-03-27, build cycle 14:15 ET)
- Closed the remaining operator-path gap by adding deterministic `make verify-scorecard-preamble-recovery-loop-heading-missing-failed` and `...-rationale-missing-failed` targets in `Makefile`, each seeding repeated failed `validation-*.json` artifacts so the digest deterministically carries `recovery_loops=1` / `looped_checks=1` before corrupting exactly one recovery-loop Markdown contract branch.
- Extended `tests/test_run_alert_dedup_cli.py` with make-level coverage that proves the rendered preamble fails closed on recovery-loop heading loss vs rationale loss while preserving the copied-through recovery-loop counts in the final status line.
- Updated `docs/RUNNER.md` and `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` so operators now have documented deterministic recipes for exercising recovery-loop drift evidence loss without waiting for organic repeated recovery churn.
- Revalidated via: `python3 -m unittest tests/test_run_alert_dedup_cli.py -k recovery_loop`.

### Smallest First Step
- [x] Lock which existing ARW artifacts count as a recovery-loop signal (`validation-*.json` failed checks only vs explicit make-level recovery scenario artifacts too) and freeze the output contract for the digest-side `recovery_loop_drift` block.

### Output Contract Draft (2026-03-27, build cycle 10:15 ET)
- Daily digests will emit a deterministic top-level `recovery_loop_drift` JSON block:
  - `recovery_event_count`: integer count of in-window recovery-loop events derived from repeated failed validation checks and/or deterministic recovery scenario artifacts
  - `looped_failed_checks`: sorted list of unique failed validation checks that reappeared across recovery-loop events
  - `latest_recovery_at`: ISO-8601 timestamp of the newest recovery-loop event, or `""` when none exist
  - `events`: compact per-event list containing `{recovered_at, source, failed_checks, status_line, reason}`
  - `reason`: `recovery_loops_present` when repeated recovery evidence exists, otherwise `no_recovery_loops`
- Digest Markdown will render a new section `## Recovery loop drift gate` with rationale line prefix:
  - `- recovery_event_count/looped_failed_checks/latest_recovery_at:`
- Operator summary will expose both raw loop count and unique repeated checks:
  - append `; recovery_loops=<count>; looped_checks=<count>` to `operator_summary.status_line`
  - persist `recovery_loop_count` and `looped_check_count` in `operator_summary`
  - persist `recovery_loop_drift_present` in `operator_summary.checks`
- Validation-evidence follow-on contract:
  - digest JSON must fail closed when `recovery_loop_drift` is missing any of `recovery_event_count`, `looped_failed_checks`, `latest_recovery_at`, `events`, or `reason`
  - digest `operator_summary` must fail closed when the new recovery-loop summary fields are missing
  - digest Markdown must fail closed when either `## Recovery loop drift gate` or `- recovery_event_count/looped_failed_checks/latest_recovery_at:` is missing
