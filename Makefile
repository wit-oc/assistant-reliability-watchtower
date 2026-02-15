.PHONY: smoke digest digest-48 verify verify-alert-format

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
