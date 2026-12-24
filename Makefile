.PHONY: check xfmt backend mcp frontend up smoke

check: xfmt backend mcp frontend

xfmt:
	xfmt --check .

backend:
	cd backend && uv sync --frozen
	scripts/with-test-db.sh sh -c 'cd backend && uv run alembic upgrade head && uv run alembic check && uv run pytest -q'

mcp:
	cd mcp-server && uv sync --frozen && uv run pytest -q

frontend:
	cd frontend && bun install --frozen-lockfile && bun test && bun run build

up:
	test -f .env || cp .env.example .env
	docker compose up -d --build
	scripts/smoke.sh

smoke:
	scripts/smoke.sh
