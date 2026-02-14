.PHONY: smoke digest digest-48 verify

OUT_DIR ?= artifacts/arw

smoke:
	python3 -m arw.run --suite smoke --out-dir $(OUT_DIR)

digest:
	python3 -m arw.run --daily-digest --out-dir $(OUT_DIR)

digest-48:
	python3 -m arw.run --daily-digest --window-hours 48 --out-dir $(OUT_DIR)

verify: smoke digest
