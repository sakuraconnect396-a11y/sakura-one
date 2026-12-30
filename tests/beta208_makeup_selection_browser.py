"""Makeup source/target selection on refresh and reopening, fictional APIs only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve()
CANDIDATE='sourceStamp208' in (root/'index.html').read_text()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.linked_sibling=role=='parent';self.calls=[];self.fail_read=False;self.show_new=False;self.change_target=False;self.remove_source=False;self.deny_read=False;self.hold_history=False;self.held_history=None
 def events(self):
  def event(id,date,loc,t,kind='practice'):
   return dict(id=id,title='架空練習 '+id,event_date=date,end_date=None,calendar_location_id=loc,location=loc,start_time=t,event_type=kind,cancelled=False,attendance_required=True,notes='')
  return [event('source','2026-12-11','世田谷','08:00:00'),event('source2','2026-12-11','世田谷','17:30:00'),event('target','2026-12-12','横浜','16:00:00','makeup'),event('target2','2026-12-13' if self.change_target else '2026-12-12','世田谷','18:30:00','makeup')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/event_attendance' and q.get('select')==['event_id,status']:
   assert q['team_id']==['eq.fixture-team'];a=q['athlete_id'][0]
   return r.fulfill(json=[dict(event_id='source',status='attending' if self.remove_source else 'absent'),dict(event_id='source2',status='absent')] if a=='eq.a' else [])
  if u.path=='/rest/v1/event_attendance' and q.get('team_events.attendance_required')==['eq.true'] and self.role!='coach':
   a=q.get('athlete_id');return r.fulfill(json=[dict(event_id=e['id'],athlete_id='a',status='absent' if not(self.remove_source and e['id']=='source') else 'attending',reason='架空理由',updated_at='2026-12-10T10:00:00Z',team_events=e) for e in self.events()[:2]] if a==['eq.a'] else [])
  if u.path=='/rest/v1/team_events' and q.get('event_type')==['in.(practice,makeup)']:
   assert q['team_id']==['eq.fixture-team'] and q['cancelled']==['eq.false']
   return r.fulfill(json=self.events() if q['offset']==['0'] else [])
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name,is_active,practice_days']:
   return r.fulfill(json=[dict(id='世田谷',name='世田谷',is_active=True,practice_days=127),dict(id='横浜',name='横浜',is_active=True,practice_days=127)])
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true']:return r.fulfill(json=[])
  if u.path=='/rest/v1/makeup_requests':
   assert m=='GET';a=q.get('athlete_id')
   if self.deny_read and a==['eq.a']:return r.fulfill(status=403,json={'code':'42501'})
   if self.fail_read and a==['eq.a']:self.fail_read=False;return r.fulfill(status=503,json={'code':'503'})
   rows=[dict(id='new',source_event_id='source2',target_event_id='target',status='pending')] if self.show_new and a==['eq.a'] else []
   if self.hold_history and a==['eq.a']:self.hold_history=False;self.held_history=(r,rows);return
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/external_my_location_teams_315':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/external_scoped_makeup_candidates_315':
   d=r.request.post_data_json;assert d['p_team']=='fixture-team' and d['p_athlete']=='a' and d['p_source'] in ('source','source2')
   return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/submit_makeup_request':
   d=r.request.post_data_json;assert d==dict(p_team='fixture-team',p_athlete='a',p_source='source2',p_target='target')
   self.calls.append(d);return r.fulfill(status=503,json={})
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,root,True)
 panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True));summary=panel.locator(':scope>summary')
 summary.click();s=panel.get_by_label('欠席した予定');t=panel.get_by_label('振替希望日');send=panel.get_by_role('button',name='振替を申請',exact=True)
 refresh=panel.get_by_role('button',name='申請履歴を更新')
 s.select_option('source');t.select_option('target2');expect(send).to_be_enabled();refresh.click()
 if not CANDIDATE:
  expect(s).to_have_value('');expect(t).to_have_value('');assert not a.calls;p.close();print('BASELINE source/target reset on refresh',role,flush=True);return
 expect(s).to_have_value('source');expect(t).to_have_value('target2')
 summary.click();summary.click();expect(s).to_have_value('source');expect(t).to_have_value('target2')
 a.fail_read=True;refresh.click();expect(panel.get_by_role('button',name='振替の情報を再取得')).to_be_visible()
 panel.get_by_role('button',name='振替の情報を再取得').click();expect(s).to_have_value('source');expect(t).to_have_value('target2')
 # Same ID but changed date is not an unchanged desired target.
 a.change_target=True;refresh.click();expect(t).to_have_value('');expect(s).to_have_value('source');expect(send).to_be_disabled()
 expect(panel.get_by_text('選択していた振替希望日は、変更されたか利用できなくなりました。',exact=False)).to_be_visible()
 t.select_option('target');a.remove_source=True;refresh.click();expect(s).to_have_value('');expect(t).to_have_value('target');expect(send).to_be_disabled()
 expect(panel.get_by_text('選択していた欠席は、変更されたか利用できなくなりました。',exact=False)).to_be_visible()
 a.remove_source=False;refresh.click();s.select_option('source2');expect(t).to_have_value('target')
 a.deny_read=True;refresh.click();expect(panel.get_by_role('button',name='振替の情報を再取得')).to_be_visible()
 a.deny_read=False;panel.get_by_role('button',name='振替の情報を再取得').click();expect(s).to_have_value('');expect(t).to_have_value('')
 s.select_option('source2');t.select_option('target')
 # Explicit attendance shortcut replaces the previous pair, never carries stale target.
 attendance=p.locator('#member22 details.family-attendance-v1').first
 if not attendance.evaluate('el=>el.open'):attendance.locator(':scope>summary').click()
 form=attendance.locator('form').filter(has_text='架空練習 source').filter(has_not_text='source2')
 form.get_by_role('button',name='この欠席から振替申請').click()
 expect(s).to_have_value('source');expect(t).to_have_value('');s.select_option('source2');t.select_option('target')
 refresh.click();expect(s).to_have_value('source2');expect(t).to_have_value('target')
 if role=='parent':
  # Sibling selection creates a distinct form; no source or target transferred.
  picker=p.locator('#member22 select[data-child-team="fixture-team"]');picker.select_option('sibling')
  sib=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='振替申請'))
  sib.locator(':scope>summary').click();expect(sib.get_by_label('欠席した予定')).to_have_value('');expect(sib.get_by_label('振替希望日')).to_have_value('')
  picker.select_option('a');summary.click();expect(s).to_have_value('');expect(t).to_have_value('');s.select_option('source2');t.select_option('target')
 send.click();expect(panel.get_by_text('申請結果を確認できませんでした。',exact=False)).to_be_visible()
 panel.get_by_role('button',name='申請状況を確認する').click()
 expect(panel.get_by_text('申請結果をまだ確認できません。',exact=False)).to_be_visible();expect(send).to_be_disabled();assert len(a.calls)==1
 a.show_new=True;panel.get_by_role('button',name='申請状況を確認する').click()
 expect(panel.get_by_text('申請を確認しました。',exact=False)).to_be_visible();expect(s).to_have_value('');expect(t).to_have_value('');expect(send).to_be_disabled()
 # Delayed response from the old panel generation cannot overwrite a newer choice.
 a.show_new=False;refresh.click();s.select_option('source');t.select_option('target2')
 a.hold_history=True;refresh.click()
 for _ in range(100):
  if a.held_history:break
  p.wait_for_timeout(25)
 assert a.held_history
 r,rows=a.held_history;summary.click();summary.click();expect(s).to_have_value('source');expect(t).to_have_value('target2')
 s.select_option('source2');t.select_option('target');r.fulfill(json=rows);expect(s).to_have_value('source2');expect(t).to_have_value('target')
 assert len(a.calls)==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()
 print('PASS exact source/target refresh/close/error, changed date, ineligible source, fresh shortcut, sibling, one-write recovery',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for role in ('athlete','parent'):run(b,role)
