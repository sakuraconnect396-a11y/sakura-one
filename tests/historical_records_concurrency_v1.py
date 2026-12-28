"""Native local PG17 concurrency test with synthetic identities only."""
import sys,tempfile,subprocess,os
from pathlib import Path
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='historical-concurrency-') as d:
  p=Path(d);pgbin=Path(sys.argv[1]);c=R.Cluster(pgbin,p/'db')
  c.execute((ROOT/'tests/ranking_fixture.sql').read_text())
  c.execute("""alter table teams add column name text default 'Fixture';alter table competition_records add column wind numeric;
create schema private;grant usage on schema private to authenticated;
create table auth.sessions(id uuid primary key,user_id uuid not null,not_after timestamptz);
create function auth.jwt() returns jsonb language sql stable as $$select jsonb_build_object('session_id',nullif(current_setting('request.jwt.claim.session_id',true),''))$$;
create function private.ranking_coach_v1(t uuid) returns boolean language sql security definer set search_path='' as $$select public.is_team_coach(t)$$;
create function private.ranking_active_athlete_v1(t uuid) returns boolean language sql security definer set search_path='' as $$select exists(select 1 from public.athletes x join public.team_members m on x.team_id=m.team_id and x.user_id=m.user_id and m.role='athlete' where x.team_id=t and x.user_id=auth.uid() and x.status='active')$$;""")
  c.execute((ROOT/'drafts/protect_historical_competition_rankings.sql').read_text());c.execute((ROOT/'drafts/historical_team_records_v1.sql').read_text())
  server=subprocess.run([str(pgbin/'pg_ctl'),'-D',str(c.path),'-l',str(p/'server.log'),'-o',"-k '' -h 127.0.0.1 -p 55432",'-w','start'],capture_output=True,text=True)
  if server.returncode:raise RuntimeError('Native loopback unavailable: '+(p/'server.log').read_text()[-600:])
  try:subprocess.run(['node',str(ROOT/'tests/historical_records_concurrency_v1.cjs')],env=dict(os.environ,PG_NODE_CLIENT=sys.argv[2]),check=True)
  finally:subprocess.run([str(pgbin/'pg_ctl'),'-D',str(c.path),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL)
if __name__=='__main__':main()
