"""Intercepted mobile calendar and Home, synthetic data only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta255_calendar_site_labels_browser import API
from diary_calendar_browser import fixture

class Scope(API):
 def __init__(self,role):
  super().__init__(role)
  self.scopes=0;self.ids=['a'];self.changes=[];self.joint_failure=False
  self.athletes['fixture-team'].append(dict(id='extra',name='架空追加',grade='高2',status='active'))
 def respond(self,r):
  req=r.request;u=urlsplit(req.url);q=parse_qs(u.query);sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/rpc/change_joint_v1':
   args=req.post_data_json
   assert self.role=='coach' and args['p_team']=='fixture-team' and args['p_id']=='joint'
   assert set(args['p_expected'])==set(self.ids)
   self.changes.append(args)
   if self.joint_failure:return r.fulfill(status=503,json={})
   self.ids=args['p_ids']
   return r.fulfill(json=dict(team_id='fixture-team',id='joint',athlete_ids=self.ids,cancelled=args['p_cancel']))
  if u.path=='/rest/v1/team_events':
   assert req.method=='GET'
   if sel=='team_id,id,joint_ids_v1':
    self.scopes+=1
    if self.joint_failure:return r.fulfill(status=403,json={'code':'42501'})
    return r.fulfill(json=[dict(id='joint',team_id='fixture-team',joint_ids_v1=self.ids)])
   if 'calendar_discipline' in sel or 'team_locations(name)' in sel or 'title' in q:
    return r.fulfill(json=[dict(id='joint',team_id='fixture-team',title='合同練習 ／ 架空合同',event_type='practice',event_date='2026-12-18',end_date='2026-12-18',start_time='09:00:00',attendance_required=True,calendar_location_id=None,calendar_closure=False,cancelled=False,notes=None,location='架空公園')])
  return super().respond(r)

def run(b,role):
 p=b.new_page(viewport={'width':360,'height':800},is_mobile=True,has_touch=True,service_workers='block')
 p.on('dialog',lambda d:d.accept())
 api=Scope(role);cal=fixture(p,api,Path(sys.argv[1]),True)
 day=cal.locator('[data-log-date="2026-12-18"]')
 expect(day).to_contain_text('架空合同')
 day.click()
 edit=cal.locator('details').filter(has=p.locator('summary').filter(has_text='参加選手の変更・合同練習の取消')).last
 if role=='coach':
  def expand():
   edit.locator('summary').click()
  expand();edit.get_by_label('架空追加').check();edit.get_by_text('参加選手を保存').click()
  expect(cal.get_by_text('参加選手（2人）',exact=False)).to_contain_text('架空追加')
  expand();api.joint_failure=True;edit.get_by_text('この日の合同練習を取り消す').click()
  expect(edit).to_contain_text('保存を確認できません')
  assert len(api.changes)==2 and len(api.ids)==2
  api.joint_failure=False;edit.get_by_text('再取得').click()
  expand();edit.get_by_text('この日の合同練習を取り消す').click()
  expect(day).not_to_contain_text('架空合同');assert api.ids==[]
 else:
  expect(edit).to_have_count(0)
  p.locator('#homeTab45').click()
  expect(p.locator('#homeMenus45')).to_contain_text('架空合同')
  assert not api.changes
 p.close();print('PASS joint scope',role,flush=True)
def outside(b,role):
 p=b.new_page(viewport={'width':360,'height':800},is_mobile=True,has_touch=True,service_workers='block')
 api=Scope(role);api.ids=['unrelated']
 cal=fixture(p,api,Path(sys.argv[1]),True)
 day=cal.locator('[data-log-date="2026-12-18"]')
 expect(cal.locator('.schedule-grid037')).to_be_visible()
 expect(day).to_be_visible();expect(cal).not_to_contain_text('架空合同')
 assert api.scopes>0
 api.joint_failure=True;before=api.scopes
 p.locator('#homeTab45').click()

 expect(p.locator('#homeMenus45')).to_contain_text('合同練習を確認できません' if role=='parent' else "練習予定を取得できません")
 expect(p.locator('#homeMenus45')).not_to_contain_text('架空合同')
 assert api.scopes>before and not api.changes
 p.close();print('PASS outside calendar and revoked home',role,flush=True)

with sync_playwright() as pw:
 with (pw.webkit.launch() if os.environ.get('SAKURA_TEST_ENGINE')=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
  if '--outside-only' not in sys.argv:
   for role in ('coach','athlete','parent'):run(b,role)
  for role in ('athlete','parent'):outside(b,role)
