"""Invite URL lifetime, coach copy and explicit acceptance using synthetic Auth/RPC only."""
import os,sys,json
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta177_invite_readback_browser import API as InviteAPI
from beta179_recovery_race_browser import ENTRY, PREFIX, ORIGIN, PROJECT
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import INVITE_CODE,TEST_TIME
ROOT=Path(sys.argv[1]).resolve()
candidate='id="inviteURL196Style"' in (ROOT/'index.html').read_text()
card197='id="inviteCard197Style"' in (ROOT/'index.html').read_text()
PARENT_CODE='a0000000-0000-0000-0000-000000000001'
def url(code):return ENTRY+'#invite='+code
class Recipient(InviteAPI):
 def __init__(self,role,mode='success'):
  super().__init__(role,mode);self.fail_login=False;self.signups=0;self.received=[]
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/auth/v1/token':
   if self.fail_login:self.fail_login=False;return r.fulfill(status=400,json={'code':'invalid_credentials'})
   return r.fulfill(json={'access_token':'fixture-token','user':{'id':'fixture-user','email':r.request.post_data_json['email']}})
  if u.path=='/auth/v1/signup':
   assert parse_qs(u.query)=={'redirect_to':[ENTRY]}
   assert r.request.post_data_json=={'email':'new@example.invalid','password':'fixture-password'}
   self.signups+=1;return r.fulfill(json={'user':{'id':'fictional-signup'}})
  if u.path=='/rest/v1/rpc/accept_invite':
   assert r.request.post_data_json=={'p_code':INVITE_CODE};self.received.append(r.request.post_data_json['p_code'])
  return super().respond(r)
class Coach(DiaryCalendarAPI):
 def __init__(self):
  super().__init__('coach');self.issued=[];self.revokes=0
 def respond(self,r):
  u=urlsplit(r.request.url)
  if u.path=='/rest/v1/rpc/create_invite':
   d=r.request.post_data_json;assert d['p_team_id']=='fixture-team' and d['p_athlete_id']=='a'
   assert d['p_role'] in ('athlete','parent');self.issued.append(d)
   return r.fulfill(json=INVITE_CODE if d['p_role']=='athlete' else PARENT_CODE)
  if u.path=='/rest/v1/rpc/revoke_invite':
   assert r.request.post_data_json=={'p_code':INVITE_CODE};self.revokes+=1;return r.fulfill(json=True)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  return super().respond(r)
