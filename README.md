# Assistant Reliability Watchtower (ARW)

ARW is a deterministic reliability harness for AI assistants.

It continuously runs probe suites, detects regressions, and emits actionable summaries with evidence.

## Why

Most assistant failures are not dramatic—they are small drifts:
- routing stops matching intent,
- state reports become inconsistent,
- recall quality degrades,
- scheduled workflows silently break.

ARW is built to catch those early.

## What’s in this repo

- `arw/` — core runner + result types
- `docs/SPEC.md` — product and architecture spec
- `docs/JOURNAL.md` — public-safe build journal
- `docs/OPERATIONS.md` — build/run/ship/deploy model
- `docs/PUBLIC_SAFE_CHECKLIST.md` — pre-publish guardrails

## Quickstart

```bash
make smoke
```

The command writes a deterministic JSON artifact path to stdout.

To emit immediate alert artifacts on severe regressions (failures), run:

```bash
python3 -m arw.run --suite smoke --immediate-alert --out-dir artifacts/arw
```

For operator workflow and triage steps, see `docs/OPERATOR_RUNBOOK.md`.

## Build / ship / deploy model

- **Build (public):** core reliability logic lives here.
- **Ship (public):** versioned releases and docs/changelog are published here.
- **Deploy (private adapter):** environment-specific wiring (IDs, credentials, internal channels, proprietary integration glue) should stay outside this repo.

See `docs/OPERATIONS.md`.

## Security stance

This repo is intentionally public-safe.
Do not commit secrets, private IDs, or user-sensitive logs.

## License

MIT
