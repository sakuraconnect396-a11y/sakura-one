"""Exact beta password recovery and multi-tab race; all Auth calls are fictional."""
import base64,hashlib,os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve();ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site';PROJECT='https://ueyiqauadzsghsvwchhj.supabase.co'
PREFIX='/'
from fixture_browser_315 import launch_options

if (__name__=='__main__' and sys.argv[3:]==['--legacy-315']) or os.environ.get('SAKURA_FIXTURE_315')=='legacy':
 ORIGIN='https://sakuraconnect396-a11y.github.io'
 PROJECT='https://svpuclllwqcyqyvfsrse.supabase.co'
 PREFIX='/sakura-one/'
ENTRY=ORIGIN+PREFIX
STORE='sakura.beta.recovery.pkce';A='first@example.invalid';B='second@example.invalid';PWD='fixture-only-new-password'

def digest(value):return base64.urlsafe_b64encode(hashlib.sha256(value.encode()).digest()).decode().rstrip('=')
class Fixture:
 def __init__(self,context):
  self.context=context;self.sent={};self.exchanges=[];self.updates=[];self.held=[];self.hold=False;self.wrong=False
  context.route('**/*',self.route)
 def route(self,r):
  req=r.request;u=urlsplit(req.url)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   if not u.path.startswith(PREFIX):return r.abort()
   f=(ROOT/(u.path[len(PREFIX):] or 'index.html')).resolve()
   if f.is_file() and ROOT in f.parents:return r.fulfill(path=f,content_type='text/javascript' if f.suffix in ('.js','.mjs') else None)
   return r.abort()
  if f'{u.scheme}://{u.netloc}'!=PROJECT:return r.abort()
  if req.method=='OPTIONS':return r.fulfill(status=204,headers={'Access-Control-Allow-Origin':ORIGIN,'Access-Control-Allow-Methods':'POST,PUT','Access-Control-Allow-Headers':'apikey,authorization,content-type'})
  headers={'Access-Control-Allow-Origin':ORIGIN}
  if u.path=='/auth/v1/recover':
   assert req.method=='POST' and parse_qs(u.query)=={'redirect_to':[ENTRY]}
   assert 'authorization' not in req.headers
   data=req.post_data_json;assert set(data)=={'email','code_challenge','code_challenge_method'} and data['code_challenge_method']=='s256' and data['email'] in (A,B)
   self.sent[data['email']]=data['code_challenge'];return r.fulfill(json={},headers=headers)
  if u.path=='/auth/v1/token' and u.query=='grant_type=password':
   assert req.method=='POST' and req.post_data_json['email']==B
   return r.fulfill(status=400,json={'error_code':'invalid_credentials'},headers=headers)
  if u.path=='/auth/v1/token' and u.query=='grant_type=pkce':
   assert req.method=='POST' and 'authorization' not in req.headers
   data=req.post_data_json;code=data['auth_code'];email={'first':A,'second':B}[code]
   assert digest(data['code_verifier'])==self.sent[email]
   self.exchanges.append(code)
   result={'access_token':'fixture-recovery-'+code,'user':{'email':B if self.wrong else email}}
   if self.hold and code=='first':self.held.append((r,result));return
   return r.fulfill(json=result,headers=headers)
  if u.path=='/auth/v1/user':
   assert req.method=='PUT' and req.headers['authorization'] in ('Bearer fixture-recovery-first','Bearer fixture-recovery-second') and req.post_data_json=={'password':PWD}
   self.updates.append(req.headers['authorization']);return r.fulfill(json={'id':'fictional'},headers=headers)
  raise AssertionError('unexpected synthetic backend path '+u.path)
 def page(self):
  p=self.context.new_page();p.set_default_timeout(10000);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')");p.goto(ENTRY);return p

def read_store(p):return p.evaluate('key=>JSON.parse(localStorage.getItem(key))',STORE)
def request(p,email):
 panel=p.locator('#recovery84');panel.locator('summary').click() if not panel.evaluate('e=>e.open') else None
 expect(p.locator('#recoverEmail84')).to_be_visible();p.locator('#recoverEmail84').fill(email);p.locator('#request84 button').click();expect(p.locator('#message84')).to_contain_text('最新のリンク')
 pending=read_store(p);assert pending['owner']==digest(email) and pending['verifier'] and pending['until']>0 and set(pending)=={'owner','verifier','until'};assert email not in str(pending);return pending

