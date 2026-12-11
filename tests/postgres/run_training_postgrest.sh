#!/bin/sh
set -eu

test_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
db=
api=
cleanup() {
    if [ -n "$api" ]; then docker stop "$api" >/dev/null 2>&1 || true; fi
    if [ -n "$db" ]; then docker stop "$db" >/dev/null 2>&1 || true; fi
}
trap cleanup EXIT

db=$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
attempt=0
until docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 15 ]; then echo 'Fixture database did not start' >&2; exit 1; fi
    sleep 1
done
docker exec -i "$db" psql -X -q -U postgres -d postgres \
    -v ON_ERROR_STOP=1 -v start_api_fixture=1 < "$test_dir/training_access_fixture.sql"

# This fixed key is used only within the fixture's network namespace.
fixture_jwt_key=sakura-fixture-network-isolated-test-key
api=$(docker run -d --rm --network "container:$db" \
    -e PGRST_DB_URI=postgres://sakura_fixture_gateway@127.0.0.1/postgres \
    -e PGRST_DB_SCHEMAS=sakura_fixture \
    -e PGRST_DB_ANON_ROLE=sakura_fixture_anonymous \
    -e PGRST_SERVER_HOST=127.0.0.1 \
    -e PGRST_JWT_SECRET="$fixture_jwt_key" \
    postgrest/postgrest:v12.2.12)

docker run --rm -i --network "container:$db" \
    -e SAKURA_FIXTURE_JWT_KEY="$fixture_jwt_key" \
    python:3.12-alpine python - < "$test_dir/training_postgrest.py"
