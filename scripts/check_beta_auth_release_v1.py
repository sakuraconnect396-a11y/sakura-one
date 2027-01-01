"""Fail-closed pre-publish gate for the exact built SAKURA ONE Beta dist.

All Auth/browser traffic is intercepted by existing fictional fixtures. No live
Supabase calls, real credentials, SMTP delivery, Site save or deployment.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="https://sakura-one-beta.sproutingchicory65.chatgpt.site"
TESTS=(
    "beta179_recovery_race_browser.py",
    "beta196_invite_url_browser.py",
    "beta213_invite_signup_race_browser.py",
    "beta214_invite_existing_readback_browser.py",
    "beta217_recovery_form_superseded_browser.py",
    "beta227_registration_guide_browser.py",
    "beta228_login_recovery_browser.py",
    "beta229_recovery_rate_limit_browser.py",
    "beta231_auth_browser.py",
    "recovery_otp_ui_candidate_browser.py",
)
# These historical-fixture assertions prevent silent baseline/skip branches.
MARKERS=('id="inviteURL196Style"','inviteIntent213','id="joinReset214"',
         'generationKey217','id="registrationGuide227"','id="loginRecovery228Style"',
         'acceptedKey229','id="confirmAgain231"','id="recoveryOtpCandidate230"')
class InputParser(HTMLParser):
    def __init__(self):
        super().__init__();self.otp=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="input" and d.get("id")=="otpCode230":self.otp.append(d)

def preflight(dist):
    html=(dist/"index.html").read_text()
    if ORIGIN not in html or "Beta site origin mismatch" not in html:
        raise ValueError("Correct Beta origin guard missing")
    if any(mark not in html for mark in MARKERS):
        raise ValueError("Mandatory existing auth/invite protection missing: "+", ".join(m for m in MARKERS if m not in html))
    parser=InputParser();parser.feed(html)
    if len(parser.otp)!=1:raise ValueError("Exactly one recovery OTP field required")
    otp=parser.otp[0]
    if otp.get("maxlength")!="8" or otp.get("type")!="text" or otp.get("inputmode")!="numeric" or otp.get("autocomplete")!="one-time-code" or "required" not in otp:
        raise ValueError("OTP field must support eight characters and preserve leading zero (6/8 digit recovery)")
    pattern=otp.get("pattern","")
    if not pattern or not all(re.fullmatch(pattern,v) for v in ("012345","00123456")) or any(re.fullmatch(pattern,v) for v in ("12345","0123456","012345678","12345a","1234567x","")):
        raise ValueError("OTP pattern must permit six and eight full digits only")
    # No persistent credentials or SMS/SMTP test actions are introduced here.
    return hashlib.sha256((dist/"index.html").read_bytes()).hexdigest()

def artifact_digest(dist):
    h=hashlib.sha256()
    for p in sorted(dist.rglob("*")):
        if p.is_symlink():raise ValueError("No symlink in candidate artifact")
        if p.is_file():
            h.update(p.relative_to(dist).as_posix().encode()+b"\0")
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()

def safe_failure(log):
    for marker,code in (
        ('Host system is missing dependencies','HOST_LIBRARIES'),
        ('Operation not permitted','IPC_DENIED'),
        ('error while loading shared libraries','DYNAMIC_LINK'),
        ('Permission denied','PERMISSION'),
        ('BrowserType.launch','LAUNCH'),
        ('TimeoutError','TIMEOUT'),
        ('AssertionError','ASSERTION'),
        ('ModuleNotFoundError','PYTHON_IMPORT'),
    ):
        if marker in log:
            return code
    return 'TEST_FAILED'


def run_engine(dist,engine,env):
    for name in TESTS:
        test=ROOT/"tests"/name
        args=[sys.executable,"-u",str(test),str(dist)]
        if name=="beta179_recovery_race_browser.py":args.append(engine)
        if name=="recovery_otp_ui_candidate_browser.py":args.append("--require-eight")
        result=subprocess.run(args,cwd=ROOT,env={**env,"SAKURA_TEST_ENGINE":engine},capture_output=True,text=True,timeout=240)
        output=result.stdout
        print(f"=== {engine}: {name} ===",flush=True)
        print(output,end="",flush=True)
        if result.stderr:print(result.stderr,end="",file=sys.stderr,flush=True)
        if result.returncode or "BASELINE" in output.upper() or "PASS" not in output:
            raise RuntimeError(f"REJECT {engine}: {name} {safe_failure(result.stderr)}")
        if name=="recovery_otp_ui_candidate_browser.py" and "PASS eight digits including leading zeroes, seven rejected" not in output:
            raise RuntimeError(f"REJECT {engine}: mandatory eight-digit test did not run")
    return engine

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist",type=Path,help="Exact local candidate build directory; do not point at live URL")
    parser.add_argument("--chromium",type=Path,default=None,help="Local Chromium executable; defaults to SAKURA_TEST_CHROMIUM")
    args=parser.parse_args()
    dist=args.dist.resolve()
    try:
        index_sha=preflight(dist);before=artifact_digest(dist)
        binary=str(args.chromium or os.environ.get("SAKURA_TEST_CHROMIUM",""))
        if not binary or not Path(binary).is_file():raise ValueError("Set --chromium or SAKURA_TEST_CHROMIUM to a local executable")
        env={**os.environ,"SAKURA_TEST_CHROMIUM":binary}
        print("AUTH RELEASE GATE: local intercepted Chromium + WebKit. Real mail and device delivery are not covered.",flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=[pool.submit(run_engine,dist,e,env) for e in ("chromium","webkit")]
            failed=False
            for engine,result in zip(('chromium','webkit'),results):
                try:
                    result.result()
                    print(f'ENGINE_RESULT {engine} PASS',flush=True)
                except (OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
                    failed=True
                    detail=str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
                    print(f'ENGINE_RESULT {engine} HOLD {detail}',flush=True)
            if failed:
                raise RuntimeError('Incomplete browser gate')
        after=artifact_digest(dist)
        if before!=after:raise ValueError("Candidate changed during tests")
        print(f"PASS AUTH RELEASE GATE index_sha256={index_sha} artifact_sha256={before}",flush=True)
        return 0
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as err:
        print("BLOCK RELEASE:",err,file=sys.stderr,flush=True)
        return 1

if __name__=="__main__":sys.exit(main())
