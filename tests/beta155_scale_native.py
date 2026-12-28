"""PG17.12 isolated synthetic benchmark; never connects to Supabase.
Usage: python tests/beta155_scale_native.py /path/to/PG17/bin [report.json]
Needs local TCP loopback. All IDs/content are generated fixtures.
"""
import hashlib,json,os,statistics,subprocess,sys,tempfile
from pathlib import Path
import ranking_native_cutover_v1 as R
import chat_push_native_v1 as P
ROOT=Path(__file__).resolve().parents[1]
FINGERPRINT='371:30da79c1292ff48991ebb5f1d2350668'
PORT='55438'
def uid(s):return hashlib.md5(s.encode()).hexdigest() # deterministic fictional identifier
def team(t):return uid(f'scale-team-{t}')
def athlete(t,i):return uid(f'scale-roster-{t}-{i}')
def actor(kind,t=1,i=1):return uid('scale-outsider' if kind=='outsider' else f'scale-coach-{t}' if kind=='coach' else f'scale-{kind}-{t}-{i}')
def literal(s):return "'"+s+"'"
def roster(t,offset=None):
 q=f"select id,team_id,user_id,name,grade,event,status,competition_category from public.athletes where team_id='{team(t)}'::uuid order by name,id"
 return q+f" limit 200 offset {offset}" if offset is not None else q
def diary(t,i,offset=None,monthly=False):
 q=f"select id,athlete_id,log_date,detail,session_kind,times,distance_km,duration_minutes from public.training_logs where team_id='{team(t)}'::uuid and athlete_id='{athlete(t,i)}'::uuid"
 if monthly:q+=" and log_date between date '2026-12-01' and date '2026-12-31'"
 q+=" order by log_date"+(" desc" if not monthly else "")+",id"+(" desc" if not monthly else "")
 return q+f" limit 200 offset {offset}" if offset is not None else q
def prepare(bin_dir,root):
 R.SQL=(ROOT/'scripts/reviewed_exit_release_catalog_v1.sql').read_text().strip().removesuffix(';')
 c=R.Cluster(bin_dir,root/'db')
 c.prime_normal_oids(PORT)
 P.baseline(c)
 for f in ('tests/fixtures/historical_beta_legacy_rpc_v1.sql','drafts/protect_historical_competition_rankings.sql','drafts/historical_team_records_v1.sql','drafts/historical_default_open_v1.sql','drafts/former_athlete_read_live_v1.sql'):
  c.execute((ROOT/f).read_text())
 c.execute('grant execute on function public.accept_invite(uuid),public.create_invite(uuid,uuid,text),public.revoke_invite(uuid) to service_role;')
 c.execute((ROOT/'drafts/reviewed_exit_live_v1.sql').read_text())
 digest=c.digest(root/'catalog.digest').replace('\t',':');assert digest==FINGERPRINT,digest
 return c
