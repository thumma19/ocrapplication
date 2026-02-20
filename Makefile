.PHONY: install dev test test-unit test-integration lint format typecheck clean help

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install the package
	pip install -e .

dev: ## Install with development dependencies
	pip install -e ".[dev]"

test: ## Run all tests (excluding integration)
	pytest tests/ -m "not integration" --cov=ocr_engine --cov-report=term-missing

test-unit: ## Run unit tests only
	pytest tests/unit/ --cov=ocr_engine --cov-report=term-missing

test-integration: ## Run integration tests (requires running Ollama)
	pytest tests/integration/ -m integration

lint: ## Run linter
	ruff check src/ tests/

format: ## Format code
	ruff format src/ tests/

typecheck: ## Run type checker
	mypy src/ocr_engine/

clean: ## Remove build artifacts
	rm -rf build/ dist/ *.egg-info src/*.egg-info .pytest_cache .mypy_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

health: ## Check Ollama connectivity
	ocr-engine health
