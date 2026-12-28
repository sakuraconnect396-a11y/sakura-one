"""Synthetic calendar attendance receipts, two same-day events and weekly absence."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.mode='wrong-event';self.writes=[];self.absences={};self.attendance_reads=0;self.held=None
  self.attendance_rows=[dict(event_id=i,athlete_id='a',status='attending',reason=None,updated_at='2026-12-09T09:00:00Z',team_events=dict(title=title,event_date='2026-12-11',end_date=None,event_type='practice',notes=None,location='架空会場',calendar_location_id=None,start_time=time)) for i,title,time in [('e1','架空の朝練','08:00:00'),('e2','架空の夕練','17:00:00')]]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/practice_week_090' and self.role!='coach':
   if q.get('athlete_id')==['eq.sibling']:return r.fulfill(json=[])
   return r.fulfill(json=[dict(team_id='fixture-team',athlete_id='a',course='free',days=127,age_band='secondary_plus',revision='fixture-week')])
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.role!='coach':
   if q.get('athlete_id')==['eq.sibling']:return r.fulfill(json=[])
   assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a'];self.attendance_reads+=1;return r.fulfill(json=self.attendance_rows)
  if u.path=='/rest/v1/event_attendance' and method=='PATCH':
   d=r.request.post_data_json;assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
   ev=q['event_id'][0][3:];old=next(x for x in self.attendance_rows if x['event_id']==ev);assert q['updated_at']==['eq.'+old['updated_at']]
   self.writes.append((u.path,ev,d))
   result=dict(team_id='fixture-team',event_id=ev,athlete_id='a',updated_at='2026-12-11T10:00:00Z',**d)
   if self.mode=='wrong-event':result['event_id']='e2' if ev=='e1' else 'e1'
   elif self.mode=='wrong-team':result['team_id']='another-team'
   elif self.mode=='wrong-reason':result['reason']='違う理由'
   elif self.mode=='invalid-time':result['updated_at']='invalid'
   elif self.mode in ('success','lost-ack'):
    old.update(status=d['status'],reason=d['reason'],updated_at=result['updated_at'])
   if self.mode=='hold':self.held=(r,result);return
   if self.mode=='lost-ack':return r.fulfill(status=503,json={})
   return r.fulfill(json=[result])
  if u.path=='/rest/v1/practice_absence_090' and self.role!='coach':
   if method=='GET':
    if q.get('athlete_id')==['eq.sibling']:return r.fulfill(json=[])
    return r.fulfill(json=list(self.absences.values()))
   if method=='POST':
    d=r.request.post_data_json;assert d['team_id']=='fixture-team' and d['athlete_id']=='a'
    date=d['practice_date'];self.writes.append((u.path,date,d))
    result=dict(d,revision='fixture-absence')
    if self.mode=='wrong-date':result['practice_date']='2026-12-15'
    else:self.absences[date]=result
    return r.fulfill(json=[result])
   if method=='DELETE':
    assert q['team_id']==['eq.fixture-team'] and q['athlete_id']==['eq.a']
    date=q['practice_date'][0][3:];old=self.absences[date];assert q['revision']==['eq.'+old['revision']]
    self.writes.append((u.path,date,'delete'));result=dict(old)
    if self.mode=='wrong-revision':result['revision']='different-revision'
    else:del self.absences[date]
    return r.fulfill(json=[result])
  return super().respond(r)
def mount(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);cal=fixture(p,a,root,True);return p,a,cal
def open_event(cal,who):
 up=cal.locator('.upcoming97')
 if not up.evaluate('x=>x.open'):up.locator('summary').click()
 up.get_by_role('button',name=who,exact=False).click()
def open_day(cal,date):
 cal.locator('[data-log-date="'+date+'"]').click()
def send(box,text):
 box.get_by_label('欠席理由（必須）').fill(text);box.get_by_role('button',name='欠席を連絡する').click()
def baseline(b):
 p,a,cal=mount(b,'athlete')
 open_event(cal,'架空の朝練');box=cal.locator('.absence90[data-event97=e1]');send(box,'架空の欠席理由')
 expect(cal.get_by_text('2026-12-11 の欠席を連絡しました。',exact=True)).to_be_visible()
 assert len(a.writes)==1 and a.attendance_rows[0]['status']=='attending'
 p.close();print('BASELINE wrong same-athlete event response falsely reported as saved',flush=True)
def unknown(box):
 expect(box.locator('.state97')).to_contain_text('確認が必要')
 expect(box.get_by_role('button',name='最新の回答を確認')).to_be_visible()
 expect(box.get_by_role('button',name='欠席を連絡する')).to_have_count(0)
 expect(box.get_by_role('button',name='欠席を取り消す')).to_have_count(0)
def candidate(b,role):
 p,a,cal=mount(b,role)
 for mode in ['wrong-event','wrong-team','wrong-reason','invalid-time']:
  a.mode=mode;open_event(cal,'架空の朝練');box=cal.locator('.absence90[data-event97=e1]');before=len(a.writes);send(box,'架空の欠席理由')
  unknown(box);expect(box.get_by_text('送信前の理由：架空の欠席理由')).to_be_visible();assert len(a.writes)==before+1
  # Other same-day event remains distinct, and reopening this event is still locked.
  open_event(cal,'架空の夕練');expect(cal.locator('.absence90[data-event97=e2] .state97')).to_contain_text('参加予定')
  open_event(cal,'架空の朝練');unknown(box);assert len(a.writes)==before+1
  box.get_by_role('button',name='最新の回答を確認').click();open_event(cal,'架空の朝練');expect(box.locator('.state97')).to_contain_text('参加予定')
 # Lost response after actual commit: no repeat, read-only repair.
 a.mode='lost-ack';send(box,'確定した欠席');unknown(box);before=len(a.writes)
 box.get_by_role('button',name='最新の回答を確認').click();open_event(cal,'架空の朝練');expect(box.locator('.state97')).to_contain_text('欠席');assert len(a.writes)==before
 a.mode='success';box.get_by_role('button',name='欠席を取り消す').click();expect(box.locator('.state97')).to_contain_text('参加予定')
 # Weekly-only day, wrong date cannot change another day; cancel receipt
 # must match original revision, or require read-only refresh.
 open_day(cal,'2026-12-14');weekly=cal.locator('.absence90[data-event97=""]');expect(weekly.get_by_role('button',name='欠席を連絡する')).to_be_visible()
 a.mode='wrong-date';send(weekly,'曜日の架空欠席');unknown(weekly);before=len(a.writes)
 weekly.get_by_role('button',name='最新の回答を確認').click();open_day(cal,'2026-12-14');expect(weekly.get_by_role('button',name='欠席を連絡する')).to_be_visible();assert len(a.writes)==before
 a.mode='success';send(weekly,'曜日の架空欠席');expect(weekly.locator('.state97')).to_contain_text('欠席')
 a.mode='wrong-revision';weekly.get_by_role('button',name='欠席を取り消す').click();unknown(weekly)
 weekly.get_by_role('button',name='最新の回答を確認').click();open_day(cal,'2026-12-14');expect(weekly.locator('.state97')).to_contain_text('欠席')
 a.mode='success';weekly.get_by_role('button',name='欠席を取り消す').click();expect(weekly.locator('.state97')).to_contain_text('参加予定')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 open_event(cal,'架空の朝練')
 if role=='parent':
  a.mode='wrong-team';send(box,'Aだけの未確認理由');unknown(box)
  p.locator('#member22 select[data-child-team="fixture-team"]').select_option('sibling')
  expect(cal.get_by_text('Aだけの未確認理由',exact=False)).to_have_count(0);expect(cal.locator('.absence90[data-event97=e1]')).to_have_count(0)
 else:
  a.mode='hold';send(box,'遅延応答');expect(box.get_by_role('button',name='欠席を連絡する')).to_be_disabled()
  for _ in range(40):
   if a.held:break
   p.wait_for_timeout(50)
  assert a.held
 p.locator('#logout20').click();expect(cal.locator('.absence90')).to_have_count(0)
 if a.held:
  r,result=a.held;r.fulfill(json=[result]);expect(cal.locator('.absence90')).to_have_count(0)
 p.close()
 print('PASS',role,'same-day wrong receipt blocked, exact statuses, read-only recovery, weekly date/revision guard, logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   if '--baseline' in sys.argv:baseline(b)
   else:
    for role in ['athlete','parent']:candidate(b,role)
