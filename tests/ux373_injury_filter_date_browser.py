"""Three synthetic roles: injury date filter survives retry within the same athlete."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta291_injury_history_compact_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
def run(b,role,width,scale):
 p=b.new_page(viewport={'width':width,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);fixture(p,a,ROOT,True)
 p.locator('#recordsTab49').click();dev=p.locator('#development038');dev.locator(':scope>summary').click();dev.get_by_role('button',name='怪我・体調',exact=True).click()
 cards=dev.locator('.injury-card149');status=dev.get_by_label('記録された回復状況');date=dev.locator('input[name=injuryThrough]')
 expect(cards).to_have_count(10);status.select_option('rehab')
 expect(dev.get_by_text('15件 / 全45件',exact=True)).to_be_visible()
 reads=len(a.reads)
 date.fill('2026-11-06')
 expect(status).to_be_enabled()
 expect(status).to_have_value('all' if BASE else 'rehab')
 expect(dev.get_by_text('37件 / 全37件' if BASE else '13件 / 全37件',exact=True)).to_be_visible()
 print('BASE' if BASE else 'NEW',role,width,scale,'date status',status.input_value(),flush=True)
 assert len(a.reads)==reads+1
 if BASE:status.select_option('rehab')
 assert all(x=='rehab' for x in cards.evaluate_all('(xs)=>xs.map(x=>x.dataset.injuryStatus)'))
 # A missing date and a failed refresh clear stale data, not the same-athlete filter.
 date.fill('');expect(cards).to_have_count(0);expect(status).to_be_disabled()
 expect(status).to_have_value('all' if BASE else 'rehab')
 assert len(a.reads)==reads+1
 a.fail=True;date.fill('2026-11-06');expect(dev.get_by_text('怪我の記録を取得できませんでした。')).to_be_visible()
 expect(cards).to_have_count(0);expect(status).to_be_disabled()
 dev.get_by_role('button',name='怪我の記録を読み直す').click()
 expect(status).to_be_enabled();expect(status).to_have_value('all' if BASE else 'rehab')
 expect(dev.get_by_text('37件 / 全37件' if BASE else '13件 / 全37件',exact=True)).to_be_visible()
 assert len(a.reads)==reads+3
 if not BASE:
  expect(cards).to_have_count(10);dev.get_by_role('button',name='さらに20件を表示').click();expect(cards).to_have_count(13)
  assert all(x=='rehab' for x in cards.evaluate_all('(xs)=>xs.map(x=>x.dataset.injuryStatus)'))
 if role!='athlete':
  picker=dev.get_by_label('育成記録の選手');picker.select_option('sibling' if role=='parent' else 'c')
  expect(cards).to_have_count(0);expect(dev.get_by_text('未共有・未入力です。',exact=True)).to_be_visible()
  expect(status).to_have_value('all')
  picker.select_option('a');expect(cards).to_have_count(10);expect(status).to_have_value('all')
 if role=='parent':expect(dev.get_by_role('button',name='経過を記録')).to_have_count(0)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close()
 print('PASS date/retry/scope/no writes',role,width,scale,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for width,scale in ((320,125),(390,200)):run(b,role,width,scale)
