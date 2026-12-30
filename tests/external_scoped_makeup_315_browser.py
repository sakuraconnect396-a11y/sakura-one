"""Synthetic scoped makeup selection, existing role UI, no live HTTP."""
import os,sys,re
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
import beta208_makeup_selection_browser as f
f.root=Path(sys.argv[1]).resolve()
NEW='00000000-0000-4000-8000-000000000701'
OTHER='00000000-0000-4000-8000-000000000702'
class API(f.API):
 def __init__(self,role):
  super().__init__(role);self.mode='ok';self.candidate_calls=[];self.hold_candidate=False;self.held_candidate=None;self.changed=False;self.committed=False;self.approved=False;self.decisions=[];self.manager_states={'pending1':'pending','pending2':'pending'}
 def candidate(self,src):
  return dict(id=NEW if src=='source' else OTHER,title='練習',location='北拠点' if src=='source' else '南拠点',event_date='2026-12-14',start_time='18:00:00' if self.changed else '16:30:00',event_type='practice')
 def events(self):
  rows=super().events()
  if self.approved:rows.append(dict(id=NEW,title='承認後の北拠点練習',location='北拠点',calendar_location_id='北拠点',event_date='2026-12-14',end_date=None,start_time='18:00:00',event_type='practice',cancelled=False,attendance_required=True,notes='架空'))
  return rows
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/rpc/external_my_location_teams_315':return r.fulfill(json=[])
  if self.role=='coach':
   if u.path=='/rest/v1/rpc/external_manager_location_coaches_315':return r.fulfill(json=[])
   if u.path=='/rest/v1/makeup_requests':
    rows=[dict(id=k,athlete_id='a',source_event_id='source',target_event_id=NEW,status=v) for k,v in self.manager_states.items()]
    if 'id' in q:rows=[x for x in rows if 'eq.'+x['id']==q['id'][0]]
    elif q.get('status')==['eq.pending']:rows=[x for x in rows if x['status']=='pending']
    return r.fulfill(json=rows)
   if u.path=='/rest/v1/athletes' and q.get('select')==['id,name']:
    return r.fulfill(json=[dict(id='a',name='架空選手')])
   if u.path=='/rest/v1/team_events' and q.get('select')==['id,title,event_date,start_time,location,calendar_location_id']:
    return r.fulfill(json=[dict(id='source',title='元練習',event_date='2026-12-11',start_time='08:00:00',location='世田谷',calendar_location_id='世田谷'),dict(id=NEW,title='受入れ練習',event_date='2026-12-14',start_time='18:00:00',location='北拠点',calendar_location_id='北拠点')])
   if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name']:
    return r.fulfill(json=[dict(id='世田谷',name='世田谷'),dict(id='北拠点',name='北拠点')])
   if u.path=='/rest/v1/rpc/decide_makeup_request':
    d=r.request.post_data_json;assert d['p_team']=='fixture-team';self.decisions.append(d)
    if d['p_request']=='pending1' and d['p_approve']:
     self.manager_states['pending1']='approved';return r.fulfill(status=503,json={})
    if d['p_request']=='pending2' and d['p_approve']:return r.fulfill(status=400,json={'code':'22023'})
    if d['p_request']=='pending2' and not d['p_approve']:
     self.manager_states['pending2']='rejected';return r.fulfill(json='rejected')
    raise AssertionError(d)
  if u.path=='/rest/v1/rpc/external_scoped_makeup_candidates_315':
   d=r.request.post_data_json;assert self.role in ('athlete','parent') and d==dict(p_team='fixture-team',p_athlete='a',p_source=d['p_source'],p_first='2026-12-11',p_last='2027-02-10') and d['p_source'] in ('source','source2')
   self.candidate_calls.append(d);rows=[self.candidate(d['p_source'])]
   if self.approved or self.committed:rows=[]
   if self.hold_candidate:
    self.hold_candidate=False;self.held_candidate=(r,rows);return
   if self.mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if self.mode=='failed':return r.fulfill(status=503,json={})
   if self.mode=='duplicate':rows*=2
   if self.mode=='bad':rows=[dict(rows[0],event_date='2026-12-01')]
   return r.fulfill(json=rows)
  if u.path=='/rest/v1/rpc/submit_makeup_request':
   d=r.request.post_data_json;assert d==dict(p_team='fixture-team',p_athlete='a',p_source='source',p_target=NEW),d
   self.calls.append(d);self.committed=True
   return r.fulfill(status=503,json={})
  if u.path=='/rest/v1/makeup_requests' and self.committed and q.get('athlete_id')==['eq.a']:
   return r.fulfill(json=[dict(id='new',source_event_id='source',target_event_id=NEW,status='approved' if self.approved else 'pending')])
  # Approved guest is now visible to this athlete even though normal
  # registered weekdays and location do not match the receiving site.
  if self.approved and self.role!='coach' and u.path=='/rest/v1/event_attendance' and q.get('athlete_id')==['eq.a']:
   if q.get('select')==['event_id,status']:
    return r.fulfill(json=[dict(event_id='source',status='absent'),dict(event_id='source2',status='absent'),dict(event_id=NEW,status='attending')])
   if q.get('team_events.attendance_required')==['eq.true']:
    return r.fulfill(json=[dict(event_id=e['id'],athlete_id='a',status='attending' if e['id']==NEW else 'absent',reason=None if e['id']==NEW else '架空理由',updated_at='2026-12-10T10:00:00Z',team_events=e) for e in [self.events()[0],self.events()[1],self.events()[-1]]])
  if u.path=='/rest/v1/practice_week_090' and q.get('athlete_id')==['eq.a']:
   return r.fulfill(json=[dict(athlete_id='a',team_id='fixture-team',days=4)])
  if u.path=='/rest/v1/athlete_locations' and q.get('athlete_id')==['eq.a']:
   return r.fulfill(json=[dict(athlete_id='a',location_id='世田谷')])
  return super().respond(r)
