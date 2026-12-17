.PHONY: check hooks backend mcp frontend fmt up smoke

check: hooks backend mcp frontend

hooks:
	uvx pre-commit run --all-files --show-diff-on-failure

backend:
	cd backend && uv sync --frozen && uv run ruff format --check . && uv run ruff check .
	scripts/with-test-db.sh sh -c 'cd backend && uv run alembic upgrade head && uv run alembic check && uv run pytest -q'

mcp:
	cd mcp-server && uv sync --frozen && uv run ruff format --check . && uv run ruff check . && uv run pytest -q

frontend:
	cd frontend && bun install --frozen-lockfile && bunx biome ci . && bun run check && bun test && bun run build

fmt:
	cd backend && uv run ruff format . && uv run ruff check --fix .
	cd mcp-server && uv run ruff format . && uv run ruff check --fix .
	cd frontend && bunx biome check --write .

up:
	test -f .env || cp .env.example .env
	docker compose up -d --build
	scripts/smoke.sh

smoke:
	scripts/smoke.sh
