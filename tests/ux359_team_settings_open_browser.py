"""Exercise coach team-settings opening while its scoped response is delayed."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.monitor=False;self.held=[];self.settings_reads=[];self.mode='hold';self.settings_writes=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/training_team_settings' and self.monitor:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team']
   assert m=='GET'
   self.settings_reads.append(q)
   result=[dict(team_id='fixture-team',team_kind='middle_school',show_fees=True,show_guardians=True,morning_fields=['condition'])]
   if self.mode=='hold':self.held.append((r,result));return
   if self.mode=='fail':return r.fulfill(status=503,json={'message':'fixture unavailable'})
   return r.fulfill(json=result)
  return super().respond(r)
def open_dev(p,a):
 fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if a.role=='coach' else '目標・大会',exact=True).click()
 expect(dev.locator('.goal-card146')).to_have_count(4)
 return dev
def run(b,role,w,s,engine,fail=False):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);dev=open_dev(p,a)
 summary=dev.get_by_text('チーム区分・機能設定',exact=True)
 if role!='coach':
  expect(summary).to_have_count(0);assert not a.settings_reads;p.close();print('PASS family hidden',role,w,s,flush=True);return
 panel=summary.locator('..');a.monitor=True
 if fail:a.mode='fail'
 summary.click();p.wait_for_timeout(150)
 if fail:
  expect(panel.get_by_text('チーム設定を取得できませんでした。',exact=False)).to_be_visible()
  a.mode='ok'
  if BASE:
   summary.click();summary.click();expect(panel.locator('form')).to_have_count(1)
   expect(panel.get_by_text('チーム設定を取得できませんでした。',exact=False)).to_be_visible()
   print('BASE failed status remains after retry',w,s,flush=True)
  else:
   retry=panel.get_by_role('button',name='チーム設定を再取得')
   assert retry.bounding_box()['height']>=44
   retry.click()
   expect(panel.locator('form')).to_have_count(1)
   expect(panel.get_by_text('チーム設定を取得できませんでした。',exact=False)).to_have_count(0)
   assert len(a.settings_reads)==2
   print('PASS 503 explicit retry, stale error removed',w,s,flush=True)
  p.close();return
 assert len(a.held)==1
 summary.click();p.wait_for_timeout(50);summary.click();p.wait_for_timeout(150)
 if BASE:
  assert len(a.held)==2,len(a.held)
  for r,row in a.held[::-1]:r.fulfill(json=row)
  expect(panel.locator('form')).to_have_count(2)
  print('BASE repeated open: reads 2, forms 2',w,s,flush=True)
 else:
  assert len(a.held)==1,len(a.held)
  expect(panel.get_by_text('設定を取得中…',exact=True)).to_have_count(1)
  r,row=a.held[0];r.fulfill(json=row)
  expect(panel.locator('form')).to_have_count(1)
  expect(panel.get_by_label('チーム区分',exact=True)).to_have_value('middle_school')
  expect(panel.get_by_label('月謝の画面を表示')).to_be_checked()
  panel.get_by_label('チーム区分',exact=True).select_option('company')
  summary.click();summary.click();p.wait_for_timeout(150)
  expect(panel.get_by_label('チーム区分',exact=True)).to_have_value('company')
  assert len(a.settings_reads)==1
  expect(panel.locator('form')).to_have_count(1)
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
  panel.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(150)
  if w==390:panel.screenshot(path=f'/tmp/ux359-{engine}.png')
  p.locator('#logout20').click();expect(panel).to_have_count(0)
  print('PASS repeat open: reads 1, form 1, reopen preserved, logout removed; writes0',w,s,flush=True)
 assert not a.writes
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s,eng)
    run(b,'coach',w,s,eng,True)