def follow(p,code):p.goto(ENTRY+'?code='+code);assert 'code=' not in p.url

def complete(p):
 expect(p.locator('#newPassword84')).to_be_visible();p.locator('#newPassword84').fill(PWD);p.locator('#change84 button[type=submit]').click();expect(p.locator('#message84')).to_contain_text('変更しました');expect(p.locator('#newPassword84')).to_be_hidden();assert read_store(p) is None

def context(b):return b.new_context(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')

def ordinary(b):
 c=context(b);a=Fixture(c);p=c.new_page();p.goto(ENTRY+'?fixture=callback#access_token=fictional&refresh_token=fictional');assert urlsplit(p.url).fragment=='';expect(p.locator('#login20')).to_be_visible();assert not a.exchanges
 request(p,A);follow(p,'first');complete(p);assert a.exchanges==['first'] and a.updates==['Bearer fixture-recovery-first'];follow(p,'first');expect(p.locator('#message84')).to_contain_text('リンクを確認できません');expect(p.locator('#newPassword84')).to_be_hidden();assert len(a.exchanges)==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');c.close();print('PASS success / callback credential scrub / replay',flush=True)

def invalid(b):
 c=context(b);a=Fixture(c);p=a.page();follow(p,'first');expect(p.locator('#message84')).to_contain_text('リンクを確認できません');assert not a.exchanges
 request(p,A);p.evaluate("key=>{const x=JSON.parse(localStorage.getItem(key));x.until=0;localStorage.setItem(key,JSON.stringify(x));}",STORE);follow(p,'first');expect(p.locator('#message84')).to_contain_text('リンクを確認できません');assert not a.exchanges and read_store(p) is None
 request(p,A);a.wrong=True;follow(p,'first');expect(p.locator('#message84')).to_contain_text('リンクを確認できません');expect(p.locator('#newPassword84')).to_be_hidden();assert not a.updates;c.close();print('PASS absent/expired verifier and mismatch',flush=True)

def cancelled(b):
 c=context(b);a=Fixture(c);p=a.page();request(p,A);a.hold=True;follow(p,'first')
 for _ in range(30):
  if a.held:break
  p.wait_for_timeout(100)
 assert len(a.held)==1
 p.locator('#email20').fill(B);p.locator('#password20').fill('fixture-wrong');p.locator('#login20 button[type=submit]').click();expect(p.locator('#status20')).to_contain_text('パスワードを確認')
 r,result=a.held.pop();r.fulfill(json=result,headers={'Access-Control-Allow-Origin':ORIGIN});p.wait_for_timeout(200)
 expect(p.locator('#newPassword84')).to_be_hidden();assert not a.updates
 c.close();print('PASS normal login supersedes pending recovery',flush=True)

def race(b):
 c=context(b);a=Fixture(c);p=a.page();q=a.page();request(p,A);a.hold=True;follow(p,'first')
 for _ in range(30):
  if a.held:break
  p.wait_for_timeout(100)
 assert len(a.held)==1
 newer=request(q,B);assert read_store(p)==newer
 r,result=a.held.pop();r.fulfill(json=result,headers={'Access-Control-Allow-Origin':ORIGIN});a.hold=False
 expect(p.locator('#message84')).to_contain_text('リンクを確認できません');expect(p.locator('#newPassword84')).to_be_hidden();assert read_store(q)==newer and not a.updates
 follow(q,'second');complete(q);assert a.exchanges==['first','second'] and a.updates==['Bearer fixture-recovery-second'];c.close();print('PASS old exchange cannot erase newer reset or open previous account',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  engine=sys.argv[2] if len(sys.argv)>2 else 'chromium';opts=launch_options(pw, engine)
  with getattr(pw,engine).launch(**opts) as b:
   ordinary(b);invalid(b);cancelled(b);race(b)
