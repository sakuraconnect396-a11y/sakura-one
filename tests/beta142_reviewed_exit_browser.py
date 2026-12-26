"""Exact beta142 browser route fixture. No live call, actual API contract."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
from datetime import datetime,timezone,timedelta
ticket='00000000-0000-4000-8000-000000000001'
class API(DiaryCalendarAPI):
 def __init__(self,role):super().__init__(role);self.preps=[];self.confirms=[];self.committed=False
 def respond(self,route):
  path=urlsplit(route.request.url).path
  if path=='/rest/v1/rpc/prepare_former_athlete_exit_ticket_v1':
   p=route.request.post_data_json;assert self.role=='coach' and p['p_team']=='fixture-team';self.preps.append(p)
   return route.fulfill(json=dict(ticket=ticket,expires_at='2026-12-11T04:00:00Z',impact=dict(current_status='active',requested_status=p['p_status'],athlete_has_account=True,guardian_links=1,guardians_with_other_enrolled_athletes=1,parent_team_memberships_without_other_enrolled_athletes=0,pending_invites=1)))
  if path=='/rest/v1/rpc/confirm_former_athlete_exit_ticket_v1':
   p=route.request.post_data_json;assert self.role=='coach' and p=={'p_ticket':ticket};self.confirms.append(p)
   if not self.committed:
    self.committed=True;self.athletes['fixture-team'][0]['status']='graduated';return route.abort()
   return route.fulfill(json=dict(status='graduated',already_applied=True))
  if path=='/rest/v1/rpc/former_athlete_archive_v1':return route.fulfill(json=[])
  return super().respond(route)
def run(b,role,root):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 page.set_default_timeout(5000);page.on('pageerror',lambda e: print('pageerror:',e,flush=True));api=API(role);fixture(page,api,root,True);print(role,'login',flush=True)
 if role=='coach':
  page.locator('#adminTab51').click();assert page.locator('#state21 option[value=graduated]').evaluate('x=>x.disabled');assert page.locator('#state21 option[value=withdrawn]').evaluate('x=>x.disabled')
  if page.locator('#rosterGrouping158').count():page.locator('#rosterGrouping158').select_option('list')
  cards=page.locator('#list21 [data-exit-impact]');card=cards.first
  if card.locator("xpath=ancestor::details[contains(@class,'rosterTools158')]").count():card.locator("xpath=ancestor::details[contains(@class,'rosterTools158')]").locator(':scope > summary').click()
  expect(card).to_be_visible()
  print('admin',flush=True);card.locator('summary').click();card.get_by_role('button',name='卒業の場合を確認').click()
  expect(card.get_by_text('解除対象の保護者リンク：1件',exact=True)).to_be_visible()
  print('preview',flush=True);confirm=card.get_by_role('button',name='卒業を確定する',exact=True);expect(confirm).to_be_disabled()
  assert len(api.preps)==1 and len(api.confirms)==0
  card.get_by_role('checkbox').check();expect(confirm).to_be_enabled();confirm.click()
  print('confirmed clicked',flush=True);retry=card.get_by_role('button',name='同じ確認で再試行する',exact=True);expect(retry).to_be_enabled()
  expect(card.get_by_role('button',name='退会の場合を確認')).to_be_disabled()
  retry.click();expect(page.locator('#message21')).to_contain_text('卒業手続きが完了しました。')
  assert len(api.preps)==1 and len(api.confirms)==2 and all(p=={'p_ticket':ticket} for p in api.confirms)
  expect(page.locator('#roster-heading-graduated')).to_be_visible()
  # Former status remains uneditable, while the ordinary profile may still be edited.
  former=page.locator('#roster-heading-graduated').locator('..')
  former.get_by_role('button',name='編集',exact=True).click();expect(page.locator('#state21')).to_be_disabled();expect(page.locator('#state21')).to_have_value('graduated')
  expect(page.locator('#name21')).to_be_enabled()
 else:
  expect(page.locator('#list21 [data-exit-impact]')).to_have_count(0);assert not api.preps and not api.confirms
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible()
 page.close();print('PASS beta142 confirmed exit, explicit checkbox, ACK recovery, old edit restrictions, mobile',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  with w.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role,Path(sys.argv[1]).resolve())
