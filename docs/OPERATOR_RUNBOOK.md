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

