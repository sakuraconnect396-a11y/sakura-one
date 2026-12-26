"""Authenticated entry with synthetic Auth/REST only; no real data or database writes."""
import os,sys,re
from datetime import date,timedelta
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login,TEST_TIME
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if "const base='https://ueyiqauadzsghsvwchhj.supabase.co'" in (root/'index.html').read_text() else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.read_error=0;self.invalid=None;self.held=None;self.hold_history=False;self.history_calls=[];self.edits=[];self.deletes=[];self.delete_held=None
  self.history_rows=[dict(id=f'log-{i:03}',team_id='fixture-team',athlete_id='a',log_date=str(date(2026,12,20)-timedelta(days=(66-i)//2)),detail=f'【練習種別：ジョグ】\n架空メニュー{i}\n\n【選手の感想】\n架空感想{i}',session_kind='morning' if i%2 else 'evening',distance_km=0 if i==65 else None if i==64 else 5.5,duration_minutes=0 if i==65 else None if i==64 else 30,intensity=None if i==64 else 5,training_metric_values=[]) for i in range(65,0,-1)]
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_logs' and route.request.method=='DELETE':
   assert self.role=='athlete' and q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   id=q['id'][0].removeprefix('eq.');self.deletes.append(id)
   match=[r for r in self.history_rows if r['id']==id];assert len(match)==1 and q['log_date']==['eq.'+match[0]['log_date']]
   self.history_rows.remove(match[0]);self.delete_held=route;return
  if u.path=='/rest/v1/training_logs' and q.get('select',[''])[0].startswith('id,team_id,athlete_id,log_date'):
   assert route.request.method=='GET';assert q['limit']==['31'] and q['order']==['log_date.desc,id.desc'];team=q['team_id'][0];ath=q['athlete_id'][0];assert team=='eq.fixture-team'
   self.history_calls.append(q)
   if self.read_error:
    status=self.read_error;self.read_error=0;return route.fulfill(status=status,json={'code':'42501' if status==403 else '503'})
   if ath=='eq.sibling':return route.fulfill(json=[dict(self.history_rows[0],id='sibling-log',athlete_id='sibling',detail='兄弟だけの架空日誌')])
   assert ath=='eq.a'
   rows=self.history_rows
   if 'or' in q:
    m=re.fullmatch(r'\(log_date.lt.(\d{4}-\d{2}-\d{2}),and\(log_date.eq.\1,id.lt.(log-\d{3})\)\)',q['or'][0]);assert m,q
    rows=[r for r in rows if (r['log_date'],r['id'])<(m[1],m[2])]
   rows=[dict(r) for r in rows[:31]]
   if self.invalid:
    if self.invalid=='scope':rows[0]['athlete_id']='other'
    if self.invalid=='team':rows[0]['team_id']='other'
    if self.invalid=='duplicate':rows[1]=dict(rows[0])
    if self.invalid=='boundary':rows=rows[1:]
    if self.invalid=='empty':rows=[]
    self.invalid=None
   if self.hold_history:self.held=(route,rows);return
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/read_health_040':
   d=route.request.post_data_json
   if self.health_fail:return route.fulfill(status=503,json={})
   if d['a']!='a':return route.fulfill(json=[])
   return route.fulfill(json=[dict(id='log-065',field='diary_fatigue',numeric_value=0),dict(id='log-065',field='diary_sleep',numeric_value=7),dict(id='log-065',field='weight',numeric_value=12345),dict(id='log-064',field='diary_fatigue',numeric_value=''),dict(id='unrelated',field='diary_fatigue',numeric_value=999)])
  if u.path=='/rest/v1/rpc/save_training_session_039':
   d=route.request.post_data_json;assert self.role=='athlete' and d['p_edit'] and d['p_athlete_id']=='a' and d['p_team_id']=='fixture-team';self.edits.append(d)
   for r in self.history_rows:
    if r['id']==d['p_request_id']:r['detail']=d['p_detail'];return route.fulfill(json=d['p_request_id'])
   raise AssertionError('wrong log')
  return super().respond(route)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.clock.set_fixed_time(TEST_TIME);p.goto(base);login(p);p.locator('#recordsTab49').click()
 n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope > summary').click()
 return p,a,n
def parent(b):
 p,a,n=mount(b,'parent');cards=n.locator('.family-diary-card-v1');more=n.get_by_role('button',name='以前の日誌を30件表示');refresh=n.get_by_role('button',name='日誌を再取得')
 expect(cards).to_have_count(30);expect(cards.first).to_contain_text('架空メニュー65');expect(cards.first).to_contain_text('架空感想65');expect(cards.first).to_contain_text('実走距離 0 km');expect(cards.first).to_contain_text('練習時間 0分');expect(cards.nth(1)).not_to_contain_text('実走距離')
 cards.first.locator('.diary-sheet-toggle134').click();cards.first.get_by_text('強度・練習環境など').click();expect(cards.first.get_by_text('練習前疲労度：0/10')).to_be_visible();expect(cards.first).not_to_contain_text('12345');expect(cards.nth(1)).not_to_contain_text('練習前疲労度')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 more.press('Enter');expect(cards).to_have_count(60);expect(cards.nth(30)).to_be_focused()
 assert cards.nth(29).locator('time').first.get_attribute('datetime')==cards.nth(30).locator('time').first.get_attribute('datetime')
 more.click();expect(cards).to_have_count(65);expect(more).to_be_hidden();expect(cards.last).to_contain_text('架空メニュー1');assert len(set(cards.evaluate_all('nodes=>nodes.map(n=>n.dataset.diaryHistoryId)')))==65
 expect(n.get_by_role('button',name='編集',exact=True)).to_have_count(0)
 for shape in ['scope','team','duplicate','boundary','empty']:
  refresh.click();expect(cards).to_have_count(30);a.invalid=shape;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('日誌を取得できませんでした。',exact=False)).to_be_visible()
 refresh.click();expect(cards).to_have_count(30);a.read_error=403;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('日誌を表示できません。',exact=False)).to_be_visible()
 refresh.click();expect(cards).to_have_count(30);a.read_error=503;more.click();expect(cards).to_have_count(0)
 refresh.click();expect(cards).to_have_count(30);a.health_fail=True;more.click();expect(cards).to_have_count(0);a.health_fail=False
 refresh.click();expect(cards).to_have_count(30);a.hold_history=True;more.click();expect(n.get_by_text('日誌を読み込み中…')).to_be_visible()
 a.hold_history=False;sel=p.get_by_label('表示するお子さん');sel.select_option('sibling');new=p.locator('#member22 .family-diary-v1').first;new.locator(':scope > summary').click();expect(new.locator('.family-diary-card-v1')).to_have_count(1);expect(new).to_contain_text('兄弟だけの架空日誌')
 assert a.held; r,rows=a.held;r.fulfill(json=rows);expect(new.locator('.family-diary-card-v1')).to_have_count(1);expect(new).not_to_contain_text('架空メニュー')
 sel.select_option('a');n=p.locator('#member22 .family-diary-v1').first;n.locator(':scope > summary').click();expect(n.locator('.family-diary-card-v1')).to_have_count(30)
 a.hold_history=True;n.get_by_role('button',name='以前の日誌を30件表示').click();expect(n.get_by_text('日誌を読み込み中…')).to_be_visible();p.locator('#homeTab45').click();r,rows=a.held;r.fulfill(json=rows);a.hold_history=False;expect(n.locator('.family-diary-card-v1')).to_have_count(0)
 p.locator('#recordsTab49').click();n.locator(':scope > summary').click();expect(n.locator('.family-diary-card-v1')).to_have_count(30)
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();assert not a.edits;p.close()
 print('PASS parent 65 same-day history, 30/60/65 focus, scope/dup/boundary/403/503/health error, sibling/tab/logout, read only, 320px125%')
def athlete(b):
 p,a,n=mount(b,'athlete');cards=n.locator('.family-diary-card-v1');more=n.get_by_role('button',name='以前の日誌を30件表示');refresh=n.get_by_role('button',name='日誌を再取得')
 expect(cards).to_have_count(30)
 # Opening the editor in the calendar keeps the records details open but
 # hidden. Re-entering Records must reload history without another toggle.
 p.locator('#scheduleTab49').click()
 cal=p.locator('#seasonSchedule037');cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習日誌を書く',exact=True).click()
 expect(cal.locator('[data-entry]')).to_be_visible()
 expect(n).to_have_attribute('open','');expect(n).to_be_hidden()
 p.locator('#recordsTab49').click();expect(cards).to_have_count(30)
 expect(cards.first).to_contain_text('架空メニュー65')
 more.click();expect(cards).to_have_count(60)
 card=cards.nth(30);card.locator('.diary-sheet-toggle134').click();card.get_by_role('button',name='編集',exact=True).click();editor=card.locator('form.diary-history-edit-v1');editor.locator('textarea').first.fill('編集中の架空日誌')
 expect(more).to_be_disabled();expect(refresh).to_be_disabled();before=len(a.history_calls);p.locator('#homeTab45').click();p.locator('#recordsTab49').click();expect(editor.locator('textarea').first).to_have_value('編集中の架空日誌');assert len(a.history_calls)==before
 editor.get_by_role('button',name='取消',exact=True).click();expect(more).to_be_enabled();more.click();expect(cards).to_have_count(65)
 old=cards.last;old.locator('.diary-sheet-toggle134').click();old.get_by_role('button',name='編集',exact=True).click();editor=old.locator('form.diary-history-edit-v1');editor.locator('textarea').first.fill('過去の記録を変更');editor.get_by_role('button',name='変更を保存').click();expect(cards).to_have_count(30);assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-001'
 more.click();expect(cards).to_have_count(60);more.click();expect(cards.last).to_contain_text('過去の記録を変更');assert len(a.edits)==1
 # Unknown deletion response: exact old log selected, pagination locked while pending, no repeat write.
 p.on('dialog',lambda d:d.accept());cards.last.locator('.diary-sheet-toggle134').click();cards.last.get_by_role('button',name='日誌を削除').click();expect(refresh).to_be_disabled();assert a.deletes==['log-001'] and a.delete_held
 a.delete_held.fulfill(status=503,json={});expect(cards.last.get_by_text('削除を確認できませんでした。',exact=False)).to_be_visible();expect(refresh).to_be_enabled()
 refresh.click();expect(cards).to_have_count(30);more.click();expect(cards).to_have_count(60);more.click();expect(cards).to_have_count(64);expect(cards.last).not_to_contain_text('過去の記録を変更');assert a.deletes==['log-001']
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty();p.close()
 print('PASS athlete same-day pages, old-record edit/cancel/save ID, preserve unsaved across tabs, no duplicate save')
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname=='fixture.invalid' and u.path=='/demo-diary-history-v1.html':return r.fulfill(path=root/'demo-diary-history-v1.html')
  r.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',route);p.goto('https://fixture.invalid/demo-diary-history-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 cards=p.locator('article');more=p.get_by_role('button',name='以前の日誌を30件表示')
 expect(cards).to_have_count(30);more.click();expect(cards).to_have_count(60);expect(cards.nth(30)).to_be_focused();more.click();expect(cards).to_have_count(65);expect(more).to_be_hidden()
 p.get_by_role('button',name='日誌を再取得').click();expect(cards).to_have_count(30);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
 print('PASS isolated no-network demo 30/60/65 and focus, reload')
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
   parent(b);athlete(b);demo(b)
