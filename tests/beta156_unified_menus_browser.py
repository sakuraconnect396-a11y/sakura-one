"""UI-only beta156; all six tabs, three roles, no real accounts or writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.notes=False;self.polls=False;self.image_calls=0
 def respond(self,route):
  u=urlsplit(route.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_notes_052':
   if q.get('select')==['audience']:return route.fulfill(json=[])
   return route.fulfill(json=[dict(id='fixture-note',team_id='fixture-team',archived=False,title='架空ノート',body='架空本文',pinned=False,revision=1,updated_at='2026-12-11T00:00:00Z',audience='all')] if self.notes else [])
  if u.path=='/rest/v1/rpc/team_note_audience_ready_v1':return route.fulfill(json=True)
  if '/functions/v1/note-images-v1/' in u.path:
   self.image_calls+=1;return route.fulfill(status=503,json={})
  if u.path=='/rest/v1/rpc/team_poll_list_052':return route.fulfill(json=[dict(id='fixture-poll',title='架空投票',deadline='2026-12-23T15:00:00Z',createdAt='2026-12-11T00:00:00Z',closed=False,multiple=False,myChoices=[],options=['はい','いいえ'],totals=None)] if self.polls else [])
  if u.path in ('/rest/v1/saved_paces','/rest/v1/athlete_goals','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones','/rest/v1/monthly_fees'):return route.fulfill(json=[])
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return route.fulfill(json=False)
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return route.fulfill(json=[])
  if u.path in ('/rest/v1/rpc/ranking_read_settings_v1','/rest/v1/rpc/ranking_consent_settings_v1'):return route.fulfill(json=[])
  return super().respond(route)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);a.linked_sibling=role=='parent';a.parent_shared=True
 fixture(p,a,ROOT,True)
 def tab(id):
  p.locator('#'+id).click();expect(p.locator('#'+id)).to_have_attribute('aria-pressed','true')
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(role,id)
 tab('homeTab45');expect(p.locator('#familyQuickV1')).to_be_visible()
 if role=='athlete':assert p.locator('[data-home-action]').evaluate_all('xs=>xs.map(x=>x.dataset.homeAction)')==(['diary','attendance','best','goal','race','contact'] if 'homePriority266Style' in (ROOT/'index.html').read_text() else ['diary','attendance','race','best','contact'])
 tab('scheduleTab49');expect(p.locator('#seasonSchedule037')).to_be_visible()
 expect(p.locator('#recordQuickV1')).to_be_hidden()
 tab('recordsTab49');expect(p.locator('#recordQuickV1')).to_be_hidden();expect(p.locator('#recordQuickGroupsV1')).to_be_empty()
 if role=='coach':
  for sel in ('#diary39','#competition56','#rankingMenuV1'):
   expect(p.locator(sel+' > summary')).to_be_visible()
  assert p.locator('#planner26 > details:visible').evaluate_all('xs=>xs.map(x=>x.id)')==['diary39','competition56','rankingMenuV1']
  p.locator('#diary39 > summary').click();expect(p.locator('#diaryAthlete39')).to_be_visible()
  p.locator('#competition56 > summary').click();expect(p.locator('#competitionAthlete56')).to_be_visible()
  p.locator('#team21').select_option('fixture-other-team');expect(p.locator('#team21')).to_have_value('fixture-other-team')
  p.locator('#team21').select_option('fixture-team')
 else:
  expect(p.locator('#staffDashboard040')).to_be_hidden();expect(p.locator('#reflectionCoach052')).to_be_hidden()
  expect(p.locator('#member22 .family-diary-v1').first.locator(':scope > summary')).to_be_visible()
  d=p.locator('#member22 .family-diary-v1').first;d.locator(':scope > summary').click();expect(d).to_have_attribute('open','')
  if role=='parent':
   selector=p.locator('[data-child-team="fixture-team"]');selector.select_option('sibling')
   expect(p.locator('[data-parent-athlete] .family-diary-v1').first).to_be_visible()
   assert p.evaluate("()=>[...document.querySelectorAll('[data-parent-athlete] .family-diary-v1')].every(d=>d.recordQuickV1.athlete==='sibling')")
 tab('contactTab49');expect(p.locator('#contactQuickV1')).to_be_hidden();expect(p.locator('#parentTeamNoticeJumpV1')).to_be_hidden()
 n=p.locator('#teamNotes052 .contactCard156').first;poll=p.locator('#teamPolls052')
 expect(n).to_be_visible();expect(poll).to_be_visible()
 expect(n.get_by_text('コーチからのお知らせはまだありません。' if role=='parent' else 'チームノートはまだありません。',exact=True)).to_be_visible()
 expect(poll.get_by_text('回答できる投票はまだありません。' if role=='parent' else 'チーム投票はまだありません。',exact=True)).to_be_visible()
 assert '0件のお知らせ' not in n.inner_text() and '0件の投票' not in poll.inner_text()
 assert '画像添付を確認できません' not in n.inner_text() and a.image_calls==0
 assert n.get_by_text('新しいノートを書く',exact=True).count()==(1 if role=='coach' else 0)
 assert poll.get_by_text('新しい投票を作る',exact=True).count()==(1 if role=='coach' else 0)
 # Now one note and one poll, including a genuine image-readiness failure.
 a.notes=a.polls=True
 n.get_by_role('button',name='お知らせを更新する' if role=='parent' else 'ノートを更新').click()
 expect(n.get_by_role('heading',name='架空ノート')).to_be_visible()
 expect(n.get_by_text('画像添付を確認できません。',exact=False)).to_be_visible()
 poll.get_by_role('button',name='投票の状況を確認する' if role=='parent' else '投票を更新').click()
 expect(poll.get_by_role('heading',name='架空投票')).to_be_visible()
 if role=='coach':expect(n.get_by_label('表示するノート')).to_be_visible()
 p.locator('#notices48 > summary').click();expect(p.locator('#notices48')).to_have_attribute('open','')
 p.locator('#chatPushPanelV1 > summary').click();expect(p.locator('#chatPushPanelV1')).to_have_attribute('open','')
 if role=='coach':
  tab('adminTab51');expect(p.locator('#team21')).to_be_visible();expect(p.locator('#staffDashboard040')).to_be_visible()
 else:expect(p.locator('#adminTab51')).to_be_hidden()
 tab('manageTab45');expect(p.get_by_role('heading',name='その他・アカウント設定')).to_be_visible()
 p.locator('#logout20').click();expect(p.locator('#login20')).to_be_visible();expect(p.locator('#teamNotes052')).to_be_empty()
 p.close();print('PASS unified menus, contact empty/nonempty states, role boundaries, all tabs',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  with w.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
