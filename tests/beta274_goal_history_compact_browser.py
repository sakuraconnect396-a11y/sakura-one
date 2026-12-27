"""Existing goal display, long history vs active goals, synthetic three-role tests."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
SHOT=os.environ.get('SAKURA_GOAL_SHOT')
LARGE=os.environ.get('SAKURA_LARGE')=='1'
def run(b,role,all_past=False):
 p=b.new_page(viewport={'width':390 if SHOT or LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 if not SHOT or LARGE:
  size='200%' if LARGE else '125%'
  p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{size}')")
 a=API(role)
 a.goals.extend(dict(id='old-'+str(i),event='1500m',unit='seconds',target=240+i,deadline=f'2026-11-{i+1:02}') for i in range(10))
 if all_past:a.goals=[g for g in a.goals if g['deadline']<'2026-12-20']
 fixture(p,a,ROOT,True)
 p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 cards=dev.locator('.goal-card146');expect(cards).to_have_count(12 if all_past else 14)
 header=dev.get_by_role('heading',name='目標記録・達成率',exact=True)
 next_heading=dev.get_by_role('heading',name='成長レポート' if role=='parent' else '大会標準記録',exact=True)
 if all_past:
  expect(dev.get_by_text('現在挑戦中の目標はありません。',exact=True)).to_be_visible()
  history=dev.locator('[data-goal-history274]')
  expect(history.locator(':scope>summary')).to_contain_text('12件')
  expect(dev.locator('.goal-card146:visible')).to_have_count(0)
  history.locator(':scope>summary').click();expect(dev.locator('.goal-card146:visible')).to_have_count(12)
  expect(next_heading).to_be_visible()
  assert not a.writes
  p.close();print('PASS all-past goals, explicit empty active state, intact history',role,flush=True);return
 assert cards.first.get_attribute('data-goal-state')=='挑戦中'
 assert cards.nth(1).get_attribute('data-goal-state')=='記録待ち'
 goalbox=header.locator('..')
 measure=goalbox.evaluate('x=>Math.round(x.getBoundingClientRect().height)')
 if SHOT:
  header.evaluate("x=>x.scrollIntoView({block:'start'})");p.screenshot(path=SHOT+'-'+role+'.png')
 if BASE:
  assert dev.locator('.goal-card146:visible').count()==14
  print('BASELINE goal section height',role,measure,flush=True);p.close();return
 history=goalbox.locator('[data-goal-history274]');expect(history).to_be_visible()
 expect(history.locator(':scope>summary')).to_contain_text('過去・達成済みの目標（12件）')
 expect(dev.locator('.goal-card146:visible')).to_have_count(2)
 assert measure< (1800 if LARGE else 1300),measure
 whole=cards.all_text_contents()
 history.locator(':scope>summary').click();expect(dev.locator('.goal-card146:visible')).to_have_count(14)
 assert whole==cards.all_text_contents()
 expect(history.locator('.goal-card146').filter(has_text='800m')).to_contain_text('期限内のベスト：2:10.00')
 history.locator(':scope>summary').click();expect(dev.locator('.goal-card146:visible')).to_have_count(2)
 if role=='athlete':
  form=goalbox.locator('form');expect(form.get_by_role('button',name='目標を登録')).to_be_visible()
  form.locator('[name=event]').fill('5000m');form.locator('[name=deadline]').fill('2027-12-31');form.locator('[name=target]').fill('16:30')
  form.get_by_role('button',name='目標を登録').click();expect(cards).to_have_count(15)
  expect(dev.locator('.goal-card146:visible')).to_have_count(3)
  assert len(a.writes)==1 and a.writes[0]['target']==990
 else:
  expect(goalbox.get_by_role('button',name='目標を登録')).to_have_count(0)
  picker=dev.get_by_label('育成記録の選手')
  history.locator(':scope>summary').click()
  picker.select_option('sibling' if role=='parent' else 'c');expect(cards).to_have_count(0);expect(history).to_have_count(0)
  picker.select_option('a');expect(cards).to_have_count(14);expect(dev.locator('.goal-card146:visible')).to_have_count(2)
  assert not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);expect(history).to_have_count(0)
 print('PASS goal section height',role,measure,'active/history count, expand contents, correct scope, registration, logout',flush=True)
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):run(b,role)
   if not BASE:run(b,'parent',all_past=True)
