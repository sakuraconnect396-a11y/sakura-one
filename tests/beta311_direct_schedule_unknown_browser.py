"""Single schedule writes: unknown response never replays blindly (synthetic only)."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.writes=[];self.own=[];self.common=[];self.checks=[];self.commit=True;self.fail=False;self.bad=False;self.deny=False;self.hold=False;self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path in ('/rest/v1/team_events','/rest/v1/athlete_schedule_entries'):
   common=u.path.endswith('team_events');rows=self.common if common else self.own
   if m in ('POST','PATCH','DELETE'):
    assert self.role==('coach' if common else 'athlete');d=r.request.post_data_json if m!='DELETE' else {}
    self.writes.append((m,d))
    if self.deny:return r.fulfill(status=403,json={'code':'42501'})
    if self.commit:
     if m=='POST':rows.append(dict(d,id='created-'+str(len(self.writes)),**({'cancelled':False} if common else {})))
     elif m=='PATCH':
      row=next(x for x in rows if q['id']==['eq.'+x['id']]);row.update(d)
     else:rows[:]=[x for x in rows if q['id']!=['eq.'+x['id']]]
    if self.hold:self.held=r;return
    return r.fulfill(status=503,json={})
   if m=='GET' and q.get('limit')==['51']:
    assert self.role==('coach' if common else 'athlete') and q['team_id']==['eq.fixture-team']
    if not common:assert q['athlete_id']==['eq.a']
    self.checks.append(q)
    if self.fail:return r.fulfill(status=503,json={})
    found=[x for x in rows if all(q.get(k) in (None,['eq.'+str(x.get(k))]) for k in ('id','title','kind','event_type','start_date','event_date'))]
    if self.bad and found:found=[dict(found[0],team_id='other-team')]
    return r.fulfill(json=found)
   # Calendar list fixture; keep all unrelated API paths in original base.
   if m=='GET' and (not common and q.get('select')==['*'] or common and 'calendar_discipline' in q.get('select',[''])[0]):
    return r.fulfill(json=rows if q.get('team_id')==['eq.fixture-team'] else [])
  return super().respond(r)
def mount(b,role,w,scale,seed=False):
 p=b.new_page(viewport={'width':w,'height':820},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(scale)+"%')")
 a=API(role)
 if seed:
  a.common=[dict(id='team-existing',team_id='fixture-team',title='架空既存合宿',event_type='camp',event_date='2026-12-18',end_date='2026-12-18',start_time='09:00:00',end_time='10:00:00',location='架空会場',notes=None,cancelled=False,attendance_required=True,calendar_location_id=None,calendar_closure=False,calendar_discipline=None,calendar_goal=None)]
  a.own=[dict(id='own-existing',team_id='fixture-team',athlete_id='a',title='架空既存個人予定',kind='other',start_date='2026-12-18',end_date='2026-12-18',start_time='09:00:00',end_time='10:00:00',location='架空会場',notes=None,discipline=None,goal=None)]
 cal=fixture(p,a,ROOT,True);return p,a,cal
def edit(cal,role):
 if role=='coach':
  cal.get_by_role('button',name='予定を作成',exact=True).click()
 else:cal.get_by_role('button',name='予定を追加',exact=True).click()
 f=cal.locator('form.schedule-editor037')
 if role=='coach':
  f.get_by_role('button',name='大会',exact=True).click()
 else:f.get_by_label('予定の種類').select_option('competition')
 f.locator('[name=title]').fill('架空単独大会');f.locator('[name=start]').fill('2026-12-18')
 return f,f.get_by_role('button',name='保存して公開する' if role=='coach' else '予定を保存',exact=True)
def run(b,role,w,scale):
 p,a,cal=mount(b,role,w,scale)
 if role=='parent':
  expect(cal.get_by_role('button',name='予定を追加',exact=True)).to_be_hidden();assert not a.writes;p.close();return
 f,save=edit(cal,role);save.click()
 if BASE:
  expect(f.get_by_text('予定を保存できませんでした。')).to_be_visible();expect(save).to_be_enabled()
  save.click();p.wait_for_timeout(300);assert len(a.writes)==2
  print('BASELINE direct calendar retry after committed unknown',role,flush=True);p.close();return
 pending=cal.locator('[data-direct-schedule-pending311]')
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 expect(f.locator('[name=title]')).to_have_value('架空単独大会');assert f.evaluate("x=>x.inert") and len(a.writes)==1
 p.locator('#homeTab45').click();p.locator('#scheduleTab49').click();expect(pending).to_be_visible()
 check=pending.get_by_role('button',name='最新の予定を確認');a.fail=True;check.click()
 expect(pending.get_by_text('最新の予定を取得できませんでした。',exact=False)).to_be_visible();a.fail=False;a.bad=True;check.click()
 expect(pending.get_by_text('最新の予定を取得できませんでした。',exact=False)).to_be_visible();a.bad=False;check.click()
 expect(pending.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible()
 expect(pending.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 assert len(a.writes)==1
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden();assert len(a.writes)==1
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.locator('#logout20').click();expect(pending).to_have_count(0);p.close()
 print('PASS direct schedule write unknown, read-only check, scope rejection, tab and logout',role,w,scale,flush=True)
def update_remove(b,role):
 p,a,cal=mount(b,role,320,125,True);name='架空既存合宿' if role=='coach' else '架空既存個人予定'
 cal.locator('[data-log-date="2026-12-18"]').click()
 card=cal.locator('.schedule-row037').filter(has_text=name).first
 expect(card).to_be_visible();card.get_by_role('button',name='編集',exact=True).click()
 f=cal.locator('form.schedule-editor037');expect(f.locator('[name=title]')).to_have_value(name)
 f.locator('[name=title]').fill('架空変更');f.get_by_role('button',name='予定を保存',exact=True).click()
 pending=cal.locator('[data-direct-schedule-pending311]');expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 pending.get_by_role('button',name='最新の予定を確認').click();expect(pending.get_by_text('関連する予定候補：1件',exact=True)).to_be_visible()
 assert a.checks[-1]['id']==['eq.team-existing' if role=='coach' else 'eq.own-existing']
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden()
 card=cal.locator('.schedule-row037').filter(has_text='架空変更').first
 expect(card).to_be_visible();p.once('dialog',lambda d:d.accept());card.get_by_role('button',name='中止' if role=='coach' else '削除',exact=True).click()
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible();pending.get_by_role('button',name='最新の予定を確認').click()
 expect(pending.get_by_text('関連する予定候補：'+('1' if role=='coach' else '0')+'件',exact=True)).to_be_visible()
 if role=='coach':expect(pending.get_by_text('中止 ／ 架空変更',exact=False)).to_be_visible()
 assert [m for m,_ in a.writes]==['PATCH','PATCH' if role=='coach' else 'DELETE']
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden()
 p.locator('#logout20').click();p.close();print('PASS exact ID edit and remove unknown, no double request',role,flush=True)
def delayed(b):
 p,a,cal=mount(b,'athlete',320,125);f,save=edit(cal,'athlete');a.hold=True
 with p.expect_request(lambda r:r.method=='POST' and '/rest/v1/athlete_schedule_entries?' in r.url):save.click()
 pending=cal.locator('[data-direct-schedule-pending311]');expect(pending.get_by_text('予定を保存中…')).to_be_visible()
 for _ in range(20):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#homeTab45').click();p.locator('#scheduleTab49').click();expect(pending.get_by_text('予定を保存中…')).to_be_visible()
 a.held.fulfill(status=503,json={});expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 a.commit=False;close=pending.get_by_role('button',name='確認できない場合は入力を閉じる');p.once('dialog',lambda d:d.dismiss());close.click();expect(pending).to_be_visible()
 p.once('dialog',lambda d:d.accept());close.click();expect(pending).to_be_hidden();assert len(a.writes)==1
 p.locator('#logout20').click();p.close();print('PASS delay across tabs and explicit discard; one write',flush=True)
def rejected(b):
 p,a,cal=mount(b,'athlete',320,125);f,save=edit(cal,'athlete');a.deny=True;save.click()
 expect(f.get_by_text('予定を保存できませんでした。')).to_be_visible();expect(save).to_be_enabled()
 expect(cal.locator('[data-direct-schedule-pending311]')).to_be_hidden();expect(f.locator('[name=title]')).to_have_value('架空単独大会')
 a.deny=False;a.commit=False;save.click();pending=cal.locator('[data-direct-schedule-pending311]')
 expect(pending.get_by_text('保存結果を確認できませんでした。',exact=False)).to_be_visible()
 pending.get_by_role('button',name='最新の予定を確認').click();expect(pending.get_by_text('関連する予定候補：0件',exact=True)).to_be_visible()
 expect(pending.get_by_text('保存が確定したことを示すものではありません。',exact=False)).to_be_visible()
 assert len(a.writes)==2 and not a.own
 pending.get_by_role('button',name='確認して閉じる（再送しない）').click();expect(pending).to_be_hidden();assert len(a.writes)==2
 p.locator('#logout20').click();p.close();print('PASS explicit rejection allows correction; uncommitted unknown never auto-resends',flush=True)
with sync_playwright() as pw:
 engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
 with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  for w,scale in ((320,125),(390,200)):
   for role in ('coach','athlete','parent'):run(b,role,w,scale)
  if not BASE:update_remove(b,'coach');update_remove(b,'athlete');delayed(b);rejected(b)