def page(b,api,link=None):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.set_default_timeout(12000)
 p.add_init_script("""document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%');
 window.copied196=[];window.failClipboard196=false;
 Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{if(window.failClipboard196)throw Error('fixture');window.copied196.push(text)}}});
 """)
 def route(r):
  u=urlsplit(r.request.url)
  # An invite is a fragment; it should never be sent as a path or query.
  assert INVITE_CODE not in u.path+u.query and PARENT_CODE not in u.path+u.query
  if f'{u.scheme}://{u.netloc}'==PROJECT:return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN and u.path.startswith(PREFIX):
   f=ROOT/(u.path[len(PREFIX):] or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.clock.set_fixed_time(TEST_TIME);p.goto(link or ENTRY)
 return p
def login(p,email='new@example.invalid'):
 p.locator('#email20').fill(email);p.locator('#password20').fill('fixture-password');p.locator('#login20 button[type=submit]').click()
 expect(p.locator('#status20')).to_have_attribute('data-auth-ready','true')
def no_store(p):
 assert p.evaluate("""codes=>!codes.some(code=>[localStorage,sessionStorage].some(s=>Object.values(s).some(v=>String(v).includes(code))))""",[INVITE_CODE,PARENT_CODE])
def ready(p,a):
 expect(p.locator('#code22')).to_have_value(INVITE_CODE);expect(p.locator('#joinLinkInfo196')).to_be_visible()
 assert a.accept_calls==0 and a.received==[] and not urlsplit(p.url).fragment
 no_store(p)
def join(p,a):
 p.locator('#join22 button').click();expect(p.locator('#joinReadback177')).to_have_text('ホームで確認する')
 assert a.received==[INVITE_CODE] and a.accept_calls==1
 expect(p.locator('#code22')).to_have_value('');expect(p.locator('#joinLinkInfo196')).to_be_hidden()
 p.locator('#joinReadback177').click()
 if a.role=='athlete':
  expect(p.locator('#familyQuickV1').get_by_role('button',name='練習日誌',exact=True)).to_be_visible()
  expect(p.locator('#familyQuickV1').get_by_role('button',name='月謝の確認',exact=True)).to_have_count(0)
 else:expect(p.locator('#familyQuickV1').get_by_role('button',name='お子さんの練習日誌',exact=True)).to_be_visible()
 no_store(p)
def signout(p):
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible()
 expect(p.locator('#code22')).to_have_value('');expect(p.locator('#registerInvite34')).to_have_value('');expect(p.locator('#inviteWelcome196')).to_be_hidden();no_store(p);p.close()
def existing(b,role):
 a=Recipient(role);p=page(b,a,url(INVITE_CODE))
 expect(p.locator('#inviteWelcome196')).to_be_visible();expect(p.locator('#registerInvite34')).to_have_value(INVITE_CODE);assert not urlsplit(p.url).fragment
 assert not a.signups and not a.accept_calls;no_store(p)
 p.locator('#inviteLogin196').click()
 if role=='athlete':
  a.fail_login=True;p.locator('#email20').fill('new@example.invalid');p.locator('#password20').fill('wrong-password');p.locator('#login20 button[type=submit]').click()
  expect(p.locator('#status20')).to_contain_text('メールアドレス');expect(p.locator('#inviteWelcome196')).to_be_visible();assert a.accept_calls==0
 login(p);ready(p,a);join(p,a);signout(p);print('PASS existing login',role,flush=True)
def signup(b,role,mode):
 a=Recipient(role);p=page(b,a,url(INVITE_CODE))
 p.locator('#inviteRegister196').click();expect(p.locator('#registerInvite34')).to_have_value(INVITE_CODE)
 p.locator('#registerEmail23').fill('new@example.invalid');p.locator('#registerPassword23').fill('fixture-password')
 p.locator('#register23 button[type=submit]').click();expect(p.locator('#registerStatus23')).to_contain_text('元の招待URLを開き直してください')
 assert a.signups==1 and not a.accept_calls;no_store(p)
 if mode=='reopen':
  p.close();p=page(b,a,url(INVITE_CODE));login(p)
 else:
  p.locator('#registerStatus23').get_by_role('button',name='ログイン画面へ').click();login(p,'different@example.invalid' if mode=='wrong' else 'new@example.invalid')
 if mode=='wrong':
  expect(p.locator('#code22')).to_have_value('');expect(p.locator('#joinStatus22')).to_contain_text('異なるアカウント');assert not a.accept_calls
 else:ready(p,a);join(p,a)
 signout(p);print('PASS registration',role,mode,flush=True)
def error(b):
 a=Recipient('athlete','denied');p=page(b,a,url('invalid'))
 expect(p.locator('#status20')).to_contain_text('招待URLの形式');assert not urlsplit(p.url).fragment;expect(p.locator('#registerInvite34')).to_have_value('')
 login(p);p.evaluate("(v)=>location.hash='invite='+v",INVITE_CODE)
 ready(p,a);p.locator('#join22 button').click();expect(p.locator('#joinStatus22')).to_contain_text('参加を確認できませんでした');assert a.accept_calls==1
 expect(p.locator('#code22')).to_have_value(INVITE_CODE)
 # Different URL must not overwrite manual/pending code.
 p.evaluate("(v)=>location.hash='invite='+v",PARENT_CODE)
 expect(p.locator('#joinStatus22')).to_contain_text('別の参加手続き');expect(p.locator('#code22')).to_have_value(INVITE_CODE)
 assert a.accept_calls==1;signout(p)
 # Notification hash is unrelated and survives startup until login.
 a=Recipient('athlete');p=page(b,a,ENTRY+'#notices');assert urlsplit(p.url).fragment=='notices';expect(p.locator('#inviteWelcome196')).to_be_hidden();p.close()
 print('PASS invalid, expired/rejected, signed-in hash import, conflict, notifications',flush=True)
def coach(b):
 a=Coach();p=page(b,a);login(p);p.locator('#adminTab51').click()
 card=p.locator('#list21 .rosterCard158, #list21 > section > div > .item').filter(has_text='架空 Ａ')
 expect(card).to_be_visible();tools=card.locator('details.rosterTools158')
 if tools.count() and tools.get_attribute('open') is None:tools.locator(':scope>summary').click()
 card.get_by_role('button',name='選手用招待を発行' if card197 else '選手用招待コード',exact=True).click()
 expect(card.get_by_label('選手用招待コード（7日間・1回限り）')).to_have_value(INVITE_CODE)
 if not candidate:
  expect(card.get_by_role('button',name='選手用招待URLをコピー')).to_have_count(0);p.close();print('PASS baseline code only',flush=True);return
 card.get_by_role('button',name='選手用招待URLをコピー',exact=True).click()
 assert p.evaluate('window.copied196')==[url(INVITE_CODE)]
 card.get_by_role('button',name='保護者用招待を発行' if card197 else '保護者用招待コード',exact=True).click();expect(card.get_by_label('保護者用招待コード（7日間・1回限り）')).to_have_value(PARENT_CODE)
 p.evaluate('window.failClipboard196=true');card.get_by_role('button',name='保護者用招待URLをコピー',exact=True).click()
 fallback=card.get_by_label('保護者用招待URL',exact=True)
 expect(fallback).to_be_visible();expect(fallback).to_have_value(url(PARENT_CODE))
 assert len(a.issued)==2;no_store(p)
 # Refresh does not create a new code; cancellation revokes both representations.
 p.locator('#refresh21').click();expect(card.get_by_label('選手用招待コード（7日間・1回限り）')).to_have_value(INVITE_CODE)
 tools=card.locator('details.rosterTools158')
 if tools.count() and tools.get_attribute('open') is None:tools.locator(':scope>summary').click()
 card.get_by_role('button',name='招待を取消',exact=True).first.click();expect(card.get_by_role('button',name='選手用招待URLをコピー',exact=True)).to_have_count(0);assert a.revokes==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#list21')).to_be_empty();no_store(p);p.close()
 print('PASS coach URL role-specific, clipboard/fallback, no new issuance, revoke/logout',flush=True)
from fixture_browser_315 import launch_options
with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
 opts=launch_options(pw, engine)
 with getattr(pw,engine).launch(**opts) as b:
  coach(b)
  if candidate:
   for role in ('athlete','parent'):existing(b,role)
   signup(b,'athlete','same');signup(b,'parent','reopen');signup(b,'athlete','wrong');error(b)
  else:
   a=Recipient('athlete');p=page(b,a,url(INVITE_CODE))
   expect(p.locator('#registerInvite34')).to_have_value('');assert not a.accept_calls;p.close()
   print('PASS baseline invite URL requires manual code',flush=True)
