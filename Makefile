.PHONY: test test-catalog test-pipeline test-cov clean

test: ## Run all tests (catalog + pipeline)
	python3 -m pytest tests/ -v

test-catalog: ## Validate AgnosticV catalog structure
	python3 -m pytest tests/test_tiered_provisioning.py tests/test_template_rendering.py tests/test_variable_chains.py tests/test_deployment_order.py -v

test-pipeline: ## Run pipeline tools tests (preflight, onboard, brand-audit)
	python3 -m pytest tests/test_preflight_*.py tests/test_onboard_*.py tests/test_brand_audit.py -v

test-cov: ## Run all tests with coverage
	python3 -m pytest tests/ -v --cov

clean: ## Remove build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	rm -rf .pytest_cache .coverage htmlcov
