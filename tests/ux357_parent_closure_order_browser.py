"""Two linked fictional teams: chronological closures and independence of slow response."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta297_parent_home_closure_scope_browser import API as Base,TEAM_A,TEAM_B,TEAM_C
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self):
  super().__init__();self.hold_a=False;self.held_a=None;self.reads357=[];self.link_fail=set()
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',[''])[0][3:];sel=q.get('select',[''])[0]
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true'] and sel=='id,title,event_date,end_date,calendar_location_id,calendar_closure':
   assert t in (TEAM_A,TEAM_B) and r.request.method=='GET'
   self.reads357.append((t,'events'));self.holiday_reads.append(t)
   if t in self.fail:return r.fulfill(status=503,json={})
   rows=[('east','架空東の休み','east','2026-12-24'),('west','架空西の休み','west','2026-12-27'),('unlinked','表示禁止の休み','unlinked','2026-12-12')] if t==TEAM_A else [('b','架空Bの休み',None,'2026-12-15')]
   data=[dict(id=i,title=title,event_date=date,end_date=date,calendar_location_id=site,calendar_closure=True) for i,title,site,date in rows]
   if t==TEAM_A and self.hold_a:self.hold_a=False;self.held_a=(r,data);return
   return r.fulfill(json=data)
  if u.path=='/rest/v1/athlete_locations' and sel=='athlete_id,location_id' and t in (TEAM_A,TEAM_B):
   self.reads357.append((t,'links'))
   if t in self.link_fail:return r.fulfill(status=503,json={})
  if u.path=='/rest/v1/team_locations' and sel=='id,name,is_active,practice_days' and t in (TEAM_A,TEAM_B):
   self.reads357.append((t,'sites'))
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API() if role=='parent' else DiaryCalendarAPI(role)
 fixture(p,a,ROOT,True);p.locator('#homeTab45').click();home=p.locator('#homeMenus45')
 if role!='parent':
  expect(home.locator('.homeMonth52')).to_be_visible();expect(home.get_by_text('休みのお知らせを確認中…',exact=True)).to_have_count(0);p.close()
  print('PASS role unaffected',role,w,s,flush=True);return
 cards=home.locator('.break100');expect(cards).to_have_count(3)
 expect(home.get_by_text('休みのお知らせを確認中…',exact=True)).to_have_count(0)
 p.wait_for_timeout(200);a.reads357.clear();a.holiday_reads.clear();a.hold_a=True
 p.locator('#homeTab45').click()
 for _ in range(100):
  if a.held_a:break
  p.wait_for_timeout(25)
 assert a.held_a
 if BASE:
  p.wait_for_timeout(250)
  assert TEAM_B not in a.holiday_reads
  expect(cards).to_have_count(0)
 else:
  # The second team's verified 15 Dec closure appears even with the first held.
  expect(cards).to_have_count(1)
  expect(cards.first).to_contain_text('架空Bの休み')
  expect(home.get_by_text('休みのお知らせを確認中…',exact=True)).to_be_visible()
  assert TEAM_B in a.holiday_reads
 r,data=a.held_a;r.fulfill(json=data);a.held_a=None
 expect(cards).to_have_count(3)
 order=[('B' if '架空Bの休み' in t else 'E' if '架空東の休み' in t else 'W') for t in cards.all_text_contents()]
 assert order==(['E','W','B'] if BASE else ['B','E','W']),order
 assert sorted(a.reads357)==sorted((t,k) for t in (TEAM_A,TEAM_B) for k in ('events','links','sites')),a.reads357
 print('BASE' if BASE else 'CANDIDATE',w,s,'order',order,'same 6 reads; verified B before A release',not BASE,flush=True)
 if BASE:p.close();return
 expect(cards.filter(has_text='架空東の休み')).to_contain_text('対象のお子さん：架空 Ａ')
 expect(cards.filter(has_text='架空西の休み')).to_contain_text('対象のお子さん：架空きょうだい')
 expect(home.get_by_text('表示禁止の休み',exact=False)).to_have_count(0)
 expect(home.get_by_text('休みのお知らせを確認中…',exact=True)).to_have_count(0)
 a.link_fail={TEAM_B};p.locator('#homeTab45').click();expect(cards).to_have_count(2);expect(home.get_by_text('未取得：架空チーム',exact=False)).to_be_visible()
 expect(cards.filter(has_text='架空Bの休み')).to_have_count(0)
 a.link_fail.clear();home.get_by_role('button',name='再取得',exact=True).click();expect(cards).to_have_count(3)
 a.fail={TEAM_A};p.locator('#homeTab45').click();expect(cards).to_have_count(1);expect(cards.first).to_contain_text('架空Bの休み');expect(home.get_by_text('休みのお知らせを取得できませんでした。',exact=True)).to_be_visible()
 a.fail.clear();a.hold_a=True;p.locator('#homeTab45').click()
 for _ in range(100):
  if a.held_a:break
  p.wait_for_timeout(25)
 assert a.held_a;expect(cards).to_have_count(1)
 p.locator('#logout20').click();expect(home).to_be_empty();r,data=a.held_a;r.fulfill(json=data);p.wait_for_timeout(180);expect(home).to_be_empty()
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS scoped closure/siblings, partial read failure, retry, stale logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  eng=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if eng=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('parent','athlete','coach'):run(b,role,w,s)
