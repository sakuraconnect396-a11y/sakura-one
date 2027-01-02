"""Actual management entry; synthetic Auth/REST only. No live DB/account."""
import os,sys,re
from datetime import date,timedelta
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI
from training_planner_browser import login
root=Path(sys.argv[1]).resolve()
base='https://sakura-one-beta.sproutingchicory65.chatgpt.site' if "const base='https://ueyiqauadzsghsvwchhj.supabase.co'" in (root/'index.html').read_text() else 'https://example.invalid'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.rows_history=[dict(id=f'log-{i:03}',team_id='fixture-team',athlete_id='a',log_date=str(date(2026,12,20)-timedelta(days=(66-i)//2)),detail=f'【練習種別：ジョグ】\n架空メニュー{i}\n\n【選手の感想】\n架空感想{i}',session_kind='early' if i%2 else 'evening',distance_km=0 if i==65 else None if i==64 else 5.5,duration_minutes=0 if i==65 else None if i==64 else 30,intensity=None if i==64 else 5,times='1000m 3:30' if i==65 else None,training_metric_values=[]) for i in range(65,0,-1)]
  self.history_reads=[];self.audit_reads=[];self.posts=[];self.verifies=[];self.corrections={};self.error=0;self.invalid=None;self.audit_error=0;self.health_failure=False;self.hold_history=False;self.held=None;self.commit=True;self.fail_write=True;self.bad_verify=False
 def selected(self,q):
  return q['team_id'][0][3:],q['athlete_id'][0][3:]
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_members' and sel=='team_id,role':
   assert self.role=='coach';team=q['team_id'][0][3:];return route.fulfill(json=[dict(team_id=team,role='coach')])
  if u.path=='/rest/v1/athletes' and sel=='id,status':
   assert self.role=='coach';team=q['team_id'][0][3:];aid=q['id'][0][3:];return route.fulfill(json=[dict(id=a['id'],status=a['status']) for a in self.athletes[team] if a['id']==aid and a['status']=='active'])
  if u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,log_date,distance_km':
   assert self.role=='coach' and route.request.method=='GET' and q['limit']==['200'] and q['order']==['log_date.asc,id.asc']
   team,ath=self.selected(q);m=re.fullmatch(r'\(log_date.gte.(\d{4}-\d{2}-\d{2}),log_date.lte.(\d{4}-\d{2}-\d{2})\)',q['and'][0]);assert m
   rows=[{k:r[k] for k in ('id','team_id','athlete_id','log_date','distance_km')} for r in self.rows_history if r['team_id']==team and r['athlete_id']==ath and m[1]<=r['log_date']<=m[2]]
   rows.sort(key=lambda r:(r['log_date'],r['id']));off=int(q['offset'][0]);return route.fulfill(json=rows[off:off+200])
  if u.path=='/rest/v1/training_logs' and sel.startswith('id,team_id,athlete_id,log_date,detail,times'):
   assert self.role=='coach' and route.request.method=='GET' and q['limit']==['31'] and q['order']==['log_date.desc,id.desc']
   team,ath=self.selected(q);self.history_reads.append((team,ath,q))
   if self.error:
    code=self.error;self.error=0;return route.fulfill(status=code,json={'code':'42501' if code==403 else '503'})
   if ath!='a' or team!='fixture-team':return route.fulfill(json=[dict(self.rows_history[0],id='other-log',team_id=team,athlete_id=ath,detail='別選手だけの架空日誌')])
   rows=self.rows_history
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
  if u.path=='/rest/v1/training_logs' and sel=='id,team_id,athlete_id,detail,times,distance_km':
   assert self.role=='coach' and route.request.method=='GET' and q['limit']==['2'] and self.selected(q)==('fixture-team','a')
   id=q['id'][0][3:];self.verifies.append(id)
   rows=[{k:r[k] for k in ['id','team_id','athlete_id','detail','times','distance_km']} for r in self.rows_history if r['id']==id]
   if self.bad_verify:rows[0]['athlete_id']='other'
   return route.fulfill(json=rows)
  if u.path=='/rest/v1/training_logs' and sel=='id,log_date,intensity':
   assert self.role=='coach' and route.request.method=='GET';return route.fulfill(json=[])
  if u.path=='/rest/v1/training_targets' and 'training_menus.training_date' in q:
   assert self.role=='coach';team,ath=self.selected(q)
   # Mirror the scoped projection and date filter of the individual-plan read.
   row=dict(team_id=team,athlete_id=ath,training_menus=dict(id='plan-1',team_id=team,training_date=q['training_menus.training_date'][0][4:],detail='架空の個別予定',notes='備考',draft=False))
   return route.fulfill(json=[row] if ath=='a' else [])
  if u.path=='/rest/v1/rpc/read_health_040':
   d=route.request.post_data_json
   if self.health_failure:return route.fulfill(status=503,json={})
   if d['requested']==['diary_fatigue']:return route.fulfill(json=[])
   if d['a']!='a' or d['t']!='fixture-team' or d['requested']==['diary_condition']:return route.fulfill(json=[])
   assert d['requested']==['diary_condition','diary_fatigue','diary_sleep']
   return route.fulfill(json=[dict(id='log-065',field='diary_fatigue',numeric_value=0),dict(id='log-065',field='diary_sleep',numeric_value=7),dict(id='log-065',field='weight',numeric_value=12345),dict(id='log-064',field='diary_fatigue',numeric_value=''),dict(id='unrelated',field='diary_fatigue',numeric_value=999)])
  if u.path=='/rest/v1/training_log_corrections':
   assert self.role=='coach' and route.request.method=='GET';team,ath=self.selected(q);id=q['log_id'][0][3:];self.audit_reads.append(id)
   assert 'team_id,athlete_id,log_id' in sel
   if self.audit_error:code=self.audit_error;self.audit_error=0;return route.fulfill(status=code,json={'code':'42501'})
   return route.fulfill(json=self.corrections.get(id,[]))
  if u.path=='/rest/v1/rpc/correct_training_log':
   d=route.request.post_data_json;assert self.role=='coach' and d['p_team']=='fixture-team' and d['p_athlete']=='a';self.posts.append(d)
   row=next(r for r in self.rows_history if r['id']==d['p_log']);assert d['p_expected']=={k:row[k] for k in ['detail','times','distance_km']}
   if self.commit:
    before={k:row[k] for k in ['detail','times','distance_km']};row.update(detail=d['p_detail'].strip(),times=d['p_times'],distance_km=d['p_distance'])
    self.corrections[d['p_log']]=[dict(id='correction-1',team_id=d['p_team'],athlete_id=d['p_athlete'],log_id=d['p_log'],corrected_at='2026-12-23T16:10:00Z',corrected_by='fictional-coach',reason=d['p_reason'],before_values=before,after_values={k:row[k] for k in before})]
   if self.fail_write:return route.fulfill(status=503,json={})
   return route.fulfill(json='correction-1')
  return super().respond(route)
def mount(b,role='coach'):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,timezone_id='Pacific/Honolulu',service_workers='block');a=API(role)
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname and u.hostname.endswith('.supabase.co'):return a.respond(r)
  if f'{u.scheme}://{u.netloc}'==base:
   f=root/(u.path.lstrip('/') or 'index.html')
   if f.is_file() and f.parent==root:return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  r.abort()
 p.route('**/*',route);p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.goto(base);login(p);return p,a
def panel(p,name):
 card=p.locator('#list21 .rosterCard158, #list21 > section > div > .item').filter(has_text=name)
 card.get_by_text('個別練習・記録',exact=True).click();return card.locator('[data-coach-individual-v1]')
def coach(b):
 p,a=mount(b);p.locator('#adminTab51').click();n=panel(p,'架空 Ａ');cards=n.locator('.coach-diary-history-card-v1');more=n.get_by_role('button',name='以前の日誌を30件表示');refresh=n.get_by_role('button',name='日誌を再取得')
 expect(cards).to_have_count(30);expect(n.locator('summary').filter(has_text='架空の個別予定')).to_be_visible();expect(n.get_by_text('コンディション推移',exact=True)).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 first=cards.first;first.locator(':scope > summary').click();expect(first.get_by_text('実走距離：0 km')).to_be_visible();expect(first.get_by_text('練習時間：0分')).to_be_visible();expect(first.get_by_text('練習前疲労度：0/10')).to_be_visible();expect(first.get_by_text('架空感想65')).to_be_visible();expect(first.get_by_text('タイム：1000m 3:30')).to_be_visible();expect(first).not_to_contain_text('12345');expect(cards.nth(1)).not_to_contain_text('実走距離')
 a.audit_error=403;second=cards.nth(1);second.locator(':scope > summary').click();expect(second.get_by_text('修正権限をご確認ください。')).to_be_visible();expect(second.get_by_role('button',name='記録を修正')).to_be_disabled();expect(cards).to_have_count(30)
 more.press('Enter');expect(cards).to_have_count(60);expect(cards.nth(30)).to_be_focused();assert cards.nth(29).locator('time').get_attribute('datetime')==cards.nth(30).locator('time').get_attribute('datetime');more.click();expect(cards).to_have_count(65);expect(more).to_be_hidden()
 old=cards.last;old.locator(':scope > summary').click();old.get_by_role('button',name='記録を修正').click();form=old.locator('form[data-coach-correction-v1]');form.get_by_label('練習内容').fill('過去の架空日誌を修正');form.get_by_label('修正理由（任意）').fill('架空の修正理由');expect(refresh).to_be_disabled()
 p.locator('#homeTab45').click();p.locator('#adminTab51').click();expect(form.get_by_label('練習内容')).to_have_value('過去の架空日誌を修正')
 # Same account, network lost after committed correction. Exact-ID readback, not a second write.
 form.get_by_role('button',name='修正を保存').click();expect(form.get_by_text('修正結果がまだ確認できません。',exact=False)).to_be_visible();expect(form.get_by_role('button',name='修正を保存')).to_be_disabled();assert len(a.posts)==1 and a.posts[0]['p_log']=='log-001'
 form.get_by_role('button',name='登録内容を確認').click();expect(cards).to_have_count(30);assert a.verifies==['log-001'] and len(a.posts)==1
 more.click();expect(cards).to_have_count(60);more.click();expect(cards.last).to_contain_text('過去の架空日誌を修正');old=cards.last;old.locator(':scope > summary').click();old.get_by_text('修正履歴',exact=True).click();expect(old.get_by_text('架空の修正理由',exact=False)).to_be_visible();expect(old.get_by_text('2026/12/24',exact=False)).to_be_visible()
 # Not committed: verify different value, preserve draft, never auto-resend; explicit cancel refreshes.
 old.get_by_role('button',name='記録を修正').click();form=old.locator('form[data-coach-correction-v1]');form.get_by_label('練習内容').fill('未反映の入力');a.commit=False;form.get_by_role('button',name='修正を保存').click();form.get_by_role('button',name='登録内容を確認').click();expect(form.get_by_text('現在の記録と入力内容が一致しません。',exact=False)).to_be_visible();expect(form.get_by_label('練習内容')).to_have_value('未反映の入力');assert len(a.posts)==2;form.get_by_role('button',name='取消').click();expect(cards).to_have_count(30)
 # Confirmed correction response; exact expected fields and reset, no extra write.
 a.commit=True;a.fail_write=False;first=cards.first;first.locator(':scope > summary').click();first.get_by_role('button',name='記録を修正').click();form=first.locator('form[data-coach-correction-v1]');form.get_by_label('練習内容').fill('確認済みの架空修正');form.get_by_role('button',name='修正を保存').click();expect(cards.first).to_contain_text('確認済みの架空修正');assert len(a.posts)==3
 # Foreign-athlete correction readback is rejected rather than rendered.
 a.commit=False;a.fail_write=True;a.bad_verify=True;first=cards.first;first.locator(':scope > summary').click();first.get_by_role('button',name='記録を修正').click();form=first.locator('form[data-coach-correction-v1]');form.get_by_label('練習内容').fill('不一致の読取確認');form.get_by_role('button',name='修正を保存').click();form.get_by_role('button',name='登録内容を確認').click();expect(cards).to_have_count(0);expect(n.get_by_text('日誌を表示できません。',exact=False)).to_be_visible();assert len(a.posts)==4;a.bad_verify=False;refresh.click();expect(cards).to_have_count(30)
 for kind in ['scope','team','duplicate','boundary','empty']:
  a.invalid=kind;more.click();expect(cards).to_have_count(0);expect(n.get_by_text('日誌を取得できませんでした。',exact=False)).to_be_visible();refresh.click();expect(cards).to_have_count(30)
 for code in [403,503]:
  a.error=code;more.click();expect(cards).to_have_count(0);refresh.click();expect(cards).to_have_count(30)
 a.health_failure=True;more.click();expect(cards).to_have_count(0);a.health_failure=False;refresh.click();expect(cards).to_have_count(30)
 a.hold_history=True;more.click();expect(n.get_by_text('日誌を読み込み中…')).to_be_visible();a.hold_history=False;p.locator('#athleteNameFilter30').fill('架空C');expect(cards).to_have_count(0);other=panel(p,'架空C');expect(other.locator('.coach-diary-history-card-v1')).to_have_count(1);expect(other).to_contain_text('別選手だけの架空日誌')
 r,rows=a.held;r.fulfill(json=rows);expect(cards).to_have_count(0);expect(other).not_to_contain_text('架空メニュー')
 p.locator('#athleteFilterReset30').click();n=panel(p,'架空 Ａ');cards=n.locator('.coach-diary-history-card-v1');expect(cards).to_have_count(30)
 a.hold_history=True;n.get_by_role('button',name='以前の日誌を30件表示').click();expect(n.get_by_text('日誌を読み込み中…')).to_be_visible();a.hold_history=False;p.locator('#team21').select_option('fixture-other-team');other=panel(p,'別チーム選手');expect(other.locator('.coach-diary-history-card-v1')).to_have_count(1);r,rows=a.held;r.fulfill(json=rows);expect(other).not_to_contain_text('架空メニュー')
 p.locator('#team21').select_option('fixture-team');n=panel(p,'架空 Ａ');expect(n.locator('.coach-diary-history-card-v1')).to_have_count(30)
 a.hold_history=True;n.get_by_role('button',name='以前の日誌を30件表示').click();expect(n.get_by_text('日誌を読み込み中…')).to_be_visible();p.locator('#recordsTab49').click();expect(n.locator('.coach-diary-history-card-v1')).to_have_count(0);r,rows=a.held;r.fulfill(json=rows);a.hold_history=False;p.locator('#adminTab51').click();n=panel(p,'架空 Ａ');expect(n.locator('.coach-diary-history-card-v1')).to_have_count(30)
 p.locator('#logout20').click();expect(p.locator('#list21')).to_be_empty();assert len(a.posts)==4;p.close()
 print('PASS coach real management entry: 65 diary records, same-day boundary, details/feeling/health zero, audit 403, edit preserve, committed & uncommitted unknown correction readback, scope/403/503/health failure/child-team-tab/logout')
def role(b,role):
 p,a=mount(b,role);expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('[data-coach-individual-v1]')).to_have_count(0);assert not a.history_reads and not a.posts;p.close()
def demo(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 def route(r):
  u=urlsplit(r.request.url)
  if u.hostname=='fixture.invalid' and u.path=='/demo-coach-diary-history-v1.html':return r.fulfill(path=root/'demo-coach-diary-history-v1.html')
  r.abort();raise AssertionError('unexpected demo network')
 p.route('**/*',route);p.goto('https://fixture.invalid/demo-coach-diary-history-v1.html');p.evaluate("document.documentElement.style.fontSize='125%'")
 cards=p.locator('.card');more=p.get_by_role('button',name='以前の日誌を30件表示');refresh=p.get_by_role('button',name='日誌を再取得')
 expect(cards).to_have_count(30);more.click();expect(cards).to_have_count(60);expect(cards.nth(30)).to_be_focused();more.click();expect(cards).to_have_count(65);expect(more).to_be_hidden()
 cards.last.locator(':scope>summary').click();cards.last.get_by_role('button',name='記録を修正').click();expect(refresh).to_be_disabled();expect(p.get_by_label('選手を選択')).to_be_disabled();cards.last.get_by_role('button',name='取消').click()
 p.get_by_label('選手を選択').select_option('b');expect(cards).to_have_count(2);expect(p.get_by_role('heading',name='架空選手 Bの個人ページ')).to_be_visible();assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');p.close()
 print('PASS no-network coach demo 30/60/65, focus, edit cancel, selected athlete')
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ.get('SAKURA_TEST_CHROMIUM')) as b:
   coach(b);role(b,'athlete');role(b,'parent');demo(b)
