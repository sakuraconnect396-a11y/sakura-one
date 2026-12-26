#!/usr/bin/env bash
# Dedicated disposable Auth+Mailpit fixture. No production URL, tokens or network.
set -euo pipefail
cd "$(dirname "$0")/.."
db='' auth='' mail='' template=''
cleanup() { for c in "$auth" "$mail" "$template" "$db"; do if [[ -n "$c" ]]; then docker stop "$c" >/dev/null 2>&1 || true; fi; done; }
trap cleanup EXIT
db=$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
psql_fixture() { docker exec -i "$db" psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres "$@"; }
for i in {1..30}; do if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then break; fi; sleep 1; done
psql_fixture -c 'create schema if not exists auth; create extension if not exists pgcrypto;'
mail=$(docker run -d --rm --network "container:$db" axllent/mailpit:v1.35.0)
template=$(docker run -d --rm --network "container:$db" -v "$PWD/tests/fixtures/recovery_otp_candidate.html:/srv/recovery.html:ro" python:3.12-alpine python -m http.server 18767 --bind 127.0.0.1 --directory /srv)
key=isolated-recovery-otp-fixture-jwt-not-for-production
auth=$(docker run -d --rm --network "container:$db" \
 -e API_EXTERNAL_URL=http://127.0.0.1:9999 -e GOTRUE_API_HOST=127.0.0.1 -e GOTRUE_API_PORT=9999 \
 -e GOTRUE_SITE_URL=http://127.0.0.1:18766/ -e GOTRUE_URI_ALLOW_LIST=http://127.0.0.1:18766/ \
 -e GOTRUE_DB_DRIVER=postgres -e GOTRUE_DB_NAMESPACE=auth \
 -e 'GOTRUE_DB_DATABASE_URL=postgres://postgres@127.0.0.1/postgres?sslmode=disable&search_path=auth' \
 -e GOTRUE_JWT_SECRET="$key" -e GOTRUE_JWT_AUD=authenticated -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated \
 -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true -e GOTRUE_MAILER_AUTOCONFIRM=false \
 -e GOTRUE_SMTP_HOST=127.0.0.1 -e GOTRUE_SMTP_PORT=1025 -e GOTRUE_SMTP_ADMIN_EMAIL=fixture@example.invalid \
 -e GOTRUE_SMTP_MAX_FREQUENCY=1s -e GOTRUE_MAILER_OTP_LENGTH=6 \
 -e GOTRUE_MAILER_TEMPLATES_RECOVERY=http://127.0.0.1:18767/recovery.html \
 supabase/gotrue:v2.177.0)
for i in {1..30}; do if docker exec "$db" wget -Y off -qO /dev/null http://127.0.0.1:9999/health 2>/dev/null; then break; fi; sleep 1; done
psql_fixture <<'SQL'
insert into auth.users (id, instance_id, aud, role, email, encrypted_password, email_confirmed_at, raw_app_meta_data,
 confirmation_token, recovery_token, email_change_token_new, email_change, created_at, updated_at)
select ('10000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid,'00000000-0000-0000-0000-000000000000'::uuid,
 'authenticated','authenticated','otp-fixture-'||i||'@example.invalid',
 public.crypt('isolated-recovery-old',public.gen_salt('bf')),now(),'{"provider":"email","providers":["email"]}'::jsonb,'','','','',now(),now()
from generate_series(1,2) i;
insert into auth.identities (provider_id,user_id,identity_data,provider,created_at,updated_at)
select id::text,id,jsonb_build_object('sub',id,'email',email,'email_verified',true),'email',now(),now()
from auth.users where email like 'otp-fixture-%@example.invalid';
SQL
docker run --rm -i --network "container:$db" python:3.12-alpine python - < tests/recovery_otp_real_auth_candidate_v1.py
