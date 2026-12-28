"""Local native PostgREST JWT/RLS tests. Call only on a fresh synthetic cluster."""
import base64, hashlib, hmac, json, os, secrets, subprocess, time, urllib.request, urllib.error
from pathlib import Path

def verify_rest(cluster, postgrest, rpc_only=False):
    pg_ctl=cluster.pg.parent/'pg_ctl'
    # Random isolated gateway role password and JWT secret, never a real credential.
    pw=secrets.token_hex(24); key=secrets.token_hex(32)
    cluster.execute("create role fixture_gateway login noinherit password '"+pw+"'; grant anon,authenticated to fixture_gateway; create function public.fixture_identity() returns jsonb language sql as $$select jsonb_build_object('current',current_user,'session',session_user,'uid',auth.uid(),'rls',row_security_active('public.training_logs'))$$; revoke all on function public.fixture_identity() from public,anon;grant execute on function public.fixture_identity() to authenticated; create table public.fixture_rls(id integer); insert into public.fixture_rls values(1); alter table public.fixture_rls enable row level security; alter table public.fixture_rls force row level security; revoke all on public.fixture_rls from anon,authenticated; grant select on public.fixture_rls to authenticated;")
    # Use normal PostgreSQL session rather than --single (standalone bypasses RLS).
    (cluster.path/'pg_hba.conf').write_text("host all fixture_gateway 127.0.0.1/32 scram-sha-256\n")
    pg_port,api_port=55439,55440
    start=[str(pg_ctl),'-D',str(cluster.path),'-o',
           f"-h 127.0.0.1 -k '' -p {pg_port} -c shared_buffers=16MB -c max_connections=10 -c shared_memory_type=mmap -c dynamic_shared_memory_type=mmap",
           '-l',str(cluster.path/'local-pg.log'),'-w','start']
    subprocess.run(start,check=True,stdout=subprocess.DEVNULL,env=cluster.env)
    log=open(cluster.path/'local-rest.log','w')
    env={k:v for k,v in os.environ.items() if not k.startswith(('PG','PGRST_'))}
    env.update(PGRST_DB_URI=f'postgres://fixture_gateway:{pw}@127.0.0.1:{pg_port}/postgres',
               PGRST_DB_SCHEMAS='public',PGRST_DB_ANON_ROLE='anon',
               PGRST_SERVER_HOST='127.0.0.1',PGRST_SERVER_PORT=str(api_port),PGRST_JWT_SECRET=key)
    api=subprocess.Popen([str(postgrest)],env=env,stdout=log,stderr=log)
    t='00000000-0000-0000-0000-000000000001'; other='00000000-0000-0000-0000-000000000002'
    athletes={n:'20000000-0000-0000-0000-'+f'{n:012}' for n in (1,4,6)}
    actors={n:'10000000-0000-0000-0000-'+f'{n:012}' for n in (1,2,3,4,5,6)}
    def b64(x):return base64.urlsafe_b64encode(x).rstrip(b'=').decode()
    def token(n):
        head=b64(b'{"alg":"HS256","typ":"JWT"}')
        body=b64(json.dumps(dict(role='authenticated',sub=actors[n],exp=int(time.time())+3600),separators=(',',':')).encode())
        return f'{head}.{body}.'+b64(hmac.new(key.encode(),f'{head}.{body}'.encode(),hashlib.sha256).digest())
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(path,actor=None,args=None,expected=200,forged=False):
        headers={'Accept':'application/json'}
        if actor:headers['Authorization']='Bearer '+(token(actor) if not forged else token(actor).rsplit('.',1)[0]+'.invalid')
        payload=None
        if args is not None:
            payload=json.dumps(args).encode();headers['Content-Type']='application/json'
        req=urllib.request.Request(f'http://127.0.0.1:{api_port}'+path,data=payload,headers=headers)
        try:
            with opener.open(req,timeout=8) as r:status=r.status;raw=r.read()
        except urllib.error.HTTPError as e:status=e.code;raw=e.read()
        value=json.loads(raw) if raw else None
        assert status in ((expected,) if isinstance(expected,int) else expected),(path,actor,status,value)
        return value
    def rpc(n,name,args,expected=200):return request('/rpc/'+name,n,args,expected)
    def rows(n,expected=200):return rpc(n,'ranking_read_rows_v1',dict(t=t,k='distance',d1='2026-12-01',d2='2026-12-31'),expected)
    try:
        for _ in range(50):
            if api.poll() is not None:raise RuntimeError('PostgREST startup failed: '+(cluster.path/'local-rest.log').read_text()[-1000:])
            try:rpc(1,'ranking_read_settings_v1',dict(t=t));break
            except (urllib.error.URLError,AssertionError):time.sleep(.2)
        else:raise RuntimeError('PostgREST not ready')
        identity=rpc(2,'fixture_identity',{}); enforced=identity['rls'] and request('/fixture_rls?select=id',2)==[]
        if not enforced:
            print('FAIL-closed: local engine returned an RLS-protected fixture row; local RLS proof unavailable',flush=True)
            assert rpc_only, 'Local native RLS sentinel failed'
        else: print('Native RLS sentinel passed',flush=True)
        assert not any(x['enabled'] for x in rpc(1,'ranking_read_settings_v1',dict(t=t)))
        diary='/training_logs?select=id,athlete_id,distance_km&team_id=eq.'+t
        if enforced:
            assert len(request(diary,1))==3
            assert len(request(diary,2))==1
            assert request(diary,3)==[]
            assert request(diary,5)==[]
        request('/rpc/ranking_set_visibility_v1',1,dict(t=t,k='distance',v=True),expected=401,forged=True)
        for n in (2,3,5,None):rpc(n,'ranking_set_visibility_v1',dict(t=t,k='distance',v=True),expected=(401,403))
        assert rpc(1,'ranking_set_visibility_v1',dict(t=t,k='distance',v=True)) is True
        for n,a in ((2,1),(4,4),(6,6)):
            assert rpc(n,'ranking_own_consent_v1',dict(t=t,a=athletes[a],k='distance',v=True)) is True
        assert rows(4)==[]
        assert rpc(3,'ranking_own_consent_v1',dict(t=t,a=athletes[1],k='distance',v=True)) is True
        result=rows(4);assert len(result)==3 and [x['position'] for x in result]==[1,1,3],result
        if enforced:assert request(diary,3)==[] # Ranking consent did not grant raw diary access.
        for n in (3,5,None):rows(n,expected=(401,403))
        rpc(2,'ranking_read_settings_v1',dict(t=other),expected=403)
        request('/team_ranking_consent_v1?select=*',2,expected=(401,403))
        rpc(2,'shared_distance_ranking',dict(p_team=t,p_from='2026-12-01',p_to='2026-12-31',p_school='all',p_category='all',p_location=None),expected=(401,403,404))
        assert rpc(1,'ranking_set_visibility_v1',dict(t=t,k='distance',v=False)) is False
        rows(4,expected=403)
        if enforced:assert request(diary,3)==[]
        # Verify JWT-backed native RLS, not single-user RLS bypass: the
        # same full ranking is still reachable by coach only via old metric RPC.
        metric='30000000-0000-0000-0000-000000000001'
        out=rpc(1,'preview_training_metric_ranking',dict(p_team_id=t,p_metric_id=metric,
            p_athlete_ids=list(athletes.values()),p_from='2026-12-01',p_to='2027-01-01'))
        assert len(out)==3,out
        print('PASS native TCP + PostgREST signed JWT and RPC checks; raw diary RLS proof: '+('PASS' if enforced else 'NOT VERIFIED'),flush=True)
    finally:
        api.terminate()
        try:api.wait(timeout=5)
        except subprocess.TimeoutExpired:api.kill();api.wait()
        log.close()
        subprocess.run([str(pg_ctl),'-D',str(cluster.path),'-m','fast','-w','stop'],env=cluster.env,check=True,stdout=subprocess.DEVNULL)
