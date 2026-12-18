#!/usr/bin/env bash
set -euo pipefail

api=${API_URL:-http://localhost:8000}/api
site=${SITE_URL:-http://localhost:3000}
[[ -f .env ]] && set -a && source .env && set +a

json() { python3 -c "import json,sys; print(json.load(sys.stdin)$1)"; }
check() { echo "ok: $1"; }

curl -sf --retry 60 --retry-all-errors --retry-delay 1 "$api/health" | grep -q '"ok"'
check "GET /api/health"

token=$(curl -sf -X POST "$api/auth/login" \
  --data-urlencode "username=${ADMIN_EMAIL:-admin@openvitae.local}" \
  --data-urlencode "password=${ADMIN_PASSWORD:-changeme}" | json "['access_token']")
auth=(-H "Authorization: Bearer $token" -H "Content-Type: application/json")
check "POST /api/auth/login"

config=$(curl -sf "$api/site/config")
theme=$(python3 -c "import json,sys; print(json.dumps({'theme': json.load(sys.stdin)['theme']}))" <<<"$config")
name=$(json "['profile']['name']" <<<"$config")
check "GET /api/site/config"

tag=$(curl -sf "${auth[@]}" -X POST "$api/tags" -d "{\"name\":\"smoke-$$\"}" | json "['id']")
check "POST /api/tags"

pub=$(curl -sf "${auth[@]}" -X POST "$api/publications" \
  -d "{\"title\":\"Smoke test $$\",\"authors\":\"OpenVitae\",\"year\":2026,\"tag_ids\":[$tag]}" | json "['id']")
check "POST /api/publications"

curl -sf "$api/publications" | grep -q "Smoke test $$"
check "GET /api/publications lists it"

curl -sf "${auth[@]}" -X PUT "$api/site/config" -d "$theme" >/dev/null
check "PUT /api/site/config"

curl -sf "${auth[@]}" -X DELETE "$api/publications/$pub"
curl -sf "${auth[@]}" -X DELETE "$api/tags/$tag"
check "cleanup"

curl -sf --retry 60 --retry-all-errors --retry-delay 1 "$site/" | grep -qF "$name"
check "GET / renders the profile"

echo "site $site, admin $site/admin, API docs ${API_URL:-http://localhost:8000}/docs"
