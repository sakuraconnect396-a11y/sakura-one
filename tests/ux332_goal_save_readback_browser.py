"""Exercise actual goal form under a synthetic lost acknowledgement and readback."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as GoalAPI
from diary_calendar_browser import fixture
from training_planner_browser import login
ROOT=Path(sys.argv[1]).resolve()
class API(GoalAPI):
 def __init__(self,role):
  super().__init__(role);self.mode='committed';self.fail_read=0;self.goal_reads=0;self.held_goal=None
  for g in self.goals:g.update(team_id='fixture-team',athlete_id='a')
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/athlete_goals':
   if m=='GET':
    self.goal_reads+=1
    if self.fail_read:return r.fulfill(status=self.fail_read,json={'code':'42501' if self.fail_read==403 else '503'})
    return r.fulfill(json=self.goals if q.get('team_id')==['eq.fixture-team'] and q.get('athlete_id')==['eq.a'] else [])
   assert m=='POST' and self.role=='athlete'
   d=r.request.post_data_json;assert d['team_id']=='fixture-team' and d['athlete_id']=='a'
   self.writes.append(d)
   if self.mode=='hold':self.held_goal=r;return
   if self.mode=='reject':return r.fulfill(status=409,json={'code':'23505'})
   if self.mode in ('committed','success','duplicate'):
    self.goals.append(dict(d,id=f'new-{len(self.writes)}'))
    if self.mode=='duplicate':self.goals.append(dict(d,id=f'other-{len(self.writes)}'))
   return r.fulfill(status=200 if self.mode=='success' else 503,json=[] if self.mode=='success' else {'code':'503'})
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038')
 def open_dev():
  dev.locator(':scope>summary').click()
  dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 open_dev();box=dev.get_by_role('heading',name='目標記録・達成率',exact=True).locator('..');cards=box.locator('.goal-card146')
 expect(cards).to_have_count(4)
 form=box.locator('form');submit=form.get_by_role('button',name='目標を登録',exact=True)
 if role!='athlete':
  expect(submit).to_have_count(0);expect(box.locator('[data-goal-pending-ux332]')).to_have_count(0)
  picker=dev.get_by_label('育成記録の選手');picker.select_option('sibling' if role=='parent' else 'c');expect(cards).to_have_count(0)
  picker.select_option('a');expect(cards).to_have_count(4);assert not a.writes
  p.close();return
 def enter(event,target):
  form.locator('[name=event]').fill(event);form.locator('[name=deadline]').fill('2027-12-31');form.locator('[name=target]').fill(target)
 enter('5000m','16:30');submit.click()
 if '--baseline' in sys.argv:
  expect(form.get_by_role('status')).to_contain_text('操作を完了できませんでした')
  expect(submit).to_be_enabled();submit.click();expect(form.get_by_role('status')).to_contain_text('操作を完了できませんでした')
  assert len(a.writes)==2 and a.writes[0]==a.writes[1]
  print('BASE identical POST twice after lost acknowledgement',w,s,flush=True);p.close();return
 panel=box.locator('[data-goal-pending-ux332]');check=panel.get_by_role('button',name='登録内容を確認',exact=True)
 expect(panel.get_by_role('status')).to_contain_text('登録結果が確認できません')
 expect(submit).to_be_hidden();assert len(a.writes)==1
 # Even programmatically submitting the still present old form cannot resend.
 form.evaluate("f=>f.dispatchEvent(new Event('submit',{cancelable:true,bubbles:true}))");p.wait_for_timeout(100);assert len(a.writes)==1
 # An unrelated failed reload cannot clear the session-scoped pending request.
 a.fail_read=503;check.click()
 retry=dev.get_by_role('button',name='育成記録を再取得',exact=True);expect(retry).to_be_visible();expect(submit).to_have_count(0)
 a.fail_read=403;retry.click();expect(retry).to_be_visible();expect(submit).to_have_count(0)
 a.fail_read=0;retry.click();expect(panel.get_by_role('status')).to_contain_text('同じ内容の新しい目標が確認できました')
 expect(cards).to_have_count(5);expect(submit).to_be_visible();assert len(a.writes)==1
 # A noncommitted failure retains the input across closing and reopening the screen.
 a.mode='not_committed';enter('800m','2:00');form.locator('[name=deadline]').fill('2026-12-08');submit.click();expect(check).to_be_visible();assert len(a.writes)==2
 dev.locator(':scope>summary').click();expect(cards).to_have_count(0);open_dev()
 expect(panel.get_by_role('status')).to_contain_text('同じ内容の新しい目標は確認できません')
 expect(submit).to_be_hidden();expect(panel).to_contain_text('800m')
 restore=panel.get_by_role('button',name='入力に戻る（再登録は手動）',exact=True)
 p.once('dialog',lambda d:d.dismiss());restore.click();expect(submit).to_be_hidden();assert len(a.writes)==2
 p.once('dialog',lambda d:d.accept());restore.click();expect(submit).to_be_visible();expect(form.locator('[name=event]')).to_have_value('800m');expect(form.locator('[name=target]')).to_have_value('120');assert len(a.writes)==2
 a.mode='success';form.locator('[name=deadline]').fill('2027-12-31');submit.click();expect(cards).to_have_count(6);assert len(a.writes)==3
 # Explicit DB rejection retains ordinary retry; ambiguous duplicate readback never claims success.
 a.mode='reject';enter('100m','12.34');submit.click();expect(form.get_by_role('status')).to_contain_text('同じ内容がすでに登録')
 expect(submit).to_be_visible();assert len(a.writes)==4
 a.mode='duplicate';submit.click();expect(check).to_be_visible();check.click()
 expect(panel.get_by_role('status')).to_contain_text('同じ内容の新しい目標が複数')
 expect(submit).to_be_hidden();expect(restore).to_have_count(0);assert len(a.writes)==5
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);expect(panel).to_have_count(0)
 login(p);p.locator('#recordsTab49').click();open_dev();expect(submit).to_be_visible();expect(cards).to_have_count(8)
 # Old response after a logout cannot mark the new session as pending.
 a.mode='hold';enter('200m','24.5');submit.click()
 for _ in range(100):
  if a.held_goal:break
  p.wait_for_timeout(25)
 assert a.held_goal;expect(panel.get_by_role('status')).to_contain_text('登録処理中')
 p.locator('#logout20').click();expect(panel).to_have_count(0)
 login(p);p.locator('#recordsTab49').click();open_dev();expect(submit).to_be_visible()
 a.held_goal.fulfill(status=503,json={'code':'503'});p.wait_for_timeout(150)
 expect(submit).to_be_visible();expect(panel).to_be_hidden();assert len(a.writes)==6
 p.locator('#logout20').click()
 p.close();print('PASS committed/uncommitted, no resend, 503/403 readback, close/reopen, explicit restore/rejection, ambiguity/logout/relogin/stale',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
