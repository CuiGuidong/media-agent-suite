.PHONY: install test lint run-api run-worker compile

install:
	python -m pip install -e ".[dev]"

compile:
	python -m compileall apps packages tests

test:
	pytest -q

lint:
	ruff check apps packages tests

run-api:
	uvicorn apps.api.main:app --host 0.0.0.0 --port 18080 --reload

run-worker:
	python -m apps.worker.main
