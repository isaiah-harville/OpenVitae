#!/usr/bin/env bash
set -euo pipefail

if [[ -n "${TEST_DATABASE_URL:-}" ]]; then
  export DATABASE_URL="$TEST_DATABASE_URL"
  exec "$@"
fi

if ! docker info >/dev/null 2>&1; then
  echo "The backend tests need Postgres. Start Docker, or set TEST_DATABASE_URL to a database whose name contains 'test'." >&2
  exit 1
fi

container=$(docker run -d --rm -e POSTGRES_PASSWORD=test -e POSTGRES_DB=openvitae_test -p 127.0.0.1::5432 postgres:17-alpine)
trap 'docker rm -f "$container" >/dev/null' EXIT
port=$(docker port "$container" 5432/tcp | head -1 | cut -d: -f2)
for _ in $(seq 60); do
  docker exec "$container" pg_isready -U postgres -d openvitae_test -h 127.0.0.1 >/dev/null 2>&1 && break
  sleep 1
done

export TEST_DATABASE_URL="postgresql+psycopg2://postgres:test@127.0.0.1:${port}/openvitae_test"
export DATABASE_URL="$TEST_DATABASE_URL"
"$@"
