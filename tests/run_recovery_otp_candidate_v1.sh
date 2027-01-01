#!/usr/bin/env bash
# Dedicated disposable Auth+Mailpit fixture. No production URL, tokens or network.
set -euo pipefail
cd "$(dirname "$0")/.."
otp_length="${SAKURA_FIXTURE_OTP_LENGTH:-6}"
[[ "$otp_length" == 6 || "$otp_length" == 8 ]] || { echo "Only fixture OTP lengths 6 and 8 allowed" >&2; exit 2; }
db='' auth='' mail='' template=''
cleanup() { for c in "$auth" "$mail" "$template" "$db"; do if [[ -n "$c" ]]; then docker stop "$c" >/dev/null 2>&1 || true; fi; done; }
trap cleanup EXIT
db=$(docker run -d --rm --network none -e POSTGRES_HOST_AUTH_METHOD=trust postgres:17-alpine)
psql_fixture() { docker exec -i "$db" psql -X -q -v ON_ERROR_STOP=1 -U postgres -d postgres "$@"; }
for i in {1..30}; do if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1; then break; fi; sleep 1; done
psql_fixture -c 'create schema if not exists auth; create extension if not exists pgcrypto;'
mail=$(docker run -d --rm --network "container:$db" axllent/mailpit:v1.35.0)
template=$(docker run -d --rm --network "container:$db" -v "$PWD/tests/fixtures/recovery_otp_candidate.html:/srv/recovery.html:ro" python:3.12-alpine python -m http.server 18767 --bind 127.0.0.1 --directory /srv)
GOTRUE_JWT_SECRET=$(openssl rand -hex 32)
export GOTRUE_JWT_SECRET
auth=$(docker run -d --rm --network "container:$db" \
 -e API_EXTERNAL_URL=http://127.0.0.1:9999 -e GOTRUE_API_HOST=127.0.0.1 -e GOTRUE_API_PORT=9999 \
 -e GOTRUE_SITE_URL=http://127.0.0.1:18766/ -e GOTRUE_URI_ALLOW_LIST=http://127.0.0.1:18766/ \
 -e GOTRUE_DB_DRIVER=postgres -e GOTRUE_DB_NAMESPACE=auth \
 -e 'GOTRUE_DB_DATABASE_URL=postgres://postgres@127.0.0.1/postgres?sslmode=disable&search_path=auth' \
 -e GOTRUE_JWT_SECRET -e GOTRUE_JWT_AUD=authenticated -e GOTRUE_JWT_DEFAULT_GROUP_NAME=authenticated \
 -e GOTRUE_EXTERNAL_EMAIL_ENABLED=true -e GOTRUE_MAILER_AUTOCONFIRM=false \
 -e GOTRUE_SMTP_HOST=127.0.0.1 -e GOTRUE_SMTP_PORT=1025 -e GOTRUE_SMTP_ADMIN_EMAIL=fixture@example.invalid \
 -e GOTRUE_RATE_LIMIT_EMAIL_SENT=10 -e GOTRUE_MAILER_SUBJECTS_RECOVERY="Reset Password" -e GOTRUE_SMTP_MAX_FREQUENCY=1s -e GOTRUE_MAILER_OTP_LENGTH="$otp_length" \
 -e GOTRUE_MAILER_TEMPLATES_RECOVERY=http://127.0.0.1:18767/recovery.html \
 supabase/gotrue:v2.177.0)
unset GOTRUE_JWT_SECRET
for i in {1..30}; do if docker exec "$db" wget -Y off -qO /dev/null http://127.0.0.1:9999/health 2>/dev/null; then break; fi; sleep 1; done
if [[ ${1:-} == --family ]]; then
  ids=$(docker run --pull=never --rm --network "container:$db" \
    -v "$PWD/tests/family_auth_fixture.py:/case.py:ro" \
    -v "$PWD/tests/recovery_otp_real_auth_candidate_v1.py:/recovery_otp_real_auth_candidate_v1.py:ro" \
    python:3.12-alpine python -B /case.py)
  read -r coach athlete parent <<<"$ids"
  for id in "$coach" "$athlete" "$parent"; do [[ $id =~ ^[a-f0-9-]{36}$ ]]; done
  {
    cat tests/family_auth_invites.sql
    sed -n '/^CREATE OR REPLACE FUNCTION public.accept_invite(p_code uuid)$/,/^\$function\$;$/p' drafts/reviewed_exit_guarded_beta_20261224.sql
    cat tests/family_auth_checks.sql
  } | psql_fixture -v coach="$coach" -v athlete="$athlete" -v parent="$parent"
  echo 'PASS three verified identities, re-login, seeded coach, athlete and parent invites on one team'
  exit 0
fi
psql_fixture <<'SQL'
insert into auth.users (id, instance_id, aud, role, email, encrypted_password, email_confirmed_at, raw_app_meta_data,
 confirmation_token, recovery_token, email_change_token_new, email_change, created_at, updated_at)
select ('10000000-0000-0000-0000-'||lpad(i::text,12,'0'))::uuid,'00000000-0000-0000-0000-000000000000'::uuid,
 'authenticated','authenticated','otp-fixture-'||i||'@example.invalid',
 public.crypt('isolated-recovery-old',public.gen_salt('bf')),now(),'{"provider":"email","providers":["email"]}'::jsonb,'','','','',now(),now()
