"""Independent native PostgreSQL exit vs privacy cancellation; fictional only."""
import os,subprocess,sys,tempfile
from pathlib import Path
import chat_push_native_v1 as P
import ranking_native_cutover_v1 as R
ROOT=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory(prefix='historical-exit-race-') as d:
  p=Path(d);bin_dir=Path(sys.argv[1]);c=R.Cluster(bin_dir,p/'db');P.baseline(c)
  c.execute((ROOT/'tests/recovery_existing_rows.sql').read_text())
  for name in ['former_athlete_exit_preview_v1','former_athlete_exit_rehearsal_v1','former_athlete_team_access_rehearsal_v1','historical_team_records_v1']:
   c.execute((ROOT/'drafts'/f'{name}.sql').read_text())
  server=subprocess.run([str(bin_dir/'pg_ctl'),'-D',str(c.path),'-l',str(p/'server.log'),'-o',"-k '' -h 127.0.0.1 -p 55434",'-w','start'],capture_output=True,text=True)
  if server.returncode:raise RuntimeError((p/'server.log').read_text()[-600:])
  try:subprocess.run(['node',str(ROOT/'tests/historical_exit_concurrency_v1.cjs')],env=dict(os.environ,PG_NODE_CLIENT=sys.argv[2]),check=True)
  finally:subprocess.run([str(bin_dir/'pg_ctl'),'-D',str(c.path),'-m','fast','-w','stop'],stdout=subprocess.DEVNULL)
if __name__=='__main__':main()
