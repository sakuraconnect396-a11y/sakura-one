"""Run existing fictional Auth fixtures against pinned local review artifacts only."""
from pathlib import Path
import json
from datetime import datetime, timezone
import os
import re
import sys
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from stage_dual_origins_315 import stage, digest, DIGEST
from check_beta_auth_release_v1 import safe_failure

qa = Path.home()/'.local/share/sakura-one-qa'
tools = qa/'314'
python = tools/'venv/bin/python'
chrome = tools/'browsers/chromium-1260/chrome-linux64/chrome'
env = dict(HOME=str(Path.home()), PATH='/usr/bin:/bin', LANG='C.UTF-8',
           FONTCONFIG_FILE=str(tools/'fonts.conf'), PYTHONDONTWRITEBYTECODE='1',
           LD_LIBRARY_PATH=str(tools/'libs/usr/lib/x86_64-linux-gnu'),
           PLAYWRIGHT_BROWSERS_PATH=str(tools/'browsers'), SAKURA_TEST_CHROMIUM=str(chrome))


def save_result(folder, results, verified):
    # Only fixed labels and booleans. No browser output, URLs or credentials.
    passed = verified and all(results.get(k) is True for k in (
        'BETA_AUTH','LEGACY_RECOVERY_chromium','LEGACY_RECOVERY_webkit'))
    summary = dict(utc=datetime.now(timezone.utc).isoformat(), artifacts=DIGEST,
                   checks=results, unchanged=verified, passed=passed)
    with tempfile.NamedTemporaryFile(mode='w', dir=folder, prefix='browser-315-',
                                     suffix='.json', delete=False) as report:
        json.dump(summary,report,sort_keys=True)
        report.flush()
        os.fsync(report.fileno())
    return passed


def run(label, args, marker, results):
    results[label]=False
    try:
        r = subprocess.run([python, *args], cwd=ROOT, env=env, capture_output=True,
                           text=True, timeout=2700, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        print('HOLD',label,'TIMEOUT',flush=True)
        return False
    if label=='BETA_AUTH':
        for line in r.stdout.splitlines():
            if re.fullmatch(r'ENGINE_RESULT (chromium|webkit) (PASS|HOLD [a-zA-Z0-9_.: ]{1,128})',line):
                _,engine,status,*_=line.split()
                results['BETA_AUTH_'+engine]=status=='PASS'
                print(line,flush=True)
    if r.returncode == 0 and marker in r.stdout:
        results[label]=True
        print('PASS',label,flush=True)
        return True
    print('HOLD',label,safe_failure(r.stderr),flush=True)
    return False


def main():
    if sys.argv[1:] not in ([],['--pending-315']):
        raise SystemExit('HOLD ARGUMENT')
    pending = sys.argv[1:]==['--pending-315']
    os.umask(0o077)
    if os.geteuid()==0 or not python.is_file() or not chrome.is_file():
        raise SystemExit('HOLD OWNER_RUNTIME')
    with tempfile.TemporaryDirectory(dir=qa/'315') as tmp:
        out=Path(tmp)/'review'
        stage(qa/'315/rc-no-push-a52a16df',out)
        print('LOCAL AUTH FIXTURES ONLY',flush=True)
        results={}
        run('BETA_AUTH',['scripts/check_beta_auth_release_v1.py',out/'beta','--chromium',chrome],
               'PASS AUTH RELEASE GATE',results)
        if pending:
            if DIGEST['production']!='4c2f46d2adc0d24f211d5872dae29b8bb7a49b559e6ad7914cfabb45c74a8d85':
                raise SystemExit('HOLD LEGACY_CANDIDATE_CHANGED')
            results['LEGACY_RECOVERY_chromium']=True
            results['chromium_carried_forward']=True
            print('PRIOR_PASS LEGACY_RECOVERY_chromium',flush=True)
        for engine in (['webkit'] if pending else ['chromium','webkit']):
            run('LEGACY_RECOVERY_'+engine,['tests/beta179_recovery_race_browser.py',
                   out/'production',engine,'--legacy-315'],'PASS',results)
        verified=all(digest({p.name:p.read_bytes() for p in (out/o).iterdir()})==DIGEST[o]
                     for o in DIGEST)
        ok=save_result(qa/'315',results,verified)
        print('BROWSER_315', 'PASS' if ok else 'HOLD',flush=True)
        if not ok:
            raise SystemExit(1)


if __name__=='__main__':
    main()
