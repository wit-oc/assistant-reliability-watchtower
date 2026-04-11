.PHONY: smoke digest digest-48 verify verify-alert-format verify-scorecard-gate verify-scorecard-evidence verify-scorecard-preamble verify-scorecard-preamble-freshness-fresh verify-scorecard-preamble-freshness-stale verify-scorecard-preamble-freshness-heading-missing-failed verify-scorecard-preamble-freshness-rationale-missing-failed verify-scorecard-preamble-unstable-probe verify-scorecard-preamble-probe-trend-heading-missing-failed verify-scorecard-preamble-probe-trend-rationale-missing-failed verify-scorecard-preamble-warning-degraded verify-scorecard-preamble-no-source verify-scorecard-preamble-severe-failure verify-scorecard-preamble-validation-failed verify-scorecard-preamble-send-evidence-failed verify-scorecard-preamble-channel-confirmation-failed verify-scorecard-preamble-artifact-missing-failed verify-scorecard-preamble-validation-evidence-failed verify-scorecard-preamble-operator-summary-heading-missing-failed verify-scorecard-preamble-operator-summary-json-missing-fields-failed verify-scorecard-preamble-operator-summary-json-missing-block-failed verify-scorecard-preamble-alert-dedup-evidence-failed verify-scorecard-preamble-alert-dedup-json-missing-fields-failed verify-scorecard-preamble-alert-dedup-json-unreadable-failed verify-scorecard-preamble-alert-dedup-heading-missing-failed verify-scorecard-preamble-suppressed-alert-present verify-scorecard-preamble-suppressed-alert-heading-missing-failed verify-scorecard-preamble-suppressed-alert-rationale-missing-failed verify-scorecard-preamble-probe-runtime-heading-missing-failed verify-scorecard-preamble-probe-runtime-rationale-missing-failed verify-scorecard-preamble-recovery-loop-heading-missing-failed verify-scorecard-preamble-recovery-loop-rationale-missing-failed verify-scorecard-preamble-delivery-latency-heading-missing-failed verify-scorecard-preamble-delivery-latency-rationale-missing-failed verify-scorecard-preamble-probe-flap-streak-heading-missing-failed verify-scorecard-preamble-probe-flap-streak-rationale-missing-failed verify-scorecard-preamble-probe-remediation-staleness-heading-missing-failed verify-scorecard-preamble-probe-remediation-staleness-rationale-missing-failed verify-scorecard-preamble-probe-evidence-age-heading-missing-failed verify-scorecard-preamble-probe-evidence-age-rationale-missing-failed verify-scorecard-preamble-probe-evidence-freshness-alignment-heading-missing-failed verify-scorecard-preamble-probe-evidence-freshness-alignment-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-rationale-missing-failed

OUT_DIR ?= artifacts/arw

smoke:
	python3 -m arw.run --suite smoke --out-dir $(OUT_DIR)

digest:
	python3 -m arw.run --daily-digest --out-dir $(OUT_DIR)

digest-48:
	python3 -m arw.run --daily-digest --window-hours 48 --out-dir $(OUT_DIR)

verify: smoke digest

verify-alert-format:
	python3 -m unittest -q tests.test_alert_format

verify-scorecard-gate:
	python3 -m unittest -q tests.test_validation_gate

verify-scorecard-evidence:
	@digest_paths="$$(python3 -m arw.run --daily-digest --out-dir $(OUT_DIR))"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	alert_paths="$$(python3 -c "from pathlib import Path; from arw.alert import load_latest_severe_alert_artifacts; artifacts = load_latest_severe_alert_artifacts(Path('$(OUT_DIR)')); print(artifacts['json_path'] + '|' + artifacts['markdown_path'])")"; \
	alert_json_path="$${alert_paths%%|*}"; \
	alert_md_path="$${alert_paths#*|}"; \
	python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--alert-json-path "$$alert_json_path" \
		--alert-markdown-path "$$alert_md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:scorecard-evidence" \
		--confirmation-ref "dry-run:scorecard-evidence" \
		--out-dir $(OUT_DIR)

