"""Athlete competition-record home shortcut with fictional Auth/REST and writes."""
import sys,os
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta202_athlete_race_home_browser import API as Base,mount,A,B,C
ROOT=Path(sys.argv[1]).resolve()
CANDIDATE='function openHomeBest203(' in (ROOT/'index.html').read_text()
class API(Base):
 def __init__(self,mode='multi',role='athlete'):
  super().__init__(mode,role);self.history=[];self.record_writes=[];self.records={A:[],B:[]};self.lost=False;self.history_deny=False;self.hold_record=False;self.record_route=None;self.hold_history=False;self.history_route=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',[''])[0].removeprefix('eq.');m=r.request.method
  if u.path=='/rest/v1/athletes' and t in (A,B,C) and q.get('select')==['id,user_id,name,grade,event,status'] and (self.mode=='allpaused' and t in (A,B) or self.mode=='paused' and t==B):
   return r.fulfill(json=[dict(id='a' if t==A else 'd',name='架空本人',user_id='fixture-user',grade='中1',event='1500m',status='paused')])
  if u.path=='/rest/v1/competition_records':
   if m=='POST':
    d=r.request.post_data_json
    assert self.role=='athlete' and d['team_id']==B and d['athlete_id']=='d' and d['approval_status']=='pending'
    self.record_writes.append(d);self.records[B].append(d)
    if self.hold_record:self.record_route=r;return
    if self.lost:return r.fulfill(status=503,json={})
    return r.fulfill(json=[{'id':d['id']}])
   if q.get('select')==['id'] and 'id' in q:
    assert t in (A,B)
    return r.fulfill(json=[{'id':d['id']} for d in self.records[t] if 'eq.'+d['id']==q['id'][0]])
   if q.get('order')==['competition_date.desc,id.desc']:
    aid=q['athlete_id'][0][3:]
    assert t in (A,B) and aid==('a' if t==A else 'd')
    self.history.append((t,aid))
    if self.history_deny:return r.fulfill(status=403,json={'code':'42501'})
    if self.hold_history:self.hold_history=False;self.history_route=r;return
    return r.fulfill(json=self.records[t] if q['offset']==['0'] else [])
  return super().respond(r)
