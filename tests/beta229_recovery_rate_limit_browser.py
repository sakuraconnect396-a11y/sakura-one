"""Isolated verification of password-reset send throttle, explicit 429, and unknown ACK."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta179_recovery_race_browser import Fixture,context,request,follow,complete,read_store,A,B,ORIGIN
root=Path(sys.argv[1]).resolve();candidate='acceptedKey229' in (root/'index.html').read_text()
GEN='sakura.beta.recovery.generation';ACCEPT='sakura.beta.recovery.accepted'
class RateFixture(Fixture):
 def __init__(self,c):
  super().__init__(c);self.recover_attempts=0;self.mode='ok';self.pending=[]
 def route(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/auth/v1/recover' and u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':
   self.recover_attempts+=1
   if self.mode=='429':
    return self.reject(r)
   if self.mode=='hold429':
    self.pending.append(r);return
   if self.mode=='uncertain':return r.abort()
  return super().route(r)
 def reject(self,r):
  r.fulfill(status=429,json={'error_code':'over_email_send_rate_limit'},headers={'Access-Control-Allow-Origin':ORIGIN})
def submit(p,email):
 p.locator('#recoverEmail84').fill(email);p.locator('#request84 button').click()
def expire_cooldown(p):
 p.evaluate("key=>{const x=JSON.parse(localStorage.getItem(key));x.at=Date.now()-61000;localStorage.setItem(key,JSON.stringify(x))}",ACCEPT)
def run(b):
 c=context(b);a=RateFixture(c);p=a.page()
 prior=request(p,A);gen=p.evaluate('k=>localStorage.getItem(k)',GEN)
 a.mode='429';submit(p,A)
 if candidate:
  expect(p.locator('#message84')).to_contain_text('受付済み')
  assert a.recover_attempts==1 and read_store(p)==prior
  expire_cooldown(p);submit(p,A)
  expect(p.locator('#message84')).to_contain_text('送信制限中');expect(p.locator('#message84')).to_contain_text('保持しています')
  assert a.recover_attempts==2 and read_store(p)==prior and p.evaluate('k=>localStorage.getItem(k)',GEN)==gen
  assert set(p.evaluate('k=>JSON.parse(localStorage.getItem(k))',ACCEPT))=={'challenge','at'}
  # The prior fixture email still uses exactly its accepted verifier.
  follow(p,'first');complete(p);assert a.exchanges==['first']
  assert p.evaluate('k=>localStorage.getItem(k)',ACCEPT) is None
  print('PASS immediate repeat suppressed, explicit 429 preserves prior accepted same-account request',flush=True)
 else:
  expect(p.locator('#message84')).to_contain_text('送信できませんでした')
  assert a.recover_attempts==2 and read_store(p)!=prior
  print('BASELINE rejected resend replaces prior accepted verifier',flush=True)
 c.close()
def concurrent(b):
 c=context(b);a=RateFixture(c);p=a.page();q=a.page()
 request(p,A);expire_cooldown(p)
 a.mode='hold429';submit(p,A)
 for _ in range(25):
  if a.pending:break
  p.wait_for_timeout(100)
 assert len(a.pending)==1
 a.mode='ok';newer=request(q,B);newgen=q.evaluate('k=>localStorage.getItem(k)',GEN)
 a.reject(a.pending.pop());expect(p.locator('#message84')).to_contain_text('送信制限中')
 assert read_store(q)==newer and q.evaluate('k=>localStorage.getItem(k)',GEN)==newgen
 follow(q,'second');complete(q);assert a.exchanges==['second']
 c.close();print('PASS late 429 does not overwrite newer other-tab request',flush=True)
def uncertain(b):
 c=context(b);a=RateFixture(c);p=a.page();prior=request(p,A);expire_cooldown(p)
 a.mode='uncertain';submit(p,A);expect(p.locator('#message84')).to_contain_text('送信を確認できませんでした')
 assert read_store(p)!=prior and a.recover_attempts==2
 c.close();print('PASS unknown delivery never restores prior verifier',flush=True)
def different(b):
 c=context(b);a=RateFixture(c);p=a.page();request(p,A);a.mode='429';submit(p,B)
 expect(p.locator('#message84')).to_contain_text('送信制限中');assert read_store(p) is None and a.recover_attempts==2
 assert '保持しています' not in p.locator('#message84').inner_text()
 c.close();print('PASS different account rejected: no cross-account restoration',flush=True)
def legacy(b):
 c=context(b);a=RateFixture(c);p=a.page();request(p,A)
 p.evaluate('k=>localStorage.removeItem(k)',ACCEPT)
 a.mode='429';submit(p,A);expect(p.locator('#message84')).to_contain_text('送信制限中')
 assert read_store(p) is None and a.recover_attempts==2
 c.close();print('PASS legacy unmarked prior request not considered accepted',flush=True)
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  run(b)
  if candidate:concurrent(b);uncertain(b);different(b);legacy(b)