def run_benchmark(bin_dir,root,seed=True):
 env={k:v for k,v in os.environ.items() if not k.startswith('PG')};passfile=root/'empty-pgpass';passfile.touch(mode=0o600);env.update(PGPASSFILE=str(passfile),PSQLRC='/dev/null',PGSERVICEFILE='/dev/null')
 def cmd(name,args,**kw):return subprocess.run([str(bin_dir/name),*args],env=env,text=True,check=True,**kw)
 def query(sql,allow_denied=False):
  result=subprocess.run([str(bin_dir/'psql'),'-XAtq','-h','127.0.0.1','-p',PORT,'-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1','-F','|','-f','-'],input=sql+';\n',env=env,capture_output=True,text=True,timeout=90)
  if allow_denied:return result
  if result.returncode:raise RuntimeError(result.stderr[-1000:])
  return result.stdout.strip()
 def as_user(uid,sql):return f"set jit=off; set statement_timeout='60s'; set role authenticated; set request.jwt.claim.sub='{uid}'; {sql}"
 def rows(uid,q):
  s=query(as_user(uid,q));return (0 if not s else len(s.splitlines()),hashlib.sha256(s.encode()).hexdigest())
 def plans(uid,q,runs=5):
  results=[]
  for _ in range(runs):
   v=json.loads(query(as_user(uid,'explain (analyze,buffers,format json) '+q)))[0]
   results.append(v)
  def scan(p):
   res=[{k:p.get(k) for k in ['Node Type','Index Name','Relation Name','Actual Rows','Shared Hit Blocks','Shared Read Blocks'] if k in p}]
   for sub in p.get('Plans',[]):res+=scan(sub)
   return res
  return {'median_ms':round(statistics.median(x['Execution Time'] for x in results),3),
          'samples_ms':[x['Execution Time'] for x in results],
          'plan':scan(results[-1]['Plan']),
          'planning_ms':results[-1]['Planning Time']}
 cases={
  'coach_roster_all':(actor('coach'),roster(1),1003),
  'coach_roster_other':(actor('coach'),roster(2),0),
  'other_coach_roster':(actor('coach',2),roster(1),0),
  'athlete_roster':(actor('athlete'),roster(1),1),
  'parent_roster':(actor('parent'),roster(1),1),
  'outsider_roster':(actor('outsider'),roster(1),0),
  'coach_diary_shared':(actor('coach'),diary(1,1),480),
  'coach_diary_other':(actor('coach'),diary(2,1),0),
  'other_coach_diary':(actor('coach',2),diary(1,1),0),
  'athlete_own_diary':(actor('athlete'),diary(1,1),480),
  'athlete_other_diary':(actor('athlete'),diary(1,2),0),
  'parent_shared_diary':(actor('parent'),diary(1,1),480),
  'parent_unshared_diary':(actor('parent',1,2),diary(1,2),0),
  'parent_other_diary':(actor('parent'),diary(1,2),0),
  'outsider_diary':(actor('outsider'),diary(1,1),0),
 }
 for o in range(0,1001,200):cases[f'roster_page_{o}']=(actor('coach'),roster(1,o),min(200,1003-o))
 for o in (0,200,400):cases[f'diary_page_{o}']=(actor('coach'),diary(1,1,o),min(200,480-o))
 def verify():
  out={}
  for k,(u,q,n) in cases.items():
   got=rows(u,q);assert got[0]==n,(k,got,n);out[k]=got
  for q in (roster(1),diary(1,1)):
   x=query('set role anon; '+q,True);assert x.returncode and 'permission denied' in x.stderr,x.stderr
  # Read permissions must disappear on grant or membership revocation; rollback fixtures.
  sql=f"begin; delete from public.diary_parent_grants where team_id='{team(1)}' and athlete_id='{athlete(1,1)}'; "+as_user(actor('parent'),diary(1,1))+'; rollback;'
  assert query(sql)=='','revoked share leaked'
  sql=f"begin; delete from public.team_members where team_id='{team(1)}' and user_id='{actor('coach')}'; "+as_user(actor('coach'),roster(1))+'; rollback;'
  assert query(sql)=='','revoked membership leaked'
  return out
 def measure():
  result={f'coach_roster_page_{o}':plans(actor('coach'),roster(1,o)) for o in (0,200,400,600,800,1000)}
  result.update({'coach_diary_first200':plans(actor('coach'),diary(1,1,0)),
     'coach_diary_month':plans(actor('coach'),diary(1,1,monthly=True)),
     'parent_diary_first200':plans(actor('parent'),diary(1,1,0)),
     'athlete_diary_first200':plans(actor('athlete'),diary(1,1,0))})
  return result
 cmd('pg_ctl',['-D',str(root/'db'),'-l',str(root/'server.log'),'-o',f"-h 127.0.0.1 -k '' -p {PORT}",'-w','start'],stdout=subprocess.DEVNULL)
 try:
  if seed:
   cmd('psql',['-X','-h','127.0.0.1','-p',PORT,'-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1','-f',str(ROOT/'tests/beta155_scale_seed.sql')],stdout=subprocess.DEVNULL,timeout=90)
   query('analyze')
  sizes=json.loads(query("select jsonb_build_object('teams',(select count(*) from public.teams),'athletes',(select count(*) from public.athletes),'logs',(select count(*) from public.training_logs))"))
  assert sizes=={'teams':6,'athletes':6018,'logs':362160},sizes
  assert query(as_user(actor('coach'),"select row_security_active('public.athletes') and row_security_active('public.training_logs') and row_security_active('public.parent_links') and row_security_active('public.team_members')"))=='t','fixture RLS is not active'
  before_results=verify();before=measure();print('Baseline',json.dumps({k:v['median_ms'] for k,v in before.items()}),flush=True)
  query('create index bench_roster_team_name_id on public.athletes(team_id,name,id); analyze public.athletes')
  assert before_results==verify()
  roster_only=measure();print('Roster index only',json.dumps({k:v['median_ms'] for k,v in roster_only.items()}),flush=True)
  query('create index bench_diary_team_athlete_date_id on public.training_logs(team_id,athlete_id,log_date,id); analyze public.training_logs')
  after_results=verify();assert before_results==after_results
  after=measure();print('Both indexes',json.dumps({k:v['median_ms'] for k,v in after.items()}),flush=True)
  result={'fingerprint':FINGERPRINT,'sizes':sizes,'role_cases':len(cases),'extra_cases':'anonymous denial, parent grant revocation, coach membership revocation; pre and post','before':before,'roster_only':roster_only,'both_indexes':after,
      'index_bytes':json.loads(query("select jsonb_build_object('roster',pg_relation_size('public.bench_roster_team_name_id'),'diary',pg_relation_size('public.bench_diary_team_athlete_date_id'))"))}
  print('PASS exact results/role boundaries/denials; candidate indexes local only',flush=True)
  return result
 finally:
  cmd('pg_ctl',['-D',str(root/'db'),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL)
if __name__=='__main__':
 bin_dir=Path(sys.argv[1]).resolve()
 with tempfile.TemporaryDirectory(prefix='sakura-beta155-scale-') as d:
  root=Path(d);prepare(bin_dir,root);out=run_benchmark(bin_dir,root)
 if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
