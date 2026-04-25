.PHONY: install dev-install run docker-up docker-down docker-logs \
        test test-cov lint format typecheck clean help

install:
	pip install --upgrade pip
	pip install -r requirements.txt

dev-install: install
	pip install -r requirements-dev.txt

run:
	streamlit run main.py

run-groq:
	LLM_BACKEND=groq streamlit run main.py

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f newsbot

docker-clean:
	docker compose down -v --remove-orphans
	docker rmi newsbot:latest 2>/dev/null || true

test:
	pytest tests/ -v

test-cov:
	pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

lint:
	ruff check .

format:
	black .
	ruff check --fix .

typecheck:
	mypy app/ config.py --ignore-missing-imports

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	rm -rf htmlcov/ .coverage

help:
	@echo ""
	@echo "  NewsBot — available make targets"
	@echo "  ─────────────────────────────────"
	@echo "  install      Install production deps"
	@echo "  dev-install  Install all deps (including dev)"
	@echo "  run          Start Streamlit app (local)"
	@echo "  run-groq     Start app with Groq backend"
	@echo "  docker-up    Start full stack via Docker Compose"
	@echo "  docker-down  Stop Docker Compose stack"
	@echo "  test         Run test suite"
	@echo "  test-cov     Run tests with coverage report"
	@echo "  lint         Run ruff linter"
	@echo "  format       Auto-format with black + ruff"
	@echo "  clean        Remove build / cache artefacts"
	@echo ""