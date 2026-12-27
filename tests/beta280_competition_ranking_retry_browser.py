"""Coach competition ranking follows a complete read; retry without leaving the section."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
LARGE=os.getenv('SAKURA_RANK_LARGE')=='1'
uid=lambda n:f'00000000-0000-0000-0000-{n:012d}'
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.fail=True;self.rank_calls=[];self.changed=False;self.empty=False;self.hold=False;self.held=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if q.get('order')==['id.asc'] and u.path in ('/rest/v1/athletes','/rest/v1/competition_records'):
   assert self.role=='coach' and r.request.method=='GET'
   team=q['team_id'][0][3:];cursor=q.get('id',[''])[0];self.rank_calls.append((team,u.path,cursor))
   assert team in self.athletes
   if u.path.endswith('/athletes'):
    if cursor:return r.fulfill(json=[])
    return r.fulfill(json=[dict(id=uid(i),name=('別チーム' if team=='fixture-other-team' else '架空')+str(i),grade='中1',status='active',competition_category='female' if i==2 else 'male') for i in range(1,4)])
   if cursor:
    if self.fail:
     self.fail=False;return r.fulfill(status=503,json={'code':'503'})
    return r.fulfill(json=[])
   rows=[] if self.empty else [dict(id=uid(i+10),athlete_id=uid((i+1)//2),competition_date='2026-12-02',event='800m' if i%2 else '1500m',result_value=120+i if i%2 else (235 if self.changed and i==4 else 240+i),result_unit='seconds',wind=None,official=True,approval_status='approved') for i in range(1,7)]
   if self.hold:self.held=(r,rows);return
   return r.fulfill(json=rows)
  return super().respond(r)

def check(b,role):
 p=b.new_page(viewport={'width':390 if LARGE else 320,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+('200%' if LARGE else '125%')+"')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 menu=p.locator('#rankingMenuV1')
 if role!='coach':
  expect(menu).to_be_hidden();assert not a.rank_calls;p.close();return
 if not menu.evaluate('e=>e.open'):menu.locator(':scope>summary').click()
 rank=menu.locator('#teamRanking68');rank.locator(':scope>summary').click()
 expect(rank.get_by_text('ランキングを取得できません。',exact=True)).to_be_visible()
 expect(rank.locator('[data-ranking-card]')).to_have_count(0)
 retry=rank.get_by_role('button',name='競技記録ランキングを再取得',exact=True)
 if BASE:
  expect(retry).to_have_count(0);print('BASE second-page failure has no retry control',flush=True);p.close();return
 expect(retry).to_be_visible();retry.click()
 expect(rank.locator('[data-ranking-card]')).to_have_count(3)
 event=rank.get_by_label('ランキング種目');division=rank.get_by_label('現在の所属区分');gender=rank.get_by_label('競技区分')
 event.select_option('["1500m","seconds"]');division.select_option('中学生');gender.select_option('female')
 expect(rank.locator('[data-ranking-card]')).to_have_count(1);expect(rank.locator('[data-ranking-card]')).to_contain_text('4:04.00')
 refresh=rank.get_by_role('button',name='競技記録ランキングを更新',exact=True)
 a.fail=True;a.changed=True;refresh.click()
 expect(rank.get_by_text('ランキングを取得できません。',exact=True)).to_be_visible();expect(rank.locator('[data-ranking-card]')).to_have_count(0)
 retry.click();expect(rank.locator('[data-ranking-card]')).to_have_count(1);expect(rank.locator('[data-ranking-card]')).to_contain_text('3:55.00')
 expect(event).to_have_value('["1500m","seconds"]');expect(division).to_have_value('中学生');expect(gender).to_have_value('female')
 a.empty=True;refresh.click();expect(rank.get_by_text('集計できる公式・承認済み記録がありません。',exact=True)).to_be_visible()
 expect(refresh).to_be_visible();a.empty=False;refresh.click();expect(rank.locator('[data-ranking-card]')).to_have_count(1)
 # Late old results cannot appear after leaving the tab.
 a.hold=True;refresh.click()
 for _ in range(100):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held
 p.locator('#scheduleTab49').click();a.held[0].fulfill(json=a.held[1]);a.hold=False
 expect(rank.locator('[data-ranking-card]')).to_have_count(0)
 p.locator('#recordsTab49').click()
 if not menu.evaluate('e=>e.open'):menu.locator(':scope>summary').click()
 if not rank.evaluate('e=>e.open'):rank.locator(':scope>summary').click()
 expect(rank.locator('[data-ranking-card]')).to_have_count(3)
 expect(gender).to_have_value('all')
 gender.select_option('female')
 p.locator('#team21').select_option('fixture-other-team')
 if not menu.evaluate('e=>e.open'):menu.locator(':scope>summary').click()
 if not rank.evaluate('e=>e.open'):rank.locator(':scope>summary').click()
 expect(rank.locator('[data-ranking-card]')).to_have_count(3)
 expect(rank.locator('[data-ranking-card]').first).to_contain_text('別チーム')
 expect(gender).to_have_value('all')
 p.locator('#logout20').click();expect(rank.locator('[data-ranking-card]')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 print('PASS complete retry/refresh with filter state, no partial or stale rank',flush=True);p.close()
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ['coach','athlete','parent']:check(b,role)
