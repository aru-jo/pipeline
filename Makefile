.PHONY: dev migrate migrate-create test scrape seed lint format setup help

help:
	@echo "Available commands:"
	@echo "  make setup          - First-time setup: copy .env, start services, migrate, seed"
	@echo "  make dev            - Start all services with Docker Compose"
	@echo "  make migrate        - Run Alembic migrations"
	@echo "  make migrate-create - Create a new migration (MSG=<message>)"
	@echo "  make seed           - Seed companies from profile.yaml"
	@echo "  make scrape         - Trigger manual scrape (SOURCE=greenhouse|lever|all)"
	@echo "  make test           - Run test suite"
	@echo "  make lint           - Run ruff linter"
	@echo "  make format         - Run ruff formatter"
	@echo "  make logs           - Follow all service logs"
	@echo "  make down           - Stop all services"
	@echo "  make reset          - Stop services and wipe volumes (DESTRUCTIVE)"

setup:
	@echo "==> Copying .env.example to .env (skip if exists)"
	@test -f .env || cp .env.example .env
	@echo "==> Copying profile.example.yaml to config/profile.yaml (skip if exists)"
	@test -f config/profile.yaml || cp config/profile.example.yaml config/profile.yaml
	@echo "==> Starting services"
	docker compose up -d postgres redis
	@echo "==> Waiting for Postgres..."
	@sleep 5
	@echo "==> Running migrations"
	$(MAKE) migrate
	@echo "==> Seeding companies"
	$(MAKE) seed
	@echo ""
	@echo "Setup complete! Run: make dev"

dev:
	docker compose up --build

migrate:
	docker compose run --rm backend alembic upgrade head

migrate-create:
	docker compose run --rm backend alembic revision --autogenerate -m "$(MSG)"

seed:
	docker compose run --rm backend python -m scripts.seed_companies

scrape:
	docker compose run --rm backend python -m app.cli scrape $(SOURCE)

test:
	docker compose run --rm backend pytest tests/ -v

lint:
	docker compose run --rm backend ruff check app/

format:
	docker compose run --rm backend ruff format app/

logs:
	docker compose logs -f

down:
	docker compose down

reset:
	@echo "WARNING: This will destroy all data. Press Ctrl-C to cancel, Enter to continue."
	@read _
	docker compose down -v
