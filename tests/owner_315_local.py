"""Owner-only local checks. Disposable PG, fake SMTP capture and browser routes."""
import os
import sys
import json
import subprocess
import socketserver
import threading
import queue
import secrets
import time
from pathlib import Path
from urllib.parse import urlsplit, urlencode, parse_qs
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from guard_315_mail import validate
from stage_315_devices import prepare, ROOT as QA
from native_315 import fixture, run, PG, TABLES

TOOLS=QA.parent/'314'
SENDER='sender@fixture.invalid'
TO='recipient@fixture.invalid'


class Capture(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(10)
        self.wfile.write(b'220 localhost fixture\r\n')
        ready=False
        while line:=self.rfile.readline(8192):
            cmd=line.strip().upper()
            reply=b'250 OK'
            if cmd==b'QUIT':
                self.wfile.write(b'221 Bye\r\n')
                return
            if cmd.startswith((b'EHLO ',b'HELO ',b'MAIL FROM:')):
                ready=False
            elif cmd==('RCPT TO:<'+TO+'>').upper().encode():
                ready=True
            elif cmd==b'DATA' and ready:
                self.wfile.write(b'354 End with dot\r\n')
                data=bytearray()
                while len(data)<100000:
                    row=self.rfile.readline(8192)
                    if row==b'.\r\n':
                        break
                    if not row:
                        return
                    data.extend(row[1:] if row.startswith(b'..') else row)
                else:
                    return
                self.server.inbox.put(bytes(data))
                ready=False
            else:
                reply=b'550 disabled'
            self.wfile.write(reply+b'\r\n')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def exercise(smtp,source,URL):
    from email.parser import BytesParser
    from email import policy
    from guard_315_mail import Links
    origin='https://'+source+'.sakura-315.test'
    site=origin+('/' if source=='beta' else '/sakura-one/')
    client=build_opener(ProxyHandler({}),NoRedirect())
    def post(path,body):
        req=Request(URL+path,json.dumps(body).encode(),{'Content-Type':'application/json'})
        with client.open(req,timeout=10) as r:
            return json.load(r)
    for _ in range(100):
        try:
            with client.open(URL+'/health',timeout=1) as r:
                assert json.load(r)['version']=='v2.177.0'
            break
        except OSError:
            time.sleep(.1)
    else:
        raise RuntimeError('health')
    user=dict(email=TO,password=secrets.token_hex(24))
    for kind,path in [('signup','signup'),('recovery','recover')]:
        result=post('/'+path+'?'+urlencode(dict(redirect_to=site)),user if kind=='signup' else dict(email=TO))
        raw=smtp.inbox.get(timeout=10)
        validate(raw,source,kind,TO,SENDER)
        links=Links()
        links.feed(BytesParser(policy=policy.default).parsebytes(raw).get_content())
        try:
            client.open(URL+'/verify?'+urlsplit(links.targets[0]).query,timeout=10)
        except HTTPError as e:
            redirect=e.headers['Location']
            assert e.code in (302,303) and redirect.startswith(site+'#')
            fragment=parse_qs(urlsplit(redirect).fragment)
            assert 'error' not in fragment and len(fragment['access_token'])==1
        else:
            raise RuntimeError('no redirect')
        if kind=='signup':
            original_id=result['id']
            assert post('/token?grant_type=password',user)['user']['id']==original_id
            time.sleep(1.2)
        else:
            replacement=secrets.token_hex(24)
            update=Request(URL+'/user',json.dumps(dict(password=replacement)).encode(),
                {'Content-Type':'application/json','Authorization':'Bearer '+fragment['access_token'][0]},method='PUT')
            with client.open(update,timeout=10) as response:
                uid=json.load(response)['id']
            try:
                post('/token?grant_type=password',user)
            except HTTPError as err:
                assert err.code in (400,401,403)
            else:
                raise RuntimeError('old login accepted')
            user['password']=replacement
            assert post('/token?grant_type=password',user)['user']['id']==uid==original_id
    assert smtp.inbox.empty()


def mail(d,source):
    from external_team_restore_315 import AUTH,URL
    origin='https://'+source+'.sakura-315.test'
    site=origin+('/' if source=='beta' else '/sakura-one/')
    with socketserver.TCPServer(('127.0.0.1',0),Capture) as smtp:
        smtp.inbox=queue.Queue()
        threading.Thread(target=smtp.serve_forever,daemon=True).start()
        env=dict(API_EXTERNAL_URL=origin+'/gateway/auth/v1',GOTRUE_SITE_URL=site,
            GOTRUE_MAILER_URLPATHS_CONFIRMATION='/gateway/auth/v1/verify',
            GOTRUE_MAILER_URLPATHS_RECOVERY='/gateway/auth/v1/verify',
            GOTRUE_URI_ALLOW_LIST=site,GOTRUE_API_HOST='127.0.0.1',GOTRUE_API_PORT='9999',
            GOTRUE_DB_DRIVER='postgres',GOTRUE_DB_NAMESPACE='auth',
            GOTRUE_DB_DATABASE_URL=f'postgres://postgres@localhost/postgres?host={d}&sslmode=disable&search_path=auth',
            GOTRUE_JWT_SECRET=secrets.token_hex(32),GOTRUE_JWT_AUD='authenticated',
            GOTRUE_JWT_DEFAULT_GROUP_NAME='authenticated',GOTRUE_EXTERNAL_EMAIL_ENABLED='true',
            GOTRUE_MAILER_AUTOCONFIRM='false',GOTRUE_SMTP_HOST='127.0.0.1',
            GOTRUE_SMTP_PORT=str(smtp.server_address[1]),GOTRUE_SMTP_ADMIN_EMAIL=SENDER,
            GOTRUE_SMTP_MAX_FREQUENCY='1s',GOTRUE_RATE_LIMIT_EMAIL_SENT='10')
        with subprocess.Popen([AUTH],cwd=d,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
            try:
                exercise(smtp,source,URL)
            finally:
                proc.terminate()
                smtp.shutdown()


def local(task):
    from external_team_restore_315 import cluster
    source='production' if task=='auth-production' else 'beta'
    if task=='dump-beta':
        with cluster() as (d,db):
            ddl,rows=fixture(source)
            db.execute(ddl+rows)
            args=['-h',d,'-U','postgres','-p','5432']
            run(PG/'pg_dump',*args,'-Fc','-f',d+'/test.dump','postgres')
            run(PG/'createdb',*args,'restored')
            run(PG/'pg_restore',*args,'-e','-d','restored',d+'/test.dump')
            for t in TABLES:
                def exported(database):
                    return run(PG/'psql',*args,'-XAt','-v','ON_ERROR_STOP=1','-d',database,'-c','select row_to_json(x) from '+t+' x order by row_to_json(x)::text')
                assert exported('postgres')==exported('restored')
        print(source,'PG17_DUMP PASS',flush=True)
    else:
        with cluster() as (d,db):
            db.execute('create schema auth; create extension if not exists pgcrypto')
            mail(d,source)
        print(source,'LOCAL_AUTH_CAPTURE PASS',flush=True)


def browser(engine):
    from playwright.sync_api import sync_playwright
    from fixture_browser_315 import launch_options
    with sync_playwright() as pw:
        b=getattr(pw,engine).launch(**launch_options(pw,engine))
        for source in ('beta',):
            src=QA/'dual-review-315'/source
            qa,files=prepare(source,{str(p.relative_to(src)):p.read_bytes() for p in src.rglob('*') if p.is_file()})
            path='/' if source=='beta' else '/sakura-one/'
            ctx=b.new_context(service_workers='block',viewport={'width':390,'height':844})
            errors=[]
            def route(r):
                url=urlsplit(r.request.url)
                if url.scheme!='https' or url.netloc!=qa[8:] or not url.path.startswith(path):
                    errors.append('origin')
                    return r.abort()
                name=url.path[len(path):] or 'index.html'
                if name not in files:
                    return r.fulfill(status=404)
                import mimetypes
                r.fulfill(body=files[name],content_type=mimetypes.guess_type(name)[0] or 'application/octet-stream')
            ctx.route('**/*',route)
            page=ctx.new_page()
            page.on('pageerror',lambda e:errors.append('script'))
            page.set_default_timeout(7000)
            page.goto(qa+path)
            page.locator('#email20').wait_for()
            page.locator('#recovery84 summary').click()
            if not page.locator('#recoveryOtpForm230').is_visible():
                page.locator('#recoveryOtpToggle230').click()
            page.locator('#otpCode230').wait_for()
            assert not errors
            ctx.close()
            print(source,engine,'QA_FORM PASS',flush=True)
        b.close()


def main():
    from browser_owner_315 import env,python
    import signal
    if os.geteuid()==0:
        raise RuntimeError('normal WSL user required')
    os.chdir(ROOT)
    tasks=[(task,['unshare','-Urn','sh','-ec',
        'ip link set lo up && exec unshare -U --map-user=1000 --map-group=1000 python3 -B tests/owner_315_local.py --child '+task],
        {'PATH':str(PG)+':/usr/bin:/bin:/usr/sbin','HOME':'/nonexistent','TEST_GOTRUE':str(TOOLS/'gotrue')}) for task in ('dump-beta','auth-production','auth-beta')]
    for engine in ('chromium','webkit'):
        tasks.append((engine,[python,'-B',__file__,'--child',engine],env))
    failures=[]
    requested=sys.argv[1:]
    if not requested or set(requested)-{t[0] for t in tasks}:
        raise SystemExit('Specify pending checks: dump-beta auth-production auth-beta chromium webkit')
    for name,cmd,settings in tasks:
        if name not in requested:
            continue
        try:
            with subprocess.Popen(cmd,env=settings,start_new_session=True,stderr=subprocess.DEVNULL) as result:
                try:
                    if result.wait(timeout=150):
                        failures.append(name)
                except subprocess.TimeoutExpired:
                    os.killpg(result.pid,signal.SIGTERM)
                    raise
        except (OSError,subprocess.TimeoutExpired):
            failures.append(name)
    print('QA315_LOCAL', 'HOLD '+' '.join(failures) if failures else 'PASS')
    return int(bool(failures))


def report(task,exc):
    import traceback
    # No messages, request bodies, addresses, links or tracebacks in the report.
    stack=traceback.extract_tb(exc.__traceback__)
    line=next((f.lineno for f in reversed(stack) if f.filename==__file__),0)
    print('HOLD',task,type(exc).__name__,line,exc.code if isinstance(exc,HTTPError) else '-',flush=True)


if __name__=='__main__':
    if not __debug__:
        sys.exit(2)
    if sys.argv[1:2]!=['--child']:
        sys.exit(main())
    task=sys.argv[2]
    try:
        if task in ('dump-beta','auth-production','auth-beta'):
            local(task)
        elif task in ('chromium','webkit'):
            browser(task)
        else:
            sys.exit(2)
    except Exception as exc:
        report(task,exc)
        sys.exit(1)
