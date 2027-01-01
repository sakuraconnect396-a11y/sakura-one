"""Isolated scoped practice editor against exact staged index; every HTTP call synthetic."""
from external_scoped_coach_315_browser import API,BASE,DIST,ROOT,TEAM1,TEAM2,SITE1,SITE2,E,uid
from training_planner_browser import login,TEST_TIME
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
import os
EDIT=uid(32); EDIT2=uid(33)
class EditAPI(API):
 def __init__(self,role):
  super().__init__(role)
  self.edit_states={}
  self.edit_calls=[];self.edit_writes=[];self.edit_receipts={}
  self.mode='ok';self.get_mode='ok';self.pending_time=False;self.pending_cancel=False;self.delay=False;self.edit_held=None
  for team,site,event,name in [(TEAM1,SITE1,EDIT,'東編集練習'),(TEAM2,SITE2,EDIT2,'西編集練習')]:
   self.created.append(dict(event_id=event,title=name,event_type='practice',event_date='2026-12-11',end_date='2026-12-11',start_time='09:00:00',end_time='10:00:00',location_id=site,location_name='東拠点' if team==TEAM1 else '西拠点',notes='元メモ',attendance_required=True,cancelled=False,calendar_closure=False))
   self.edit_states[event]=dict(team=team,revision=0)
 def state(self,event,request=None):
  e=next(x for x in self.created if x['event_id']==event);v=self.edit_states[event]['revision']
  row={k:e[k] for k in ('event_id','location_id','event_date','title','start_time','end_time','notes','cancelled')}
  row.update(revision=v,editable=not e['cancelled'],time_editable=not e['cancelled'] and not self.pending_time,cancellable=not e['cancelled'] and not self.pending_cancel,confirmed_request=self.edit_receipts.get(request)==(event,v))
  return row
 def respond(self,r):
  url=urlsplit(r.request.url)
  path=url.path
  if path.endswith('/rpc/external_location_practice_edit_state_315') or path.endswith('/rpc/external_location_update_practice_315'):
   d=r.request.post_data_json;event=d['p_event'];team=d['p_team']
   self.edit_calls.append((path,d.copy()))
   assert self.kind in ('scoped','mixed') and team in (TEAM1,TEAM2) and r.request.headers['authorization']=='Bearer fixture-token'
   if self.revoked or self.get_mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if path.endswith('_state_315'):
    assert d.keys()=={'p_team','p_event','p_request'}
    if event==E:return r.fulfill(json=[])
    assert self.edit_states[event]['team']==team
    if self.get_mode=='failed':return r.fulfill(status=503,json={})
    row=self.state(event,d['p_request'])
    if self.get_mode=='wrong':row['location_id']=SITE2 if team==TEAM1 else SITE1
    if self.get_mode=='false_confirmation':row.update(confirmed_request=True,title='別の予定')
    if self.delay:self.edit_held=(r,[row]);return
    return r.fulfill(json=[row])
   assert self.edit_states[event]['team']==team
   self.edit_writes.append(d)
   assert d['p_expected_revision']==self.edit_states[event]['revision']
   if self.mode=='denied':return r.fulfill(status=403,json={'code':'42501'})
   if self.mode=='unknown':return r.fulfill(status=503,json={})
   e=next(x for x in self.created if x['event_id']==event)
   if self.mode=='conflict':
    self.edit_states[event]['revision']+=1;e['title']='管理者が変更'
    return r.fulfill(status=409,json={'code':'PT409'})
   if self.mode=='invalid':return r.fulfill(status=400,json={'code':'22023'})
   e.update(title=d['p_title'],start_time=d['p_start'],end_time=d['p_end'],notes=d['p_notes'],cancelled=d['p_cancel'])
   self.edit_states[event]['revision']+=1
   rev=self.edit_states[event]['revision'];self.edit_receipts[d['p_request']]=(event,rev)
   if self.mode=='lost':return r.fulfill(status=503,json={})
   if self.mode=='wrong_receipt':return r.fulfill(json=rev+3)
   return r.fulfill(json=rev)
  return super().respond(r)
