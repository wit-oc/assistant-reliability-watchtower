# ARW Runner

Current runner supports deterministic probe execution and digest artifact generation.

## Capabilities

- Typed probe/run result models (`types.py`)
- Deterministic probe suites (`probes.py`)
- CLI runner entrypoint (`run.py`)
- JSON artifact persistence to `artifacts/arw/`
- Daily digest formatter (`arw/digest.py`) with JSON + Markdown outputs

## Commands

Operator shortcuts:

```bash
make smoke
make digest
make digest-48
make verify
```

Run probes:

```bash
python3 -m arw.run --suite smoke --out-dir artifacts/arw
```

Run probes with severe-regression immediate alert artifacts enabled:

```bash
python3 -m arw.run --suite smoke --immediate-alert --out-dir artifacts/arw
```

Generate daily digest (last 24h by default):

```bash
python3 -m arw.run --daily-digest --out-dir artifacts/arw
```

Custom digest window:

```bash
python3 -m arw.run --daily-digest --window-hours 48 --out-dir artifacts/arw
```
