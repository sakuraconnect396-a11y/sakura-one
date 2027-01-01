"""Only outstanding tests for the pinned Pages candidate. No live requests."""
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from browser_owner_315 import env, qa, python
from check_beta_auth_release_v1 import TESTS, safe_failure
from stage_dual_origins_315 import digest

PIN='4c2f46d2adc0d24f211d5872dae29b8bb7a49b559e6ad7914cfabb45c74a8d85'
PENDING=tuple(t for t in TESTS if t!='beta179_recovery_race_browser.py')
DIST=qa/'315/dual-review-315/production'


def require_candidate():
    items=list(DIST.iterdir())
    if (DIST.is_symlink() or any(p.is_symlink() or not p.is_file() for p in items)
            or digest({p.name:p.read_bytes() for p in items})!=PIN):
        raise SystemExit('HOLD DIST_CHANGED')


def check(engine):
    results={}
    for name in PENDING:
        args=[python,'-B',ROOT/'tests'/name,DIST]
        if name=='recovery_otp_ui_candidate_browser.py':
            args.append('--require-eight')
        try:
            r=subprocess.run(args, env=dict(env,SAKURA_TEST_ENGINE=engine,SAKURA_FIXTURE_315='legacy'),
                             cwd=ROOT,capture_output=True,text=True,timeout=240,stdin=subprocess.DEVNULL)
            success=(r.returncode==0 and 'PASS' in r.stdout and 'BASELINE' not in r.stdout.upper()
                     and (args[-1]!='--require-eight' or
                          'PASS eight digits including leading zeroes, seven rejected' in r.stdout))
            state='PASS' if success else safe_failure(r.stderr)
        except subprocess.TimeoutExpired:
            state='TIMEOUT'
        results[name]=state
        print(engine,name,state,flush=True)
        if state in ('IPC_DENIED','LAUNCH','DYNAMIC_LINK','HOST_LIBRARIES','PYTHON_IMPORT'):
            break
    return results


def main():
    os.umask(0o077)
    if os.geteuid()==0 or not python.is_file() or len(PENDING)!=9:
        raise SystemExit('HOLD OWNER_RUNTIME')
    require_candidate()
    with ThreadPoolExecutor(max_workers=2) as pool:
        engines=('chromium','webkit')
        report=dict(zip(engines,pool.map(check,engines)))
    require_candidate()
    ok=all(len(rows)==len(PENDING) and set(rows.values())=={'PASS'} for rows in report.values())
    with tempfile.NamedTemporaryFile(mode='w',dir=qa/'315',prefix='legacy-pending-315-',
                                     suffix='.json',delete=False) as f:
        json.dump(dict(artifact=PIN,results=report,passed=ok),f)
        f.flush()
        os.fsync(f.fileno())
    print('LEGACY_PENDING_315','PASS' if ok else 'HOLD')
    return 0 if ok else 1


if __name__=='__main__':
    sys.exit(main())
