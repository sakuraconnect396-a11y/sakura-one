"""Synthetic offset-page overlap: never render or copy an uncertain menu list."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta289_planner_partial_browser import API as PartialAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(PartialAPI):
 def __init__(self,role):
  super().__init__(role);self.fail_practice=False;self.mode='overlap';self.writes=[];self.pages=[];self.held_page=None
 def respond(self,route):
  r=route.request;u=urlsplit(r.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_menus' and r.method in ('POST','PATCH','DELETE'):
   self.writes.append(r.method);return route.fulfill(status=400,json={'message':'fixture: unexpected write'})
  if u.path=='/rest/v1/training_menus' and q.get('limit')==['63']:
   off=int(q.get('offset',['0'])[0]);self.pages.append(off)
   if self.deny_menus:return route.fulfill(status=403,json={'code':'42501'})
   rows=[dict(row) for row in self.rows[off:off+63]]
   if self.mode=='hold' and off==62:
    self.held_page=(route,[dict(self.rows[61]),*rows]);return
   if self.mode=='overlap' and off==62:rows.insert(0,dict(self.rows[61]))
   elif self.mode=='first' and off==0:rows[1]=dict(rows[0])
   elif self.mode=='missing' and off==0:rows[1].pop('id')
   elif self.mode=='lookahead' and off==0:rows[-1]=dict(rows[0])
   return route.fulfill(json=rows)
  return super().respond(route)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(s)+"%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#planner26')).to_be_hidden();assert not a.writes;p.close();return
 cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
 p.locator('#plannerListToggle99').click()
 status=p.locator('#menuStatus23');lst=p.locator('#menuList23');more=p.locator('#menuMore25');retry=p.locator('#refreshMenus23')
 cp=p.locator('#plannerCopy26');edit=p.locator('#plannerEditLoad27')
 expect(lst.locator('.planner-menu')).to_have_count(63)
 # Retain independent pasted input, but never synthesize a copy from bad page.
 p.locator('#plannerBulk26 > summary').click();p.locator('#plannerPaste26').fill('架空の手入力')
 more.click()
 if '--baseline' in sys.argv:
  expect(lst.locator('.planner-menu')).to_have_count(67)
  expect(lst.get_by_text('架空メニュー 061',exact=True)).to_have_count(2)
  expect(status).to_contain_text('67件を表示しています')
  expect(cp).to_be_enabled();expect(edit).to_be_enabled()
  p.locator('#plannerPaste26').fill('')
  cp.click()
  assert p.locator('#plannerPaste26').input_value().count('架空メニュー 061')==2
  print('BASE duplicate=2, copied duplicate=2, count=67',w,s,flush=True);p.close();return
 expect(status).to_contain_text('重複または不整合')
 expect(lst.locator('.planner-menu')).to_have_count(0)
 expect(cp).to_be_disabled();expect(edit).to_be_disabled();expect(more).to_be_hidden();expect(retry).to_be_visible()
 expect(p.locator('#plannerPaste26')).to_have_value('架空の手入力')
 for mode in ('first','missing','lookahead'):
  a.mode=mode;retry.click();expect(status).to_contain_text('重複または不整合');expect(lst.locator('.planner-menu')).to_have_count(0);expect(cp).to_be_disabled();expect(edit).to_be_disabled()
 a.mode='normal';retry.click();expect(lst.locator('.planner-menu')).to_have_count(63);more.click()
 expect(lst.locator('.planner-menu')).to_have_count(66);expect(lst.get_by_text('架空メニュー 061',exact=True)).to_have_count(1)
 expect(status).to_contain_text('66件を表示しています');expect(cp).to_be_enabled();expect(edit).to_be_enabled()
 p.locator('#plannerPaste26').fill('');cp.click()
 copied=p.locator('#plannerPaste26').input_value().splitlines();assert len(copied)==65 and sum('架空メニュー 061' in row for row in copied)==1
 p.locator('#plannerEdit27 > summary').click();edit.click();expect(p.locator('#plannerEditRows27 .planner-edit-row')).to_have_count(65)
 a.deny_menus=True;p.locator('#plannerToday58').click()
 expect(status).to_contain_text('アクセス権限がありません');expect(lst.locator('.planner-menu')).to_have_count(0);expect(cp).to_be_disabled();expect(edit).to_be_disabled()
 a.deny_menus=False;retry.click();expect(lst.locator('.planner-menu')).to_have_count(63)
 a.mode='hold';more.click()
 for _ in range(60):
  if a.held_page:break
  p.wait_for_timeout(50)
 assert a.held_page
 a.mode='normal';p.locator('#plannerToday58').click();expect(lst.locator('.planner-menu')).to_have_count(63)
 old,rows=a.held_page;old.fulfill(json=rows);p.wait_for_timeout(150)
 expect(lst.locator('.planner-menu')).to_have_count(63);expect(status).not_to_contain_text('不整合')
 more.click();expect(lst.locator('.planner-menu')).to_have_count(66)
 assert not a.writes
 p.locator('#logout20').click();expect(lst.locator('.planner-menu')).to_have_count(0)
 p.close();print('PASS overlap/first/missing/lookahead/retry/copy/edit/403/stale/logout; 65 unique drafts, writes0',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
