# ARW v1.1 Checklist (Execution + Reliability Hardening)

Status: active
Owner: Wit
Updated: 2026-02-23

## Objective
Productionize ARW into a repeatable, auditable weekly reliability operation with strict output contracts and failure-recovery ergonomics.

## Acceptance Criteria
- [ ] Weekly scorecard lane has deterministic completion gate (artifact, recipient verification, send evidence, channel confirmation).
- [ ] Failure-recovery runbook supports deterministic retry and catch-up for reporting/auth failures.
- [ ] Digest output includes concise per-test pass/fail logic snippets (human-inspectable).
- [ ] ARW jobs remain hard-scoped to ARW-only sources and write targets.

## Top 3 Execution Tasks (Now)

### T1 — Weekly Scorecard Validation Gate
- [ ] Implement a single validation step that fails closed unless all delivery conditions are met.
- [ ] Artifact: `docs/ARW_SCORECARD_VALIDATION_GATE.md`
- [ ] Artifact: machine-checkable checklist output in `artifacts/arw/validation-*.json`

### T2 — Failure Recovery Runbook + Commands
- [ ] Add deterministic retry/catch-up procedure for auth/reporting failures.
- [ ] Include one-command catch-up examples for digest/reporting jobs.
- [ ] Artifact: `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md`

### T3 — Test Logic Transparency Layer
- [ ] Extend digest rendering with short pass/fail logic snippets per probe.
- [ ] Keep operator-readable (1 line per test, no deep internals).
- [ ] Artifact: updated `arw/digest.py` + sample digest in `artifacts/arw/`

## Next
- [ ] Add deployment/runbook hardening step to weekly maintenance checklist.
- [ ] Add regression test for validation-gate formatter/output contract.

## Later
- [ ] Backlog grooming for additional probe suites after v1.1 hardening is complete.

## Notes
- This checklist is the source of truth for ARW v1.1 progress.
- Non-ARW work stays out of this list by design.