def run(b,role,w,scale):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 a=API(role);f.fixture(p,a,f.root,True)
 if role=='coach':
  assert not a.candidate_calls and not a.calls
  expect(p.get_by_role('button',name='振替を申請',exact=True)).to_have_count(0)
  p.on('dialog',lambda d:d.accept())
  p.locator('#adminTab51').click();p.locator('#makeupJump135').click()
  panel=p.locator('#makeupCoach50');c1=panel.locator('[data-coach-makeup="pending1"]');c2=panel.locator('[data-coach-makeup="pending2"]')
  expect(c1).to_contain_text('架空選手');expect(c1).to_contain_text('北拠点');expect(c1).to_contain_text('18:00')
  c1.get_by_role('button',name='承認',exact=True).click();expect(c1).to_contain_text('最新の処理状況：承認済み')
  expect(c1.get_by_role('button',name='承認',exact=True)).to_have_count(0)
  c2.get_by_role('button',name='承認',exact=True).click()
  expect(c2).to_contain_text('処理は受け付けられませんでした。')
  expect(c2.get_by_role('button',name='見送り',exact=True)).to_be_enabled()
  c2.get_by_role('button',name='見送り',exact=True).click();expect(c2).to_contain_text('最新の処理状況：見送り（否認）')
  assert len(a.decisions)==3 and not a.candidate_calls and not a.calls
  p.close();print('PASS manager approval/readback and known validation rejection',w,scale,flush=True);return
 panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａ：振替申請',exact=True));summary=panel.locator(':scope>summary')
 summary.click();s=panel.get_by_label('欠席した予定');t=panel.get_by_label('振替希望日');send=panel.get_by_role('button',name='振替を申請',exact=True);refresh=panel.get_by_role('button',name='申請履歴を更新')
 expect(t).to_be_visible();assert not a.candidate_calls
 expect(t.locator(f'option[value="{NEW}"]')).to_have_count(0)
 s.select_option('source');expect(t.locator(f'option[value="{NEW}"]')).to_have_count(1)
 expect(t.locator(f'option[value="{NEW}"]')).to_contain_text('北拠点')
 t.select_option(NEW);expect(send).to_be_enabled()
 refresh.click();expect(s).to_have_value('source');expect(t).to_have_value(NEW)
 a.mode='failed';refresh.click();expect(panel.get_by_text('選択していた振替先は取得できなかったため未確認です。',exact=False)).to_be_visible()
 expect(t).to_have_value('');expect(send).to_be_disabled()
 a.mode='ok';panel.get_by_role('button',name='振替候補を再取得').click();expect(t).to_have_value(NEW)

 summary.click();summary.click();expect(t).to_have_value(NEW)
 # Background clears scoped details; foreground retrieves current scope.
 p.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'))")
 expect(t).to_have_count(0)
 p.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'))")
 expect(t).to_have_value(NEW)
 # Re-selecting a different source invalidates its previous scoped choice.
 s.select_option('source2');expect(t.locator(f'option[value="{OTHER}"]')).to_have_count(1)
 expect(t).to_have_value('');expect(send).to_be_disabled();expect(t.locator(f'option[value="{NEW}"]')).to_have_count(0)
 # A late response from the first source must never modify current options.
 a.hold_candidate=True;s.select_option('source')
 for _ in range(100):
  if a.held_candidate:break
  p.wait_for_timeout(25)
 assert a.held_candidate;held,rows=a.held_candidate
 s.select_option('source2');expect(t.locator(f'option[value="{OTHER}"]')).to_have_count(1)
 held.fulfill(json=rows);p.wait_for_timeout(100)
 expect(t.locator(f'option[value="{NEW}"]')).to_have_count(0)
 # Disallow malformed duplicate responses; legacy targets remain usable.
 a.mode='duplicate';s.select_option('source');expect(panel.get_by_text('追加の振替候補を取得できませんでした。',exact=False)).to_be_visible()
 expect(t.locator(f'option[value="{NEW}"]')).to_have_count(0)
 expect(t.locator('option[value="target"]')).to_have_count(1)
 a.mode='ok';panel.get_by_role('button',name='振替候補を再取得').click();expect(t.locator(f'option[value="{NEW}"]')).to_have_count(1)
 t.select_option(NEW)
 # Candidate is re-read immediately before sending. A changed start time
 # invalidates the old choice, with no submission.
 a.changed=True;send.click()
 expect(t).to_have_value('');expect(t.locator(f'option[value="{NEW}"]')).to_contain_text('18:00');expect(panel.get_by_text('選択していた振替希望日は、変更されたか利用できなくなりました。',exact=False)).to_be_visible()
 assert not a.calls
 t.select_option(NEW);a.mode='failed';send.click()
 expect(panel.get_by_text('振替候補を確認できません。',exact=False)).to_be_visible()
 expect(send).to_be_disabled();assert not a.calls
 a.mode='ok';panel.get_by_role('button',name='振替候補を再取得').click()
 expect(t).to_have_value(NEW)
 # Revocation clears the form and selected private candidate details.
 a.mode='denied';refresh.click();expect(panel.get_by_role('button',name='振替の情報を再取得')).to_be_visible()
 expect(t).to_have_count(0)
 a.mode='ok';panel.get_by_role('button',name='振替の情報を再取得').click();expect(s).to_have_value('')
 if role=='parent':
  s.select_option('source');expect(t.locator(f'option[value="{NEW}"]')).to_have_count(1);t.select_option(NEW)
  pick=p.locator('#member22 select[data-child-team="fixture-team"]');pick.select_option('sibling')
  sib=p.locator('#member22 details').filter(has=p.locator('summary').filter(has_text='架空のとても長いお子さんの名前').filter(has_text='振替申請'))
  sib.locator(':scope>summary').click();expect(sib.get_by_label('振替希望日').locator(f'option[value="{NEW}"]')).to_have_count(0)
  pick.select_option('a');summary.click();expect(s).to_have_value('')
 s.select_option('source');expect(t.locator(f'option[value="{NEW}"]')).to_contain_text('18:00');t.select_option(NEW)
 send.click();expect(panel.get_by_text('申請結果を確認できませんでした。',exact=False)).to_be_visible()
 assert len(a.calls)==1
 panel.get_by_role('button',name='申請状況を確認する').click()
 expect(panel.get_by_text('申請を確認しました。',exact=False)).to_be_visible()
 expect(panel.locator('[data-makeup-history="new"]')).to_contain_text('承認待ち')
 expect(t.locator(f'option[value="{NEW}"]')).to_have_count(0)
 # Ordinary schedule/attendance never displays pending scoped candidate.
 assert not p.locator('#seasonSchedule037').get_by_text('承認後の北拠点練習').count()
 a.approved=True;refresh.click()
 expect(panel.locator('[data-makeup-history="new"]')).to_contain_text('承認済み')
 expect(panel.locator('[data-makeup-history="new"]')).to_contain_text('承認後の北拠点練習')
 attendance=p.locator('#member22 details.family-attendance-v1').first
 if not attendance.evaluate('el=>el.open'):attendance.locator(':scope > summary').click()
 expect(attendance.locator('form').filter(has_text='承認後の北拠点練習')).to_be_visible()
 cell=attendance.locator('.family-calendar-grid-v1 [data-family-day="2026-12-14"]')
 expect(cell).to_have_attribute('aria-label',re.compile('承認後の北拠点練習'))
 expect(cell.locator('[data-preview-time251]')).to_have_text('18:00')
 assert len(a.calls)==1 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+2')
 p.locator('#logout20').click();expect(panel).to_have_count(0);p.close()
 print('PASS',role,w,scale,'scoped candidate, source/race/refresh/stamp/preflight/revocation/sibling/one-write/approved guest',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM'],'args':['--no-sandbox']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   for w,scale in [(320,125),(390,200)]:
    for role in ('athlete','parent','coach'):run(b,role,w,scale)
