"""Exact live-candidate home action cards with synthetic Auth/REST only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
root=Path(sys.argv[1]).resolve()
assert 'beta' in str(root)
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.unread=2;self.fee_reads=[];self.fail_chat=False;self.diary_mode=None
 def respond(self,route):
  u=urlsplit(route.request.url)
  if u.path=='/rest/v1/rpc/get_chat_unread_total_v1':
   return route.fulfill(status=503,json={}) if self.fail_chat else route.fulfill(json=self.unread)
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return route.fulfill(json=False)
  if u.path in ('/rest/v1/saved_paces','/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones'):return route.fulfill(json=[])
  if u.path=='/rest/v1/training_logs' and self.diary_mode and parse_qs(u.query).get('select',[''])[0]=='id,athlete_id,log_date,detail,session_kind':
   if self.diary_mode=='error':return route.fulfill(status=503,json={})
   return route.fulfill(json=[])
  if u.path=='/rest/v1/monthly_fees':
   self.fee_reads.append(self.role);assert self.role=='parent';return route.fulfill(json=[])
  return super().respond(route)
def run(b,role):
 page=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 page.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 api=API(role);fixture(page,api,root,True);page.locator('#homeTab45').click()
 quick=page.locator('#familyQuickV1');expect(quick).to_be_visible()
 buttons=quick.locator('button[data-home-action]')
 expected={'athlete':['diary','attendance','race','best','contact'],'parent':['attendance','fees','diary','best','contact'],'coach':['attendance','best','contact']}[role]
 if 'homePriority266Style' in (root/'index.html').read_text():expected={'athlete':['diary','attendance','best','goal','race','contact'],'parent':['attendance','fees','goal','diary','best','contact'],'coach':['attendance','menu','coach-diary','athletes','best','contact']}[role]
 expect(buttons).to_have_count(len(expected));assert buttons.evaluate_all('bs=>bs.map(b=>b.dataset.homeAction)')==expected
 assert buttons.evaluate_all('bs=>bs.every(b=>b.offsetHeight>=58&&b.scrollWidth<=b.clientWidth)')
 assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not api.fee_reads
 status=quick.locator('[data-home-status=contact]');expect(status).to_have_text('未読チャット 2件')
 expect(page.locator('#chatUnreadBadgeV1')).to_be_visible();expect(page.locator('#chatUnreadHomeV1')).not_to_be_visible()
 api.unread=0;page.locator('#homeTab45').click();expect(status).to_have_text('未読チャットなし')
 api.fail_chat=True;page.locator('#homeTab45').click();expect(status).to_have_text('新着の連絡を確認')
 api.fail_chat=False;api.unread=2
 if role=='athlete':
  diary_status=quick.locator('[data-home-status=diary]');expect(diary_status).to_have_text('今日の記録 2件')
  api.diary_mode='empty';page.locator('#homeTab45').click();expect(diary_status).to_have_text('今日の記録はまだありません')
  api.diary_mode='error';page.locator('#homeTab45').click();expect(diary_status).to_have_text('今日の記録を取得できませんでした')
  api.diary_mode=None;page.locator('#homeTab45').click();expect(diary_status).to_have_text('今日の記録 2件')
  assert not quick.get_by_role('button',name='月謝の確認',exact=True).count()
  quick.get_by_role('button',name='練習日誌',exact=True).click();expect(page.locator('#member22 .family-diary-v1').first).to_have_attribute('open','')
  page.locator('#homeTab45').click()
  quick.get_by_role('button',name='練習・大会の出欠',exact=True).click();expect(page.locator('#scheduleTab49')).to_have_attribute('aria-pressed','true')
  page.locator('#homeTab45').click();quick.get_by_role('button',name='大会予定を登録',exact=True).click()
  editor=page.locator('#seasonSchedule037 .schedule-editor037');expect(editor.get_by_role('heading',name='大会予定を登録')).to_be_visible()
  editor.get_by_role('button',name='閉じる',exact=True).click()
  page.locator('#homeTab45').click();quick.get_by_role('button',name='自己ベストを入力',exact=True).click();expect(page.locator('#manage45')).to_have_attribute('data-entry95','member-best' if page.locator('#memberCompetitionUnify169').count() else 'best')
 elif role=='parent':
  expect(quick.locator('[data-home-status=diary]')).to_have_text('共有された日誌を確認')
  quick.get_by_role('button',name='月謝の確認',exact=True).click();expect(page.locator('[data-team-fee039]').first).to_have_attribute('open','')
  assert not quick.get_by_role('button',name='大会予定を登録',exact=True).count()
  page.locator('#homeTab45').click();quick.get_by_role('button',name='お子さんの練習日誌',exact=True).click();expect(page.locator('[data-parent-athlete] .family-diary-v1').first).to_have_attribute('open','')
  page.locator('#homeTab45').click();quick.get_by_role('button',name='お子さんの自己ベストを確認',exact=True).click()
  if page.locator('#memberCompetitionUnify169').count():expect(page.locator('#manage45')).to_have_attribute('data-entry95','member-best')
  else:expect(page.locator('#development038')).to_have_attribute('open','')
 else:
  assert not quick.get_by_role('button',name='月謝の確認',exact=True).count()
  quick.get_by_role('button',name='出欠管理',exact=True).click();expect(page.locator('#events46')).to_be_visible()
  page.locator('#homeTab45').click();quick.get_by_role('button',name='自己ベストを入力',exact=True).click()
  if page.locator('#developmentUnify166').count():
   expect(page.locator('#competition56')).to_have_attribute('open','');expect(page.locator('#development038')).not_to_have_attribute('open','')
  else:expect(page.locator('#development038')).to_have_attribute('open','')
 page.locator('#homeTab45').click();quick.get_by_role('button',name='チームからの連絡',exact=True).click();expect(page.locator('#contactTab49')).to_have_attribute('aria-pressed','true')
 page.locator('#logout20').click();expect(page.locator('#login20')).to_be_visible()
 expect(quick.locator('button')).to_have_count(0);expect(quick).to_be_hidden()
 if role!='parent':assert not api.fee_reads
 page.close();print('PASS beta127 home actions, truthful state, role privacy, navigation, logout',role,flush=True)
if __name__=="__main__":
 with sync_playwright() as p:
  eng=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (p.webkit.launch() if eng=='webkit' else p.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for r in ('athlete','parent','coach'):run(b,r)
