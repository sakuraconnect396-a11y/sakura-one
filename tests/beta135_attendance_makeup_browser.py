"""Beta135 exact scoped attendance filters + makeup counts and search."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.writes=[];self.roster_failed=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/event_attendance' and self.role!='coach' and q.get('team_events.attendance_required')==['eq.true']:
   if q['athlete_id']==['eq.sibling']:return r.fulfill(json=[])
   assert q['athlete_id']==['eq.a']
   return r.fulfill(json=[dict(event_id=id,status=status,reason='学校行事' if status=='absent' else None,updated_at='2026-12-09T09:00:00Z',team_events=dict(title=label,event_date=date,end_date=None,event_type='competition',notes=None,calendar_location_id=None)) for id,status,date,label in [('e1','attending','2026-12-11','架空の参加'),('e2','absent','2026-12-12','架空の欠席'),('e3','undecided','2026-12-13','架空の未定')]])
  if u.path=='/rest/v1/team_events' and self.role=='coach' and q.get('select')==['id,title,event_date,end_date,event_type,location,start_time,notes,cancelled,calendar_location_id,calendar_discipline']:
   return r.fulfill(json=[dict(id='ongoing',title='開催中の合宿',event_date='2026-12-10',end_date='2026-12-11',event_type='camp',cancelled=False,location=None)])
  if u.path=='/rest/v1/team_events' and self.role=='coach' and q.get('select')==['id,title,event_date,start_time,location,calendar_location_id']:
   return r.fulfill(json=[dict(id='old',title='欠席した練習',event_date='2026-12-09',location='架空拠点'),dict(id='ongoing',title='振替希望',event_date='2026-12-11',location='架空拠点')])
  if u.path=='/rest/v1/event_attendance' and q.get('event_id')==['eq.ongoing'] and self.role=='coach':
   return r.fulfill(json=[dict(athlete_id=id,status=status,reason='学校行事' if status=='absent' else None,athletes=dict(name=name,status=state)) for id,name,status,state in [('a','架空出席','attending','active'),('b','架空欠席','absent','active'),('c','架空未定','undecided','active'),('d','架空在籍外','absent','withdrawn')]])
  if u.path=='/rest/v1/makeup_requests':
   if self.role=='coach':
    assert q.get('status')==['eq.pending']
    return r.fulfill(json=[dict(id='pending1',athlete_id='a',source_event_id='old',target_event_id='ongoing',status='pending')])
   return r.fulfill(json=[dict(id='req1',source_event_id='practice',target_event_id='target',status='pending'),dict(id='req2',source_event_id='past',target_event_id='target',status='approved'),dict(id='req3',source_event_id='past',target_event_id='already-requested',status='rejected')] if q['athlete_id']==['eq.a'] else [])
  if u.path=='/rest/v1/event_attendance' and r.request.method=='PATCH':
   self.writes.append(r.request.post_data_json);return r.fulfill(status=503,json={})
  return super().respond(r)
def member(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,root,True)
 panel=p.locator('#member22 details.family-attendance-v1').first;panel.locator(':scope > summary').click()
 chips=panel.get_by_role('group',name='出欠状況で絞り込む')
 expect(chips.get_by_role('button',name='すべて 3件')).to_be_visible()
 chips.get_by_role('button',name='欠席 1件').click()
 expect(panel.locator('form:visible')).to_have_count(1);expect(panel.locator('form:visible')).to_contain_text('架空の欠席')
 chips.get_by_role('button',name='未定 1件').click()
 expect(panel.locator('form:visible')).to_have_count(1);expect(panel.locator('form:visible')).to_contain_text('架空の未定')
 chips.get_by_role('button',name='参加予定 1件').click()
 expect(panel.locator('form:visible')).to_have_count(1);expect(panel.locator('form:visible')).to_contain_text('架空の参加')
 assert not a.writes
 chips.get_by_role('button',name='すべて 3件').click();expect(panel.locator('form:visible')).to_have_count(3)
 # A failed save is not counted as a new answer or falsely retained as known.
 form=panel.locator('form').filter(has_text='架空の参加')
 expect(form.locator('.attendance-badge135')).to_have_text('参加予定')
 if role=='athlete':
  form.get_by_label('出欠',exact=True).select_option('undecided')
  expect(chips.get_by_role('button',name='参加予定 1件')).to_be_visible()
  form.get_by_role('button',name='出欠を保存').click()
  expect(form.locator('.attendance-badge135')).to_have_text('確認が必要')
  expect(chips.get_by_role('button',name='確認が必要 1件')).to_be_visible()
  expect(form.get_by_role('button',name='最新の回答を読み直す')).to_be_visible();expect(form.get_by_role('button',name='出欠を保存')).to_be_disabled()
  form.get_by_role('button',name='最新の回答を読み直す').click()
  expect(form.locator('.attendance-badge135')).to_have_text('参加予定')
  assert len(a.writes)==1
 panel.get_by_role('button',name='振替の申請・確認へ').click()
 makeup=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True))
 hist=makeup.get_by_role('group',name='振替の状況で絞り込む')
 expect(hist.get_by_role('button',name='すべて 3件')).to_be_visible()
 hist.get_by_role('button',name='確認待ち 1件').click();expect(makeup.locator('[data-makeup-history]')).to_have_count(1);expect(makeup.locator('[data-makeup-history=req1]')).to_be_visible()
 hist.get_by_role('button',name='承認済み 1件').click();expect(makeup.locator('[data-makeup-history=req2]')).to_be_visible();expect(makeup.locator('[data-makeup-history=req1]')).to_have_count(0)
 hist.get_by_role('button',name='見送り 1件').click();expect(makeup.locator('[data-makeup-history=req3]')).to_be_visible()
 if role=='parent':
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(p.locator('[data-makeup-history=req3]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and len(a.writes)==(1 if role=='athlete' else 0)
 p.close();print('PASS member saved-status filters, makeup status counts, scoped child',role,flush=True)
def coach(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API('coach');fixture(p,a,root,True);p.locator('#adminTab51').click()
 card=p.locator('#eventsList46 > div details').filter(has_text='開催中の合宿').first
 # Actual event list structure varies; select its exact summary.
 card=p.locator('#eventsList46 details').filter(has=p.get_by_text('2026-12-10〜2026-12-11 ／ 開催中の合宿',exact=True)).first
 card.locator(':scope>summary').click()
 expect(card.get_by_text('参加予定 1名 ／ 欠席 1名 ／ 未定 1名',exact=True)).to_be_visible()
 chips=card.get_by_role('group',name='選手の出欠状況で絞り込む')
 chips.get_by_role('button',name='欠席 1名').click();expect(card.locator('.attendance-roster-row135:visible')).to_have_count(1);expect(card.locator('.attendance-roster-row135:visible')).to_contain_text('架空欠席')
 chips.get_by_role('button',name='未定 1名').click();expect(card.locator('.attendance-roster-row135:visible')).to_contain_text('架空未定')
 chips.get_by_role('button',name='現在は在籍外 1名').click();expect(card.locator('.attendance-roster-row135:visible')).to_contain_text('架空在籍外')
 chips.get_by_role('button',name='すべて 4名').click();expect(card.locator('.attendance-roster-row135:visible')).to_have_count(4)
 p.locator('#makeupJump135').click();expect(p.locator('#makeupCoach50')).to_have_attribute('open','')
 search=p.get_by_label('振替申請を検索');expect(search).to_be_visible();search.fill('存在しない名前');expect(p.locator('[data-coach-makeup]')).to_have_count(0)
 search.fill('架空');expect(p.locator('[data-coach-makeup=pending1]')).to_be_visible()
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not a.writes
 p.close();print('PASS coach scoped counts, former excluded, status filter and makeup search',flush=True)
if __name__=="__main__":
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   member(b,'athlete');member(b,'parent');coach(b)
