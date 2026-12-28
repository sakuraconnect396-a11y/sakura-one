"""Read-only check of subject labels at all family attendance actions; fictional API only."""
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta184_calendar_attendance_receipt_browser import mount,open_event,API
from diary_calendar_browser import fixture
from pathlib import Path
ROOT=Path(sys.argv[1]).resolve()
BASELINE='--baseline' in sys.argv

def run(browser,role):
 p,a,cal=mount(browser,role)
 up=cal.locator('.upcoming97')
 expect(up).to_be_visible()
 p.locator('#homeTab45').click();p.locator('#familyQuickV1 [data-home-action=attendance]').click()
 expect(up).to_have_attribute('open','')
 badge=up.locator('summary [data-attendance-scope240]')
 if BASELINE:
  expect(badge).to_have_count(0);p.close();print('BASELINE: home attendance scrolls to an unnamed list',role,flush=True);return
 def label(loc,name):
  expect(loc).to_be_visible();expect(loc).to_contain_text('対象選手：'+name);expect(loc.locator('small')).to_be_visible()
 label(badge,'架空 Ａ');team=badge.locator('small').inner_text();assert team
 open_event(cal,'架空の朝練')
 box=cal.locator('.absence90[data-event97=e1]');label(box.locator('[data-attendance-scope240]'),'架空 Ａ')
 expect(box.locator('[data-attendance-scope240] small')).to_have_text(team)
 panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope > summary').click()
 form=panel.locator('form').filter(has_text='架空の朝練')
 label(form.locator('[data-attendance-scope240]'),'架空 Ａ');expect(form.locator('[data-attendance-scope240] small')).to_have_text(team)
 if role=='parent':
  child=p.locator('#member22 select[data-child-team="fixture-team"]');child.select_option('sibling')
  sibling=child.locator('option:checked').inner_text();assert sibling!='架空 Ａ' and len(sibling)>30
  label(up.locator('summary [data-attendance-scope240]'),sibling)
  expect(up.locator('summary [data-attendance-scope240] small')).to_have_text(team)
  expect(cal.locator('[data-attendance-scope240]').filter(has_text='架空 Ａ')).to_have_count(0)
  expect(box).to_have_count(0)
 assert not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('[data-attendance-scope240]')).to_have_count(0);p.close()
 print('PASS exact subject/team on home jump, daily action and separate list, sibling/logout, no writes',role,flush=True)

def coach(browser):
 p=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 a=API('coach');cal=fixture(p,a,ROOT,True)
 expect(cal.get_by_label('選手の表示')).to_be_visible();expect(cal.locator('.upcoming97')).to_have_count(0)
 expect(cal.locator('[data-attendance-scope240]')).to_have_count(0)
 assert not a.writes;p.close();print('PASS coach aggregate scope unchanged',flush=True)

with sync_playwright() as pw:
 engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
 with getattr(pw,engine).launch(**opts) as b:
  for role in ('athlete','parent'):run(b,role)
  if not BASELINE:coach(b)
