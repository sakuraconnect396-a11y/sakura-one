"""Unsent goal input, actual screen with isolated synthetic API."""
import os,sys
from playwright.sync_api import sync_playwright,expect
from ux332_goal_save_readback_browser import API,ROOT
from diary_calendar_browser import fixture
from training_planner_browser import login
BASE='--baseline' in sys.argv
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038')
 def open_dev():
  dev.locator(':scope>summary').click()
  dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 open_dev()
 box=dev.get_by_role('heading',name='目標記録・達成率',exact=True).locator('..')
 cards=box.locator('.goal-card146');expect(cards).to_have_count(4)
 form=box.locator('form');submit=form.get_by_role('button',name='目標を登録',exact=True)
 refresh=dev.get_by_role('button',name='育成記録を更新',exact=True)
 retry=dev.get_by_role('button',name='育成記録を再取得',exact=True)
 def fields(values):
  for name,value in values.items():
   x=form.locator('[name='+name+']')
   if name=='unit':x.select_option(value)
   else:x.fill(value)
 def verify(values):
  for name,value in values.items():expect(form.locator('[name='+name+']')).to_have_value(value)
 empty=dict(event='',unit='seconds',target='',deadline='')
 if role!='athlete':
  expect(submit).to_have_count(0);refresh.click();expect(cards).to_have_count(4);expect(submit).to_have_count(0);assert not a.writes
  p.close();print('PASS view-only refresh',role,w,s,flush=True);return
 original=dict(event='5000m',unit='seconds',target='16分30秒',deadline='2027-12-31')
 fields(original);before=a.goal_reads
 refresh.click()
 if BASE:
  verify(empty);assert a.goal_reads==before+1 and not a.writes
  print('BASELINE unsent 3 fields cleared by refresh',role,w,s,flush=True);p.close();return
 verify(original);expect(form.locator('[role=status]')).to_contain_text('未登録の入力を保持')
 assert a.goal_reads==before+1 and not a.writes
 # An incomplete/invalid draft and changed unit also survive, without submitting.
 draft=dict(event='走幅跳',unit='meters',target='6.',deadline='')
 fields(draft);a.fail_read=503;refresh.click();expect(retry).to_be_visible();expect(form).to_have_count(0)
 a.fail_read=0;retry.click();verify(draft)
 expect(form.locator('[name=target]')).to_have_attribute('inputmode','decimal')
 assert not a.writes
 # Explicit denial clears the old draft and exposes no form while denied.
 a.fail_read=403;refresh.click();expect(retry).to_be_visible();expect(form).to_have_count(0)
 a.fail_read=0;retry.click();verify(empty)
 fields(original);refresh.click();verify(original)
 a.mode='success';submit.click();expect(cards).to_have_count(5);verify(empty)
 assert len(a.writes)==1 and a.writes[0]['target']==990
 # A refresh never opens or overwrites an unresolved registration.
 fields(original);a.mode='not_committed';submit.click()
 pending=box.locator('[data-goal-pending-ux332]');expect(pending).to_be_visible()
 refresh.click();expect(pending).to_contain_text('同じ内容の新しい目標は確認できませんでした')
 expect(submit).to_be_hidden();assert len(a.writes)==2
 p.locator('#logout20').click();expect(form).to_have_count(0)
 login(p);p.locator('#recordsTab49').click();open_dev();verify(empty);assert len(a.writes)==2
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS exact raw draft, incomplete values, 503/403, explicit save, pending safeguard, logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
