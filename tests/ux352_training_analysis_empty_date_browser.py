"""Three-role training load analysis: cleared date cannot retain another period."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta275_growth_comparison_browser import API as Base,fixture
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.analysis_reads=[];self.team_reads=[];self.hold=False;self.held=None;self.deny=0
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/read_health_040':
   d=r.request.post_data_json
   if 'resting_hr' in d.get('requested',[]) and 'condition' in d['requested']:
    assert d['t']=='fixture-team' and d['a'] in {'coach':('a','c'),'athlete':('a',),'parent':('a','sibling')}[self.role]
    self.analysis_reads.append(d)
    if self.deny:return r.fulfill(status=self.deny,json={'code':'42501' if self.deny==403 else '503'})
    rows=[dict(field='fatigue',day='2026-12-01',numeric_value=6)] if d['a']=='a' and d['from_date']<='2026-12-01'<=d['through_date'] and self.role!='parent' else []
    if self.hold:self.hold=False;self.held=(r,rows);return
    return r.fulfill(json=rows)
  if u.path=='/rest/v1/training_logs' and q.get('select')==['id,athlete_id,log_date,distance_km,duration_minutes,intensity,session_kind']:
   assert self.role=='coach' and q['team_id']==['eq.fixture-team']
   self.team_reads.append(q)
   return r.fulfill(json=[dict(id='team1',athlete_id='a',log_date='2026-12-01',distance_km=20,duration_minutes=50,intensity=5,session_kind='morning')])
  return super().respond(r)
def run(b,role,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{z}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 analysis=dev.locator('details').filter(has=p.get_by_text('練習負荷とコンディション分析',exact=True))
 analysis.locator(':scope>summary').click()
 end=analysis.get_by_label('集計基準日');start=analysis.get_by_label('期間の開始日');mode=analysis.get_by_label('負荷の集計期間')
 mode.select_option('day');end.fill('2026-12-01')
 distance=analysis.get_by_role('heading',name='距離 km：30.4（1日）',exact=False);expect(distance).to_be_visible()
 expect(analysis.get_by_role('heading',name='疲労 /10：'+('未入力・集計対象外' if role=='parent' else '6（1日）'),exact=False)).to_be_visible()
 before=len(a.analysis_reads);end.fill('');expect(end).to_have_value('')
 if BASE:
  expect(distance).to_be_visible();assert len(a.analysis_reads)==before
  mode.select_option('custom');expect(start).to_be_hidden()
  mode.select_option('day')
 else:
  expect(distance).to_have_count(0)
  msg=analysis.get_by_text('集計基準日を選択してください。',exact=True);expect(msg).to_be_visible()
  assert msg.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)")>=16*z/100
  assert msg.evaluate("(e)=>e.compareDocumentPosition(e.parentNode.querySelector('fieldset'))&Node.DOCUMENT_POSITION_FOLLOWING")
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  mode.select_option('custom');expect(start).to_be_visible();assert len(a.analysis_reads)==before
  mode.select_option('day');expect(start).to_be_hidden()
  assert len(a.analysis_reads)==before
  if os.environ.get('UX352_SCREENSHOT') and role=='parent' and z==200:
   analysis.get_by_text('集計基準日を選択してください。',exact=True).evaluate("e=>e.scrollIntoView({block:'center'})");p.screenshot(path='/tmp/ux352-new.png')
 end.fill('2026-12-01');expect(distance).to_be_visible()
 a.hold=True;end.fill('2026-12-10')
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(25)
 assert a.held
 end.fill('');expect(end).to_have_value('')
 r,rows=a.held;r.fulfill(json=rows);a.held=None;p.wait_for_timeout(150)
 late=analysis.get_by_role('heading',name='距離 km：0（1日）',exact=False)
 if BASE:
  expect(late).to_be_visible()
  print('BASELINE',role,w,z,'clear retains 30.4km, late response shows 0km, custom start invisible',flush=True);p.close();return
 expect(late).to_have_count(0);expect(analysis.get_by_text('集計基準日を選択してください。',exact=True)).to_be_visible()
 # Explicit valid selection recovers; zero remains distinct from absent data.
 end.fill('2026-12-10');expect(late).to_be_visible()
 # Invalid custom period has no prior result.
 end.fill('2026-12-01');expect(distance).to_be_visible()
 mode.select_option('custom');start.fill('2026-12-02')
 expect(analysis.get_by_text('開始日から366日以内の範囲を指定してください。',exact=True)).to_be_visible()
 expect(distance).to_have_count(0)
 start.fill('2026-12-01');expect(distance).to_be_visible()
 for code in (503,403):
  a.deny=code;analysis.get_by_role('button',name='再集計',exact=True).click();expect(analysis.get_by_text('集計できませんでした。',exact=True)).to_be_visible();expect(distance).to_have_count(0)
 a.deny=0;analysis.get_by_role('button',name='再集計',exact=True).click();expect(distance).to_be_visible()
 if role=='coach':
  analysis.get_by_label('負荷の集計対象').select_option('team')
  expect(analysis.get_by_role('heading',name='距離 km：20（1日）',exact=False)).to_be_visible()
  count=len(a.team_reads);end.fill('');expect(analysis.get_by_role('heading',name='距離 km：20（1日）',exact=False)).to_have_count(0)
  assert len(a.team_reads)==count
  analysis.get_by_label('負荷の集計対象').select_option('athlete');end.fill('2026-12-01');expect(distance).to_be_visible()
 if role!='athlete':
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  analysis.locator(':scope>summary').click();mode.select_option('day');end.fill('2026-12-01')
  expect(analysis.get_by_role('heading',name='距離 km：未入力・集計対象外',exact=False)).to_be_visible();expect(distance).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(analysis).to_have_count(0)
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 print('PASS',role,w,z,'no stale value, delayed response ignored, valid custom/recovery, role scope',flush=True)
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for w,z in ((320,125),(390,200)):
     run(b,role,w,z)
