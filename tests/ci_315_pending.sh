#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
db='' auth=''
cleanup() {
  if [[ -n $auth ]]; then docker stop "$auth" >/dev/null || true; fi
  if [[ -n $db ]]; then docker stop "$db" >/dev/null || true; fi
}
trap cleanup EXIT
db=$(docker run --rm -d --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
for i in {1..60}; do
  if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
  sleep 1
done
sql() { docker exec -i "$db" psql -XAtq -U postgres -v ON_ERROR_STOP=1 "$@"; }
case "${1:-}" in
  dump-beta)
    PYTHONPATH=tests python3 -B -c "from native_315 import fixture;print(''.join(fixture('beta')))" | sql
    docker exec "$db" pg_dump -U postgres -Fc -f /tmp/beta.dump postgres
    docker exec "$db" createdb -U postgres restored
    docker exec "$db" pg_restore -U postgres -e -d restored /tmp/beta.dump
    for t in auth.users teams team_members athletes parent_links monthly_fees team_invites; do
      q="select row_to_json(x) from $t x order by row_to_json(x)::text"
      before=$(sql -d postgres -c "$q")
      after=$(sql -d restored -c "$q")
      [[ -n $before && $before == "$after" ]]
    done
    echo 'beta PG17_DUMP PASS'
    exit 0;;
  production) route='/sakura-one/';;
  beta) route='/';;
  *) exit 2;;
esac
sql -c 'create schema auth; create extension if not exists pgcrypto'
origin="https://$1.sakura-315.test"
GOTRUE_JWT_SECRET=$(openssl rand -hex 32)
export GOTRUE_JWT_SECRET
auth=$(docker run --rm -d --network "container:$db" \
  -e API_EXTERNAL_URL="$origin/gateway/auth/v1" -e GOTRUE_SITE_URL="$origin$route" -e GOTRUE_URI_ALLOW_LIST="$origin$route" \
  -e GOTRUE_MAILER_URLPATHS_CONFIRMATION=/gateway/auth/v1/verify -e GOTRUE_MAILER_URLPATHS_RECOVERY=/gateway/auth/v1/verify \
  -e GOTRUE_API_HOST=127.0.0.1 -e GOTRUE_API_PORT=9999 -e GOTRUE_DB_DRIVER=postgres -e GOTRUE_DB_NAMESPACE=auth \
  -e 'GOTRUE_DB_DATABASE_URL=postgres://postgres@127.0.0.1/postgres?sslmode=disable&search_path=auth' \
  -e GOTRUE_JWT_SECRET -e GOTRUE_JWT_AUD=authenticated -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated \
  -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true -e GOTRUE_MAILER_AUTOCONFIRM=false -e GOTRUE_SMTP_HOST=127.0.0.1 \
  -e GOTRUE_SMTP_PORT=1025 -e GOTRUE_SMTP_ADMIN_EMAIL=sender@fixture.invalid \
  -e GOTRUE_SMTP_MAX_FREQUENCY=1s -e GOTRUE_RATE_LIMIT_EMAIL_SENT=10 supabase/gotrue:v2.177.0)
unset GOTRUE_JWT_SECRET
docker run --rm --network "container:$db" -v "$PWD:/work:ro" -w /work python:3.14-slim python -B tests/ci_315_pending.py "$1"
