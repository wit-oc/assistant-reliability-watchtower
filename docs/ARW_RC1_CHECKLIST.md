# ARW RC1 Checklist

Updated: 2026-04-10

## Release posture

ARW RC1 is an **internal OpenClaw skill release candidate**, not a broad public release.

The target is a repo-backed skill that gives operators a clean install/use surface for ARW’s existing runner, digest, alert, and validation workflow without requiring them to understand the entire historical backlog.

## Sprint objective

Prepare ARW for RC1 as an OpenClaw-native skill while freezing non-RC gate proliferation unless a new item directly improves:
- release packaging,
- operator decision quality,
- probe portability,
- or install/verification ergonomics.

## RC1 acceptance criteria

### A. Packaging surface
- [x] Create a dedicated skill scaffold under `skills/assistant-reliability-watchtower/`.
- [x] Replace scaffold placeholders with ARW-specific instructions and references.
- [x] Validate skill structure successfully with the packaging validator.
- [x] Produce the first `.skill` artifact candidate.

### B. One clean operator path
- [x] Provide one clean quickstart path for `smoke`, `digest`, `verify-scorecard-evidence`, and `verify-scorecard-preamble`.
- [x] Add repo-backed wrapper scripts so the skill can call ARW deterministically from one place.
- [x] Document expected outputs and artifact locations.

### C. Release contract
- [x] Publish a concise RC1 release contract: what ARW is, what it watches, what it does not watch, and what “done” means.
- [x] Publish a probe catalog with current probe families and emitted signal classes.
- [x] Publish a minimal configuration contract for thresholds, artifact directory, and expected recipient/delivery refs.

### D. Portability and safety
- [x] Keep the release surface public-safe and ARW-scoped.
- [x] Remove or isolate workspace-specific assumptions from the skill-facing surface.
- [x] Keep environment-specific adapters outside the RC1 skill contract.

### E. Completion signaling
- [x] When all RC1 acceptance criteria are satisfied, post a priority completion message in `#arw` mentioning `<@246113117183016960>` with the packaged artifact path and validation proof.
  - 2026-04-10 16:16 ET: posted Discord completion signal in `#arw` (`messageId=1492257073969365153`) with packaged artifact `/Users/wit/.openclaw/workspace/arw-watchtower/skills/dist/assistant-reliability-watchtower.skill`, validation proof `/Users/wit/.openclaw/workspace/arw-watchtower/artifacts/arw/validation-20260410T201625Z.json`, and wrapper preamble proof from `verify-scorecard-preamble`.

## In scope for RC1
- Skill packaging scaffold
- Wrapper scripts for common ARW operations
- RC1 docs and probe catalog
- Packaging validation and first candidate artifact
- Tightening the operator-facing install/use path

## Out of scope for RC1
- Endless new timestamp/evidence micro-gates that do not improve RC readiness
- Non-ARW integrations or cross-workspace expansion
- Public marketplace release polish beyond an internal installable candidate
- Full general-purpose multi-tenant monitoring abstractions

## Current work sequence
1. [x] Wire recurring jobs to prioritize RC1 blockers and announce completion.
2. [x] Re-run the package/wrapper proof after the cron/RC wiring lands.
3. [x] Signal completion only when the final RC1 checklist is fully green.

## Anti-goals
- Do not mistake additional self-validation gates for release progress.
- Do not broaden scope beyond ARW-only artifacts and docs.
- Do not ship a skill that still requires operators to reverse-engineer the repo.

## Current proof

- Wrapper help: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py --help`
- Wrapper smoke: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py smoke --repo-root /Users/wit/.openclaw/workspace/arw-watchtower` -> `artifacts/arw/arw-smoke-20260410T182141Z.json`
- Wrapper digest: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py digest --repo-root /Users/wit/.openclaw/workspace/arw-watchtower --window-hours 24` -> `artifacts/arw/arw-digest-20260410T182141Z.{json,md}`
- Wrapper verification: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py verify-scorecard-evidence --repo-root /Users/wit/.openclaw/workspace/arw-watchtower` -> `artifacts/arw/validation-20260410T182133Z.json`
- Wrapper preamble: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py verify-scorecard-preamble --repo-root /Users/wit/.openclaw/workspace/arw-watchtower` -> `ARW scorecard: gate=passed ...`
- Package validation + artifact: `python3 /opt/homebrew/lib/node_modules/openclaw/skills/skill-creator/scripts/package_skill.py skills/assistant-reliability-watchtower skills/dist` -> `skills/dist/assistant-reliability-watchtower.skill`
- Revalidated after cron/RC wiring on 2026-04-10 16:16 ET:
  - Wrapper smoke: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py smoke --repo-root /Users/wit/.openclaw/workspace/arw-watchtower` -> `artifacts/arw/arw-smoke-20260410T201619Z.json`
  - Wrapper digest: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py digest --repo-root /Users/wit/.openclaw/workspace/arw-watchtower --window-hours 24` -> `artifacts/arw/arw-digest-20260410T201622Z.{json,md}`
  - Wrapper verification: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py verify-scorecard-evidence --repo-root /Users/wit/.openclaw/workspace/arw-watchtower` -> `artifacts/arw/validation-20260410T201625Z.json`
  - Wrapper preamble: `python3 skills/assistant-reliability-watchtower/scripts/arw_skill.py verify-scorecard-preamble --repo-root /Users/wit/.openclaw/workspace/arw-watchtower` -> `ARW scorecard: gate=passed ...`
  - Package validation + artifact: `python3 /opt/homebrew/lib/node_modules/openclaw/skills/skill-creator/scripts/package_skill.py skills/assistant-reliability-watchtower skills/dist` -> `skills/dist/assistant-reliability-watchtower.skill`
