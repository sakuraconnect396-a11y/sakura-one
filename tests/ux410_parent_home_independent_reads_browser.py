"""Fictional multi-team parent home: a slow closure cannot block joint practices."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from ux357_parent_closure_order_browser import API as Base,TEAM_A,TEAM_B,TEAM_C
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv

class API(Base):
 def __init__(self):
  super().__init__();self.joint=[];self.hold_joint=False;self.held_joint=None;self.joint_fail=set()
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',[''])[0][3:];sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_events' and sel=='id,team_id,event_date,start_time,title,location,cancelled':
   assert r.request.method=='GET' and t in (TEAM_A,TEAM_B)
   self.joint.append((t,'events'))
   data=[dict(id=t+'-yes',team_id=t,event_date='2026-12-18' if t==TEAM_A else '2026-12-14',start_time='09:30:00',title='合同練習 ／ 架空'+('東' if t==TEAM_A else '西'),location='架空会場',cancelled=False),
         dict(id=t+'-no',team_id=t,event_date='2026-12-13',start_time='08:00:00',title='合同練習 ／ 表示禁止',location='表示禁止会場',cancelled=False)]
   if t==TEAM_A and self.hold_joint:self.hold_joint=False;self.held_joint=(r,data);return
   return r.fulfill(json=data)
  if u.path=='/rest/v1/team_events' and sel=='team_id,id,joint_ids_v1':
   assert r.request.method=='GET' and t in (TEAM_A,TEAM_B)
   self.joint.append((t,'scope'))
   if t in self.joint_fail:return r.fulfill(status=503,json={})
   return r.fulfill(json=[dict(id=t+'-yes',team_id=t,joint_ids_v1=['sibling'] if t==TEAM_A else ['d']),dict(id=t+'-no',team_id=t,joint_ids_v1=['forbidden'])])
  return super().respond(r)

def wait_held(p,a,name):
 for _ in range(160):
  if getattr(a,name):return
  p.wait_for_timeout(25)
 raise AssertionError('fixture request not reached: '+name)
def release(a,name):
 r,data=getattr(a,name);r.fulfill(json=data);setattr(a,name,None)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API() if role=='parent' else DiaryCalendarAPI(role)
 fixture(p,a,ROOT,True);p.locator('#homeTab45').click();home=p.locator('#homeMenus45')
 rows=home.locator('[data-parent-joint-row-ux315]');closures=home.locator('.break100')
 if role!='parent':
  expect(home.locator('.homeMonth52')).to_be_visible();expect(rows).to_have_count(0);expect(home.get_by_text('休みのお知らせを確認中…',exact=True)).to_have_count(0);p.close();print('PASS other role',role,w,s,flush=True);return
 expect(rows).to_have_count(2);expect(closures).to_have_count(3);p.wait_for_timeout(150)
 def clear():a.joint.clear();a.reads357.clear();a.holiday_reads.clear()
 def counts():
  assert sorted(a.reads357)==sorted((t,k) for t in (TEAM_A,TEAM_B) for k in ('events','links','sites')),a.reads357
  assert a.joint==[(TEAM_A,'events'),(TEAM_A,'scope'),(TEAM_B,'events'),(TEAM_B,'scope')],a.joint
  expect(rows.first).to_contain_text('架空西');expect(rows.first).to_contain_text('対象のお子さん：架空 Ａ')
  expect(rows.last).to_contain_text('対象のお子さん：架空きょうだい')
  expect(home.get_by_text('表示禁止会場',exact=False)).to_have_count(0)
  assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 clear();a.hold_a=True;p.locator('#homeTab45').click();wait_held(p,a,'held_a')
 expect(closures).to_have_count(1);expect(closures.first).to_contain_text('架空Bの休み')
 if BASE:
  p.wait_for_timeout(250);assert not a.joint,a.joint;expect(rows).to_have_count(0)
 else:
  expect(rows).to_have_count(2);expect(home.get_by_text('休みのお知らせを確認中…',exact=True)).to_be_visible()
  assert len(a.joint)==4,a.joint
 print('BASE' if BASE else 'NEW','joint reads before closure release',len(a.joint),'verified rows',rows.count(),w,s,flush=True)
 release(a,'held_a');expect(rows).to_have_count(2);expect(closures).to_have_count(3);counts()
 # Reversing the delay does not block closures.
 clear();a.hold_joint=True;p.locator('#homeTab45').click();wait_held(p,a,'held_joint')
 expect(closures).to_have_count(3);expect(rows).to_have_count(0)
 release(a,'held_joint');expect(rows).to_have_count(2);counts()
 # Failed roster on the other team never erases verified first-team joint sessions.
 clear();a.hold_a=True;a.joint_fail={TEAM_B};p.locator('#homeTab45').click();wait_held(p,a,'held_a')
 if not BASE:
  expect(rows).to_have_count(1);expect(rows.first).to_contain_text('架空東')
  expect(home.get_by_text('合同練習を確認できません',exact=False)).to_be_visible()
 release(a,'held_a');expect(rows).to_have_count(1);expect(closures).to_have_count(3)
 expect(home.get_by_text('合同練習を確認できません',exact=False)).to_be_visible()
 expect(rows.first).not_to_contain_text('架空西');a.joint_fail.clear()
 # Logout invalidates both pipelines' late responses; old session cannot open a card.
 a.hold_a=True;a.hold_joint=True;p.locator('#homeTab45').click();wait_held(p,a,'held_a')
 if not BASE:wait_held(p,a,'held_joint')
 p.locator('#logout20').click();expect(home).to_be_empty();release(a,'held_a')
 if a.held_joint:release(a,'held_joint')
 p.wait_for_timeout(150);expect(home).to_be_empty()
 assert not a.writes; p.close();print('PASS scope, independent delays, same read count, failure and logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ['SAKURA_TEST_ENGINE']=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('parent','athlete','coach'):run(b,role,w,s)
