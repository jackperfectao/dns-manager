.PHONY: install run test test-cov lint format clean

# Default target
.DEFAULT_GOAL := run

# Install dependencies
install:
	pip install -e ".[dev]"

# Run with uvicorn
run:
	uvicorn app.main:create_app --factory --host $(HTTP_HOST) --port $(HTTP_PORT) --reload

# Run with default settings
run-default:
	uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8080 --reload

# Run tests
test:
	pytest tests/ -v

# Run tests with coverage
test-cov:
	pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

# Lint
lint:
	ruff check app/ tests/

# Format
format:
	ruff format app/ tests/

# Clean
clean:
	rm -rf build/
	rm -rf *.egg-info
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

# Full CI pipeline
ci: format lint test-cov
