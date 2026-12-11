"""Isolated PostgREST API checks using synthetic users, never production."""
import base64, hashlib, hmac, json, os, time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
BASE="http://127.0.0.1:3000"
KEY=os.environ["FIXTURE_JWT_KEY"]
def token(n,key=KEY):
    if os.environ.get("FIXTURE_REAL_AUTH") and key == KEY:
        request = Request(
            "http://127.0.0.1:9999/token?grant_type=password",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"email": f"diary-role-{n}@example.invalid",
                             "password": "diary-fixture-password"}).encode(),
        )
        try:
            with urlopen(request, timeout=5) as response:
                return json.load(response)["access_token"]
        except HTTPError as error:
            code = json.load(error).get("error_code")
            raise AssertionError(f"Fixture Auth role {n}: HTTP {error.code} ({code})") from None
    enc=lambda b:base64.urlsafe_b64encode(b).rstrip(b"=")
    head=enc(b'{"alg":"HS256","typ":"JWT"}')
    body=enc(json.dumps({"role":"authenticated","sub":f"10000000-0000-0000-0000-{n:012d}","exp":int(time.time())+600}).encode())
    raw=head+b"."+body
    return (raw+b"."+enc(hmac.new(key.encode(),raw,hashlib.sha256).digest())).decode()
def call(path,t=None,body=None):
    headers={"Authorization":"Bearer "+t} if t else {}
    if body is not None: headers["Content-Type"]="application/json"
    req=Request(BASE+path,headers=headers,data=json.dumps(body).encode() if body is not None else None)
    try: r=urlopen(req,timeout=5)
    except HTTPError as e: r=e
    with r:
        raw=r.read()
        return r.status,json.loads(raw) if raw else None
for _ in range(30):
    try:
        status,_=call("/training_logs")
        if status in (401,403): break
    except URLError: pass
    time.sleep(1)
else: raise AssertionError("API unavailable")
t="00000000-0000-0000-0000-000000000001"
a="20000000-0000-0000-0000-000000000001"
l="40000000-0000-0000-0000-000000000001"
for n,expected in [(1,1),(2,1),(3,1),(4,0),(5,0)] + ([(6,0)] if os.environ.get("FIXTURE_REAL_AUTH") else []):
    code,rows=call("/training_logs?select=id,detail,condition",token(n))
    assert code==200 and len(rows)==expected,(n,code)
    code,rows=call("/training_metric_values?select=value",token(n))
    assert code==200 and len(rows)==expected,(n,code)
    print("role",n,"visibility PASS")
assert call("/training_logs",token(1,"incorrect-fixture-signing-key"))[0]==401
assert call("/training_logs")[0] in (401,403)
payload=dict(p_team_id=t,p_athlete_id=a,p_log_id=l,p_log_date="2026-12-11",p_detail="API edit",p_metrics={},p_scores={"condition":6})
for n in ((3,4,5,6) if os.environ.get("FIXTURE_REAL_AUTH") else (3,4,5)):
    assert call("/rpc/edit_training_diary_with_scores",token(n),payload)[0]>=400
assert call("/rpc/edit_training_diary_with_scores",token(2),payload)==(200,l)
assert call("/training_logs?select=condition",token(3))==(200,[{"condition":6}])
print("API mutation restrictions and signed token checks PASS")
