"""Synthetic queue edit retained while another application is saved."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from ux394_inventory_history_loading_browser import API as Base,wait
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASELINE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role,case):
  super().__init__(role);self.case=case;self.trial_reads=[];self.trial_writes=[];self.trial_hold=None;self.link_writes=[];self.link_hold=None
  self.trial_rows={}
  for team in ('fixture-team','fixture-other-team'):
   self.trial_rows[team]=[dict(id='application-'+i,team_id=team,status='new',athlete_id=None,contact_name=('架空別団体' if team!='fixture-team' else '架空申込')+i,email=i+'@example.invalid',submitted_at='2026-12-19T01:00:00Z') for i in ('A','B')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/club_trial_applications_042':
   assert self.role=='coach';team=q['team_id'][0][3:]
   if m=='PATCH':
    d=r.request.post_data_json;assert team=='fixture-team' and q['id']==['eq.application-B'] and d==dict(status='attended',athlete_id=None),d
    self.trial_writes.append(d);row=self.trial_rows[team][1];row.update(d)
    if self.case=='conflict':self.trial_rows[team][0]['status']='closed'
    self.trial_hold=r;return
   assert m=='GET';self.trial_reads.append(team)
   if self.case=='denied' and team=='fixture-team' and self.trial_writes:return r.fulfill(status=403,json={'code':'42501'})
   return r.fulfill(json=self.trial_rows[team])
  if u.path=='/rest/v1/rpc/set_club_trial_link_042':
   d=r.request.post_data_json;assert self.role=='coach' and d==dict(t='fixture-team',enabled=True)
   self.link_writes.append(d);self.link_hold=r;return
  if u.path=='/rest/v1/club_trial_links_042' and self.link_writes and q['team_id']==['eq.fixture-team']:
   return r.fulfill(json=[dict(code='00000000-0000-4000-8000-000000000001',expires_at='2026-12-31T00:00:00Z',remaining=10)])
  return super().respond(r)
def open_queue(p):
 p.locator('#adminTab51').click()
 trial=p.locator('#clubTrial042');expect(trial).to_be_visible()
 if not trial.evaluate('e=>e.open'):trial.locator(':scope>summary').click()
 return trial
def run(b,role,w,s,case):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role,case);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#clubTrial042')).to_be_hidden()
  p.locator('#recordsTab49').click();p.locator('#manageTab45').click()
  assert not a.trial_reads and not a.trial_writes
  p.locator('#logout20').click();p.close();print('PASS member queue not exposed',role,w,s,flush=True);return
 trial=open_queue(p)
 def card(name):return trial.locator('article').filter(has=p.get_by_role('heading',name=name,exact=True))
 A,B=card('架空申込A'),card('架空申込B')
 phase=lambda c:c.get_by_label('受付状況')
 expect(A).to_be_visible();phase(A).select_option('joined');A.get_by_label('入会した選手').select_option('a')
 oldA=A.element_handle();phase(B).select_option('attended');B.get_by_role('button',name='受付状況を保存').click()
 wait(p,lambda:a.trial_hold is not None)
 if not BASELINE:expect(A.get_by_role('button',name='受付状況を保存')).to_be_disabled()
 assert len(a.trial_writes)==1
 # Canonical response after a delayed commit, including possible concurrent A update.
 a.trial_hold.fulfill(json=[a.trial_rows['fixture-team'][1]])
 expect(trial.get_by_text('受付状況を保存しました。',exact=True)).to_be_visible()
 wait(p,lambda:len(a.trial_reads)==2)
 # Wait for actual scope refresh/render rather than count of requests alone.
 p.wait_for_function('(e)=>!e.isConnected',arg=oldA);expect(phase(B)).to_have_value('attended')
 if BASELINE:expect(phase(A)).to_have_value('closed' if case=='conflict' else 'new')
 elif case=='conflict':
  expect(phase(A)).to_have_value('closed')
  expect(A.get_by_text('別の操作で受付状況が変わりました。最新の内容を確認してから改めて入力してください。',exact=True)).to_be_visible()
 else:
  expect(phase(A)).to_have_value('joined');expect(A.get_by_label('入会した選手')).to_have_value('a')
  expect(A.get_by_text('未保存の入力を保持しています。',exact=True)).to_be_visible()
 assert len(a.trial_writes)==1 and a.trial_reads==['fixture-team','fixture-team']
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#team21').select_option('fixture-other-team');trial=open_queue(p)
 other=card('架空別団体A');expect(other).to_be_visible();expect(phase(other)).to_have_value('new')
 expect(other.get_by_text('未保存の入力を保持しています。',exact=True)).to_have_count(0)
 p.locator('#logout20').click();expect(p.locator('#clubTrialBody042')).to_be_empty()
 assert len(a.trial_writes)==1
 p.close();print('BASE' if BASELINE else 'NEW',role,w,s,case,'reads',a.trial_reads,'writes',len(a.trial_writes),flush=True)
def extra(b,w,s,case):
 p=b.new_page(viewport=dict(width=w,height=844),is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API('coach',case);fixture(p,a,ROOT,True);trial=open_queue(p)
 A=trial.locator('article').filter(has=p.get_by_role('heading',name='架空申込A',exact=True))
 B=trial.locator('article').filter(has=p.get_by_role('heading',name='架空申込B',exact=True))
 expect(A).to_be_visible();A.get_by_label('受付状況').select_option('joined');A.get_by_label('入会した選手').select_option('a')
 old=A.element_handle()
 if case=='link':
  trial.get_by_role('button',name='体験申込URLを発行・更新').click()
  wait(p,lambda:a.link_hold is not None)
  expect(A.get_by_role('button',name='受付状況を保存')).to_be_disabled()
  A.get_by_role('button',name='受付状況を保存').evaluate('e=>e.onclick()')
  assert not a.trial_writes and len(a.link_writes)==1
  a.link_hold.fulfill(json=True)
  p.wait_for_function('(e)=>!e.isConnected',arg=old)
  expect(A.get_by_label('受付状況')).to_have_value('joined');expect(A.get_by_label('入会した選手')).to_have_value('a')
  expect(A.get_by_text('未保存の入力を保持しています。',exact=True)).to_be_visible()
  expect(trial.get_by_label('共有する体験申込URL')).to_have_value('https://sakura-one-beta.sproutingchicory65.chatgpt.site/index.html#trial=00000000-0000-4000-8000-000000000001')
  expect(A.get_by_role('button',name='受付状況を保存')).to_be_enabled()
  assert not a.trial_writes and len(a.link_writes)==1
 else:
  B.get_by_label('受付状況').select_option('attended');B.get_by_role('button',name='受付状況を保存').click()
  wait(p,lambda:a.trial_hold is not None)
  a.trial_hold.fulfill(json=[a.trial_rows['fixture-team'][1]])
  expect(trial.get_by_text('体験申込を取得できませんでした。',exact=True)).to_be_visible()
  expect(A).to_have_count(0);expect(B).to_have_count(0)
  expect(trial.get_by_role('button',name='体験申込URLを発行・更新')).to_have_count(0)
  assert len(a.trial_writes)==1 and not a.link_writes
 assert a.trial_reads==['fixture-team','fixture-team']
 p.locator('#logout20').click();expect(p.locator('#clubTrialBody042')).to_be_empty()
 p.close();print('PASS extra',case,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    if '--extra' in sys.argv:
     for case in ('link','denied'):extra(b,w,s,case)
    else:
     for case in ('keep','conflict'):run(b,'coach',w,s,case)
     for role in ('parent','athlete'):run(b,role,w,s,'keep')
