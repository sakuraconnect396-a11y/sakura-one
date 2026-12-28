"""Synthetic guardian: site-specific closure text must identify the correct linked children."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta201_parent_home_scope_browser import API as Base,TEAM_A,TEAM_B,TEAM_C
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self):
  super().__init__();self.holiday_reads=[];self.fail=set()
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);t=q.get('team_id',[''])[0][3:]
  if u.path=='/rest/v1/team_events' and q.get('calendar_closure')==['eq.true'] and q.get('select')==['id,title,event_date,end_date,calendar_location_id,calendar_closure']:
   assert t in (TEAM_A,TEAM_B) and r.request.method=='GET';self.holiday_reads.append(t)
   if t in self.fail:return r.fulfill(status=503,json={})
   rows=[('east','架空東の休み','east'),('west','架空西の休み','west'),('ghost','架空の拠点名なし休み','ghost'),('all','架空全拠点休み',None),('unlinked','表示禁止の休み','unlinked')] if t==TEAM_A else [('b','架空Bの休み',None)]
   return r.fulfill(json=[dict(id=i,title=title,event_date='2026-12-20',end_date='2026-12-21',calendar_location_id=site,calendar_closure=True) for i,title,site in rows])
  if u.path=='/rest/v1/athlete_locations' and q.get('select')==['athlete_id,location_id'] and t in (TEAM_A,TEAM_B):
   rows=[('a','east'),('a','ghost'),('sibling','west'),('unlinked','unlinked')] if t==TEAM_A else [('d','b')]
   return r.fulfill(json=[dict(athlete_id=i,location_id=s) for i,s in rows])
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name,is_active,practice_days'] and t in (TEAM_A,TEAM_B):
   rows=[('east','世田谷クラス'),('west','横浜クラス'),('unlinked','表示禁止拠点')] if t==TEAM_A else [('b','架空B拠点')]
   return r.fulfill(json=[dict(id=i,name=n,is_active=True,practice_days=127) for i,n in rows])
  return super().respond(r)
def run(b,role,large):
 p=b.new_page(viewport={'width':390 if large else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if large else '125%')+"')")
 if role!='parent':
  a=DiaryCalendarAPI(role);fixture(p,a,ROOT,True);p.locator('#homeTab45').click();expect(p.locator('#homeMenus45')).to_be_visible();expect(p.locator('#homeMenus45').get_by_text('対象のお子さん：',exact=False)).to_have_count(0);p.close();print('PASS existing home unaffected',role,flush=True);return
 a=API();fixture(p,a,ROOT,True);p.locator('#homeTab45').click();home=p.locator('#homeMenus45');cards=home.locator('.break100');expect(cards).to_have_count(5)
 ghost=cards.filter(has_text='架空の拠点名なし休み');east=cards.filter(has_text='架空東の休み');west=cards.filter(has_text='架空西の休み');all_sites=cards.filter(has_text='架空全拠点休み')
 if BASE:
  expect(ghost).to_contain_text('全拠点');assert '架空 Ａ' not in east.inner_text();print('BASELINE missing location shown as all sites and siblings not distinguished',flush=True);p.close();return
 expect(ghost).to_contain_text('拠点名を確認できません');expect(ghost).not_to_contain_text('全拠点')
 expect(east).to_contain_text('世田谷クラス');expect(east).to_contain_text('対象のお子さん：架空 Ａ');expect(east).not_to_contain_text('架空きょうだい')
 expect(west).to_contain_text('横浜クラス');expect(west).to_contain_text('対象のお子さん：架空きょうだい');expect(west).not_to_contain_text('架空 Ａ')
 expect(all_sites).to_contain_text('全拠点');expect(all_sites).to_contain_text('架空 Ａ');expect(all_sites).to_contain_text('架空きょうだい')
 expect(cards.filter(has_text='架空Bの休み')).to_contain_text('対象のお子さん：架空 Ａ')
 expect(home.get_by_text('表示禁止の休み',exact=False)).to_have_count(0);assert set(a.holiday_reads)=={TEAM_A,TEAM_B}
 # A failed second-team read cannot erase verified first-team notices or label them as global.
 a.fail.add(TEAM_B);p.locator('#homeTab45').click();expect(cards).to_have_count(4);expect(home.get_by_text('休みのお知らせを取得できませんでした。',exact=True)).to_be_visible()
 a.fail.clear();home.get_by_role('button',name='再取得',exact=True).click();expect(cards).to_have_count(5);expect(ghost).not_to_contain_text('全拠点')
 p.locator('#recordsTab49').click();p.locator('#member22 [data-child-team=fixture-team]').select_option('sibling');p.locator('#homeTab45').click();expect(cards).to_have_count(5);expect(east).not_to_contain_text('架空きょうだい');expect(west).to_contain_text('架空きょうだい')
 assert not a.writes and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS site closure, linked siblings, missing site, independent retry, logout',390 if large else 320,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('parent','athlete','coach'):
    for large in ((False,) if BASE else (False,True)):run(b,role,large)