from generate_series(1,3) i;
insert into auth.identities (provider_id,user_id,identity_data,provider,created_at,updated_at)
select id::text,id,jsonb_build_object('sub',id,'email',email,'email_verified',true),'email',now(),now()
from auth.users where email like 'otp-fixture-%@example.invalid';
SQL
docker run --rm -i --network "container:$db" -e SAKURA_FIXTURE_OTP_LENGTH="$otp_length" python:3.12-alpine python - < tests/recovery_otp_real_auth_candidate_v1.py

# Only the fresh user's UUID returned by GoTrue /user is passed to isolated psql.
athlete_uid=$(docker run --rm -i --network "container:$db" -e SAKURA_FIXTURE_OTP_LENGTH="$otp_length" python:3.12-alpine python - journey < tests/recovery_otp_real_auth_candidate_v1.py)
[[ "$athlete_uid" =~ ^[a-f0-9-]{36}$ ]]
echo "PASS signup, confirmation SMTP link, password login, ${otp_length}-digit recovery, replay rejection, same identity"
# Extra recipient exists only in this networkless, disposable cluster. Never
# export its password, email contents, tokens or recovery codes to the host.
mail_case() {
  docker run --pull=never --rm -i --network "container:$db" \
    -e SAKURA_FIXTURE_OTP_LENGTH="$otp_length" \
    -v "$PWD/tests/recovery_otp_real_auth_candidate_v1.py:/fixture.py:ro" \
    python:3.12-alpine python -B - "$1" <<'PY'
import sys,time,re,secrets
from fixture import req,recover,verify,MAIL,OTP_LENGTH
address='otp-fixture-3@example.invalid'
def send():
    recover(address,secrets.token_urlsafe(48))
def messages(count):
    for _ in range(30):
        rows=req(MAIL+'/api/v1/messages')['messages']
        ids={x['ID'] for x in rows if x['Subject']=='Reset Password'
             and any(y['Address']==address for y in x['To'])}
        if len(ids)==count:
            return ids
        time.sleep(.25)
    raise AssertionError('unexpected number of captured recovery emails')
def code(ident):
    html=req(MAIL+'/api/v1/message/'+ident)['HTML']
    return re.search(r'<strong>([0-9]{'+str(OTP_LENGTH)+r'})</strong>',html)[1]
if sys.argv[1]=='issue':
    send()
    assert messages(1)
else:
    first=messages(1)
    expired=code(next(iter(first)))
    verify(address,expired,(400,403))
    send()
    second=messages(2)
    replaced=code(next(iter(second-first)))
    time.sleep(1.2)
    send()
    current=code(next(iter(messages(3)-second)))
    assert current!=replaced
    verify(address,replaced,(400,403))
    session=verify(address,current)
    assert session['user']['email']==address and session['access_token']
    verify(address,current,(400,403))
    print('PASS expired, superseded and replayed codes rejected, latest accepted once',OTP_LENGTH)
PY
}
mail_case issue
psql_fixture <<'SQL'
do $$begin
 update auth.users set recovery_sent_at=now()-interval '2 days'
 where email='otp-fixture-3@example.invalid' and recovery_sent_at is not null;
 if not found then raise exception 'isolated recovery mail absent'; end if;
end$$;
SQL
mail_case verify
{
 cat <<'SQL'
begin;
create role authenticated;
create table public.team_members(team_id uuid,user_id uuid references auth.users,role text,unique(team_id,user_id,role));
create table public.athletes(id uuid primary key,team_id uuid,status text,user_id uuid references auth.users);
create table public.team_invites(id uuid primary key,code uuid unique,team_id uuid,athlete_id uuid references public.athletes,role text,used_at timestamptz,used_by uuid,revoked_at timestamptz,expires_at timestamptz);
create table public.practice_fixture(athlete_id uuid references public.athletes,record_value integer);
insert into public.athletes values(gen_random_uuid(),gen_random_uuid(),'active',null);
insert into public.practice_fixture select id,120 from public.athletes;
insert into public.team_invites select gen_random_uuid(),gen_random_uuid(),team_id,id,'athlete',null,null,null,now()+interval '1 day' from public.athletes;
select code as invite_code from public.team_invites \gset
SQL
 sed -n '/^CREATE OR REPLACE FUNCTION public.accept_invite(p_code uuid)$/,/^\$function\$;$/p' drafts/reviewed_exit_guarded_beta_20261224.sql
 cat <<'SQL'
set local role authenticated;
set local request.jwt.claim.sub = :'athlete_uid';
set local test.invite = :'invite_code';
do $$
begin
 perform public.accept_invite(current_setting('test.invite')::uuid);
 begin
  perform public.accept_invite(current_setting('test.invite')::uuid);
  raise exception 'unexpected reuse';
 exception when raise_exception then
  if sqlerrm <> 'Invite unavailable' then raise; end if;
 end;
end$$;
reset role;
do $$
begin
 if (select count(*) from public.team_members m
 join public.athletes a using (team_id,user_id)
 join public.team_invites i on i.athlete_id=a.id and i.team_id=m.team_id
 join public.practice_fixture p on p.athlete_id=a.id
 where m.role='athlete' and m.user_id=auth.uid() and i.used_by=m.user_id and i.used_at is not null and p.record_value=120)<>1
 then raise exception 'membership, invite or practice mismatch';end if;
end$$;
rollback;
SQL
} | psql_fixture -v athlete_uid="$athlete_uid"
echo 'PASS existing accept_invite, athlete membership, preserved practice record, replay denial and rollback'
