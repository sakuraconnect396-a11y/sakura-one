"""Isolated beta candidate UI with fictional scoped RPC fixture; no live calls."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from beta186_event_roster_browser import Store,API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class Lessons(Store):
 def __init__(self):super().__init__();self.lessons={};self.writes=[];self.missing=False;self.fail_after=False;self.revoked=False;self.calls=[]
class LessonAPI(API):
 def respond(self,route):
  url=urlsplit(route.request.url);m=route.request.method;s=self.store
  if url.path.startswith('/rest/v1/rpc/coach_lesson_'):
   s.calls.append(self.role)
   assert m=='POST'
   if s.missing:return route.fulfill(status=404,json={'code':'PGRST202'})
   if s.revoked:return route.fulfill(status=403,json={'code':'42501'})
   d=route.request.post_data_json;assert d['p_team']=='fixture-team'
   def allowed(r):return self.role=='coach'
   def copy(r):return dict(r,role=self.role)
   if url.path.endswith('coach_lesson_bookings_read_v2'):
    return route.fulfill(json=[copy(r) for r in s.lessons.values() if allowed(r) and (not d['p_athlete'] or r['athlete_id']==d['p_athlete'])])
   if url.path.endswith('coach_lesson_booking_read_one_v2'):
    r=s.lessons.get(d['p_id']);return route.fulfill(json=copy(r) if r and allowed(r) else None)
   assert url.path.endswith('coach_lesson_booking_write_v2')
   id=d['p_id'];action=d['p_action'];s.writes.append((self.role,action,id))
   if action in ('create','create_confirmed'):
    assert self.role=='coach' and d['p_athlete'] in ('a',None) and d['p_title'].strip()
    if id in s.lessons:return route.fulfill(json=copy(s.lessons[id]))
    r=dict(id=id,team_id='fixture-team',athlete_id=d['p_athlete'],athlete_name='架空 Ａ' if d['p_athlete'] else None,title=d['p_title'],options=d['p_options'],location=d['p_location'],detail=d['p_detail'],state='confirmed' if action=='create_confirmed' else 'open',choice=1 if action=='create_confirmed' else None,starts_at=d['p_options'][0]['start'] if action=='create_confirmed' else None,ends_at=d['p_options'][0]['end'] if action=='create_confirmed' else None,revision=1);s.lessons[id]=r
   else:
    r=s.lessons[id];assert allowed(r)
    if r['revision']!=d['p_revision']:return route.fulfill(status=409,json={'code':'40001'})
    if action=='replace_confirmed':
     o=d['p_options'][0]
     r.update(title=d['p_title'],athlete_id=d['p_athlete'],athlete_name='架空 Ａ' if d['p_athlete'] else None,options=[o],location=d['p_location'],detail=d['p_detail'],starts_at=o['start'],ends_at=o['end'])
    elif action=='cancel':
     assert self.role=='coach';r.update(state='cancelled',starts_at=None,ends_at=None)
    else:raise AssertionError(action)
    r['revision']+=1
   if s.fail_after:
    s.fail_after=False;return route.fulfill(status=503,json={})
   return route.fulfill(json=copy(r))
  return super().respond(route)
def mount(b,role,s,enabled=True,api_cls=LessonAPI,select_day=True):
 p=b.new_page(viewport={'width':390 if os.environ.get('SAKURA_MEMO_SHOT') or os.environ.get('SAKURA_LARGE')=='1' else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if os.environ.get('SAKURA_LARGE')=='1' else '100%' if os.environ.get('SAKURA_MEMO_SHOT') else '125%')+"')")
 p.on('dialog',lambda d:d.accept())
 if enabled:p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.dataset.coachMemoV2='enabled')")
 a=api_cls(role,s);cal=fixture(p,a,ROOT,True)
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 cal.get_by_role('button',name='翌月',exact=True).click()
 panel=cal.locator('.private-lesson-panel-v1')
 if role=='coach' and enabled and not s.missing:expect(panel.get_by_role('button',name='この日に予定メモを登録')).to_be_visible()
 if select_day: cal.locator('[data-log-date="2027-01-10"]').click()
 return p,cal,panel
def main(b):
 s=Lessons()
 pc,cc,c=mount(b,'coach',s)
 expect(c.get_by_role('button',name='この日に予定メモを登録')).to_be_visible()
 choice=cc.locator('[data-memo-choice270]');expect(choice).to_be_visible();expect(choice.get_by_role('button',name='チーム予定を登録')).to_be_visible()
 choice.get_by_role('button',name='自分だけの予定メモを登録').click();expect(choice).to_have_count(0)
 f=c.locator('form.lesson-editor-v1')
 f.get_by_label('予定名').fill('個人架空A');f.get_by_label('関連選手（任意）').select_option('a');f.get_by_label('場所').fill('架空競技場');f.get_by_label('メモ').fill('架空個別指導')
 expect(f.get_by_label('日付')).to_have_value('2027-01-10')
 f.get_by_label('開始').fill('17:30')
 s.fail_after=True
 f.get_by_text('保存する').click()
 expect(f).to_have_count(0)
 assert len(s.writes)==1
 top=cc.locator('[data-lesson-marker-v1]')
 lower=cc.locator('[data-lesson-daily-v1="2027-01-10"]')
 box=pc.get_by_role('dialog',name='予定メモの詳細')
 if os.environ.get('SAKURA_MEMO_SHOT'):
  top.evaluate("el=>el.closest('.schedule-grid037').scrollIntoView({block:'start'})");pc.screenshot(path=os.environ['SAKURA_MEMO_SHOT']+'.png')
 for memo in (top,lower):
  expect(memo).to_have_text('17:30 個人架空A')
  memo.tap()
  for text in ('個人架空A','関連選手：架空 Ａ','場所：架空競技場','メモ：架空個別指導'):
   expect(box.get_by_text(text)).to_be_visible()
  box.get_by_text('閉じる').click()
 for role in ('athlete','parent'):
  page,cal,panel=mount(b,role,s)
  expect(panel).to_have_count(0);expect(cal.locator('[data-memo-choice270]')).to_have_count(0)
  expect(page.locator('[data-lesson-marker-v1],[data-lesson-daily-v1]')).to_have_count(0)
  expect(page.get_by_text('個人架空A',exact=False)).to_have_count(0);expect(page.get_by_text('自分だけの予定メモ',exact=True)).to_have_count(0)
  assert set(s.calls)=={'coach'}
  page.close()
 top.click()
 box.get_by_text('変更する').click()
 f.get_by_label('予定名').fill('遠征準備');f.get_by_label('開始').fill('17:45')
 f.get_by_text('保存する').click()
 expect(lower).to_have_text('17:45 遠征準備')
 lower.click()
 box.get_by_text('取り消す').click()
 expect(c.get_by_text('取消済み',exact=False)).to_be_visible()
 expect(top).to_have_count(0)
 expect(lower).to_have_count(0)
 # Both upper/lower offer identical entry choices, existing team draft stays safe.
 cc.locator('[data-daily-date-add252="2027-01-10"]').tap();expect(choice).to_be_visible()
 choice.get_by_role('button',name='チーム予定を登録').tap();teamform=cc.locator('form.schedule-editor037');expect(teamform.locator('[name=start]')).to_have_value('2027-01-10')
 teamform.locator('[name=title]').fill('架空のチーム予定入力中')
 cc.locator('[data-daily-date-add252="2027-01-11"]').tap();expect(teamform.locator('[name=title]')).to_have_value('架空のチーム予定入力中');expect(teamform.locator('[data-calendar-draft252]')).to_be_visible()
 teamform.get_by_role('button',name='閉じる',exact=True).tap()
 cc.locator('[data-daily-date-add252="2027-01-10"]').tap();expect(choice).to_be_visible();choice.get_by_role('button',name='自分だけの予定メモを登録').tap();expect(f.get_by_label('日付')).to_have_value('2027-01-10')
 # Revocation after rows were displayed must remove both stale markers and dialog contents.
 f.get_by_label('予定名').fill('指導外の自由メモ');expect(f.get_by_label('関連選手（任意）')).to_have_value('');f.get_by_label('場所').fill('架空競技場2');f.get_by_label('メモ').fill('失効確認用')
 f.get_by_label('開始').fill('17:30');f.get_by_text('保存する').tap()
 expect(top).to_have_text('17:30 指導外の自由メモ');expect(lower).to_have_text('17:30 指導外の自由メモ')
 assert any(r['title']=='指導外の自由メモ' and r['athlete_id'] is None for r in s.lessons.values())
 assert pc.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 s.revoked=True;top.tap()
 expect(box).to_have_count(0);expect(top).to_have_count(0);expect(lower).to_have_count(0)
 expect(c.get_by_text('閲覧できません。所属をご確認ください。')).to_be_visible()
 pc.close()
 missing=Lessons();missing.missing=True
 pm,cm,m=mount(b,'coach',missing)
 expect(m).to_have_count(1);expect(m).to_be_hidden();expect(cm.locator('[data-memo-choice270]')).to_have_count(0);expect(cm.locator('[data-lesson-marker-v1],[data-lesson-daily-v1]')).to_have_count(0)
 pm.close()
 # Exact published default is OFF, even with an available synthetic server.
 off=Lessons();po,co,mo=mount(b,'coach',off,False);expect(mo).to_have_count(0);expect(co.locator('[data-memo-choice270]')).to_have_count(0);assert not off.calls and not off.writes;po.close()
 print('PASS coach CRUD, both calendars with touch, lost acknowledgement, no athlete/parent UI or requests, revocation removes stale details, missing RPC hides feature')
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:main(b)
