"""Synthetic trip-plan save/readback: no real API requests."""
from pathlib import Path
import os,sys
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]);BASE='--baseline' in sys.argv
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.plan=None;self.mode='lost';self.read_mode='normal';self.writes=[];self.reads314=[];self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/trip_plans_049':
   if m=='GET':
    assert q['team_id']==['eq.fixture-team'];event=q['event_id'][0][3:];self.reads314.append(event)
    row=self.plan if self.plan and self.plan['event_id']==event else None
    if self.read_mode=='wrong':row=dict(team_id='wrong-team',event_id=event,meeting_time=None,meeting_place='架空の別チーム案内',transport='',lodging='',packing='',published=True)
    if self.read_mode=='error':return r.fulfill(status=503,json={})
    if self.read_mode=='deny':return r.fulfill(status=403,json={'code':'42501'})
    if not row or (self.role!='coach' and not row['published'] and self.read_mode!='draft'):return r.fulfill(json=[])
    return r.fulfill(json=[row])
   assert self.role=='coach'
   d=r.request.post_data_json
   if m=='POST':
    assert d['team_id']=='fixture-team';event=d['event_id']
   else:
    assert m=='PATCH' and q['team_id']==['eq.fixture-team'];event=q['event_id'][0][3:]
   self.writes.append((m,event,d.copy()))
   if m=='POST' and self.plan and self.plan['event_id']==event:return r.fulfill(status=409,json={'code':'23505'})
   row=dict(d,team_id='fixture-team',event_id=event)
   if row.get('meeting_time'):row['meeting_time']+=':00'
   if self.mode=='deny':return r.fulfill(status=403,json={'code':'42501'})
   if self.mode=='uncommitted':return r.fulfill(status=503,json={})
   self.plan=row
   if self.mode=='hold':self.held=(r,row);return
   if self.mode=='lost':return r.fulfill(status=503,json={})
   if self.mode=='wrong':return r.fulfill(json=[dict(row,event_id='other-event')])
   return r.fulfill(json=[row])
  return super().respond(r)
def mount(b,role,w,scale,api=None):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=api or API(role);cal=fixture(p,a,ROOT,True)
 # Existing camp spans Dec 9-11. Choose today.
 cal.locator('[data-log-date="2026-12-11"]').click()
 # Use exact summary, rather than nesting other event details.
 card=cal.locator('article.schedule-row037').filter(has_text='架空合宿').locator('details').filter(has_text='遠征・合宿の案内').first
 expect(card).to_be_visible();card.locator(':scope>summary').click()
 return p,a,cal,card