def run(browser,role,w,scale):
 page=browser.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 api=EditAPI(role)
 def intercept(r):
  u=urlsplit(r.request.url)
  if u.hostname=='ueyiqauadzsghsvwchhj.supabase.co':return api.respond(r)
  if f'{u.scheme}://{u.netloc}'==BASE:
   name=u.path.lstrip('/') or 'index.html';f=DIST/name
   if not f.is_file():f=ROOT/name
   if f.parent in (ROOT,DIST) and f.is_file():return r.fulfill(path=f,content_type='text/javascript' if f.suffix=='.mjs' else None)
  return r.abort()
 page.route('**/*',intercept)
 page.clock.set_fixed_time(TEST_TIME)
 page.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{scale}%')")
 page.goto(BASE+'/index.html');login(page)
 panel=page.locator('#scopedCoach315');entry=page.locator('#scopedCoachEntry315')
 page.wait_for_function("document.querySelector('#status20').dataset.authReady==='true'")
 if role not in ('scoped','mixed'):
  expect(panel).to_be_hidden();expect(entry).to_be_hidden();assert not api.edit_calls;page.close();return
 if role=='mixed':entry.click()
 def card(name):
  return panel.locator('article.item').filter(has=page.locator('strong').filter(has_text=name))
 def editor(name):
  c=card(name);d=c.locator('details.scoped-practice-edit315')
  if not d.evaluate('(x)=>x.open'):d.locator('summary').first.click()
  return d
 def select(team):
  panel.get_by_label('担当チーム').select_option(team)
 def fill(d,name,start=None,end=None,notes=None):
  d.get_by_label('変更後の予定名').fill(name)
  if start is not None:d.get_by_label('変更後の開始時刻').fill(start)
  if end is not None:d.get_by_label('変更後の終了時刻').fill(end)
  if notes is not None:d.get_by_label('変更後のメモ（任意）').fill(notes)
 def save(d):d.get_by_role('button',name='変更を保存').click()
 expect(card('東編集練習')).to_be_visible()
 # Legacy events can be viewed but not edited in this route.
 d=editor('短距離練習');expect(d.get_by_text('この予定の変更・中止は管理者にご相談ください。')).to_be_visible();expect(d.get_by_role('button',name='変更を保存')).to_have_count(0)
 api.delay=True;d=editor('東編集練習');page.wait_for_timeout(250);assert api.edit_held
 rr,data=api.edit_held;api.delay=False;select(TEAM2);rr.fulfill(json=data)
 expect(card('西編集練習')).to_be_visible();expect(panel.get_by_label('変更後の予定名')).to_have_count(0)
 select(TEAM1);d=editor('東編集練習');expect(d.get_by_label('変更後の予定名')).to_have_value('東編集練習')
 assert panel.evaluate('(x)=>x.scrollWidth<=x.clientWidth+2')
 # No-op does not dispatch. Then one exact timestamped revision and read-back.
 save(d);expect(d.get_by_text('変更はありません。')).to_be_visible();assert not api.edit_writes
 fill(d,'東変更','09:30','10:30','新メモ');save(d)
 expect(card('東変更')).to_be_visible();expect(panel.get_by_text('予定を変更しました。')).to_be_visible()
 assert len(api.edit_writes)==1 and api.edit_writes[0]['p_expected_revision']==0
 assert api.edit_writes[0]['p_start']=='09:30:00'
 d=editor('東変更');expect(d.get_by_label('変更後のメモ（任意）')).to_have_value('新メモ')
 # Pending makeup blocks time/cancellation while title and notes still editable.
 api.pending_time=True;api.pending_cancel=True
 d.get_by_role('button',name='最新の予定を再確認').click()
 d=editor('東変更');expect(d.get_by_label('変更後の開始時刻')).to_be_disabled();expect(d.get_by_text('振替の申請中は時間を変更できません。')).to_be_visible();expect(d.get_by_text('練習を中止',exact=True)).to_have_count(0)
 api.pending_time=False;api.pending_cancel=False
 d.get_by_role('button',name='最新の予定を再確認').click()
 # 503 after commit confirms exact request, not another send.
 d=editor('東変更');api.mode='lost';fill(d,'東通信断',notes='保持');save(d)
 expect(card('東通信断')).to_be_visible();expect(panel.get_by_text('予定を変更しました。')).to_be_visible();assert len(api.edit_writes)==2
 # Known conflict -> current value, explicit prior input restore (no auto send).
 d=editor('東通信断');api.mode='conflict';fill(d,'東入力保持',notes='保存したいメモ');save(d)
 expect(card('管理者が変更')).to_be_visible();d=editor('管理者が変更')
 expect(d.get_by_text('変更できませんでした。最新の予定をご確認ください。')).to_be_visible()
 expect(d.get_by_label('変更後の予定名')).to_have_value('管理者が変更')
 d.get_by_role('button',name='入力内容を戻す').click();expect(d.get_by_label('変更後の予定名')).to_have_value('東入力保持')
 # Current scope checked again at send. Changed state before dispatch => no write.
 e=next(e for e in api.created if e['event_id']==EDIT);e['title']='先に更新';api.edit_states[EDIT]['revision']+=1
 api.mode='ok';save(d);expect(card('先に更新')).to_be_visible();assert len(api.edit_writes)==3
 d=editor('先に更新');expect(d.get_by_text('変更できませんでした。最新の予定をご確認ください。')).to_be_visible()
 # A failed preflight is not a write, and its input can be restored only
 # after reading the current revision. No stale time change when makeup arrives.
 fill(d,'事前確認が失敗',notes='入力を復元');api.get_mode='failed';save(d)
 expect(panel.get_by_text('予定を取得できませんでした。')).to_be_visible();assert len(api.edit_writes)==3
 api.get_mode='ok';panel.get_by_role('button',name='予定を再確認').click();d=editor('先に更新')
 expect(d.get_by_role('button',name='入力内容を戻す')).to_be_visible();d.get_by_role('button',name='入力内容を戻す').click()
 expect(d.get_by_label('変更後の予定名')).to_have_value('事前確認が失敗')
 fill(d,'拒否された変更','09:45','10:45');api.pending_time=True;api.pending_cancel=True;save(d)
 expect(panel.get_by_text('振替の申請中は時間を変更できません。')).to_be_visible();assert len(api.edit_writes)==3
 api.pending_time=False;api.pending_cancel=False;d=editor('先に更新');d.get_by_role('button',name='最新の予定を再確認').click()
 d=editor('先に更新');api.mode='denied';fill(d,'権限拒否後に消す');save(d)
 expect(panel.get_by_text('予定を変更できません。担当権限を管理者にご確認ください。')).to_be_visible()
 assert len(api.edit_writes)==4;expect(panel.get_by_text('権限拒否後に消す')).to_have_count(0)
 panel.get_by_role('button',name='担当情報を再確認').click();d=editor('先に更新');expect(d.get_by_label('変更後の予定名')).to_have_value('先に更新')
 # Unknown result stays pending across reload, month/team changes and background.
 api.mode='unknown';fill(d,'未確定予定',notes='未確定のメモ');save(d)
 expect(panel.get_by_text('予定の保存結果が未確定です。',exact=False)).to_be_visible()
 d=editor('先に更新');d.get_by_role('button',name='保存結果を再確認').click()
 expect(d.get_by_text('予定の保存結果が未確定です。',exact=False)).to_be_visible();expect(d.get_by_role('button',name='変更を保存')).to_have_count(0)
 select(TEAM2);expect(card('西編集練習')).to_be_visible();d2=editor('西編集練習');expect(d2.get_by_label('変更後の予定名')).to_have_value('西編集練習')
 # Unknown request remains isolated to first team's event. Cancel a second event explicitly.
 api.mode='ok';d2.get_by_text('練習を中止',exact=True).click();expect(d2.get_by_text('中止後は元に戻せません。',exact=False)).to_be_visible()
 d2.get_by_role('button',name='中止を確定').click();expect(card('西編集練習（中止）')).to_be_visible();expect(panel.get_by_text('練習を中止しました。')).to_be_visible()
 assert len(api.edit_writes)==6 and api.edit_writes[-1]['p_cancel'] is True and api.edit_writes[-1]['p_title']=='西編集練習'
 select(TEAM1);expect(panel.get_by_text('予定の保存結果が未確定です。',exact=False)).to_be_visible()
 page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'))")
 expect(panel.get_by_text('先に更新',exact=False)).to_have_count(0)
 page.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'))")
 if role=='mixed':entry.click()
 else:panel.get_by_role('button',name='担当情報を再確認').click()
 expect(panel.get_by_text('予定の保存結果が未確定です。',exact=False)).to_be_visible();assert len(api.edit_writes)==6
 # A forged mismatched site/confirmation cannot clear the lock or reveal details.
 d=editor('先に更新');api.get_mode='wrong';d.get_by_role('button',name='保存結果を再確認').click();expect(d.get_by_text('予定を取得できませんでした。')).to_be_visible()
 api.get_mode='false_confirmation';d.get_by_role('button',name='予定を再確認').click();expect(d.get_by_text('予定の保存結果が未確定です。',exact=False)).to_be_visible()
 api.get_mode='ok';api.revoked=True;panel.get_by_role('button',name='担当情報を更新').click();expect(panel.get_by_text('現在利用できる担当コーチの所属がありません。',exact=False)).to_be_visible();expect(panel.get_by_text('先に更新',exact=False)).to_have_count(0)
 page.locator('#logout20').click();expect(panel).to_be_hidden();expect(entry).to_be_hidden()
 page.close();print(f'PASS scoped practice editor {role} {w}px {scale}% state, exact receipt, pending makeup, lost response, conflict, unknown, cancel, scope/logout')
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ.get('SAKURA_TEST_CHROMIUM','/usr/bin/chromium'),'args':['--no-sandbox']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as browser:
   for w,scale in [(320,125),(390,200)]:
    for role in ('scoped','mixed','coach','athlete','parent'):run(browser,role,w,scale)
