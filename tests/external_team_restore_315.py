"""Fresh PG17 + GoTrue only. Launch via external_team_restore_315.sh."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from subprocess import run, Popen, DEVNULL, PIPE
from tempfile import TemporaryDirectory
import json
import os
import secrets
import socket
import time
import urllib.request
from uuid import UUID

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
URL = 'http://127.0.0.1:9999'
AUTH = Path(os.environ['TEST_GOTRUE'])
if not __debug__ or socket.if_nameindex() != [(1, 'lo')] or os.getuid() == 0:
    raise RuntimeError('Requires isolated loopback, non-root, Python assertions')
if sha256(AUTH.read_bytes()).hexdigest() != 'bde91101eb64db8dbbbd1489ae005bf9f8d54bcd47753d04e811779e30cfcd5a':
    raise RuntimeError('Review the GoTrue v2.177.0 linux/amd64 binary first')


def command(*args, data=None):
    return run(args, input=data, check=True, stdout=PIPE).stdout


@contextmanager
def cluster():
    with TemporaryDirectory(prefix='so315-', dir='/tmp') as d:
        command('initdb', '-U', 'postgres', '-D', d+'/data', '-A', 'trust', '--no-locale', '-E', 'UTF8')
        ctl = ['pg_ctl', '-D', d+'/data', '-w']
        command(*ctl, '-l', d+'/log', '-o', f"-k {d} -h '' -p 5432", 'start')
        try:
            with psycopg.connect(host=d, port=5432, dbname='postgres', user='postgres', autocommit=True) as db:
                assert db.info.server_version // 10000 == 17
                yield d, db
        finally:
            command(*ctl, '-m', 'fast', 'stop')


def request(path, payload=None):
    body = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(URL+path, data=body, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.load(response)


@contextmanager
def serve(d, key):
    env = dict(API_EXTERNAL_URL=URL, GOTRUE_SITE_URL=URL, GOTRUE_API_HOST='127.0.0.1',
               GOTRUE_API_PORT='9999', GOTRUE_DB_DRIVER='postgres', GOTRUE_DB_NAMESPACE='auth',
               GOTRUE_DB_DATABASE_URL=f'postgres://postgres@localhost/postgres?host={d}&sslmode=disable&search_path=auth',
               GOTRUE_JWT_SECRET=key, GOTRUE_JWT_AUD='authenticated', GOTRUE_JWT_DEFAULT_GROUP_NAME='authenticated',
               GOTRUE_EXTERNAL_EMAIL_ENABLED='true', GOTRUE_MAILER_AUTOCONFIRM='true')
    with Popen([AUTH], env=env, cwd=d, stdout=DEVNULL, stderr=DEVNULL) as proc:
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError('GoTrue unavailable')
                try:
                    assert request('/health')['version']=='v2.177.0'
                    break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('GoTrue timeout')
            yield
        finally:
            proc.terminate()


def fingerprint(db):
    tables = db.execute("""select schemaname,tablename from pg_tables where schemaname not in
        ('pg_catalog','information_schema') and schemaname not like 'pg_%' order by 1,2""").fetchall()
    result = {}
    for schema, table in tables:
        stmt = sql.SQL("""select count(*),md5(string_agg(to_jsonb(x)::text,chr(10)
            order by to_jsonb(x)::text)) from {} x""").format(sql.Identifier(schema,table))
        result[schema,table] = db.execute(stmt).fetchone()
    return result


def verify_permissions(db, users):
    team = '81000000-0000-4000-8000-000000000402'
    roster = 'select count(distinct athlete_id) from external_location_roster_315(%s)'
    records = "select count(*) from external_location_progress_315(%s,'81000000-0000-4000-8000-000000000501')"

    def as_user(n, query):
        with db.transaction():
            if n is None:
                db.execute('set local role anon')
            else:
                db.execute('set local role authenticated')
                claims = json.dumps(dict(session_id=users[n]['session'],is_anonymous=False))
                db.execute("select set_config('request.jwt.claim.sub',%s,true),set_config('request.jwt.claims',%s,true)",
                           (users[n]['id'],claims))
            return db.execute(query,(team,)).fetchone()[0]

    assert [as_user(n,roster) for n in (101,301,302)]==[15,8,15]
    assert as_user(301,records)==2
    for n in [None,102,1101,1201,1199,1299]:
        try:
            as_user(n,records)
        except psycopg.errors.InsufficientPrivilege:
            continue
        raise AssertionError('Restored actor unexpectedly accessed coaching records')
    for n,expected in [(101,15),(301,0),(302,0),(1101,0),(1201,2),(1299,0)]:
        assert as_user(n,'select count(*) from monthly_fees where team_id=%s')==expected
    for n,expected in [(101,15),(301,0),(1101,1),(1201,1),(1199,0)]:
        assert as_user(n,'select count(*) from training_logs where team_id=%s')==expected
    with db.transaction(force_rollback=True):
        db.execute('delete from auth.sessions where id=%s',(users[301]['session'],))
        try:
            as_user(301,records)
        except psycopg.errors.InsufficientPrivilege:
            pass
        else:
            raise AssertionError('Revoked session accepted')
    assert as_user(301,records)==2
    print('PASS restored role separation, consent, revoked session and rollback')


# Optional v12.2.12 Linux static binary, isolated namespace only.
def verify_rest(db,d,key,users,accounts):
    from urllib.error import HTTPError
    binary=Path(os.environ['TEST_POSTGREST'])
    assert sha256(binary.read_bytes()).hexdigest()=='16dbc82fd830db6a28a03231ec99fcd28139fd4558bebe402586d9534376cec1'
    if os.environ.get('PUSH_PY'):
        import external_push_315
        external_push_315.prepare(db)
    db.execute('create role fixture_gateway login noinherit;grant anon,authenticated to fixture_gateway')
    env=dict(PGRST_DB_URI=f'postgres://fixture_gateway@localhost/postgres?host={d}&sslmode=disable',
             PGRST_DB_SCHEMAS='public',PGRST_DB_ANON_ROLE='anon',PGRST_JWT_SECRET=key,
             PGRST_SERVER_HOST='127.0.0.1',PGRST_SERVER_PORT='3000')
    url='http://127.0.0.1:3000/'
    team='81000000-0000-4000-8000-000000000402'
    def call(n,path,body=None,expected=200):
        headers={'Content-Type':'application/json'}
        if n:
            headers['Authorization']='Bearer '+users[n]['access']
        req=urllib.request.Request(url+path,headers=headers,data=json.dumps(body).encode() if body else None)
        try:
            res=urllib.request.urlopen(req,timeout=5)
        except HTTPError as exc:
            res=exc
        with res:
            rows=json.load(res)
            assert res.status==expected,(n,path,res.status,rows.get('code') if isinstance(rows,dict) else None)
            if expected!=200:
                assert rows['code']=='42501'
            return rows
    with Popen([binary],env=env,cwd=d,stdout=DEVNULL,stderr=DEVNULL) as proc:
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError('PostgREST unavailable')
                try:
                    with urllib.request.urlopen(url,timeout=2):
                        break
                except OSError:
                    time.sleep(.1)
            else:
                raise RuntimeError('REST readiness timeout')
            if os.environ.get('PUSH_PY'):
                external_push_315.verify(db,call,team,users)
                return
            for n,count in [(101,15),(301,8),(302,15)]:
                rows=call(n,'rpc/external_location_roster_315',dict(p_team=team))
                assert len({x['athlete_id'] for x in rows})==count
            rpc='rpc/external_location_progress_315'
            payload=dict(p_team=team,p_athlete='81000000-0000-4000-8000-000000000501')
            assert {x['kind'] for x in call(301,rpc,payload)}=={'diary','record'}
            for n in [None,102,1101,1201,1199,1299]:
                call(n,rpc,payload,403 if n else 401)
            for n,count in [(101,15),(301,0),(1101,1),(1201,1),(1199,0),(1299,0)]:
                assert len(call(n,'training_logs?select=id&team_id=eq.'+team))==count
            if os.environ.get('BROWSER_PY'):
                for n in [101,301,1101,1102,1201,1199,1299]:
                    assert len(call(n,'diary_parent_grants?select=athlete_id'))==int(n==1101)
                with serve(d,key), TemporaryDirectory(prefix='browser315-') as home:
                    run([os.environ['BROWSER_PY'],ROOT/'tests/external_team_api_315_browser.py'],
                        env=dict(os.environ,HOME=home),input=json.dumps({n:accounts[n] for n in (301,101,1101,1201)}).encode(),check=True)
                assert db.execute("select count(*) from staff_feedback_040 where body=%s and author=%s",
                                  ('架空の連携試験',users[301]['id'])).fetchone()==(2,)
            db.execute('delete from auth.sessions where id=%s',(users[301]['session'],))
            call(301,rpc,payload,403)
            print('PASS restored GoTrue via PostgREST: roster, progress, diary RLS, session revocation')
        finally:
            proc.terminate()


def main():
    key = secrets.token_hex(32)
    people = [101,102,301,302,1199,1299,*range(1101,1116),*[x for x in range(1201,1216) if x!=1209]]
    accounts = {n:dict(email=f'pilot-{n}@example.invalid',password=secrets.token_urlsafe(24)) for n in people}
    users = {}
    with cluster() as (d,db):
        db.execute('create schema auth')
        with serve(d,key):
            for n,account in accounts.items():
                uid = UUID(request('/signup',account)['user']['id'])
                sid, = db.execute('select id from auth.sessions where user_id=%s',(uid,)).fetchone()
                users[n] = dict(id=str(uid),session=str(sid))
        marker = secrets.token_hex(16)
        Path(d,'isolated').write_text(marker)
        fixture = json.dumps(dict(socket=d, marker=marker, users=users)).encode()
        run(['node',ROOT/'tests/reflection-052/external-team-pilot-archive-315.mjs','--native-fixture'],
            input=fixture,check=True)
        if os.environ.get('BROWSER_PY'):
            # The older pilot archive predates this calendar RPC. Keep its beta definition intact.
            source=(ROOT/'tests/calendar_314_beta_functions.sql').read_text()
            name='public.coach_practice_exclusions_118'
            start=source.index('create or replace function '+name+'(')
            end=source.index(';',source.index('grant execute on function '+name,start))
            db.execute(source[start:end+1])
            # The ranking fixture originally simulated consent only through the owner role.
            # Reproduce the beta owner policy and column grants on this disposable cluster.
            db.execute('''create policy diary_owner_only on public.diary_parent_grants
                for all to authenticated using (owner_id=auth.uid() and public.is_team_member(team_id)
                and exists(select from public.athletes a where a.team_id=diary_parent_grants.team_id
                and a.id=diary_parent_grants.athlete_id and a.user_id=auth.uid() and a.status='active'));
                grant select(team_id,athlete_id,owner_id), insert(team_id,athlete_id,owner_id), delete
                on public.diary_parent_grants to authenticated''')
        before = fingerprint(db)
        roles = db.execute("""select rolname,rolbypassrls from pg_roles
            where rolname not like 'pg_%' and rolname<>'postgres'""").fetchall()
        dump = command('pg_dump','-w','-h',d,'-U','postgres','-Fc','postgres')
    with cluster() as (d,db):
        for name,bypass in roles:
            db.execute(sql.SQL('create role {} nologin '+('bypassrls' if bypass else 'nobypassrls')).format(sql.Identifier(name)))
        command('pg_restore','-w','-h',d,'-U','postgres','-1','-d','postgres',data=dump)
        after = fingerprint(db)
        assert before==after, [k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)]
        print('PASS separate PG17 restore, all synthetic tables:',len(before))
        with serve(d,key):
            for n,account in accounts.items():
                result = request('/token?grant_type=password',account)
                assert result.get('access_token') and result['user']['id']==users[n]['id']
                assert db.execute('select count(*) from auth.identities where user_id=%s',(users[n]['id'],)).fetchone()==(1,)
                sid, = db.execute('select id from auth.sessions where user_id=%s order by created_at desc limit 1',
                                  (users[n]['id'],)).fetchone()
                users[n]['session'] = str(sid)
                if os.environ.get('TEST_POSTGREST'):
                    users[n]['access'] = result['access_token']
        verify_permissions(db,users)
        if os.environ.get('TEST_POSTGREST'):
            verify_rest(db,d,key,users,accounts)
        print('PASS restored GoTrue re-login and identical UUIDs:',len(users))


if __name__=='__main__':
    main()
