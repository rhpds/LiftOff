.PHONY: test test-cov lint clean

test:
	python3 -m pytest tests/ -v

test-cov:
	python3 -m pytest tests/ -v --cov

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	rm -rf .pytest_cache .coverage htmlcov
