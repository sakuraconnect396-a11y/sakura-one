"""Exact beta131 UI regression, synthetic identities and REST."""
import os,sys
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1])
class API(DiaryCalendarAPI):
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,status,user_id,grade,competition_category']:
   if self.role=='athlete':
    return route.fulfill(json=[dict(id='a',name='架空本人',status='active',user_id='fixture-user'),dict(id='unlinked',name='架空別人',status='active',user_id='other')])
   if self.role=='parent':
    return route.fulfill(json=[dict(id='a',name='架空の子A',status='active',user_id='child'),dict(id='sibling',name='架空の子B',status='active',user_id='child2'),dict(id='unlinked',name='架空別人',status='active',user_id='other')])
  if u.path in ('/rest/v1/saved_paces','/rest/v1/athlete_goals','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones','/rest/v1/monthly_fees'):return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert route.request.method=='POST' and route.request.post_data_json['p_kind']=='profiles'
   return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return route.fulfill(json=False)
  return super().respond(route)
tabs={'home':'homeTab45','schedule':'scheduleTab49','records':'recordsTab49','contact':'contactTab49','manage':'manageTab45','admin':'adminTab51'}
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);api.linked_sibling=role=='parent';fixture(p,api,root,True)
 status=p.locator('#status20');expect(status).to_have_attribute('data-auth-ready','true')
 for tab in list(tabs) if role=='coach' else list(tabs)[:-1]:
  button=p.locator('#'+tabs[tab]);button.click();expect(button).to_have_attribute('aria-pressed','true')
  assert status.evaluate('x=>x.getBoundingClientRect().width<=1')
  expect(status).to_have_attribute('aria-live','polite')
  if tab=='manage':
   expect(p.locator('#cloudNote31')).to_be_visible()
   expect(p.get_by_role('heading',name='その他・アカウント設定')).to_be_visible()
   expect(p.locator('#teams20 .teamRole131').first).to_have_text({'coach':'コーチ','athlete':'選手','parent':'保護者'}[role])
   expect(p.get_by_role('heading',name='招待コードでチームに参加')).to_be_visible()
  else:expect(p.locator('#cloudNote31')).to_be_hidden()
  if role!='coach':
   expect(p.locator('#adminTab51')).to_be_hidden();expect(p.locator('#staffDashboard040')).to_be_hidden();expect(p.locator('#coachSiblingFeeV1')).to_be_hidden()
  if tab=='schedule' and role!='coach':
   expect(p.locator('[data-member-heading-v1]').first).to_contain_text('予定・出欠')
  if tab=='records':
   dev=p.locator('#development038')
   expect(dev.locator('.record-menu-name-v1')).to_have_text({'coach':'自己ベスト・選手育成','athlete':'自己ベスト・目標・体調','parent':'お子さんの自己ベスト・目標'}[role])
   if role!='coach':
    expect(p.locator('[data-member-heading-v1]').first).to_contain_text('記録')
    dev.locator(':scope > summary').click()
    expect(dev.get_by_role('button',name='目標・大会',exact=True)).to_be_visible()
    if role=='parent':
     select=dev.get_by_label('育成記録の選手')
     expect(select.locator('option')).to_have_text(['架空の子A','架空の子B'])
    else:
     expect(dev.get_by_label('育成記録の選手')).to_have_count(0)
     expect(dev.locator('.best95')).to_be_visible()
    assert '架空別人' not in dev.inner_text()
    dev.locator(':scope > summary').click()
  if role=='athlete':assert '月謝の確認' not in p.locator('body').inner_text()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),(role,tab)
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible()
 expect(status).not_to_have_attribute('data-auth-ready','true');assert status.evaluate('x=>x.getBoundingClientRect().width>1')
 p.route('**/auth/v1/token*',lambda r:r.fulfill(status=400,json={'error':'invalid_grant','error_description':'Invalid login credentials'}))
 p.locator('#email20').fill('test@example.invalid');p.locator('#password20').fill('wrong-password');p.locator('#login20 button[type=submit]').click()
 expect(status).not_to_have_text('接続中…');assert status.evaluate('x=>x.getBoundingClientRect().width>1')
 p.close();print('PASS role tabs, status, navigation, labels, mobile, logout, auth error',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('coach','athlete','parent'):run(b,role)
