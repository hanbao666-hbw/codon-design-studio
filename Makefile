.PHONY: install test lint web bench clean

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest

lint:
	python -m ruff check codonopt server tests bench

web:
	cd web && npm install && npm run build

# DNA Chisel 依赖 numpy；-s 用于规避用户级 site-packages 中损坏的 numpy
bench:
	python -s bench/run_benchmark.py

clean:
	rm -rf .pytest_cache .ruff_cache build dist *.egg-info web/dist
