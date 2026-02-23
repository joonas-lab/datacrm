.PHONY: help up down build logs seed reset db-shell test lint api embeddings classify setup

help: ## Näytä tämä ohje
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ─── Docker ───────────────────────────────
up: ## Käynnistä kaikki palvelut
	docker compose up -d

down: ## Sammuta kaikki
	docker compose down

build: ## Rakenna ja käynnistä
	docker compose up -d --build

logs: ## API-lokit (live)
	docker compose logs -f api

# ─── Tietokanta ───────────────────────────
seed: ## Populoi testidata
	docker compose exec api python -m scripts.seed

reset: ## Nollaa kanta + seed
	docker compose down -v && docker compose up -d && sleep 8 && docker compose exec api python -m scripts.seed

db-shell: ## psql-komentorivi
	docker compose exec db psql -U datacrm

# ─── AI ───────────────────────────────────
embeddings: ## Generoi embeddings
	curl -s -X POST http://localhost:8000/api/v1/ai/embeddings/generate | python3 -m json.tool

segments: ## Alusta toimialasegmentit
	curl -s -X POST http://localhost:8000/api/v1/ai/setup/seed-segments | python3 -m json.tool

classify: ## Batch-luokittele yritykset
	curl -s -X POST http://localhost:8000/api/v1/ai/classify/batch | python3 -m json.tool

ai-costs: ## AI-kustannukset
	curl -s http://localhost:8000/api/v1/ai/costs | python3 -m json.tool

# ─── Kehitys ──────────────────────────────
api: ## API lokaalisti
	uvicorn app.main:app --reload --port 8000

install: ## Asenna riippuvuudet
	pip install -r requirements.txt -r requirements-dev.txt

test: ## Testit
	python -m pytest tests/ -v --tb=short

lint: ## Koodin laatu
	ruff check app/ scripts/

format: ## Formatoi
	ruff format app/ scripts/

# ─── Setup ────────────────────────────────
setup: ## Ensimmäinen asennus
	@echo "🚀 DataCRM Setup"
	cp -n .env.example .env || true
	docker compose up -d --build
	@sleep 8
	docker compose exec api python -m scripts.seed
	@echo "✅ http://localhost:8000/docs"
