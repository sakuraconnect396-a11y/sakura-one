"""Three-role competition history/PB and goal precision, no synthetic writes."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta191_competition_event_input_browser import API as CompetitionAPI,rec,UUID
from beta146_goal_readability_browser import API as GoalAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(CompetitionAPI):
 def __init__(self,role):
  super().__init__(role)
  self.records['a']+=[rec('precise1','走幅跳',6.121,'meters'),rec('precise2','走幅跳',6.124,'meters'),rec('small','架空計測距離',0.001,'meters')]
  self.records['sibling']+=[rec('private','走幅跳',9.876,'meters')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/competition_records' and q.get('order')==['id.asc'] and self.role=='coach':
   assert r.request.method=='GET'
   return r.fulfill(json=[] if 'id' in q else [
    dict(rec(UUID(101),'走幅跳',6.121,'meters'),athlete_id=UUID(1)),
    dict(rec(UUID(102),'走幅跳',6.124,'meters'),athlete_id=UUID(2))])
  return super().respond(r)
class Goals(GoalAPI):
 def __init__(self,role):
  super().__init__(role)
  self.goals=[dict(id='precise',event='走幅跳',unit='meters',target=6.124,deadline='2026-12-31')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date,id']:
   assert r.request.method=='GET'
   return r.fulfill(json=[rec('precise1','走幅跳',6.121,'meters')] if q['athlete_id']==['eq.a'] and q['team_id']==['eq.fixture-team'] else [])
  return super().respond(r)
def page(b,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 return p
def run(b,role,w,s):
 p=page(b,w,s);api=API(role);fixture(p,api,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 panel.get_by_role('button',name='さらに50件を表示',exact=True).click()
 first='6.12 m' if BASE else '6.121 m';second='6.12 m' if BASE else '6.124 m';small='0.00 m' if BASE else '0.001 m'
 for id,text in [('precise1',first),('precise2',second),('small',small),('r6','4.80 m'),('r2','4:30.00')]:
  expect(panel.locator('[data-competition-record="'+id+'"]')).to_contain_text(text)
 expect(panel.locator('.pb145-card').filter(has_text='走幅跳')).to_contain_text(second)
 assert panel.get_by_text('9.876 m',exact=True).count()==0
 if role=='parent':expect(panel.locator('.competitionEntry165')).to_have_count(0)
 if role=='coach':
  ranks=p.locator('#rankingMenuV1');ranks.locator(':scope>summary').click();r=ranks.locator('#teamRanking68');r.locator(':scope>summary').click()
  select=r.get_by_label('ランキング種目');select.select_option('["走幅跳","meters"]')
  cards=r.locator('[data-ranking-card]');expect(cards).to_have_count(2)
  expect(cards.first).to_contain_text(second);expect(cards.last).to_contain_text(first)
  expect(cards.first).to_contain_text('架空C')
 assert not api.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(panel.locator('.pb145-card')).to_have_count(0);p.close()
 p=page(b,w,s);api=Goals(role);fixture(p,api,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 card=dev.locator('.goal-card146');expect(card).to_have_count(1);expect(card).to_have_attribute('data-goal-state','挑戦中')
 expect(card).to_contain_text(second);expect(card).to_contain_text('自己ベスト：'+first)
 expect(card).to_contain_text('目標まであと '+('0.00 m' if BASE else '0.003 m'))
 if role=='parent':expect(dev.get_by_role('button',name='目標を登録',exact=True)).to_have_count(0)
 assert not api.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(card).to_have_count(0);p.close()
 print(('BASE rounded ' if BASE else 'PASS exact ')+'record/PB/goal '+role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