def run(b,role,w,scale):
 a=API(role)
 if role!='coach':a.plan=dict(team_id='fixture-team',event_id='camp',meeting_time='08:15:00',meeting_place='架空集合場所',transport='',lodging='',packing='架空持ち物',published=True)
 p,a,cal,card=mount(b,role,w,scale,a)
 if role=='coach':
  place=card.locator('[name=meeting_place]');save=card.get_by_role('button',name='遠征・合宿の案内を保存')
  expect(place).to_be_visible();place.fill('架空集合場所');card.locator('[name=meeting_time]').fill('08:15');card.get_by_label('出欠登録済みの選手・保護者に公開').check();save.click()
  if BASE:
   expect(card.get_by_text('案内を保存できませんでした。',exact=False)).to_be_visible()
   save.click();expect(card.get_by_text('案内を保存できませんでした。',exact=False)).to_be_visible()
   assert len(a.writes)==2 and a.plan and a.writes[0]==a.writes[1]
   print('BASE committed 503 allowed duplicate POST',flush=True);p.close();return
  check=card.get_by_role('button',name='最新の案内を確認',exact=True)
  expect(check).to_be_visible();expect(save).to_have_count(0)
  assert len(a.writes)==1
  # Closing and opening the card must not unlock a pending request.
  card.locator(':scope>summary').click();expect(check).to_have_count(0)
  card.locator(':scope>summary').click();expect(check).to_be_visible();assert len(a.writes)==1
  p.locator('#homeTab45').click();p.locator('#scheduleTab49').click()
  cal.locator('[data-log-date="2026-12-11"]').click();card.locator(':scope>summary').click()
  expect(check).to_be_visible();assert len(a.writes)==1
  a.read_mode='error';check.click();expect(card.get_by_text('最新の案内を取得できませんでした。',exact=False)).to_be_visible();expect(save).to_have_count(0)
  a.read_mode='wrong';check.click();expect(card.get_by_text('最新の案内を取得できませんでした。',exact=False)).to_be_visible();expect(card.get_by_text('架空の別チーム案内',exact=False)).to_have_count(0)
  a.read_mode='normal';check.click();expect(card.get_by_text('案内の保存内容を確認しました。',exact=True)).to_be_visible();expect(place).to_have_value('架空集合場所');assert len(a.writes)==1
  # Known committed status after wrong ack is not falsely reported as success.
  a.mode='wrong';place.fill('架空変更後');save.click();expect(check).to_be_visible();assert len(a.writes)==2
  check.click();expect(card.get_by_text('案内の保存内容を確認しました。',exact=True)).to_be_visible();expect(place).to_have_value('架空変更後')
  # Unknown but not committed: show current data, keep input for explicit restore.
  a.mode='uncommitted';place.fill('架空未送信復元');save.click();expect(check).to_be_visible()
  check.click();expect(card.get_by_text('送信前の内容と一致しません。',exact=False)).to_be_visible()
  expect(place).to_have_value('架空変更後');restore=card.get_by_role('button',name='送信前の入力に戻す')
  restore.click();expect(place).to_have_value('架空未送信復元')
  a.mode='ok';save.click();expect(card.get_by_text('案内を公開しました。',exact=True)).to_be_visible();assert len(a.writes)==4
  a.mode='deny';place.fill('権限失効');save.click();expect(card.get_by_text('案内を保存できませんでした。',exact=False)).to_be_visible();expect(save).to_have_count(0)
  # Read-only refresh after a definitive rejection; previous confirmed value remains.
  card.get_by_role('button',name='案内を再取得').click();expect(place).to_have_value('架空未送信復元')
  a.mode='hold';place.fill('架空遅延');save.click();expect(card.get_by_text('案内を保存しています…',exact=True)).to_be_visible();assert a.held
  p.locator('#logout20').click();r,row=a.held;r.fulfill(json=[row]);expect(card).to_have_count(0)
  print('PASS scoped ACK, unknown lock, readback, error, restore, definitive reject, logout',role,w,scale,flush=True)
 else:
  expect(card.get_by_text('集合場所：架空集合場所')).to_be_visible()
  assert not a.writes
  card.locator(':scope>summary').click();a.read_mode='wrong';card.locator(':scope>summary').click()
  if BASE:
   expect(card.get_by_text('集合場所：架空の別チーム案内')).to_be_visible()
   print('BASE mismatched trip response shown',role,flush=True)
  else:
   expect(card.get_by_text('案内を取得できませんでした。',exact=True)).to_be_visible()
   expect(card.get_by_text('架空の別チーム案内',exact=False)).to_have_count(0)
   retry=card.get_by_role('button',name='案内を再取得');a.read_mode='normal';retry.click()
   expect(card.get_by_text('集合場所：架空集合場所')).to_be_visible()
   a.plan['published']=False;a.read_mode='draft'
   card.locator(':scope>summary').click();card.locator(':scope>summary').click()
   expect(card.get_by_text('閲覧できる案内はありません。',exact=True)).to_be_visible()
   expect(card.get_by_text('集合場所：架空集合場所')).to_have_count(0)
   expect(card.locator('form')).to_have_count(0);assert not a.writes
   p.locator('#logout20').click();expect(card).to_have_count(0)
   print('PASS member read-only, wrong scope, nonpublic draft, retry/logout',role,w,scale,flush=True)
 p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
