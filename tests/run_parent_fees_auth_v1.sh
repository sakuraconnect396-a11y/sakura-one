#!/usr/bin/env bash
# All credentials and data are disposable. Nothing is exposed outside the container loopback.
set -euo pipefail
cd "$(dirname "$0")/.."
db='' auth='' api='' bridge=''
cleanup() {
  for container in "$bridge" "$api" "$auth" "$db"; do
    if [[ -n "$container" ]]; then docker stop "$container" >/dev/null 2>&1 || true; fi
  done
}
trap cleanup EXIT
db=$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust \
  -e POSTGRES_DB=sakura_parent_fees_fixture postgres:17-alpine)
psql_fixture() {
  docker exec -i "$db" psql -X -q -v ON_ERROR_STOP=1 -U postgres -d sakura_parent_fees_fixture "$@"
}
for i in {1..30}; do
  if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then break; fi
  sleep 1
done
docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null
psql_fixture -c "create schema auth;"

key=isolated-fee-fixture-jwt-key-not-for-production
auth=$(docker run -d --rm --network "container:$db" \
  -e API_EXTERNAL_URL=http://127.0.0.1:9999 -e GOTRUE_API_HOST=127.0.0.1 \
  -e GOTRUE_API_PORT=9999 -e GOTRUE_SITE_URL=http://127.0.0.1:9999 \
  -e GOTRUE_DB_DRIVER=postgres -e GOTRUE_DB_NAMESPACE=auth \
  -e 'GOTRUE_DB_DATABASE_URL=postgres://postgres@127.0.0.1/sakura_parent_fees_fixture?sslmode=disable&search_path=auth' \
  -e GOTRUE_JWT_SECRET="$key" -e GOTRUE_JWT_AUD=authenticated \
  -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true \
  -e GOTRUE_MAILER_AUTOCONFIRM=true supabase/gotrue:v2.177.0)
for i in {1..30}; do
  if docker exec "$db" wget -Y off -qO /dev/null http://127.0.0.1:9999/health; then break; fi
  sleep 1
done
docker exec "$db" wget -Y off -qO /dev/null http://127.0.0.1:9999/health
psql_fixture < tests/fixtures/parent_fees_platform_v1.sql
psql_fixture < tests/fixtures/legacy_catalog_schema.sql
psql_fixture < drafts/fee_confirmation_guard_052.sql
psql_fixture -c "set sakura.fixture_parent_fees_v1='enabled'" -f - < tests/fixtures/parent_fees_auth_v1.sql

api=$(docker run -d --rm --network "container:$db" \
  -e PGRST_DB_URI=postgres://fixture_gateway@127.0.0.1/sakura_parent_fees_fixture -e PGRST_DB_SCHEMAS=public \
  -e PGRST_DB_ANON_ROLE=anon -e PGRST_SERVER_HOST=127.0.0.1 -e PGRST_JWT_SECRET="$key" \
  postgrest/postgrest:v12.2.12)
run_checks() {
  docker run --rm -i --network "container:$db" python:3.12-alpine python - "$1" < tests/parent_fees_real_auth_v1.py
}
run_checks before-revocation
bridge=$(docker run -d --rm --network "container:$db" python:3.12-alpine sleep 480)
SAKURA_TEST_WEBKIT=0 SAKURA_AUTH_BRIDGE="$bridge" python -B tests/parent_fees_auth_browser_v1.py
# Keep the preceding legacy/browser checks on the pre-migration schema.
psql_fixture < drafts/sibling_fee_settings_v1.sql
psql_fixture < drafts/sibling_fee_issue_v1.sql
psql_fixture -c "set sakura.fixture_parent_fees_v1='enabled'" -f - < tests/fixtures/sibling_fees_auth_v1.sql
psql_fixture -c "notify pgrst, 'reload schema'"
docker cp tests/parent_fees_real_auth_v1.py "$bridge:/tmp/parent_fees_real_auth_v1.py"
docker cp tests/sibling_fees_real_auth_v1.py "$bridge:/tmp/sibling_fees_real_auth_v1.py"
run_sibling_checks() {
  docker exec "$bridge" python -B /tmp/sibling_fees_real_auth_v1.py "$1"
}
read -r first_month next_month <<< "$(run_sibling_checks billing-months)"
run_migrated_browser() {
  SAKURA_TEST_WEBKIT=0 SAKURA_AUTH_BRIDGE="$bridge" python -B tests/parent_fees_auth_browser_v1.py "$1" "$first_month" "$next_month"
  if [[ "${SAKURA_TEST_WEBKIT:-0}" == 1 ]]; then
    SAKURA_AUTH_BRIDGE="$bridge" python -B tests/parent_fees_auth_browser_v1.py "$1" "$first_month" "$next_month"
  fi
}
run_sibling_checks sibling-before-revocation
run_migrated_browser sibling-before-revocation
psql_fixture -c "set sakura.fixture_parent_fees_v1='enabled'" -f - < tests/fixtures/parent_fees_revoke_v1.sql
run_checks after-revocation
run_sibling_checks sibling-after-revocation
run_migrated_browser sibling-after-revocation
# Verify only after the legacy and sibling fixture expectations are complete.
psql_fixture < drafts/sibling_fee_enrollment_v1.sql
psql_fixture -c "notify pgrst, 'reload schema'"
for i in {1..25}; do
  if docker exec "$bridge" python -B -c 'import sys; sys.path.insert(0,"/tmp"); from sibling_fees_real_auth_v1 import rpc, TEAM, B, login; sys.exit(rpc("get_fee_enrollment_v1",login(1),p_team_id=TEAM,p_athlete_id=B)[0] != 200)'; then
    break
  fi
  sleep 1
done
run_sibling_checks enrollment
