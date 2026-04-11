# ARW Scorecard Validation Gate (v1.1)

Status: draft
Owner: Wit
Updated: 2026-02-23

## Purpose

Define a single fail-closed validation gate that must pass before a weekly ARW scorecard is considered delivered.

## Gate Contract

The validation step returns one deterministic JSON object.

```json
{
  "kind": "scorecard_validation_gate",
  "version": "1.1",
  "passed": true,
  "checks": {
    "artifact_present": true,
    "recipient_verified": true,
    "send_evidence_present": true,
    "channel_confirmation_present": true
  },
  "artifact": {
    "json_path": "artifacts/arw/arw-digest-YYYYMMDDTHHMMSSZ.json",
    "markdown_path": "artifacts/arw/arw-digest-YYYYMMDDTHHMMSSZ.md"
  },
  "evidence": {
    "recipient": "discord:channel:1470629147201110081",
    "send_ref": "<message-id-or-log-ref>",
    "confirmation_ref": "<channel-confirmation-ref>"
  },
  "failed_checks": []
}
```

## Required Checks (all must be true)

1. `artifact_present`
   - Digest JSON + Markdown artifact files exist for the same run timestamp.
2. `recipient_verified`
   - Target recipient exactly matches initiative `report_channel`.
3. `send_evidence_present`
   - A concrete send reference exists (message ID or deterministic send log reference).
4. `channel_confirmation_present`
   - Channel confirms receipt (message readback, provider ack, or equivalent deterministic confirmation).

## Fail-Closed Behavior

- If any check is false, set `passed=false`.
- Populate `failed_checks` with failed check keys.
- Weekly scorecard state is `not_delivered` until a passing gate artifact exists.

## Artifact Location

- Machine-checkable gate outputs MUST be written to:
  - `artifacts/arw/validation-YYYYMMDDTHHMMSSZ.json`

## Notes

- This document defines the contract first; implementation can be added in a follow-up delta.
- Non-ARW recipients and non-ARW artifact paths are out of scope by design.
