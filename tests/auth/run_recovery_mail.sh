#!/bin/sh
set -eu

test_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
db=
mailbox=
auth=
cleanup() {
    if [ -n "$auth" ]; then docker stop "$auth" >/dev/null 2>&1 || true; fi
    if [ -n "$mailbox" ]; then docker stop "$mailbox" >/dev/null 2>&1 || true; fi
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
docker exec "$db" psql -X -q -U postgres -d postgres -v ON_ERROR_STOP=1 -c 'CREATE SCHEMA auth'

mailbox=$(docker run -d --rm --network "container:$db" \
    -e MP_UI_BIND_ADDR=127.0.0.1:8025 \
    -e MP_SMTP_BIND_ADDR=127.0.0.1:1025 \
    axllent/mailpit:v1.20)

# All credentials and endpoints below are confined to the disposable fixture.
auth=$(docker run -d --rm --network "container:$db" \
    -e API_EXTERNAL_URL=http://127.0.0.1:9999 \
    -e GOTRUE_API_HOST=127.0.0.1 -e GOTRUE_API_PORT=9999 \
    -e GOTRUE_SITE_URL=http://127.0.0.1:9999 \
    -e GOTRUE_DB_DRIVER=postgres -e GOTRUE_DB_NAMESPACE=auth \
    -e GOTRUE_DB_DATABASE_URL='postgres://postgres@127.0.0.1/postgres?sslmode=disable&search_path=auth' \
    -e GOTRUE_JWT_SECRET=sakura-auth-isolated-fixture-signing-key \
    -e GOTRUE_JWT_AUD=authenticated -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated \
    -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true -e GOTRUE_MAILER_AUTOCONFIRM=true \
    -e GOTRUE_SMTP_HOST=127.0.0.1 -e GOTRUE_SMTP_PORT=1025 \
    -e GOTRUE_SMTP_ADMIN_EMAIL=fixture@example.invalid \
    -e GOTRUE_RATE_LIMIT_EMAIL_SENT=20 \
    -e GOTRUE_MAILER_OTP_LENGTH=6 -e GOTRUE_MAILER_OTP_EXP=12 \
    -e GOTRUE_MAILER_TEMPLATES_RECOVERY=http://127.0.0.1:8935/recovery.html \
    supabase/gotrue:v2.177.0)

docker run --rm -i --network "container:$db" \
    python:3.12-alpine python - < "$test_dir/recovery_mail.py"
