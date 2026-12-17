"""Offline fixture only. Requires the diary test's cached PostgreSQL, GoTrue and Python images."""
import json
import secrets
import subprocess
import time
from contextlib import ExitStack

PG = 'postgres:17-alpine'
AUTH = 'supabase/gotrue:v2.177.0'
CLIENT = 'python:3.12-alpine'
URL = 'http://127.0.0.1:9999'


def docker(*args, data=None):
    result = subprocess.run(['docker', *args], input=data, capture_output=True)
    if result.returncode:
        raise RuntimeError('Fixture Docker step failed: ' + args[0])
    return result.stdout


def start(stack, network, *args):
    name = docker('run', '--pull=never', '--rm', '-d', '--log-driver=none',
                  '--network', network, *args).decode().strip()
    stack.callback(docker, 'rm', '-f', name)
    return name


def sql(db, statement):
    return docker('exec', '-i', db, 'psql', '-XqAt', '-v', 'ON_ERROR_STOP=1',
                  '-U', 'postgres', data=statement.encode()).strip()


def cluster(stack):
    db = start(stack, 'none', '--tmpfs', '/var/lib/postgresql/data:rw,nosuid,nodev',
               '-e', 'POSTGRES_HOST_AUTH_METHOD=trust', PG, '-c', 'listen_addresses=127.0.0.1')
    for _ in range(60):
        try:
            docker('exec', db, 'pg_isready', '-h', '127.0.0.1', '-U', 'postgres')
            return db
        except RuntimeError:
            time.sleep(0.5)
    raise RuntimeError('Fixture database unavailable')


def serve(stack, db, signing_key):
    env = dict(API_EXTERNAL_URL=URL, GOTRUE_SITE_URL=URL, GOTRUE_API_HOST='127.0.0.1',
               GOTRUE_API_PORT='9999', GOTRUE_DB_DRIVER='postgres', GOTRUE_DB_NAMESPACE='auth',
               GOTRUE_DB_DATABASE_URL='postgres://postgres@127.0.0.1/postgres?sslmode=disable&search_path=auth',
               GOTRUE_JWT_SECRET=signing_key, GOTRUE_JWT_AUD='authenticated',
               GOTRUE_JWT_DEFAULT_GROUP_NAME='authenticated', GOTRUE_EXTERNAL_EMAIL_ENABLED='true',
               GOTRUE_MAILER_AUTOCONFIRM='true')
    start(stack, 'container:' + db, *[a for k, v in env.items() for a in ('-e', k + '=' + v)], AUTH)


CLIENT_CODE = """
import json, sys, time, urllib.request
base = 'http://127.0.0.1:9999'
for _ in range(60):
    try:
        urllib.request.urlopen(base + '/health', timeout=2).close()
        break
    except OSError:
        time.sleep(.5)
else:
    sys.exit(1)
payload = sys.stdin.buffer.read()
for path in sys.argv[1:]:
    req = urllib.request.Request(base + path, data=payload, headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=5) as response:
        session = json.load(response)
    if not session.get('access_token'):
        sys.exit(1)
    print(session['user']['id'])
"""


def login(db, payload, signup=False):
    paths = ['/signup'] if signup else []
    paths.append('/token?grant_type=password')
    return docker('run', '--pull=never', '--rm', '-i', '--network', 'container:' + db,
                  CLIENT, 'python', '-c', CLIENT_CODE, *paths, data=payload).splitlines()


def check(db, user):
    result = sql(db, """select u.id from auth.users u join auth.identities i on u.id=i.user_id
        join public.fixture_diary d on d.owner_id=u.id where i.provider='email'
        and d.entry='1500m' and nullif(u.encrypted_password,'') is not null;""")
    if not user or result != user:
        raise RuntimeError('Restored identity or diary mismatch')


def main():
    credentials = json.dumps(dict(email='runner@example.invalid', password=secrets.token_urlsafe(24))).encode()
    signing_key = secrets.token_hex(32)
    with ExitStack() as source:
        db = cluster(source)
        sql(db, "create schema auth;")
        serve(source, db, signing_key)
        registered, original = login(db, credentials, signup=True)
        if registered != original:
            raise RuntimeError('Initial identity mismatch')
        sql(db, """create table public.fixture_diary(owner_id uuid references auth.users, entry text);
            insert into public.fixture_diary select id, '1500m' from auth.users;""")
        check(db, original)
        archive = docker('exec', db, 'pg_dump', '-U', 'postgres', '-Fc', 'postgres')
    with ExitStack() as target:
        db = cluster(target)
        docker('exec', '-i', db, 'pg_restore', '-U', 'postgres', '-d', 'postgres',
               '--single-transaction', '--exit-on-error', data=archive)
        check(db, original)
        serve(target, db, signing_key)
        if login(db, credentials) != [original]:
            raise RuntimeError('Login did not preserve the account')
        check(db, original)
    print('PASS isolated GoTrue signup, password login, archive, fresh restore, same ID and diary')


if __name__ == '__main__':
    main()
