# ARW Operator Runbook (v0.1)

This runbook is for day-to-day operation of the public ARW harness.

## Preconditions

- Python 3.10+ available
- Run commands from repo root
- Keep artifacts public-safe (`artifacts/arw/`)

## Operator shortcuts

Use make targets for deterministic execution:

```bash
make smoke
make digest
make digest-48
make verify
make verify-scorecard-evidence
```

Equivalent raw commands are documented in `docs/RUNNER.md`.

## Triage flow

1. Run `make verify`.
2. If smoke probes fail, inspect latest `arw-smoke-*.json` artifact first.
3. If digest fails, inspect latest `arw-digest-*.json` and error output.
4. Record outcome in `docs/JOURNAL.md` with timestamp and next action.

## Publish-safe guardrail

Before sharing artifacts externally:

- Re-check `docs/PUBLIC_SAFE_CHECKLIST.md`
- Confirm no private IDs, secrets, or environment-specific endpoints

## Weekly maintenance checklist (hardening)

Run once per week (before scheduled scorecard delivery):

1. **Runner + contract drift check**
   - `python3 -m unittest discover -s tests -p 'test_*.py'`
   - Confirm validation-gate tests and digest-format tests both pass.
2. **Dry-run delivery gate evidence**
   - Run `make verify-scorecard-evidence`.
   - This target emits a fresh digest pair, then immediately validates the emitted JSON+Markdown artifacts through the fail-closed scorecard gate using deterministic dry-run delivery refs.
   - If `artifacts/arw/` already contains a real severe-alert JSON+Markdown pair, the same run auto-attaches it so alert dedup evidence is checked too.
   - Confirm the emitted `validation-*.json` shows `"passed": true` and `checks.validation_evidence_present: true`.
3. **Failure-recovery readiness**
   - Re-open `docs/ARW_FAILURE_RECOVERY_RUNBOOK.md` and verify command examples still match current CLI flags.
4. **ARW-only scope enforcement**
   - Confirm cron/job wrappers still read/write only ARW-approved paths and initiatives.
5. **Journal + operator note**
   - Append one entry to `docs/JOURNAL.md` with timestamp, latest validation artifact path, and any follow-up action.

