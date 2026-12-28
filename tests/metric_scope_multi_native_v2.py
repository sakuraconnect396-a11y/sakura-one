"""Isolated current beta replay, same SQL/JS cases, actual trigger role tests."""
from pathlib import Path
import json,subprocess,tempfile,sys
import beta155_scale_native as B
ROOT=Path(__file__).resolve().parents[1]
bin_dir=Path(sys.argv[1]);port='55446'
with tempfile.TemporaryDirectory(prefix='metric-scope-multi-') as d:
 p=Path(d);c=B.prepare(bin_dir,p)
 # The current live provider fingerprint was read in beta only, no actual rows.
 old_hash='474a09b949bb5e90c2f595330a8ff4a0'
 ctl=[str(bin_dir/'pg_ctl'),'-D',str(c.path)]
 subprocess.run(ctl+['-l',str(p/'server.log'),'-o',f"-k '' -h 127.0.0.1 -p {port}",'-w','start'],env=c.env,check=True,stdout=subprocess.DEVNULL)
 try:
  def sql(s,error=None):
   r=subprocess.run([str(bin_dir/'psql'),'-XAtq','-h','127.0.0.1','-p',port,'-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1','-f','-'],input=s,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=c.env,text=True,timeout=90)
   if error:assert r.returncode and error in r.stderr,(r.returncode,r.stderr,error)
   elif r.returncode:raise AssertionError(r.stderr)
   return r.stdout.strip()
  def fingerprint():
   return sql("select md5(pg_get_functiondef(p.oid)),p.prosecdef,pg_get_userbyid(p.proowner),has_function_privilege('anon',p.oid,'execute'),has_function_privilege('authenticated',p.oid,'execute'),has_function_privilege('service_role',p.oid,'execute') from pg_proc p where oid='public.validate_training_metric_event_scope()'::regprocedure;")
  before=fingerprint();assert before==old_hash+'|f|postgres|f|f|t',before
  sql((ROOT/'drafts/metric_scope_multi_candidate_v2.sql').read_text());after=fingerprint()
  assert after.split('|')[1:]==before.split('|')[1:] and after!=before,(before,after)
  rows=json.loads((ROOT/'tests/metric_scope_multi_v2_cases.json').read_text())
  data=json.dumps(rows,ensure_ascii=False).replace("'","''")
  result=sql("select jsonb_agg(public.training_metric_scope_matches_v2(x->>0,case when x->1='null'::jsonb then null else array(select jsonb_array_elements_text(x->1)) end) order by n) from jsonb_array_elements('"+data+"'::jsonb) with ordinality as a(x,n);")
  assert json.loads(result)==[r[2] for r in rows],list(zip(rows,json.loads(result)))
  print('PASS shared SQL/JS matrix',len(rows),'trigger metadata',before,after,flush=True)
  test=(ROOT/'tests/metric_scope_multi_native_v2.sql').read_text()
  print(sql(test),flush=True)
 finally:subprocess.run(ctl+['-m','fast','-w','stop'],env=c.env,check=True,stdout=subprocess.DEVNULL)
