# Assistant Reliability Watchtower (ARW)

Version: 0.1 (draft)  
Owner: Wit  
Created: 2026-02-13 (America/New_York)

## 1) Why this exists

Assistants fail in boring, expensive ways: routing drift, memory misses, stale state, false confidence, broken integrations, and silent regressions after updates.

ARW is a continuous reliability layer that:
- runs deterministic probe scenarios,
- detects breakage early,
- summarizes impact in plain language,
- and surfaces only high-signal updates.

Goal: make day-to-day assistant behavior steadily more trustworthy with minimal human babysitting.

---

## 2) Product promise

If ARW is active, then reliability should improve over time without increasing noise.

### Primary outcomes
- Fewer silent failures in normal assistant workflows
- Faster mean time to detect (MTTD) regressions
- Clear repros and fix recommendations when failures occur
- Publicly reusable reliability harness that others can adopt

### Non-goals (v1)
- Not a replacement for all QA
- Not full autonomous remediation in production
- Not a user analytics or surveillance system

---

## 3) Core principles

1. **Deterministic first** — reproducible test scenarios before cleverness.
2. **Minimal noise** — only page on meaningful deltas.
3. **Human-auditable** — every alert links to evidence + repro.
4. **Privacy-by-default** — redact/mask sensitive content in artifacts.
5. **Portable** — can run for one assistant now, multi-agent later.

---

## 4) What ARW monitors (v1)

### Reliability domains
1. **Intake routing correctness**
   - Example: `/task` and @mention routing behavior in expected channels.
2. **State consistency**
   - Example: `/think` configured level vs reported runtime/state surfaces.
3. **Memory recall quality**
   - Example: local recall returns expected known facts from fixture notes.
4. **Scheduler/reminder integrity**
   - Example: one-shot and recurring reminders fire with correct payload.
5. **Channel delivery correctness**
   - Example: reply tags and route-to-channel behavior.

### Probe output contract
Each probe run emits:
- status: pass/fail/degraded
- evidence pointers (log path, key fields)
- confidence
- impact class (low/med/high)
- suggested remediation

---

## 5) Architecture (v1)

## 5.1 Components
- **Probe Runner**: executes scenario packs on schedule.
- **Signal Normalizer**: converts raw outputs into typed reliability events.
- **Scorer**: computes domain scores + overall reliability index.
- **Reporter**: posts concise alerts/digests.
- **Artifact Store**: local markdown/json artifacts for traceability.

## 5.2 Data flow
1. Trigger (cron/manual)
2. Run probe pack
3. Normalize results
4. Diff against last known-good baseline
5. If threshold exceeded -> alert; else include in digest
6. Persist artifact + update trendline

---

## 6) How often ARW speaks (interaction model)

### A) Ongoing interaction cadence (default)
- **Critical regression**: immediate alert
- **High-severity regression**: within current hour
- **Normal updates**: daily short digest
- **Strategy/roadmap updates**: weekly summary

### B) Invocation model (how to run it)
- **Automatic**: scheduled probe runs via cron
- **Manual quick check**: `arw run --suite smoke`
- **Manual full check**: `arw run --suite full`
- **Pre-change gate**: `arw run --suite impacted --since <baseline>`

(Exact command names may be wrappers over Python scripts in v1.)

---

## 7) Alerting policy

Send alert only when one of the following is true:
- previously passing probe now fails,
- reliability score drops beyond configured threshold,
- a high-impact domain fails twice consecutively,
- known issue reopens after being marked fixed.

Alert format:
- what changed,
- user-visible impact,
- confidence,
- repro steps,
- best next action.

---

## 8) Security and privacy guardrails

- Never include secrets/tokens in artifacts.
- Redact user message bodies unless strictly needed for repro.
- Store only minimal metadata for diagnostics.
- Public reports use anonymized fixtures and synthetic examples.

---

## 9) Multi-agent roadmap

Yes—ARW is intentionally designed to evolve into multi-agent support.

### Evolution path
- **Phase 1**: single-assistant local reliability harness (this workspace)
- **Phase 2**: multi-session reliability across channel contexts
- **Phase 3**: multi-agent reliability graph (agent-to-agent contracts)
- **Phase 4**: federated scorecards for shared/open ecosystems

---

## 10) RelayTrace convergence plan

ARW and RelayTrace are complementary:
- **ARW** = reliability probing + regression detection
- **RelayTrace** = event traceability and orchestration-level observability

Convergence concept:
- Use RelayTrace event schema as ARW’s canonical telemetry envelope.
- Feed ARW probe events into RelayTrace timeline views.
- Add reliability overlays (pass/fail/degraded) on top of orchestration traces.

This supports eventual operator + engineering dashboards with one shared truth plane.

---

## 11) Public storytelling and sharing model

### Repo companion narrative
Maintain a lightweight journal in-repo:
- kickoff post (origin story + design intent)
- daily/near-daily field notes (what failed, what improved, what surprised us)
- weekly reliability changelog

### Publish channels (default proposal)
1. GitHub repo docs + changelog (source of truth)
2. Moltbook short field notes (operator/agent community)
3. Optional X threads (human-curated highlights)

No private user data, no secret configs, no sensitive logs.

---

## 12) MVP scope (first shippable)

Deliverables:
1. `tools/arw/run.py` basic probe runner
2. 3-5 deterministic probe scenarios (routing, think-state consistency, recall smoke, cron fire)
3. artifact output schema (`artifacts/arw/*.json` + markdown summary)
4. daily digest formatter
5. severe-regression immediate alert path

Success criteria:
- catches at least one real regression during pilot,
- generates low-noise daily reports,
- creates actionable repros without manual spelunking.

---

## 13) Story seed (origin)

Prompt that sparked ARW:
> “If you could do one thing hands-free that you maintain and make better day to day, and maybe share with the world, what would it be?”

Initial answer:
> Build the system that continuously checks assistant reliability so trust improves automatically instead of by luck.

That becomes ARW.
