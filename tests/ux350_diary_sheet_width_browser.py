"""Actual diary calendar + history at mobile font sizes, fixture only."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta134_diary_sheet_browser import Calendar
from diary_calendar_browser import fixture
from diary_history_v1_browser import API as FamilyHistory
from coach_diary_history_v1_browser import API as CoachHistory,panel
from training_planner_browser import login,TEST_TIME
from urllib.parse import urlsplit

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
def new_page(b,w,z):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(z)+"%')")
 return p
def size(row):
 for _ in range(50):
  expect(row.locator('.diary-sheet-menu134')).to_be_visible()
  result=row.evaluate("""e=>{let m=e.querySelector('.diary-sheet-menu134'),t=m.querySelector('.sheet-text134'),v=e.querySelector('.diary-sheet-metric134');return {menu:m.clientWidth,text:t.clientWidth,metric:v.clientWidth,height:e.clientHeight, font:getComputedStyle(t).fontSize, textScroll:t.scrollHeight,textHeight:t.clientHeight}}""")
  if result['menu']>0:return result
  row.page.wait_for_timeout(100)
 raise AssertionError('Diary row never became measurable')
def screenshot(p,row,tag):
 if os.environ.get('UX350_SCREENSHOT'):
  row.evaluate("e=>e.scrollIntoView({block:'center'})");p.wait_for_timeout(150);row.screenshot(path='/tmp/'+tag+'.png')
def calendar(b,role,w,z):
 p=new_page(b,w,z);a=Calendar(role);cal=fixture(p,a,ROOT,True)
 if role=='coach':
  plan=cal.get_by_role('region',name='月の日別練習メニュー（全体）');expect(plan).to_be_visible()
  assert not plan.locator('xpath=..').get_attribute('data-diary-sheet-ux350')
  cal.get_by_label('選手の表示').select_option('a')
 grid=cal.get_by_role('region',name='月の日別練習日誌')
 rows=grid.locator('[data-day="2026-12-11"] [data-diary-calendar-entry]');expect(rows).to_have_count(2)
 first=rows.first;m=size(first);print('calendar',role,w,z,m,flush=True)
 expect(first.locator('.diary-sheet-menu134')).to_contain_text('朝のジョグ30分')
 expect(first.locator('.diary-sheet-metric134')).to_contain_text('5:00/km')
 expect(rows.nth(1).locator('.diary-sheet-metric134')).to_contain_text('0 km')
 if z==200:
  if BASE: assert m['menu']<100 and m['textScroll']>m['textHeight'],m
  else:assert m['menu']>=145 and m['textScroll']<=m['textHeight']+1 and m['metric']>=70,m
  if role=='parent':screenshot(p,first,'ux350-calendar-'+('old' if BASE else 'new'))
 elif z==125:
  assert m['menu']<(125 if BASE else 300),m
  if not BASE:assert m['menu']>=140,m
 else:assert 125<=m['menu']<=140,m
 if not BASE:
  assert first.locator('.diary-sheet-metric134 wbr').count()==1
  assert first.locator('.diary-sheet-metric134 .sheet-text134').inner_text().replace('\n','')=='5:00/km'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),role
 before=len(a.reads)
 first.locator(':scope>summary').click()
 expect(first.get_by_text('架空の朝の感想')).to_be_visible()
 expect(first.get_by_text('タイム：5:00/km')).to_be_visible()
 expect(rows.nth(1).get_by_text('架空の夕方の感想')).to_be_hidden()
 assert len(a.reads)==before
 if role=='coach':
  cal.get_by_label('選手の表示').select_option('');expect(cal.get_by_role('region',name='月の日別練習メニュー（全体）')).to_be_visible()
  expect(grid).to_have_count(0)
 p.close()
def history(b,role,w,z):
 p=new_page(b,w,z);a=CoachHistory(role) if role=='coach' else FamilyHistory(role)
 data=a.rows_history if role=='coach' else a.history_rows
 long_time=('5:00/km '*15).strip()
 data[1]['times']=long_time
 data[0].update(detail='【練習種別：ジョグ】\n朝のジョグ30分\n\n【選手の感想】\n架空の朝の感想',times='5:00/km',distance_km=6)
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==ORIGIN:
   f=ROOT/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==ROOT:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.clock.set_fixed_time(TEST_TIME);p.goto(ORIGIN);login(p)
 if role=='coach':
  p.locator('#adminTab51').click();n=panel(p,'架空 Ａ');cards=n.locator('.coach-diary-history-card-v1');button=':scope>summary'
 else:
  p.locator('#recordsTab49').click();n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope>summary').click();cards=n.locator('.family-diary-card-v1');button='.diary-sheet-toggle134'
 expect(cards).to_have_count(30);row=cards.first;m=size(row);print('history',role,w,z,m,flush=True)
 expect(row.locator('.diary-sheet-menu134')).to_contain_text('朝のジョグ30分');expect(row.locator('.diary-sheet-metric134')).to_contain_text('5:00/km')
 long=cards.nth(1).locator('.diary-sheet-metric134 .sheet-text134');expect(long).to_have_text(long_time);assert long.locator('wbr').count()==0
 if z==200:
  if BASE:assert m['menu']<100,m
  else:assert m['menu']>=100 and m['metric']>=65,m
  if role=='parent':screenshot(p,row.locator(button),'ux350-history-'+('old' if BASE else 'new'))
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),role
 calls=a.history_reads if role=='coach' else a.history_calls
 before=len(calls);row.locator(button).click();expect(row.get_by_text('架空の朝の感想')).to_be_visible()
 if role=='coach':expect(row.get_by_text('タイム：5:00/km')).to_be_visible()
 else:expect(row.locator('.diary-times264').get_by_text('5:00/km',exact=True)).to_be_visible()
 assert len(calls)==before
 if role=='parent':expect(row.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 if role=='athlete':expect(row.get_by_role('button',name='編集',exact=True)).to_be_visible()
 row.locator(button).click()
 if role=='parent':
  p.get_by_label('表示するお子さん').first.select_option('sibling')
  n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope>summary').click()
  expect(n.locator('.family-diary-card-v1')).to_have_count(1);expect(n).to_contain_text('兄弟だけの架空日誌');expect(n).not_to_contain_text('架空の朝の感想')
 p.locator('#logout20').click();expect(p.locator('.family-diary-card-v1,.coach-diary-history-card-v1')).to_have_count(0)
 assert not (a.posts if role=='coach' else a.edits+a.deletes)
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('coach','athlete','parent'):
    for w,z in ((320,100),(320,125),(390,200)):
     calendar(b,role,w,z);history(b,role,w,z)
 print('PASS three roles, calendar and history, detail and scope',flush=True)
