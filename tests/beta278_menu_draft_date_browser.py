"""Selected calendar day must seed new coach menu drafts, never overwrite entered content."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture

class DraftApi(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.new_drafts=[]
 def respond(self,route):
  r=route.request
  if urlsplit(r.url).path=='/rest/v1/training_menus' and r.method=='POST':
   assert self.role=='coach'
   row=r.post_data_json
   assert row['team_id']=='fixture-team' and row['draft'] is True
   self.new_drafts.append(row)
   self.rows.append(dict(row,id='fixture-new-draft'))
   return route.fulfill(json=[{'id':'fixture-new-draft'}])
  return super().respond(route)
ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
LARGE=os.getenv('SAKURA_DRAFT_LARGE')=='1'
def run(b,role):
 p=b.new_page(viewport={'width':390 if LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if LARGE else '125%')+"')")
 a=DraftApi(role);cal=fixture(p,a,ROOT,True)
 editor=p.locator('#plannerEditor26');date=p.locator('#menuDate24')
 if role!='coach':
  expect(editor).to_be_hidden();p.close();return
 cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
 expect(p.locator('#plannerSelectedDay99')).to_contain_text('2026-12-11')
 editor.locator('summary').click();expect(date).to_be_visible()
 if BASE:
  print('BASE selected 12/11: draft date=',repr(date.input_value()),flush=True)
  assert not date.input_value()
  p.close();return
 expect(date).to_have_value('2026-12-11')
 # A pristine auto-filled date follows a new selected day.
 cal.locator('[data-log-date="2026-12-13"]').click()
 expect(date).to_have_value('2026-12-13')
 # Do not write a menu under an unintended date when changing calendar selection.
 p.locator('#menuDetail24').fill('架空の練習メニュー')
 cal.locator('[data-log-date="2026-12-16"]').click()
 expect(date).to_have_value('2026-12-13')
 expect(p.locator('#menuDetail24')).to_have_value('架空の練習メニュー')
 p.locator('#menuCancel24').click()
 expect(date).to_have_value('2026-12-16')
 date.fill('2026-12-18')
 cal.locator('[data-log-date="2026-12-19"]').click()
 expect(date).to_have_value('2026-12-18')
 p.locator('#menuCancel24').click();expect(date).to_have_value('2026-12-19')
 p.locator('#menuDetail24').fill('架空新規下書き')
 p.locator('#menuForm24 button[type=submit]').click()
 expect(p.locator('#menuSaveStatus24')).to_contain_text('下書きを保存しました')
 assert len(a.new_drafts)==1 and a.new_drafts[0]['training_date']=='2026-12-19'
 expect(date).to_have_value('2026-12-19')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 print('PASS selected draft calendar seed, manual date and draft preserved',flush=True)
 p.close()

if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ['coach','athlete','parent']:run(b,role)
