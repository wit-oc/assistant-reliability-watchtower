# ARW Operations (Build / Run / Ship / Deploy)

## 1) Build (public repo)

Develop these in public:
- probe runner logic
- probe schemas
- scoring + digest formatting
- tests + docs

Commit small, deterministic increments.

## 2) Run (portable)

Run locally or in CI:

```bash
python3 -m arw.run --suite smoke --out-dir artifacts/arw
```

Future suites:
- `smoke`
- `full`
- `impacted`

## 3) Ship (public)

- Tag release versions for stable checkpoints.
- Keep `docs/JOURNAL.md` and changelog updated with user-safe notes.
- Link reproducible artifacts in release notes where possible.

## 4) Deploy (private adapter layer)

Environment-specific adapter logic belongs outside this repo:
- channel IDs / routing config
- host-specific cron schedules
- secrets/tokens
- organization-specific policy wrappers

Pattern:
- ARW core imported as a dependency/module
- private deployment glue calls ARW and handles local plumbing

## 5) Suggested adapter interface

Inputs:
- suite name
- baseline id/version
- execution context metadata

Outputs:
- typed run summary
- artifact path
- severity classification for alert routing

This keeps ARW portable and safe to share while still being useful in private operator environments.