verify-scorecard-preamble:
	@validation_path="$$( $(MAKE) --no-print-directory -f $(lastword $(MAKEFILE_LIST)) verify-scorecard-evidence )"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-freshness-fresh:
	@scenario_out_dir="$(OUT_DIR)/freshness-fresh"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:freshness-fresh" \
		--confirmation-ref "dry-run:freshness-fresh" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-freshness-stale:
	@scenario_out_dir="$(OUT_DIR)/freshness-stale"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T20:00:01+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:freshness-stale" \
		--confirmation-ref "dry-run:freshness-stale" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-freshness-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/freshness-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Digest freshness gate\n', '## Missing freshness heading\n'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:freshness-heading-missing-failed" \
		--confirmation-ref "dry-run:freshness-heading-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-freshness-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/freshness-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- latest_run_age/max_age/source_count:', '- malformed freshness rationale:'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:freshness-rationale-missing-failed" \
		--confirmation-ref "dry-run:freshness-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-unstable-probe:
	@scenario_out_dir="$(OUT_DIR)/unstable-probe"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); statuses = ['pass', 'fail', 'pass', 'fail']; finished = ['2026-03-12T10:00:00+00:00', '2026-03-12T11:00:00+00:00', '2026-03-12T12:00:00+00:00', '2026-03-12T13:00:00+00:00']; [ (out_dir / ('arw-smoke-seed-%d.json' % index)).write_text(json.dumps({'suite': 'smoke', 'started_at': finished[index - 1], 'finished_at': finished[index - 1], 'counts': {'pass': 1 if status == 'pass' else 0, 'degraded': 0, 'fail': 1 if status == 'fail' else 0}, 'results': [{'name': 'routing_smoke', 'status': status, 'confidence': 0.99, 'impact': 'Routing remains deterministic.', 'suggested_remediation': 'Inspect route fixtures for state drift.' if status == 'fail' else 'None', 'evidence': {'expected': 'ok', 'actual': status}}]}, indent=2) + '\n', encoding='utf-8') for index, status in enumerate(statuses, start=1) ]"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --trend-window 4 --trend-flip-threshold 2 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-12T13:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:unstable-probe" \
		--confirmation-ref "dry-run:unstable-probe" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-trend-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-trend-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); statuses = ['pass', 'fail', 'pass', 'fail']; finished = ['2026-03-12T10:00:00+00:00', '2026-03-12T11:00:00+00:00', '2026-03-12T12:00:00+00:00', '2026-03-12T13:00:00+00:00']; [ (out_dir / ('arw-smoke-seed-%d.json' % index)).write_text(json.dumps({'suite': 'smoke', 'started_at': finished[index - 1], 'finished_at': finished[index - 1], 'counts': {'pass': 1 if status == 'pass' else 0, 'degraded': 0, 'fail': 1 if status == 'fail' else 0}, 'results': [{'name': 'routing_smoke', 'status': status, 'confidence': 0.99, 'impact': 'Routing remains deterministic.', 'suggested_remediation': 'Inspect route fixtures for state drift.' if status == 'fail' else 'None', 'evidence': {'expected': 'ok', 'actual': status}}]}, indent=2) + '\n', encoding='utf-8') for index, status in enumerate(statuses, start=1) ]"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --trend-window 4 --trend-flip-threshold 2 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-12T13:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe stability trend gate\n', '## Missing probe trend heading\n'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-trend-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-trend-heading-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-trend-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-trend-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); statuses = ['pass', 'fail', 'pass', 'fail']; finished = ['2026-03-12T10:00:00+00:00', '2026-03-12T11:00:00+00:00', '2026-03-12T12:00:00+00:00', '2026-03-12T13:00:00+00:00']; [ (out_dir / ('arw-smoke-seed-%d.json' % index)).write_text(json.dumps({'suite': 'smoke', 'started_at': finished[index - 1], 'finished_at': finished[index - 1], 'counts': {'pass': 1 if status == 'pass' else 0, 'degraded': 0, 'fail': 1 if status == 'fail' else 0}, 'results': [{'name': 'routing_smoke', 'status': status, 'confidence': 0.99, 'impact': 'Routing remains deterministic.', 'suggested_remediation': 'Inspect route fixtures for state drift.' if status == 'fail' else 'None', 'evidence': {'expected': 'ok', 'actual': status}}]}, indent=2) + '\n', encoding='utf-8') for index, status in enumerate(statuses, start=1) ]"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --trend-window 4 --trend-flip-threshold 2 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-12T13:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- unstable probes:', '- malformed probe trend rationale:'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-trend-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-trend-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-warning-degraded:
	@scenario_out_dir="$(OUT_DIR)/warning-degraded"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T18:59:55+00:00', 'finished_at': '2026-03-12T19:00:00+00:00', 'counts': {'pass': 0, 'degraded': 1, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'degraded', 'confidence': 0.95, 'impact': 'Routing remains available but slower than target.', 'suggested_remediation': 'Inspect upstream latency before it hard-fails.', 'evidence': {'expected': 'latency<250ms', 'actual': 'latency=420ms'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T19:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:warning-degraded" \
		--confirmation-ref "dry-run:warning-degraded" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-no-source:
	@scenario_out_dir="$(OUT_DIR)/no-source"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T19:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:no-source" \
		--confirmation-ref "dry-run:no-source" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-severe-failure:
	@scenario_out_dir="$(OUT_DIR)/severe-failure"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T20:59:55+00:00', 'finished_at': '2026-03-12T21:00:00+00:00', 'counts': {'pass': 0, 'degraded': 0, 'fail': 1}, 'results': [{'name': 'routing_smoke', 'status': 'fail', 'confidence': 0.99, 'impact': 'Critical user-visible routing failure blocks scorecard trust.', 'suggested_remediation': 'Rollback the last routing guard change before the next delivery window.', 'evidence': {'expected': 'routing=ok', 'actual': 'routing=timeout'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T21:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:severe-failure" \
		--confirmation-ref "dry-run:severe-failure" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-validation-failed:
	@scenario_out_dir="$(OUT_DIR)/validation-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:WRONG-RECIPIENT" \
		--send-ref "dry-run:validation-failed" \
		--confirmation-ref "dry-run:validation-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-send-evidence-failed:
	@scenario_out_dir="$(OUT_DIR)/send-evidence-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--confirmation-ref "dry-run:send-evidence-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-channel-confirmation-failed:
	@scenario_out_dir="$(OUT_DIR)/channel-confirmation-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:channel-confirmation-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-artifact-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/artifact-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	rm -f "$$md_path"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:artifact-missing-failed" \
		--confirmation-ref "dry-run:artifact-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-validation-evidence-failed:
	@scenario_out_dir="$(OUT_DIR)/validation-evidence-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- status:', '- malformed status:'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:validation-evidence-failed" \
		--confirmation-ref "dry-run:validation-evidence-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-operator-summary-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/operator-summary-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Operator summary\n', '## Missing operator summary heading\n'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:operator-summary-heading-missing-failed" \
		--confirmation-ref "dry-run:operator-summary-heading-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-operator-summary-json-missing-fields-failed:
	@scenario_out_dir="$(OUT_DIR)/operator-summary-json-missing-fields-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "import json; from pathlib import Path; json_path = Path('$$json_path'); payload = json.loads(json_path.read_text(encoding='utf-8')); payload['operator_summary'].pop('failed_validation_checks', None); json_path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:operator-summary-json-missing-fields-failed" \
		--confirmation-ref "dry-run:operator-summary-json-missing-fields-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-operator-summary-json-missing-block-failed:
	@scenario_out_dir="$(OUT_DIR)/operator-summary-json-missing-block-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "import json; from pathlib import Path; json_path = Path('$$json_path'); payload = json.loads(json_path.read_text(encoding='utf-8')); payload.pop('operator_summary', None); json_path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:operator-summary-json-missing-block-failed" \
		--confirmation-ref "dry-run:operator-summary-json-missing-block-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-alert-dedup-evidence-failed:
	@scenario_out_dir="$(OUT_DIR)/alert-dedup-evidence-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	alert_paths="$$(python3 -c "import json; from pathlib import Path; from arw.alert import build_immediate_alert, persist_immediate_alert; from arw.types import ProbeResult, ProbeStatus, RunSummary; out_dir = Path('$$scenario_out_dir'); summary = RunSummary(suite='smoke', started_at='2026-03-12T18:44:55+00:00', finished_at='2026-03-12T18:45:00+00:00', results=[ProbeResult(name='routing_smoke', status=ProbeStatus.FAIL, confidence=0.99, impact='Critical user-visible routing failure blocks scorecard trust.', suggested_remediation='Rollback the last routing guard change before the next delivery window.', evidence={'expected': 'routing=ok', 'actual': 'routing=timeout'})]); alert = build_immediate_alert(summary); json_path, md_path = persist_immediate_alert(alert, out_dir); print(str(json_path) + '|' + str(md_path))")"; \
	alert_json_path="$${alert_paths%%|*}"; \
	alert_md_path="$${alert_paths#*|}"; \
	python3 -c "from pathlib import Path; md_path = Path('$$alert_md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- fingerprint/cooldown/last_alert_at/reason:', '- malformed dedup rationale:'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--alert-json-path "$$alert_json_path" \
		--alert-markdown-path "$$alert_md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:alert-dedup-evidence-failed" \
		--confirmation-ref "dry-run:alert-dedup-evidence-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-alert-dedup-json-missing-fields-failed:
	@scenario_out_dir="$(OUT_DIR)/alert-dedup-json-missing-fields-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	alert_paths="$$(python3 -c "import json; from pathlib import Path; from arw.alert import build_immediate_alert, persist_immediate_alert; from arw.types import ProbeResult, ProbeStatus, RunSummary; out_dir = Path('$$scenario_out_dir'); summary = RunSummary(suite='smoke', started_at='2026-03-12T18:44:55+00:00', finished_at='2026-03-12T18:45:00+00:00', results=[ProbeResult(name='routing_smoke', status=ProbeStatus.FAIL, confidence=0.99, impact='Critical user-visible routing failure blocks scorecard trust.', suggested_remediation='Rollback the last routing guard change before the next delivery window.', evidence={'expected': 'routing=ok', 'actual': 'routing=timeout'})]); alert = build_immediate_alert(summary); json_path, md_path = persist_immediate_alert(alert, out_dir); print(str(json_path) + '|' + str(md_path))")"; \
	alert_json_path="$${alert_paths%%|*}"; \
	alert_md_path="$${alert_paths#*|}"; \
	python3 -c "import json; from pathlib import Path; json_path = Path('$$alert_json_path'); payload = json.loads(json_path.read_text(encoding='utf-8')); payload['dedup'].pop('reason', None); json_path.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--alert-json-path "$$alert_json_path" \
		--alert-markdown-path "$$alert_md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:alert-dedup-json-missing-fields-failed" \
		--confirmation-ref "dry-run:alert-dedup-json-missing-fields-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-alert-dedup-json-unreadable-failed:
	@scenario_out_dir="$(OUT_DIR)/alert-dedup-json-unreadable-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	alert_paths="$$(python3 -c "import json; from pathlib import Path; from arw.alert import build_immediate_alert, persist_immediate_alert; from arw.types import ProbeResult, ProbeStatus, RunSummary; out_dir = Path('$$scenario_out_dir'); summary = RunSummary(suite='smoke', started_at='2026-03-12T18:44:55+00:00', finished_at='2026-03-12T18:45:00+00:00', results=[ProbeResult(name='routing_smoke', status=ProbeStatus.FAIL, confidence=0.99, impact='Critical user-visible routing failure blocks scorecard trust.', suggested_remediation='Rollback the last routing guard change before the next delivery window.', evidence={'expected': 'routing=ok', 'actual': 'routing=timeout'})]); alert = build_immediate_alert(summary); json_path, md_path = persist_immediate_alert(alert, out_dir); print(str(json_path) + '|' + str(md_path))")"; \
	alert_json_path="$${alert_paths%%|*}"; \
	alert_md_path="$${alert_paths#*|}"; \
	python3 -c "from pathlib import Path; json_path = Path('$$alert_json_path'); json_path.write_text('{not valid json\\n', encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--alert-json-path "$$alert_json_path" \
		--alert-markdown-path "$$alert_md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:alert-dedup-json-unreadable-failed" \
		--confirmation-ref "dry-run:alert-dedup-json-unreadable-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"


verify-scorecard-preamble-alert-dedup-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/alert-dedup-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$(python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00)"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	alert_paths="$$(python3 -c "import json; from pathlib import Path; from arw.alert import build_immediate_alert, persist_immediate_alert; from arw.types import ProbeResult, ProbeStatus, RunSummary; out_dir = Path('$$scenario_out_dir'); summary = RunSummary(suite='smoke', started_at='2026-03-12T18:44:55+00:00', finished_at='2026-03-12T18:45:00+00:00', results=[ProbeResult(name='routing_smoke', status=ProbeStatus.FAIL, confidence=0.99, impact='Critical user-visible routing failure blocks scorecard trust.', suggested_remediation='Rollback the last routing guard change before the next delivery window.', evidence={'expected': 'routing=ok', 'actual': 'routing=timeout'})]); alert = build_immediate_alert(summary); json_path, md_path = persist_immediate_alert(alert, out_dir); print(str(json_path) + '|' + str(md_path))")"; \
	alert_json_path="$${alert_paths%%|*}"; \
	alert_md_path="$${alert_paths#*|}"; \
	python3 -c "from pathlib import Path; md_path = Path('$$alert_md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Deduplication gate\n', '## Missing dedup heading\n'), encoding='utf-8')"; \
	validation_path="$$(python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--alert-json-path "$$alert_json_path" \
		--alert-markdown-path "$$alert_md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:alert-dedup-heading-missing-failed" \
		--confirmation-ref "dry-run:alert-dedup-heading-missing-failed" \
		--out-dir "$$scenario_out_dir")"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"


verify-scorecard-preamble-suppressed-alert-present:
	@scenario_out_dir="$(OUT_DIR)/suppressed-alert-present"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; suppressed = [{'name': 'first', 'generated_at': '2026-03-12T18:10:00+00:00', 'fingerprint': 'fingerprint-alpha'}, {'name': 'second', 'generated_at': '2026-03-12T18:20:00+00:00', 'fingerprint': 'fingerprint-alpha'}, {'name': 'third', 'generated_at': '2026-03-12T18:25:00+00:00', 'fingerprint': 'fingerprint-beta'}]; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8'); [ (out_dir / f\"arw-dedup-suppressed-{item['name']}.json\").write_text(json.dumps({'kind': 'immediate_alert_dedup_evidence', 'generated_at': item['generated_at'], 'suite': 'smoke', 'severity': 'severe', 'source_run': {'started_at': item['generated_at'], 'finished_at': item['generated_at']}, 'dedup': {'fingerprint': item['fingerprint'], 'duplicate': True, 'cooldown_seconds': 10800, 'last_alert_at': '2026-03-12T17:00:00+00:00', 'suppressed': True, 'reason': 'within_cooldown_duplicate'}, 'failed_probe_names': ['routing_smoke']}, indent=2) + '\n', encoding='utf-8') for item in suppressed ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:suppressed-alert-present" \
		--confirmation-ref "dry-run:suppressed-alert-present" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-suppressed-alert-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/suppressed-alert-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; suppressed = {'kind': 'immediate_alert_dedup_evidence', 'generated_at': '2026-03-12T18:20:00+00:00', 'suite': 'smoke', 'severity': 'severe', 'source_run': {'started_at': '2026-03-12T18:19:55+00:00', 'finished_at': '2026-03-12T18:20:00+00:00'}, 'dedup': {'fingerprint': 'fingerprint-alpha', 'duplicate': True, 'cooldown_seconds': 10800, 'last_alert_at': '2026-03-12T17:00:00+00:00', 'suppressed': True, 'reason': 'within_cooldown_duplicate'}, 'failed_probe_names': ['routing_smoke']}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8'); (out_dir / 'arw-dedup-suppressed-seed.json').write_text(json.dumps(suppressed, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Suppressed severe alert visibility\n', '## Missing suppressed alert visibility heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:suppressed-alert-heading-missing-failed" \
		--confirmation-ref "dry-run:suppressed-alert-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-suppressed-alert-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/suppressed-alert-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T17:59:55+00:00', 'finished_at': '2026-03-12T18:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok'}}]}; suppressed = {'kind': 'immediate_alert_dedup_evidence', 'generated_at': '2026-03-12T18:20:00+00:00', 'suite': 'smoke', 'severity': 'severe', 'source_run': {'started_at': '2026-03-12T18:19:55+00:00', 'finished_at': '2026-03-12T18:20:00+00:00'}, 'dedup': {'fingerprint': 'fingerprint-alpha', 'duplicate': True, 'cooldown_seconds': 10800, 'last_alert_at': '2026-03-12T17:00:00+00:00', 'suppressed': True, 'reason': 'within_cooldown_duplicate'}, 'failed_probe_names': ['routing_smoke']}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8'); (out_dir / 'arw-dedup-suppressed-seed.json').write_text(json.dumps(suppressed, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T18:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- count/latest_suppressed_at/active_fingerprints:', '- malformed suppressed alert rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:suppressed-alert-rationale-missing-failed" \
		--confirmation-ref "dry-run:suppressed-alert-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-runtime-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-runtime-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T18:59:55+00:00', 'finished_at': '2026-03-12T19:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok', 'runtime_ms': 1800}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --probe-runtime-threshold-ms 1000 --digest-as-of 2026-03-12T19:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe runtime drift gate\n', '## Missing probe runtime heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-runtime-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-runtime-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-runtime-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-runtime-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); payload = {'suite': 'smoke', 'started_at': '2026-03-12T18:59:55+00:00', 'finished_at': '2026-03-12T19:00:00+00:00', 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing behaves normally.', 'suggested_remediation': 'None', 'evidence': {'expected': 'ok', 'actual': 'ok', 'runtime_ms': 1800}}]}; (out_dir / 'arw-smoke-seed.json').write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --probe-runtime-threshold-ms 1000 --digest-as-of 2026-03-12T19:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- slow_probe_count/slow_probes/latest_slow_at:', '- malformed probe runtime rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-runtime-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-runtime-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-recovery-loop-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/recovery-loop-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); validations = [{'generated_at': '2026-03-12T18:10:00+00:00', 'failed_checks': ['send_evidence_present'], 'status_line': 'gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present'}, {'generated_at': '2026-03-12T19:10:00+00:00', 'failed_checks': ['send_evidence_present'], 'status_line': 'gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present'}]; [(out_dir / ('validation-seed-%d.json' % index)).write_text(json.dumps({'kind': 'scorecard_validation_gate', 'generated_at': item['generated_at'], 'passed': False, 'failed_checks': item['failed_checks'], 'status_line': item['status_line']}, indent=2) + '\n', encoding='utf-8') for index, item in enumerate(validations, start=1)]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T19:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Recovery loop drift gate\n', '## Missing recovery loop heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:recovery-loop-heading-missing-failed" \
		--confirmation-ref "dry-run:recovery-loop-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-recovery-loop-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/recovery-loop-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); validations = [{'generated_at': '2026-03-12T18:10:00+00:00', 'failed_checks': ['send_evidence_present'], 'status_line': 'gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present'}, {'generated_at': '2026-03-12T19:10:00+00:00', 'failed_checks': ['send_evidence_present'], 'status_line': 'gate=failed; severity=healthy; freshness=fresh; validation=failed; unstable_probes=0; failed_checks=send_evidence_present'}]; [(out_dir / ('validation-seed-%d.json' % index)).write_text(json.dumps({'kind': 'scorecard_validation_gate', 'generated_at': item['generated_at'], 'passed': False, 'failed_checks': item['failed_checks'], 'status_line': item['status_line']}, indent=2) + '\n', encoding='utf-8') for index, item in enumerate(validations, start=1)]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 3600 --digest-as-of 2026-03-12T19:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- recovery_event_count/looped_failed_checks/latest_recovery_at:', '- malformed recovery loop rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:recovery-loop-rationale-missing-failed" \
		--confirmation-ref "dry-run:recovery-loop-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"


verify-scorecard-preamble-delivery-latency-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/delivery-latency-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); validations = [{'name': 'threshold-edge', 'generated_at': '2026-03-12T18:10:00+00:00', 'send_started_at': '2026-03-12T18:20:00+00:00', 'confirmation_at': '2026-03-12T18:25:00+00:00'}, {'name': 'slow-confirmed', 'generated_at': '2026-03-12T19:10:00+00:00', 'send_started_at': '2026-03-12T19:20:00+00:00', 'confirmation_at': '2026-03-12T19:31:00+00:00'}]; [(out_dir / f"validation-{item['name']}.json").write_text(json.dumps({'kind': 'scorecard_validation_gate', 'generated_at': item['generated_at'], 'passed': True, 'failed_checks': [], 'status_line': 'gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none', 'evidence': {'send_started_at': item['send_started_at'], 'confirmation_at': item['confirmation_at']}}, indent=2) + '\n', encoding='utf-8') for item in validations]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --max-delivery-latency-seconds 900 --digest-as-of 2026-03-12T19:45:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Delivery latency drift gate\n', '## Missing delivery latency heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:delivery-latency-heading-missing-failed" \
		--confirmation-ref "dry-run:delivery-latency-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-delivery-latency-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/delivery-latency-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); validations = [{'name': 'threshold-edge', 'generated_at': '2026-03-12T18:10:00+00:00', 'send_started_at': '2026-03-12T18:20:00+00:00', 'confirmation_at': '2026-03-12T18:25:00+00:00'}, {'name': 'slow-confirmed', 'generated_at': '2026-03-12T19:10:00+00:00', 'send_started_at': '2026-03-12T19:20:00+00:00', 'confirmation_at': '2026-03-12T19:31:00+00:00'}]; [(out_dir / f"validation-{item['name']}.json").write_text(json.dumps({'kind': 'scorecard_validation_gate', 'generated_at': item['generated_at'], 'passed': True, 'failed_checks': [], 'status_line': 'gate=passed; severity=healthy; freshness=fresh; validation=passed; unstable_probes=0; failed_checks=none', 'evidence': {'send_started_at': item['send_started_at'], 'confirmation_at': item['confirmation_at']}}, indent=2) + '\n', encoding='utf-8') for item in validations]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --max-delivery-latency-seconds 900 --digest-as-of 2026-03-12T19:45:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- slow_delivery_count/latest_slow_delivery_at/max_delivery_latency_seconds:', '- malformed delivery latency rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:delivery-latency-rationale-missing-failed" \
		--confirmation-ref "dry-run:delivery-latency-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-flap-streak-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-flap-streak-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); statuses = ['pass', 'fail', 'pass', 'fail']; finished = ['2026-03-12T10:00:00+00:00', '2026-03-12T11:00:00+00:00', '2026-03-12T12:00:00+00:00', '2026-03-12T13:00:00+00:00']; [ (out_dir / ('arw-smoke-seed-%d.json' % index)).write_text(json.dumps({'suite': 'smoke', 'started_at': finished[index - 1], 'finished_at': finished[index - 1], 'counts': {'pass': 1 if status == 'pass' else 0, 'degraded': 0, 'fail': 1 if status == 'fail' else 0}, 'results': [{'name': 'routing_smoke', 'status': status, 'confidence': 0.99, 'impact': 'Routing remains deterministic.', 'suggested_remediation': 'Inspect route fixtures for state drift.' if status == 'fail' else 'None', 'evidence': {'expected': 'ok', 'actual': status}}]}, indent=2) + '\n', encoding='utf-8') for index, status in enumerate(statuses, start=1) ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --trend-window 4 --trend-flip-threshold 2 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-12T13:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe flap streak gate\n', '## Missing probe flap streak heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-flap-streak-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-flap-streak-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-flap-streak-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-flap-streak-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); statuses = ['pass', 'fail', 'pass', 'fail']; finished = ['2026-03-12T10:00:00+00:00', '2026-03-12T11:00:00+00:00', '2026-03-12T12:00:00+00:00', '2026-03-12T13:00:00+00:00']; [ (out_dir / ('arw-smoke-seed-%d.json' % index)).write_text(json.dumps({'suite': 'smoke', 'started_at': finished[index - 1], 'finished_at': finished[index - 1], 'counts': {'pass': 1 if status == 'pass' else 0, 'degraded': 0, 'fail': 1 if status == 'fail' else 0}, 'results': [{'name': 'routing_smoke', 'status': status, 'confidence': 0.99, 'impact': 'Routing remains deterministic.', 'suggested_remediation': 'Inspect route fixtures for state drift.' if status == 'fail' else 'None', 'evidence': {'expected': 'ok', 'actual': status}}]}, indent=2) + '\n', encoding='utf-8') for index, status in enumerate(statuses, start=1) ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --trend-window 4 --trend-flip-threshold 2 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-12T13:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- flapping_probe_count/longest_flap_streak/latest_flap_at:', '- malformed probe flap streak rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-flap-streak-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-flap-streak-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-remediation-staleness-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-remediation-staleness-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-03-31T10:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'degraded', 'suggested_remediation': 'Inspect route fixtures for stale precedence drift.'}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-03-31T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'fail', 'suggested_remediation': 'Inspect route fixtures for stale precedence drift.'}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-03-31T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'fail', 'suggested_remediation': 'Inspect route fixtures for stale precedence drift.'}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': sum(1 for result in item['results'] if result['status'] == 'pass'), 'degraded': sum(1 for result in item['results'] if result['status'] == 'degraded'), 'fail': sum(1 for result in item['results'] if result['status'] == 'fail')}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Routing remains degraded until precedence is repaired.', 'suggested_remediation': result['suggested_remediation'], 'evidence': {'expected': 'route=/task', 'actual': result['status']}} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-31T14:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe remediation staleness gate\n', '## Missing probe remediation staleness heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-remediation-staleness-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-remediation-staleness-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-remediation-staleness-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-remediation-staleness-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-03-31T10:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'degraded', 'suggested_remediation': 'Inspect route fixtures for stale precedence drift.'}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-03-31T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'fail', 'suggested_remediation': 'Inspect route fixtures for stale precedence drift.'}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-03-31T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'fail', 'suggested_remediation': 'Inspect route fixtures for stale precedence drift.'}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': sum(1 for result in item['results'] if result['status'] == 'pass'), 'degraded': sum(1 for result in item['results'] if result['status'] == 'degraded'), 'fail': sum(1 for result in item['results'] if result['status'] == 'fail')}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Routing remains degraded until precedence is repaired.', 'suggested_remediation': result['suggested_remediation'], 'evidence': {'expected': 'route=/task', 'actual': result['status']}} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-31T14:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- stale_probe_count/longest_stale_run_span/latest_stale_at:', '- malformed probe remediation staleness rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-remediation-staleness-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-remediation-staleness-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-age-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-age-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-03-31T17:00:00+00:00', 'evidence_recorded_at': '2026-03-31T11:00:00+00:00'}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-03-31T18:00:00+00:00', 'evidence_recorded_at': '2026-03-31T11:15:00+00:00'}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing responds with stale upstream evidence snapshots.', 'suggested_remediation': 'Refresh the upstream evidence publisher before trusting green results.', 'evidence': {'expected': 'fresh upstream evidence', 'actual': 'cached upstream evidence', 'evidence_recorded_at': item['evidence_recorded_at']}}]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-31T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence age drift gate\n', '## Missing probe evidence age heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-age-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-age-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-age-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-age-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-03-31T17:00:00+00:00', 'evidence_recorded_at': '2026-03-31T11:00:00+00:00'}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-03-31T18:00:00+00:00', 'evidence_recorded_at': '2026-03-31T11:15:00+00:00'}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': 1, 'degraded': 0, 'fail': 0}, 'results': [{'name': 'routing_smoke', 'status': 'pass', 'confidence': 0.99, 'impact': 'Routing responds with stale upstream evidence snapshots.', 'suggested_remediation': 'Refresh the upstream evidence publisher before trusting green results.', 'evidence': {'expected': 'fresh upstream evidence', 'actual': 'cached upstream evidence', 'evidence_recorded_at': item['evidence_recorded_at']}}]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-03-31T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- stale_evidence_probe_count/stale_evidence_probes/latest_stale_evidence_at:', '- malformed probe evidence age rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-age-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-age-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-freshness-alignment-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-freshness-alignment-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-01T19:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T18:57:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata is lagging', 'evidence_recorded_at': '2026-04-01T18:05:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-01T20:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T19:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata is still lagging', 'evidence_recorded_at': '2026-04-01T18:30:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need run-vs-evidence alignment to trust fresh-looking probes.', 'suggested_remediation': 'Restore near-run evidence capture before trusting this probe.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-01T20:15:00+00:00 --max-alignment-gap-seconds 900; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence freshness alignment gate\n', '## Missing probe evidence freshness alignment heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-freshness-alignment-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-freshness-alignment-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-freshness-alignment-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-freshness-alignment-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-01T19:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T18:57:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata is lagging', 'evidence_recorded_at': '2026-04-01T18:05:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-01T20:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T19:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata is still lagging', 'evidence_recorded_at': '2026-04-01T18:30:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need run-vs-evidence alignment to trust fresh-looking probes.', 'suggested_remediation': 'Restore near-run evidence capture before trusting this probe.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-01T20:15:00+00:00 --max-alignment-gap-seconds 900; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- misaligned_probe_count/misaligned_probes/latest_misaligned_at:', '- malformed probe evidence freshness alignment rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-freshness-alignment-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-freshness-alignment-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-01T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-01T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-01T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-01T17:59:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': ''}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need probe evidence timestamps to trust freshness reporting.', 'suggested_remediation': 'Restore evidence_recorded_at emission before trusting this probe.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-01T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp coverage gate\n', '## Missing probe evidence timestamp heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-01T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-01T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-01T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-01T17:59:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': ''}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need probe evidence timestamps to trust freshness reporting.', 'suggested_remediation': 'Restore evidence_recorded_at emission before trusting this probe.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-01T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- missing_timestamp_probe_count/missing_timestamp_probes/latest_missing_timestamp_at:', '- malformed probe evidence timestamp rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

.PHONY: verify-scorecard-preamble-probe-evidence-freshness-regression-heading-missing-failed verify-scorecard-preamble-probe-evidence-freshness-regression-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-regression-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-regression-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-churn-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-churn-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-backslide-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-backslide-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-freeze-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-freeze-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-rationale-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-heading-missing-failed verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-rationale-missing-failed

verify-scorecard-preamble-probe-evidence-freshness-regression-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-freshness-regression-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-01T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T15:57:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata slowing', 'evidence_recorded_at': '2026-04-01T15:56:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-01T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata slowing more', 'evidence_recorded_at': '2026-04-01T16:50:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-01T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T17:59:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata regressing', 'evidence_recorded_at': '2026-04-01T17:40:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need worsening evidence freshness before absolute stale-age gates trip.', 'suggested_remediation': 'Refresh evidence publishers before the next scorecard window.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-01T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence freshness regression gate\n', '## Missing probe evidence freshness regression heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-freshness-regression-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-freshness-regression-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-freshness-regression-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-freshness-regression-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-01T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T15:57:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata slowing', 'evidence_recorded_at': '2026-04-01T15:56:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-01T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata slowing more', 'evidence_recorded_at': '2026-04-01T16:50:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-01T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'route metadata <=5m old', 'actual': 'route metadata <=5m old', 'evidence_recorded_at': '2026-04-01T17:59:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'queue metadata <=5m old', 'actual': 'queue metadata regressing', 'evidence_recorded_at': '2026-04-01T17:40:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need worsening evidence freshness before absolute stale-age gates trip.', 'suggested_remediation': 'Refresh evidence publishers before the next scorecard window.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-01T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- regressing_probe_count/regressing_probes/latest_regression_at:', '- malformed probe evidence freshness regression rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-freshness-regression-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-freshness-regression-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-regression-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-regression-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-03T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-03T15:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-03T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-03T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-03T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-03T16:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-03T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-03T17:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need immediate visibility when timestamp coverage backslides after previously being healthy.', 'suggested_remediation': 'Restore evidence_recorded_at emission before this probe can be trusted again.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-03T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp regression gate\n', '## Missing probe evidence timestamp regression heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-regression-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-regression-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-regression-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-regression-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-03T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-03T15:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-03T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-03T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-03T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-03T16:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-03T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-03T17:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need immediate visibility when timestamp coverage backslides after previously being healthy.', 'suggested_remediation': 'Restore evidence_recorded_at emission before this probe can be trusted again.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-03T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- regressing_timestamp_probe_count/regressing_timestamp_probes/latest_timestamp_regression_at:', '- malformed probe evidence timestamp regression rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-regression-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-regression-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"


verify-scorecard-preamble-probe-evidence-timestamp-churn-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-churn-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-06T10:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T09:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T09:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-06T11:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T10:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T10:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-06T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata after upstream replay', 'evidence_recorded_at': '2026-04-06T08:57:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when evidence timestamps churn without going missing.', 'suggested_remediation': 'Audit upstream timestamp serialization before the next scorecard window.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-06T12:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp churn gate\n', '## Missing probe evidence timestamp churn heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-churn-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-churn-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-churn-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-churn-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-06T10:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T09:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T09:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-06T11:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T10:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T10:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-06T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata after upstream replay', 'evidence_recorded_at': '2026-04-06T08:57:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when evidence timestamps churn without going missing.', 'suggested_remediation': 'Audit upstream timestamp serialization before the next scorecard window.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-06T12:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- churning_timestamp_probe_count/churning_timestamp_probes/latest_timestamp_churn_at:', '- malformed probe evidence timestamp churn rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-churn-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-churn-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-backslide-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-backslide-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-06T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T11:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-06T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T12:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T12:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-06T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T13:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata replayed slightly out of order', 'evidence_recorded_at': '2026-04-06T12:54:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when evidence timestamps move backward without going missing.', 'suggested_remediation': 'Fix upstream timestamp ordering before the next scorecard window.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-06T14:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp backslide gate\n', '## Missing probe evidence timestamp backslide heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-backslide-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-backslide-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-backslide-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-backslide-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-06T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T11:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-06T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T12:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-06T12:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-06T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-06T13:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata replayed slightly out of order', 'evidence_recorded_at': '2026-04-06T12:54:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when evidence timestamps move backward without going missing.', 'suggested_remediation': 'Fix upstream timestamp ordering before the next scorecard window.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-06T14:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- backsliding_timestamp_probe_count/backsliding_timestamp_probes/latest_timestamp_backslide_at:', '- malformed probe evidence timestamp backslide rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-backslide-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-backslide-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"


verify-scorecard-preamble-probe-evidence-timestamp-freeze-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-freeze-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-07T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T15:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-07T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata replayed unchanged', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-07T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T17:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata replayed unchanged again', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when evidence timestamps stop advancing across healthy runs.', 'suggested_remediation': 'Audit upstream evidence freshness before this probe silently replays stale state again.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-07T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp freeze gate\n', '## Missing probe evidence timestamp freeze heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-freeze-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-freeze-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-freeze-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-freeze-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-07T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T15:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-07T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T16:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata replayed unchanged', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-07T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T17:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata replayed unchanged again', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when evidence timestamps stop advancing across healthy runs.', 'suggested_remediation': 'Audit upstream evidence freshness before this probe silently replays stale state again.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-07T18:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- frozen_timestamp_probe_count/frozen_timestamp_probes/latest_timestamp_freeze_at:', '- malformed probe evidence timestamp freeze rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-freeze-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-freeze-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"
verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-jump-concentration-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-07T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T15:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-07T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata replayed once', 'evidence_recorded_at': '2026-04-07T16:28:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata jumped forward', 'evidence_recorded_at': '2026-04-07T16:37:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-07T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata unchanged', 'evidence_recorded_at': '2026-04-07T16:28:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata jumped again', 'evidence_recorded_at': '2026-04-07T17:42:00+00:00'}}]}, {'name': 'arw-smoke-seed-4.json', 'finished_at': '2026-04-07T19:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata still unchanged', 'evidence_recorded_at': '2026-04-07T16:28:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata jumped a third time', 'evidence_recorded_at': '2026-04-07T18:52:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when one probe dominates timestamp volatility across otherwise healthy runs.', 'suggested_remediation': 'Audit the dominant probe evidence source before broad timestamp churn hides the real offender.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-07T19:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp jump concentration gate\n', '## Missing probe evidence timestamp jump concentration heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-jump-concentration-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-jump-concentration-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-jump-concentration-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-jump-concentration-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-07T16:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-07T15:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-07T15:57:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-07T17:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata replayed once', 'evidence_recorded_at': '2026-04-07T16:28:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata jumped forward', 'evidence_recorded_at': '2026-04-07T16:37:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-07T18:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata unchanged', 'evidence_recorded_at': '2026-04-07T16:28:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata jumped again', 'evidence_recorded_at': '2026-04-07T17:42:00+00:00'}}]}, {'name': 'arw-smoke-seed-4.json', 'finished_at': '2026-04-07T19:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata still unchanged', 'evidence_recorded_at': '2026-04-07T16:28:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata jumped a third time', 'evidence_recorded_at': '2026-04-07T18:52:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when one probe dominates timestamp volatility across otherwise healthy runs.', 'suggested_remediation': 'Audit the dominant probe evidence source before broad timestamp churn hides the real offender.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-07T19:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- dominant_probe_name/dominant_probe_jump_count/dominant_probe_jump_ratio/latest_dominant_jump_at:', '- malformed probe evidence timestamp jump concentration rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-jump-concentration-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-jump-concentration-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-08T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-08T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-08T11:57:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'fresh recall metadata', 'evidence_recorded_at': '2026-04-08T11:56:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-08T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-08T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata advanced again', 'evidence_recorded_at': '2026-04-08T13:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata advanced again', 'evidence_recorded_at': '2026-04-08T13:57:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'recall metadata advanced again', 'evidence_recorded_at': '2026-04-08T13:56:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when multiple healthy probes suddenly share the exact same evidence timestamp.', 'suggested_remediation': 'Audit shared cache or fan-out evidence bundling before timestamp cohorts mask replayed state.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-08T14:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp cohort gate\n', '## Missing probe evidence timestamp cohort heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-08T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-08T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-08T11:57:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'fresh recall metadata', 'evidence_recorded_at': '2026-04-08T11:56:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-08T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-08T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'route metadata advanced again', 'evidence_recorded_at': '2026-04-08T13:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'queue metadata advanced again', 'evidence_recorded_at': '2026-04-08T13:57:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'recall metadata advanced again', 'evidence_recorded_at': '2026-04-08T13:56:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when multiple healthy probes suddenly share the exact same evidence timestamp.', 'suggested_remediation': 'Audit shared cache or fan-out evidence bundling before timestamp cohorts mask replayed state.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-08T14:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- largest_timestamp_cohort_size/largest_timestamp_cohort_at/largest_timestamp_cohort_run_at:', '- malformed probe evidence timestamp cohort rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-recurrence-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-08T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-08T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-08T11:57:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'fresh recall metadata', 'evidence_recorded_at': '2026-04-08T11:56:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-08T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle replayed again', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle replayed again', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle replayed again', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-08T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle replayed a second time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle replayed a second time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle replayed a second time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-4.json', 'finished_at': '2026-04-08T15:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle replayed a third time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle replayed a third time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle replayed a third time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when the exact same evidence timestamp cohort keeps recurring across consecutive healthy runs.', 'suggested_remediation': 'Audit shared cache fan-out before chronic timestamp cohort recurrence masks replayed state.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-08T15:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp cohort recurrence gate\n', '## Missing probe evidence timestamp cohort recurrence heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-recurrence-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-recurrence-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-08T12:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'fresh route metadata', 'evidence_recorded_at': '2026-04-08T11:58:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'fresh queue metadata', 'evidence_recorded_at': '2026-04-08T11:57:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'fresh recall metadata', 'evidence_recorded_at': '2026-04-08T11:56:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-08T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle replayed again', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle replayed again', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle replayed again', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-3.json', 'finished_at': '2026-04-08T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle replayed a second time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle replayed a second time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle replayed a second time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-4.json', 'finished_at': '2026-04-08T15:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle replayed a third time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle replayed a third time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle replayed a third time', 'evidence_recorded_at': '2026-04-08T12:35:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when the exact same evidence timestamp cohort keeps recurring across consecutive healthy runs.', 'suggested_remediation': 'Audit shared cache fan-out before chronic timestamp cohort recurrence masks replayed state.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-08T15:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- recurring_cohort_count/longest_cohort_recurrence/latest_recurring_cohort_at:', '- malformed probe evidence timestamp cohort recurrence rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-recurrence-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-expansion-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-09T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle first reached the core cohort', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle first reached the core cohort', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle first reached the core cohort', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-09T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'memory_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh memory metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'search_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh search metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when a shared evidence timestamp cohort keeps widening across consecutive healthy runs.', 'suggested_remediation': 'Audit the shared cache fan-out before timestamp cohort expansion hides blast-radius growth.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-09T14:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp cohort expansion gate\n', '## Missing probe evidence timestamp cohort expansion heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-expansion-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-expansion-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-expansion-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-expansion-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-09T13:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle first reached the core cohort', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle first reached the core cohort', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle first reached the core cohort', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-09T14:00:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'memory_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh memory metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}, {'name': 'search_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh search metadata', 'actual': 'shared cached evidence bundle widened to more probes', 'evidence_recorded_at': '2026-04-09T12:35:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when a shared evidence timestamp cohort keeps widening across consecutive healthy runs.', 'suggested_remediation': 'Audit the shared cache fan-out before timestamp cohort expansion hides blast-radius growth.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-09T14:15:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- expanding_cohort_count/largest_cohort_expansion/latest_expanding_cohort_at:', '- malformed probe evidence timestamp cohort expansion rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-expansion-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-expansion-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-heading-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-rotation-heading-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-09T16:15:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle first hit the routing cohort', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle first hit the routing cohort', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle first hit the routing cohort', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-09T18:15:00+00:00', 'results': [{'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle rotated to a new probe mix', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle rotated to a new probe mix', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'search_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh search metadata', 'actual': 'shared cached evidence bundle rotated to a new probe mix', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when a shared evidence timestamp cohort swaps members across consecutive healthy runs.', 'suggested_remediation': 'Audit shared cache fan-out before rotating timestamp cohorts hide stale bundle spread.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-09T18:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('## Probe evidence timestamp cohort rotation gate\n', '## Missing probe evidence timestamp cohort rotation heading\n'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-rotation-heading-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-rotation-heading-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

verify-scorecard-preamble-probe-evidence-timestamp-cohort-rotation-rationale-missing-failed:
	@scenario_out_dir="$(OUT_DIR)/probe-evidence-timestamp-cohort-rotation-rationale-missing-failed"; \
	rm -rf "$$scenario_out_dir"; \
	mkdir -p "$$scenario_out_dir"; \
	python3 -c "import json; from pathlib import Path; out_dir = Path('$$scenario_out_dir'); runs = [{'name': 'arw-smoke-seed-1.json', 'finished_at': '2026-04-09T16:15:00+00:00', 'results': [{'name': 'routing_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh route metadata', 'actual': 'shared cached evidence bundle first hit the routing cohort', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle first hit the routing cohort', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle first hit the routing cohort', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}]}, {'name': 'arw-smoke-seed-2.json', 'finished_at': '2026-04-09T18:15:00+00:00', 'results': [{'name': 'recall_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh recall metadata', 'actual': 'shared cached evidence bundle rotated to a new probe mix', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'queue_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh queue metadata', 'actual': 'shared cached evidence bundle rotated to a new probe mix', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}, {'name': 'search_smoke', 'status': 'pass', 'evidence': {'expected': 'fresh search metadata', 'actual': 'shared cached evidence bundle rotated to a new probe mix', 'evidence_recorded_at': '2026-04-09T15:00:00+00:00'}}]}]; [ (out_dir / item['name']).write_text(json.dumps({'suite': 'smoke', 'started_at': item['finished_at'], 'finished_at': item['finished_at'], 'counts': {'pass': len(item['results']), 'degraded': 0, 'fail': 0}, 'results': [{'name': result['name'], 'status': result['status'], 'confidence': 0.99, 'impact': 'Operators need visibility when a shared evidence timestamp cohort swaps members across consecutive healthy runs.', 'suggested_remediation': 'Audit shared cache fan-out before rotating timestamp cohorts hide stale bundle spread.', 'evidence': result['evidence']} for result in item['results']]}, indent=2) + '\n', encoding='utf-8') for item in runs ]"; \
	digest_paths="$$({ python3 -m arw.run --daily-digest --out-dir "$$scenario_out_dir" --window-hours 48 --freshness-max-age-seconds 93600 --digest-as-of 2026-04-09T18:30:00+00:00; })"; \
	json_path="$${digest_paths%% *}"; \
	md_path="$${digest_paths#* }"; \
	python3 -c "from pathlib import Path; md_path = Path('$$md_path'); text = md_path.read_text(encoding='utf-8'); md_path.write_text(text.replace('- rotating_cohort_count/largest_rotation_probe_count/latest_rotating_cohort_at:', '- malformed probe evidence timestamp cohort rotation rationale:'), encoding='utf-8')"; \
	validation_path="$$({ python3 -m arw.run --validate-scorecard \
		--artifact-json-path "$$json_path" \
		--artifact-markdown-path "$$md_path" \
		--actual-recipient "discord:channel:1470629147201110081" \
		--send-ref "dry-run:probe-evidence-timestamp-cohort-rotation-rationale-missing-failed" \
		--confirmation-ref "dry-run:probe-evidence-timestamp-cohort-rotation-rationale-missing-failed" \
		--out-dir "$$scenario_out_dir"; })"; \
	python3 -m arw.run --render-validation-preamble \
		--validation-json-path "$$validation_path"

