# OpenVitae

A CV site and publication manager. `frontend/` is SvelteKit (bun), `backend/` is FastAPI
(uv), `mcp-server/` is an MCP server over the API (uv), and `helm/openvitae/` is the chart.
`compose.yml` runs them with Postgres and SeaweedFS (S3).

## Commands

- `make check`: xfmt, migrations, tests and build. It starts a throwaway Postgres in
  Docker, or uses `TEST_DATABASE_URL`.
- `xfmt .`: format, lint and run the checks in `xfmt.toml`, svelte-check and helm lint included.
  Needs [xfmt](https://github.com/Harville-Labs/xfmt) 0.6.0.
- `make up`: build and start the stack, then smoke-test it. Site and `/admin` on :3000, API
  docs on :8000/docs. `make smoke` reruns the smoke test; `docker compose down -v` wipes data.
- `cd backend && uv run alembic revision --autogenerate -m "<change>"` after a model change.

## Layout

- `backend/app/`: `routers/` (everything under `/api`), `models.py`, `schemas.py`,
  `security.py` (all auth), `storage.py` (S3). Migrations in `backend/migrations/versions/`.
- `frontend/src/`: `routes/` (public site, `/admin`, the `/api` proxy) and `lib/`
  (`components/admin`, `components/public`, shared code with `*.test.ts`).
- `mcp-server/src/openvitae_mcp/`: tools in `server.py` over the HTTP client in `client.py`.

## Rules

| Invariant | Enforced by |
| --- | --- |
| Python deps through uv, no requirements files | xfmt `no-pip-requirements` |
| JS deps through bun, no other lockfile | xfmt `no-foreign-js-lockfiles` |
| Object storage is SeaweedFS, no MinIO images | xfmt `no-minio-images` |
| No passlib; `jwt` and `bcrypt` only in `app/security.py` | xfmt `no-passlib`, `security-owns-tokens` |
| Lockfiles match `pyproject.toml` | xfmt `backend-lockfile`, `mcp-lockfile` |
| The MCP server only calls routes the API has | `backend/tests/test_mcp_routes.py` |
| Browser URLs are signed for `S3_PUBLIC_ENDPOINT_URL`, server calls use `S3_ENDPOINT_URL` | `backend/tests/test_storage.py` |
| Migrations match the models | `alembic check` in `make backend` |

## Judgment

- Admin routes depend on `get_current_user`. It is the one seam for JWT, forward-auth proxy
  (`docs/authelia.md`) and API-token auth.
- When the admin can edit something new, give the MCP server a tool for it, with a test.
- The homelab cluster deploys the chart. Keep `values.yaml` keys backward compatible; the S3
  store stays under `minio.*`.
