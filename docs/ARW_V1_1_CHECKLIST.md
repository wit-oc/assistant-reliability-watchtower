# ARW v1.1 Checklist (Execution + Reliability Hardening)

Status: completed
Owner: Wit
Updated: 2026-02-27 (build cycle 16:15 ET)

## Objective
Productionize ARW into a repeatable, auditable weekly reliability operation with strict output contracts and failure-recovery ergonomics.

## Acceptance Criteria
- [x] Weekly scorecard lane has deterministic completion gate (artifact, recipient verification, send evidence, channel confirmation).
- [x] Failure-recovery runbook supports deterministic retry and catch-up for reporting/auth failures.
- [x] Digest output includes concise per-test pass/fail logic snippets (human-inspectable).
- [x] ARW jobs remain hard-scoped to ARW-only sources and write targets.

## Top 3 Execution Tasks (Now)

### T1 — Weekly Scorecard Validation Gate
- [x] Implement a single validation step that fails closed unless all delivery conditions are met.
- [x] Artifact: `docs/ARW_SCORECARD_VALIDATION_GATE.md`
- [x] Artifact: machine-checkable checklist output in `artifacts/arw/validation-*.json`

### T2 — Failure Recovery Runbook + Commands
- [x] Add deterministic retry/catch-up procedure for auth/reporting failures.
- [x] Include one-command catch-up examples for digest/reporting jobs.
- [x] Artifact: `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`

### T3 — Test Logic Transparency Layer
- [x] Extend digest rendering with short pass/fail logic snippets per probe.
- [x] Keep operator-readable (1 line per test, no deep internals).
- [x] Artifact: updated `arw/digest.py` + sample digest in `artifacts/arw/`

## Next
- [x] Add deployment/runbook hardening step to weekly maintenance checklist.
- [x] Add regression test for validation-gate formatter/output contract.

## Later
- [ ] Backlog grooming for additional probe suites after v1.1 hardening is complete.

## Notes
- This checklist is the source of truth for ARW v1.1 progress.
- Non-ARW work stays out of this list by design.
