PYTHON ?= python3
.PHONY: check lint test audit web wheel smoke

check: lint test audit

lint:
	ruff check .
	ruff format --check .

test:
	$(PYTHON) -m pytest -q
	node --test tests/*.test.mjs

audit:
	$(PYTHON) tools/check_release.py

web:
	$(PYTHON) tools/build_web.py

wheel:
	$(PYTHON) -m build --wheel

smoke:
	$(PYTHON) -m coco doctor
	$(PYTHON) examples/first_episode.py
	$(PYTHON) examples/gymnasium_loop.py
	bash scripts/run_citynav_8gpu.sh --dry-run
