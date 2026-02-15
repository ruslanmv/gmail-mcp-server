.PHONY: help install install-dev run test lint typecheck docker-up docker-down docker-logs generate-key clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ── Installation ──────────────────────────────────────────

install:  ## Install for production
	pip install -e .

install-dev:  ## Install with dev dependencies
	pip install -e ".[dev]"

# ── Running ───────────────────────────────────────────────

run:  ## Start Gmail MCP server
	gmail-mcp

# ── Quality ───────────────────────────────────────────────

test:  ## Run tests
	python -m pytest tests/ -v

lint:  ## Run linter
	ruff check src/ tests/

typecheck:  ## Run type checker
	mypy src/

# ── Docker ────────────────────────────────────────────────

docker-up:  ## Start via Docker Compose
	docker compose -f docker/docker-compose.yml up -d --build

docker-down:  ## Stop Docker services
	docker compose -f docker/docker-compose.yml down

docker-logs:  ## Tail Docker logs
	docker compose -f docker/docker-compose.yml logs -f

# ── Utilities ─────────────────────────────────────────────

generate-key:  ## Generate a Fernet encryption key for token storage
	@python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

clean:  ## Remove build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
