PYTHON ?= .venv/bin/python
URL ?= https://example.com

.PHONY: install verify crawl

install:
	python3 -m venv .venv
	$(PYTHON) -m pip install -e '.[dev]'

verify:
	$(PYTHON) -m compileall -q polite_crawler tests
	$(PYTHON) -m pytest

crawl:
	$(PYTHON) -m polite_crawler $(URL) --max-pages 5 --max-depth 1 --output /tmp/polite-crawl.jsonl
