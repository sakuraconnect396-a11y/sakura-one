"""Unpublished email OTP UI: synthetic backend only; no real email or Auth."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta179_recovery_race_browser import Fixture,context,request,complete,read_store,A,B,PWD,ORIGIN,PROJECT
root=Path(sys.argv[1]).resolve()
assert 'id="recoveryOtpCandidate230"' in (root/'index.html').read_text()
CODE='123456'
class OtpFixture(Fixture):
 def __init__(self,c):
  super().__init__(c);self.verifies=[];self.heldOtp=[];self.holdOtp=False;self.wrongIdentity=False;self.used=False
 def route(self,r):
  req=r.request;u=urlsplit(req.url)
  if f'{u.scheme}://{u.netloc}'==PROJECT and u.path=='/auth/v1/verify' and req.method=='POST':
   d=req.post_data_json
   assert set(d)=={'email','token','type'} and d['type']=='recovery' and 'authorization' not in req.headers
   self.verifies.append((d['email'],d['token']))
   headers={'Access-Control-Allow-Origin':ORIGIN}
   if d['email']!=A or d['token']!=getattr(self,'expected_code',CODE) or self.used:return r.fulfill(status=403,json={'error_code':'otp_expired'},headers=headers)
   self.used=True
   result={'access_token':'fixture-recovery-first','user':{'email':B if self.wrongIdentity else A}}
   if self.holdOtp:self.heldOtp.append((r,result));return
   return r.fulfill(json=result,headers=headers)
  return super().route(r)
def open_form(p,email=A):
 recovery=p.locator('#recovery84')
 if not recovery.evaluate('e=>e.open'):recovery.locator('summary').click()
 otp=p.locator('#recoveryOtpForm230')
 if not otp.is_visible():p.locator('#recoveryOtpToggle230').click()
 p.locator('#otpEmail230').fill(email)
 expect(p.locator('#otpCode230')).to_be_visible()
def submit(p,code=CODE):
 p.locator('#otpCode230').fill(code);p.locator('#recoveryOtpForm230 button').click()
def no_secrets(p):
 assert p.evaluate("""()=>[localStorage,sessionStorage].every(s=>Object.values(s).every(x=>!String(x).includes('123456')&&!String(x).includes('fixture-recovery-first')&&!String(x).includes('first@example.invalid')))""")
 assert CODE not in p.url
def success(b):
 c=context(b);a=OtpFixture(c);p=a.page()
 # No prior verifier in this independent browser. Only email+received OTP.
 assert read_store(p) is None
 open_form(p);submit(p,'111111');expect(p.locator('#message84')).to_contain_text('認証コードを確認できません')
 expect(p.locator('#newPassword84')).to_be_hidden();expect(p.locator('#otpCode230')).to_have_value('')
 submit(p);expect(p.locator('#newPassword84')).to_be_visible()
 expect(p.locator('#account20')).to_be_hidden();assert a.verifies==[(A,'111111'),(A,CODE)] and not a.sent
 no_secrets(p);complete(p);expect(p.locator('#email20')).to_have_value(A)
 assert a.updates==['Bearer fixture-recovery-first'];expect(p.locator('#account20')).to_be_hidden()
 open_form(p);submit(p);expect(p.locator('#message84')).to_contain_text('認証コードを確認できません')
 assert len(a.updates)==1;no_secrets(p);c.close();print('PASS independent-browser OTP, invalid and used code, password-only update',flush=True)
def eight_digits(b):
 c=context(b);a=OtpFixture(c);a.expected_code='00123456';p=a.page();open_form(p)
 field=p.locator('#otpCode230')
 field.fill('0012345')
 assert not field.evaluate('e=>e.checkValidity()')
 p.locator('#recoveryOtpForm230 button').click()
 assert not a.verifies
 submit(p,a.expected_code)
 expect(p.locator('#newPassword84')).to_be_visible()
 assert a.verifies==[(A,a.expected_code)]
 no_secrets(p);complete(p)
 assert len(a.updates)==1
 c.close();print('PASS eight digits including leading zeroes, seven rejected',flush=True)
def wrong_identity(b):
 c=context(b);a=OtpFixture(c);a.wrongIdentity=True;p=a.page();open_form(p);submit(p)
 expect(p.locator('#message84')).to_contain_text('認証コードを確認できません')
 expect(p.locator('#newPassword84')).to_be_hidden();assert not a.updates and not a.sent;no_secrets(p);c.close();print('PASS mismatched verified email cannot expose update',flush=True)
def stale(b):
 c=context(b);a=OtpFixture(c);a.holdOtp=True;p=a.page();q=a.page();open_form(p);submit(p)
 for _ in range(25):
  if a.heldOtp:break
  p.wait_for_timeout(100)
 assert len(a.heldOtp)==1
 newer=request(q,B)
 r,val=a.heldOtp.pop();r.fulfill(json=val,headers={'Access-Control-Allow-Origin':ORIGIN})
 expect(p.locator('#message84')).to_contain_text('別の再設定手続き')
 expect(p.locator('#newPassword84')).to_be_hidden();assert read_store(q)==newer and not a.updates;no_secrets(p)
 c.close();print('PASS late OTP cannot erase newer other-tab request',flush=True)
def cancel(b):
 c=context(b);a=OtpFixture(c);a.holdOtp=True;p=a.page();open_form(p);submit(p)
 for _ in range(25):
  if a.heldOtp:break
  p.wait_for_timeout(100)
 assert len(a.heldOtp)==1
 p.locator('#recovery84 summary').click()
 expect(p.locator('#otpCode230')).to_be_hidden()
 r,val=a.heldOtp.pop();r.fulfill(json=val,headers={'Access-Control-Allow-Origin':ORIGIN})
 p.wait_for_timeout(100)
 expect(p.locator('#newPassword84')).to_be_hidden();assert not a.updates and read_store(p) is None;no_secrets(p);c.close();print('PASS closing recovery discards late OTP session',flush=True)
def mobile_input(b):
  for method in ['manual','other-field','cancel']:
   c=b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
   a=OtpFixture(c);a.expected_code='00001234'
   p=a.page();request(p,A);open_form(p);submit(p,a.expected_code)
   target=p.locator('#newPassword84')
   expect(target).to_be_visible()
   p.evaluate("window.invalidFields=[];document.addEventListener('invalid',e=>invalidFields.push(e.target.id),true)")
   if method=='other-field':
    p.locator('#password20').fill(PWD)
   elif method=='manual':
    target.tap();target.press_sequentially(PWD)
   else:target.fill(PWD)
   if method=='cancel':
    p.reload();expect(target).to_be_hidden();assert not a.updates
   else:
    p.locator('#change84 button[type=submit]').tap()
    if method=='other-field':
     assert p.evaluate('invalidFields')==['newPassword84'] and not a.updates
    else:
     expect(p.locator('#message84')).to_contain_text('変更しました')
     assert len(a.updates)==1 and not p.evaluate('invalidFields')
   print('PASS mobile synthetic 8 digit recovery',method,flush=True)
   c.close()

with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  if '--mobile-input-only' in sys.argv:
   mobile_input(b)
   sys.exit(0)
  if '--require-eight' in sys.argv or '8桁または6桁' in (root/'index.html').read_text():eight_digits(b)
  success(b);wrong_identity(b);stale(b);cancel(b)
