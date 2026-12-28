"""Home and coach planner must not repeat a multi-day event's first start time."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta286_home_practice_notes_browser import API as Base,PREFIX,MENU,DIVIDER,NOTE
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role)
  self.events=[
   dict(self.row('multi','架空の三日間練習','2026-12-20','世田谷',PREFIX+MENU+DIVIDER+NOTE),end_date='2026-12-22',start_time='09:00:00',end_time='15:30:00'),
   dict(self.row('single','架空一日練習','2026-12-27','世田谷',NOTE),start_time='17:00:00',end_time='18:30:00'),
   dict(self.row('unknown','架空時間未設定','2026-12-27','世田谷',None),start_time=None,end_time=None),
   dict(self.row('other','架空他拠点','2026-12-20','横浜',None),end_date='2026-12-22',start_time='10:00:00',end_time='12:00:00')]
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role=='parent':
  cell=cal.locator('[data-log-date="2026-12-21"]')
  expect(cell.locator('[data-preview-title251]')).to_be_visible()
  expect(cell.locator('[data-preview-time251]')).to_have_count(0)
  p.locator('#homeTab45').click();expect(p.locator('#homeMenus45 .homeDay52')).to_have_count(0)
  p.close();print('PASS parent existing calendar no invalid repeated time / no home exposure',w,s,flush=True);return
 p.locator('#homeTab45').click();home=p.locator('#homeMenus45')
 cards=home.locator('.homeDay52').filter(has_text='架空の三日間練習');expect(cards).to_have_count(3)
 first,mid,last=(cards.nth(i) for i in range(3))
 for i,c in enumerate((first,mid,last)):
  expect(c.locator('summary')).to_contain_text(str(20+i))
 if BASE:
  expect(mid.locator('summary')).to_contain_text('09:00')
  expect(last.locator('summary')).to_contain_text('09:00')
  print('BASELINE repeats first-day start in home on days 2 and 3',role,flush=True)
 else:
  expect(first.locator('summary')).to_contain_text('開始09:00');expect(first.locator('summary')).not_to_contain_text('15:30')
  expect(mid.locator('summary')).not_to_contain_text('09:00');expect(mid.locator('summary')).not_to_contain_text('15:30')
  expect(last.locator('summary')).to_contain_text('終了15:30');expect(last.locator('summary')).not_to_contain_text('09:00')
  for c in (first,mid,last):
   c.locator('summary').click();expect(c.get_by_text('期間：2026-12-20〜2026-12-22',exact=False).first).to_be_visible()
   expect(c.get_by_text('備考：'+NOTE,exact=False)).to_be_visible()
  expect(home.locator('.homeDay52').filter(has_text='架空一日練習').locator('summary')).to_contain_text('17:00〜18:30')
  expect(home.locator('.homeDay52').filter(has_text='架空時間未設定').locator('summary')).not_to_contain_text(':00')
  if role=='athlete':expect(home.get_by_text('架空他拠点',exact=False)).to_have_count(0)
 if role=='coach':
  p.locator('#scheduleTab49').click()
  cal=p.locator('#seasonSchedule037');cal.locator('[data-log-date="2026-12-21"]').click()
  cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
  p.locator('#plannerListToggle99').click()
  rows=[p.locator('#training-day-2026-12-'+str(day)+' .planner-menu').filter(has_text='架空の三日間練習') for day in (20,21,22)]
  for row in rows:expect(row).to_have_count(1)
  if BASE:
   expect(rows[1]).to_contain_text('09:00');expect(rows[2]).to_contain_text('09:00')
   print('BASELINE planner repeats initial start time',flush=True)
  else:
   expect(rows[0]).to_contain_text('開始09:00');expect(rows[1]).not_to_contain_text('09:00');expect(rows[1]).not_to_contain_text('15:30');expect(rows[2]).to_contain_text('終了15:30');expect(rows[2]).not_to_contain_text('09:00')
   expect(rows[1]).to_contain_text('期間：2026-12-20〜2026-12-22')
 if not BASE:
  assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  p.locator('#logout20').click();expect(home).to_be_empty()
 p.close();print('PASS home/planner scoped per-day time',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in (('coach','athlete') if BASE else ('coach','athlete','parent')):run(b,role,w,s)
