"""Legacy attendance registration shares the calendar's pending-write guard."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.writes=[];self.events=[];self.checks=[];self.commit=True;self.deny=False;self.bad=False;self.fail=False;self.hold=False;self.held=None;self.success=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_events':
   if r.request.method=='POST':
    assert self.role=='coach';d=r.request.post_data_json;assert d['team_id']=='fixture-team';self.writes.append(d)
    if self.deny:return r.fulfill(status=403,json={'code':'42501'})
    if self.commit:self.events.append(dict(d,id='legacy-'+str(len(self.writes)),cancelled=False,calendar_closure=False,calendar_goal=None,end_time=None))
    if self.hold:self.held=r;return
    if self.success:return r.fulfill(json=[{'id':self.events[-1]['id']}])
    return r.fulfill(status=503,json={})
   if q.get('limit')==['51']:
    assert self.role=='coach' and q['team_id']==['eq.fixture-team'];self.checks.append(q)
    if self.fail:return r.fulfill(status=503,json={})
    rows=[x for x in self.events if all(q.get(k) in (None,['eq.'+str(x.get(k))]) for k in ('id','event_date','event_type','title'))]
    if self.bad and rows:rows=[dict(rows[0],team_id='other-team')]
    return r.fulfill(json=rows)
   if 'calendar_discipline' in q.get('select',[''])[0]:return r.fulfill(json=self.events if q.get('team_id')==['eq.fixture-team'] else [])
  return super().respond(r)
def mount(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':820},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(scale)+"%')")
 a=API(role);cal=fixture(p,a,ROOT,True);return p,a,cal
def legacy(p,title='架空出欠管理大会'):
 d=p.locator('#eventCreate47')
 if d.get_attribute('open') is None:d.locator(':scope>summary').click()
 f=p.locator('#eventForm47')
 # No selected roster; this follows the direct legacy path.
 f.get_by_role('button',name='大会',exact=True).click()
 f.locator('[name=title]').fill(title);f.locator('[name=date]').fill('2026-12-18')
 return f,f.get_by_role('button',name='予定を登録',exact=True)
def run(b,role,w,scale):
 p,a,cal=mount(b,role,w,scale)
 if role!='coach':
  expect(p.locator('#eventForm47')).to_be_hidden();assert not a.writes;p.close();return
 f,save=legacy(p);save.click()
 if BASE:
  expect(p.locator('#eventStatus47')).to_contain_text('登録結果を確認できません')
  expect(save).to_be_enabled();save.click();p.wait_for_timeout(300);assert len(a.writes)==2
  print('BASELINE legacy repeats POST after committed unknown',flush=True);p.close();return
 pending=p.locator('[data-legacy-schedule-pending312]')
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 expect(f.locator('[name=title]')).to_have_value('架空出欠管理大会');assert f.evaluate('x=>x.inert') and len(a.writes)==1
 check=pending.get_by_role('button',name='最新の予定を確認');a.bad=True;check.click()
 expect(pending.get_by_text('最新の予定を取得できませんでした。',exact=False)).to_be_visible()
 a.bad=False;check.click();expect(pending.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 expect(pending.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible()
 assert len(a.writes)==1;pending.get_by_role('button',name='確認して閉じる（再送しない）').click()
 expect(pending).to_be_hidden();assert not f.evaluate('x=>x.inert') and len(a.writes)==1
 p.locator('#logout20').click();expect(pending).to_be_hidden();p.close()
 print('PASS unknown lock, read-only scope check, no duplicate and logout',w,scale,flush=True)
def legacy_to_calendar(b):
 p,a,cal=mount(b,'coach',320,125);f,save=legacy(p);save.click()
 lp=p.locator('[data-legacy-schedule-pending312]');cp=cal.locator('[data-direct-schedule-pending311]')
 expect(lp.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible();expect(cp).to_be_hidden()
 p.locator('#eventCreate47 > summary').click();expect(cp.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible();expect(lp).to_be_hidden()
 cal.get_by_role('button',name='予定を作成',exact=True).click();expect(cal.locator('form.schedule-editor037')).to_have_count(0);assert len(a.writes)==1
 cp.get_by_role('button',name='最新の予定を確認').click();expect(cp.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 cp.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(cp).to_be_hidden()
 p.locator('#eventCreate47 > summary').click();expect(lp).to_be_hidden();expect(f.locator('[name=title]')).to_have_value('');assert not f.evaluate('x=>x.inert') and len(a.writes)==1
 p.locator('#logout20').click();p.close();print('PASS legacy pending prevents calendar replay, check there clears only original input',flush=True)
def calendar_to_legacy(b):
 p,a,cal=mount(b,'coach',320,125);f,_=legacy(p,'架空未保存下書き')
 p.locator('#eventCreate47 > summary').click()
 cal.get_by_role('button',name='予定を作成',exact=True).click();editor=cal.locator('form.schedule-editor037')
 editor.get_by_role('button',name='大会',exact=True).click();editor.locator('[name=title]').fill('架空カレンダー大会');editor.locator('[name=start]').fill('2026-12-18')
 editor.get_by_role('button',name='保存して公開する',exact=True).click()
 cp=cal.locator('[data-direct-schedule-pending311]');lp=p.locator('[data-legacy-schedule-pending312]')
 expect(cp.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 p.locator('#eventCreate47 > summary').click();expect(lp.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible();expect(cp).to_be_hidden()
 assert f.evaluate('x=>x.inert') and editor.evaluate('x=>x.inert') and len(a.writes)==1
 expect(f.locator('[name=title]')).to_have_value('架空未保存下書き')
 lp.get_by_role('button',name='最新の予定を確認').click();expect(lp.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 lp.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(lp).to_be_hidden();expect(editor).to_have_count(0)
 expect(f.locator('[name=title]')).to_have_value('架空未保存下書き');assert not f.evaluate('x=>x.inert') and len(a.writes)==1
 p.locator('#logout20').click();p.close();print('PASS calendar pending prevents attendance replay; unrelated legacy draft retained',flush=True)
def delayed_and_rejected(b):
 p,a,cal=mount(b,'coach',320,125);f,save=legacy(p);a.deny=True;save.click()
 expect(p.locator('#eventStatus47')).to_have_text('予定を登録できませんでした。');assert not f.evaluate('x=>x.inert')
 expect(f.locator('[name=title]')).to_have_value('架空出欠管理大会')
 a.deny=False;a.commit=False;a.hold=True
 with p.expect_request(lambda req:req.method=='POST' and '/rest/v1/team_events?' in req.url):save.click()
 lp=p.locator('[data-legacy-schedule-pending312]');cp=cal.locator('[data-direct-schedule-pending311]')
 expect(lp.get_by_text('予定を保存中…')).to_be_visible()
 for _ in range(20):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#eventCreate47 > summary').click();expect(cp.get_by_text('予定を保存中…')).to_be_visible()
 a.held.fulfill(status=503,json={});expect(cp.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 cp.get_by_role('button',name='最新の予定を確認').click();expect(cp.get_by_text('関連する予定候補：0件',exact=True)).to_be_visible()
 expect(cp.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible()
 assert len(a.writes)==2
 close=cp.get_by_role('button',name='確認できない場合は入力を閉じる')
 p.once('dialog',lambda d:d.dismiss());close.click();expect(cp).to_be_visible()
 p.once('dialog',lambda d:d.accept());close.click();expect(cp).to_be_hidden();assert len(a.writes)==2
 p.locator('#logout20').click();p.close();print('PASS rejection, uncommitted delayed 503, explicit discard and no auto-replay',flush=True)
def practice(b):
 p,a,cal=mount(b,'coach',320,125);panel=p.locator('#eventCreate47');panel.locator(':scope>summary').click();f=p.locator('#eventForm47')
 f.get_by_role('button',name='ジョグ',exact=True).click()
 site=f.locator('[name=calendar_location_id]');expect(site).to_be_enabled();site.select_option('世田谷')
 f.locator('[name=title]').fill('架空単独練習');f.locator('[name=date]').fill('2026-12-18')
 save=f.get_by_role('button',name='予定を登録',exact=True);pending=p.locator('[data-legacy-schedule-pending312]')
 save.click();expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 assert a.writes[-1]['event_type']=='practice' and a.writes[-1]['calendar_location_id']=='世田谷'
 pending.get_by_role('button',name='最新の予定を確認').click();expect(pending.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden();assert len(a.writes)==1
 # Fresh operation remains available on a definite success; prior input is discarded.
 f.get_by_role('button',name='ジョグ',exact=True).click();expect(site).to_be_enabled();site.select_option('世田谷')
 f.locator('[name=title]').fill('架空次の練習');f.locator('[name=date]').fill('2026-12-19')
 a.success=True;save.click();expect(p.locator('#eventStatus47')).to_contain_text('登録しました。')
 expect(pending).to_be_hidden();assert len(a.writes)==2
 p.locator('#logout20').click();p.close();print('PASS ordinary practice, non-competition recovery, fresh success',flush=True)
def team_scope(b):
 p,a,cal=mount(b,'coach',320,125);f,save=legacy(p,'架空元チーム大会');save.click()
 lp=p.locator('[data-legacy-schedule-pending312]');cp=cal.locator('[data-direct-schedule-pending311]');expect(lp).to_be_visible()
 team=p.locator('#team21');team.select_option('fixture-other-team')
 expect(lp).to_be_hidden();expect(cp).to_be_hidden()
 assert not f.evaluate('x=>x.inert')
 team.select_option('fixture-team')
 panel=p.locator('#eventCreate47')
 if panel.get_attribute('open') is None:panel.locator(':scope>summary').click()
 expect(lp.get_by_text('架空元チーム大会',exact=False)).to_be_visible();assert f.evaluate('x=>x.inert')
 lp.get_by_role('button',name='最新の予定を確認').click();expect(lp.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 assert a.checks[-1]['team_id']==['eq.fixture-team'] and len(a.writes)==1
 lp.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(lp).to_be_hidden()
 p.locator('#logout20').click();p.close();print('PASS team switch isolates recovery; returning restores exact source',flush=True)
with sync_playwright() as pw:
 engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
 with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,scale in ((320,125),(390,200)):
   for role in ('coach','athlete','parent'):run(b,role,w,scale)
  if not BASE:legacy_to_calendar(b);calendar_to_legacy(b);delayed_and_rejected(b);practice(b);team_scope(b)
