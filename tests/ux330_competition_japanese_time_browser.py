"""Three-role synthetic competition input; Japanese times share goal notation."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta191_competition_event_input_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
VALID=[('100m','１２．３４秒',12.34,'12.34秒'),('1500m','４分３０．１２秒',270.12,'4:30.12'),('マラソン','2時間35分08.125秒',9308.125,'2:35:08.125')]
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 expect(panel.locator('[data-competition-record=r1]')).to_be_visible()
 entry=panel.locator('.competitionEntry165')
 if role=='parent':
  expect(entry).to_have_count(0)
  expect(panel.locator('[data-competition-record=r2]')).to_contain_text('4:30.00')
  assert not a.writes;p.close();print('PASS parent read-only display',w,s,flush=True);return
 def setup(event,name,value):
  if not entry.evaluate('el=>el.open'):entry.locator('summary').click()
  f=entry.locator('form');f.locator('[name=name]').fill(name);f.locator('[name=event]').fill(event);f.locator('[name=result]').fill(value)
  return f
 def submit(f):f.locator('button[type=submit]').click()
 error='大会日・大会名・種目・記録を確認してください。'
 if BASE:
  for event,value,_,_ in VALID:
   f=setup(event,'架空大会',value);submit(f);expect(f.get_by_text(error,exact=True)).to_be_visible();assert not a.writes
  print('BASELINE 3 familiar Japanese time formats rejected',role,w,s,flush=True);p.close();return
 f=setup('1500m','架空大会','4分60秒');expect(f.locator('[name=result]')).to_have_attribute('placeholder','例：4分51.94秒、2:35:08')
 for invalid in ('4分60秒','2時間60分08秒','2時間08秒','1分12.3456秒','0秒','1000001秒','1分2秒追加','-1秒','4:60'):
  f.locator('[name=result]').fill(invalid);submit(f);expect(f.get_by_text(error,exact=True)).to_be_visible();assert not a.writes
 # The notation is never accepted in a non-time field.
 for (event,unit,value) in [('走幅跳','meters','5秒'),('十種競技','points','4500秒')]:
  f=setup(event,'架空単位エラー',value);expect(f.locator('[name=unit]')).to_have_value(unit);submit(f);expect(f.get_by_text(error,exact=True)).to_be_visible();assert not a.writes
 for i,(event,value,seconds,display) in enumerate(VALID):
  f=setup(event,'架空日本語大会'+str(i),value)
  expect(f.locator('[name=unit]')).to_have_value('seconds')
  a.lost=i==2
  submit(f)
  if a.lost:
   verify=f.get_by_role('button',name='登録状況を確認する');expect(verify).to_be_visible()
   assert len(a.writes)==i+1;expect(f.locator('[name=result]')).to_have_value(value)
   verify.click()
  expect(panel.get_by_text('架空日本語大会'+str(i),exact=True)).to_be_visible()
  assert len(a.writes)==i+1 and a.writes[-1]['result_value']==seconds and a.writes[-1]['result_unit']=='seconds',a.writes[-1]
  expect(panel.locator('[data-competition-record="'+a.writes[-1]['id']+'"]')).to_contain_text(display)
 # Old colon/numeric time and other units retain the exact existing behavior.
 for i,(event,value,number,unit) in enumerate([('1500m','4:31.25',271.25,'seconds'),('走幅跳','5.20',5.2,'meters'),('十種競技','4500',4500,'points')]):
  a.lost=False;f=setup(event,'架空従来形式'+str(i),value);submit(f);expect(panel.get_by_text('架空従来形式'+str(i),exact=True)).to_be_visible()
  assert a.writes[-1]['result_value']==number and a.writes[-1]['result_unit']==unit
 assert len(a.writes)==6
 for old in a.original:assert next(x for x in a.records['a'] if x['id']==old['id'])==old
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel.locator('[data-competition-record]')).to_have_count(0)
 p.close();print('PASS Japanese time 3/3, invalid/units, lost ACK exact numeric save, existing formats/logout',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
