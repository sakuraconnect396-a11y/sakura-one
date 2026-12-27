"""Isolated beta candidate UI with fictional scoped RPC fixture; no live calls."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class Lessons(Store):
 def __init__(self):super().__init__();self.lessons={};self.writes=[];self.missing=False;self.fail_after=False;self.revoked=False
class LessonAPI(API):
 def respond(self,route):
  url=urlsplit(route.request.url);m=route.request.method;s=self.store
  if url.path.startswith('/rest/v1/rpc/lesson_'):
   assert m=='POST'
   if s.missing:return route.fulfill(status=404,json={'code':'PGRST202'})
   d=route.request.post_data_json;assert d['p_team']=='fixture-team'
   def allowed(r):return self.role=='coach' or (r['athlete_id']=='a' and not (self.role=='parent' and s.revoked))
   def copy(r):return dict(r,role=self.role)
   if url.path.endswith('lesson_bookings_read_v1'):
    return route.fulfill(json=[copy(r) for r in s.lessons.values() if allowed(r) and (not d['p_athlete'] or r['athlete_id']==d['p_athlete'])])
   if url.path.endswith('lesson_booking_read_one_v1'):
    r=s.lessons.get(d['p_id']);return route.fulfill(json=copy(r) if r and allowed(r) else None)
   assert url.path.endswith('lesson_booking_write_v1')
   id=d['p_id'];action=d['p_action'];s.writes.append((self.role,action,id))
   if action in ('create','create_confirmed'):
    assert self.role=='coach' and d['p_athlete']=='a'
    if id in s.lessons:return route.fulfill(json=copy(s.lessons[id]))
    r=dict(id=id,team_id='fixture-team',athlete_id=d['p_athlete'],athlete_name='架空 Ａ',options=d['p_options'],location=d['p_location'],detail=d['p_detail'],state='confirmed' if action=='create_confirmed' else 'open',choice=1 if action=='create_confirmed' else None,starts_at=d['p_options'][0]['start'] if action=='create_confirmed' else None,ends_at=d['p_options'][0]['end'] if action=='create_confirmed' else None,revision=1);s.lessons[id]=r
   else:
    r=s.lessons[id];assert allowed(r)
    if r['revision']!=d['p_revision']:return route.fulfill(status=409,json={'code':'40001'})
    if action=='request':
     assert self.role in ('athlete','parent');r.update(state='requested',choice=d['p_choice'])
    elif action=='confirm':
     assert self.role=='coach' and r['choice']==d['p_choice'];o=r['options'][r['choice']-1];r.update(state='confirmed',starts_at=o['start'],ends_at=o['end'])
    elif action=='cancel':
     assert self.role=='coach';r.update(state='cancelled',starts_at=None,ends_at=None)
    else:raise AssertionError(action)
    r['revision']+=1
   if s.fail_after:
    s.fail_after=False;return route.fulfill(status=503,json={})
   return route.fulfill(json=copy(r))
  return super().respond(route)
def mount(b,role,s):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('dialog',lambda d:d.accept())
 a=LessonAPI(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 cal.get_by_role('button',name='翌月',exact=True).click()
 cal.locator('[data-log-date="2027-01-10"]').click()
 panel=cal.locator('.private-lesson-panel-v1')
 return p,cal,panel
def main(b):
 s=Lessons()
 pc,cc,c=mount(b,'coach',s)
 expect(c.get_by_role('button',name='この日に個人レッスンを登録')).to_be_visible()
 c.get_by_role('button',name='この日に個人レッスンを登録').click()
 f=c.locator('form.lesson-editor-v1')
 f.get_by_label('対象選手').select_option('a');f.get_by_label('場所').fill('架空競技場');f.get_by_label('内容・備考').fill('架空個別指導')
 expect(f.get_by_label('日付')).to_have_value('2027-01-10')
 f.get_by_role('button',name='候補日時を追加').click()
 f.get_by_label('日付').last.fill('2027-01-11');f.get_by_label('開始').last.fill('19:00');f.get_by_label('終了').last.fill('20:00')
 # Lost acknowledgement must read exact ID once, never resend.
 s.fail_after=True;f.get_by_role('button',name='候補日時を提示する').click()
 expect(c.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 expect(f).to_have_count(0);assert len(s.writes)==1
 expect(cc.locator('[data-lesson-marker-v1]')).to_have_count(0)
 pp,cp,p=mount(b,'parent',s)
 expect(p.get_by_text('希望日時の未回答',exact=True)).to_be_visible()
 if os.environ.get('SAKURA_LESSON_PREVIEW'):p.screenshot(path=os.environ['SAKURA_LESSON_PREVIEW'])
 expect(p.get_by_role('button',name='この日に個人レッスンを登録')).to_have_count(0)
 p.get_by_role('button',name='この日時を希望').last.click()
 expect(p.get_by_text('コーチの承認待ち',exact=True)).to_be_visible()
 assert len(s.writes)==2
 expect(cp.locator('[data-lesson-marker-v1]')).to_have_count(0)
 c.get_by_role('button',name='再読み込み',exact=True).click()
 expect(c.get_by_role('button',name='希望日時で確定する')).to_be_visible()
 c.get_by_role('button',name='希望日時で確定する').click()
 expect(c.get_by_text('予約確定',exact=True)).to_be_visible()
 expect(cc.locator('[data-log-date="2027-01-11"] [data-lesson-marker-v1]')).to_contain_text('個人レッスン')
 expect(cc.locator('[data-log-date="2027-01-11"] .lesson-start-v1')).to_have_text('19:00')
 assert len(s.writes)==3
 pa,ca,a=mount(b,'athlete',s)
 expect(a.get_by_text('予約確定',exact=True)).to_be_visible()
 expect(a.get_by_role('button',name='取り消す')).to_have_count(0)
 expect(ca.locator('[data-log-date="2027-01-11"] [data-lesson-marker-v1]')).to_contain_text('個人レッスン')
 p.get_by_role('button',name='再読み込み',exact=True).click()
 expect(cp.locator('[data-log-date="2027-01-11"] [data-lesson-marker-v1]')).to_contain_text('個人レッスン')
 for page,cal,role in [(pc,cc,'coach'),(pa,ca,'athlete'),(pp,cp,'parent')]:
  top=cal.locator('[data-log-date="2027-01-11"] [data-lesson-marker-v1]')
  lower=cal.locator('[data-lesson-daily-v1="2027-01-11"]')
  for memo in (top,lower):
   expect(memo).to_have_text('個人レッスン 19:00')
   expect(cal.get_by_text('架空個別指導',exact=False)).to_have_count(0)
   memo.click()
   box=page.get_by_role('dialog',name='個人レッスンの詳細')
   for text in ('架空 Ａ','場所：架空競技場','内容：架空個別指導'):
    expect(box.get_by_text(text,exact=True)).to_be_visible()
   expect(box.get_by_role('button',name='変更する')).to_have_count(1 if role=='coach' else 0)
   expect(box.get_by_role('button',name='取り消す')).to_have_count(1 if role=='coach' else 0)
   box.get_by_role('button',name='閉じる').click()
  assert len(s.writes)==3
  print('PASS top and daily lesson memos, private detail on tap only',role,flush=True)
 pp.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
 expect(p.get_by_text('架空個別指導')).to_have_count(0)
 expect(cp.locator('[data-lesson-marker-v1]')).to_have_count(0)
 expect(cp.locator('[data-lesson-daily-v1]')).to_have_count(0)
 # Revoke after rendering, before opening. The old list must not supply details.
 pp.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 expect(cp.locator('[data-lesson-daily-v1]')).to_have_count(1)
 s.revoked=True
 cp.locator('[data-lesson-daily-v1]').click()
 expect(cp.locator('[data-lesson-daily-v1]')).to_have_count(0)
 expect(cp.locator('[data-lesson-marker-v1]')).to_have_count(0)
 expect(cp.locator('.lesson-detail-v1')).to_have_count(0)
 expect(cp.get_by_text('架空個別指導',exact=False)).to_have_count(0)
 cc.locator('[data-lesson-daily-v1]').click()
 c.get_by_role('button',name='取り消す').click()
 expect(c.get_by_text('取消済み',exact=True)).to_be_visible()
 expect(cc.locator('[data-lesson-marker-v1]')).to_have_count(0)
 a.get_by_role('button',name='再読み込み',exact=True).click()
 expect(a.get_by_text('取消済み',exact=True)).to_be_visible()
 expect(ca.locator('[data-lesson-marker-v1]')).to_have_count(0)
 expect(ca.locator('[data-lesson-daily-v1]')).to_have_count(0)
 for page in [pc,pp,pa]:
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.locator('#logout20').click();expect(page.locator('.private-lesson-panel-v1')).to_have_count(0);page.close()
 s.missing=True;page,cal,panel=mount(b,'coach',s);expect(panel).to_be_hidden();expect(cal.locator('.schedule-grid037')).to_be_visible();page.close()
 print('PASS coach candidates, parent request, coach approval, athlete/parent calendar, sibling isolation, lost ACK, cancel, logout, missing RPC hidden',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:main(b)
