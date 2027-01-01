"""Run existing fictional Auth fixtures against pinned local review artifacts only."""
from pathlib import Path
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


def run(label, args, marker):
    try:
        r = subprocess.run([python, *args], cwd=ROOT, env=env, capture_output=True,
                           text=True, timeout=2700, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        print('HOLD',label,'TIMEOUT',flush=True)
        return False
    if label=='BETA_AUTH':
        for line in r.stdout.splitlines():
            if re.fullmatch(r'ENGINE_RESULT (chromium|webkit) (PASS|HOLD [a-zA-Z0-9_.: ]{1,128})',line):
                print(line,flush=True)
    if r.returncode == 0 and marker in r.stdout:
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
        ok=run('BETA_AUTH',['scripts/check_beta_auth_release_v1.py',out/'beta','--chromium',chrome],
               'PASS AUTH RELEASE GATE')
        if pending:
            if DIGEST['production']!='4c2f46d2adc0d24f211d5872dae29b8bb7a49b559e6ad7914cfabb45c74a8d85':
                raise SystemExit('HOLD LEGACY_CANDIDATE_CHANGED')
            print('PRIOR_PASS LEGACY_RECOVERY_chromium',flush=True)
        for engine in (['webkit'] if pending else ['chromium','webkit']):
            ok=run('LEGACY_RECOVERY_'+engine,['tests/beta179_recovery_race_browser.py',
                   out/'production',engine,'--legacy-315'],'PASS') and ok
        for origin in DIGEST:
            if digest({p.name:p.read_bytes() for p in (out/origin).iterdir()}) != DIGEST[origin]:
                raise SystemExit('HOLD DIST_CHANGED')
        if not ok:
            raise SystemExit(1)


if __name__=='__main__':
    main()