def test(b):
 a=API();p=mount(b,a);q=p.locator('#familyQuickV1')
 targets=p.locator('#member22 [data-member-competition169=athlete]')
 def home():p.locator('#homeTab45').click()
 def best():q.locator('[data-home-action=best]').click()
 best()
 if not CANDIDATE:
  expect(p.locator('#manage45')).to_have_attribute('data-entry95','member-best')
  expect(targets).to_have_count(2)
  for target in targets.all():expect(target).to_have_js_property('open',False)
  assert not a.history and not a.record_writes
  p.close();print('BASELINE multi-team PB shortcut opens neither entry; two ambiguous sections',flush=True);return
 picker=q.locator('[data-best-home-picker203]')
 expect(picker).to_be_visible();expect(picker.locator('[data-best-choice203]')).to_have_count(2)
 assert len(set(picker.locator('[data-best-choice203]').all_text_contents()))==2 and '未連携チーム' not in picker.inner_text()
 assert not a.history and not a.record_writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 picker.locator('[data-best-choice203]').last.click()
 detail=targets.last;entry=detail.locator('.competitionEntry165');form=entry.locator('form')
 expect(detail).to_have_js_property('open',True);expect(entry).to_have_js_property('open',True)
 expect(form).to_contain_text('登録先：架空チーム（2） ／ 架空本人')
 expect(targets.first).to_have_js_property('open',False)
 expect(detail).to_contain_text('競技記録はありません。')
 assert a.history==[(B,'d')]
 form.locator('[name=name]').fill('架空大会B')
 form.get_by_label('種目を選ぶ').select_option('1500m')
 form.locator('[name=result]').fill('4:30')
 home();best();picker.locator('[data-best-choice203]').first.click()
 expect(targets.first.locator('.competitionEntry165')).to_have_js_property('open',True)
 expect(targets.first.locator('[name=name]')).to_have_value('')
 expect(detail).to_have_js_property('open',False)
 assert not a.record_writes
 home();best();picker.locator('[data-best-choice203]').last.click()
 expect(form.locator('[name=name]')).to_have_value('架空大会B')
 expect(form.locator('[name=result]')).to_have_value('4:30')
 a.hold_record=True;form.locator('button[type=submit]').click()
 for _ in range(70):
  if a.record_route:break
  p.wait_for_timeout(50)
 assert a.record_route and len(a.record_writes)==1
 home();best();picker.locator('[data-best-choice203]').last.click()
 expect(form.locator('button[type=submit]')).to_be_disabled()
 expect(form.locator('[name=name]')).to_have_value('架空大会B')
 a.record_route.fulfill(status=503,json={});a.hold_record=False
 verify=form.get_by_role('button',name='登録状況を確認する');expect(verify).to_be_visible()
 home();best();picker.locator('[data-best-choice203]').last.click()
 expect(verify).to_be_visible();expect(verify).to_be_focused()
 assert len(a.record_writes)==1
 verify.click();expect(detail).to_contain_text('架空大会B');assert len(a.record_writes)==1
 home();best();expect(picker).to_be_visible();q.locator('[data-home-action=diary]').click();expect(picker).to_have_count(0)
 best();picker.get_by_role('button',name='閉じる').click();expect(picker).to_have_count(0)
 # Re-select failed history does not redirect to another team or overwrite input.
 a.history_deny=True;best();picker.locator('[data-best-choice203]').first.click()
 expect(targets.first).to_contain_text('取得できませんでした',timeout=10000)
 expect(detail).to_have_js_property('open',False);assert len(a.record_writes)==1
 home();a.history_deny=False;a.hold_history=True;best();picker.locator('[data-best-choice203]').last.click()
 for _ in range(70):
  if a.history_route:break
  p.wait_for_timeout(50)
 assert a.history_route
 p.locator('#logout20').click();a.history_route.fulfill(json=a.records[B]);expect(targets).to_have_count(0)
 p.close();print('PASS explicit team, dirty retention, pending write/read recovery, denial, logout',flush=True)
def filtered(b,mode,role='athlete'):
 a=API(mode,role);p=mount(b,a)
 p.locator('[data-home-action=best]').click()
 expect(p.locator('[data-best-home-picker203]')).to_have_count(0)
 targets=p.locator('#member22 [data-member-competition169='+role+']')
 expect(targets.first).to_have_js_property('open',True)
 if role=='athlete':expect(targets.first.locator('.competitionEntry165')).to_have_js_property('open',True)
 else:expect(targets.locator('.competitionEntry165')).to_have_count(0)
 assert not a.record_writes and all(t==A for t,id in a.history)
 p.close();print('PASS direct eligible scope',mode,role,flush=True)
def paused(b):
 a=API('allpaused');p=mount(b,a);q=p.locator('#familyQuickV1')
 expect(q.locator('[data-home-action=best]')).to_have_attribute('aria-label','自己ベストを確認')
 q.locator('[data-home-action=best]').click();picker=q.locator('[data-best-home-picker203]')
 expect(picker).to_contain_text('競技記録を確認するチーム')
 picker.locator('[data-best-choice203]').last.click()
 expect(p.locator('[data-member-competition169=athlete]').last).to_have_js_property('open',True)
 expect(p.locator('[data-member-competition169=athlete] .competitionEntry165')).to_have_count(0)
 assert not a.record_writes;p.close();print('PASS all paused read-only',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium');opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
  with getattr(pw,engine).launch(**opts) as b:
   test(b)
   if CANDIDATE:
    filtered(b,'single');filtered(b,'paused');filtered(b,'single','parent');paused(b)
