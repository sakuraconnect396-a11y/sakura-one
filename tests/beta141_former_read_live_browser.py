"""Exact beta141 read-only flow, fictional intercepted Auth/REST."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
T='00000000-0000-4000-8000-000000000001';A='00000000-0000-4000-8000-000000000002';L='00000000-0000-4000-8000-000000000003'
class API(DiaryCalendarAPI):
 def __init__(self,role):super().__init__(role);self.calls=[]
 def respond(self,route):
  path=urlsplit(route.request.url).path
  if path in ('/rest/v1/rpc/former_athlete_exit_preview_v1','/rest/v1/rpc/prepare_former_athlete_exit_ticket_v1'):
   p=route.request.post_data_json;self.calls.append(('preview',p));assert self.role=='coach' and p['p_team']=='fixture-team'
   impact=dict(current_status='active',requested_status=p['p_status'],athlete_has_account=True,guardian_links=1,guardians_with_other_enrolled_athletes=1,parent_team_memberships_without_other_enrolled_athletes=0,pending_invites=1)
   return route.fulfill(json=dict(ticket=L,expires_at='2026-12-11T04:00:00Z',impact=impact) if 'prepare_' in path else impact)
  if path=='/rest/v1/rpc/former_athlete_archive_v1':
   p=route.request.post_data_json;self.calls.append(('archive',p))
   if p['p_kind']=='profiles':return route.fulfill(json=[dict(athlete_id=A,team_id=T,team_name='架空の以前のチーム',status='graduated')] if self.role=='athlete' else [])
   assert self.role=='athlete' and p['p_team']==T and p['p_athlete']==A
   if p['p_kind']=='diary':return route.fulfill(json=[dict(id=L,record_date='2026-12-01',detail='架空過去の日誌',distance_km=0,duration_minutes=30)])
   return route.fulfill(json=[dict(id=L,record_date='2026-12-01',competition_name='架空大会',event='1500m',result_value=250,result_unit='seconds',wind=0,official=True)])
  if 'former_athlete_exit_ticket' in path:raise AssertionError('No real write API')
  return super().respond(route)
def run(b,role,root):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);fixture(p,api,root,True);assert not api.calls
 if role=='coach':
  p.locator('#adminTab51').click();card=p.locator('#list21 [data-exit-impact]').first;expect(card).to_be_visible()
  card.locator('summary').click();card.get_by_role('button',name='卒業の場合を確認').click()
  expect(card.get_by_text('解除対象の保護者リンク：1件',exact=True)).to_be_visible()
  if 'confirm_former_athlete_exit_ticket_v1' in (root/'index.html').read_text():
   expect(card.get_by_role('button',name='卒業を確定する',exact=True)).to_be_disabled()
   expect(card.get_by_role('checkbox')).not_to_be_checked()
  else:
   expect(card.get_by_text('確定処理の接続準備中です。',exact=False)).to_be_visible()
   expect(card.get_by_role('button',name='卒業を確定',exact=False)).to_have_count(0)
  assert len([c for c in api.calls if c[0]=='preview'])==1
  p.locator('#recordsTab49').click();expect(card.locator('li')).to_have_count(0)
 else:expect(p.locator('#list21 [data-exit-impact]')).to_have_count(0)
 p.locator('#manageTab45').click();former=p.locator('#formerArchiveRehearsalV1')
 if role=='athlete':
  expect(former).to_be_visible();former.locator('summary').click()
  former.get_by_role('button',name='架空の以前のチーム',exact=False).click()
  expect(former.get_by_text('架空過去の日誌',exact=True)).to_be_visible();expect(former.get_by_text('0 km',exact=False)).to_be_visible()
  former.get_by_role('button',name='競技記録',exact=True).click();expect(former.get_by_text('1500m ／ 架空大会',exact=True)).to_be_visible()
 else:
  p.wait_for_timeout(300);expect(former).to_be_hidden()
  assert not any(x[0]=='archive' and x[1]['p_kind']!='profiles' for x in api.calls)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('#formerArchivePanelV1')).to_be_empty()
 p.close();print('PASS beta141 personal archive/coach preflight, no write, role & logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  with w.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role,Path(sys.argv[1]).resolve())
