"""Actual beta entry point, synthetic three roles and goal deadline/input."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.writes=[];self.linked_sibling=role=='parent'
  self.goals=[dict(id='g1',event='1500m',unit='seconds',target=270,deadline='2026-12-31'),dict(id='g2',event='800m',unit='seconds',target=120,deadline='2026-12-08'),dict(id='g3',event='走幅跳',unit='meters',target=5,deadline='2026-12-31'),dict(id='g4',event='3000m',unit='seconds',target=600,deadline='2026-12-08')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/athlete_goals':
   if method=='POST':
    assert self.role=='athlete';d=r.request.post_data_json;assert d['team_id']=='fixture-team' and d['athlete_id']=='a';self.writes.append(d);self.goals.append(dict(d,id='new'));return r.fulfill(json=[])
   assert method=='GET';return r.fulfill(json=self.goals if q.get('athlete_id')==['eq.a'] and q.get('team_id')==['eq.fixture-team'] else [])
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date,id']:
   assert method=='GET'
   def rec(id,event,v,day,**extra):
    return dict(id=id,event=event,result_value=v,result_unit='seconds',competition_date=day,competition_name='架空大会',wind=None,official=True,approval_status='approved',**extra)
   rows=[rec('r1','1500m',285,'2026-12-05'),rec('r2','800m',119,'2026-12-10'),rec('r3','800m',130,'2026-12-05'),rec('r4','3000m',590,'2026-12-08'),dict(rec('p','1500m',260,'2026-12-07'),approval_status='pending'),dict(rec('w','1500m',255,'2026-12-07'),wind=3)]
   return r.fulfill(json=rows if q['athlete_id']==['eq.a'] and q['team_id']==['eq.fixture-team'] else [])
  if u.path in ('/rest/v1/meet_standards','/rest/v1/standard_reviews','/rest/v1/development_milestones','/rest/v1/saved_paces'):
   if method=='POST':
    assert self.role=='coach' and u.path.endswith('meet_standards');self.writes.append(r.request.post_data_json)
   return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/read_health_040':return r.fulfill(json=[])
  if u.path=='/rest/v1/rpc/can_write_injury_note_040':return r.fulfill(json=False)
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role)
 fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope > summary').click()
 dev.get_by_role('button',name='育成・大会' if role=='coach' else '目標・大会',exact=True).click()
 cards=dev.locator('.goal-card146')
 expect(cards).to_have_count(4)
 expect(cards.first).to_have_attribute('data-goal-state','挑戦中')
 assert sorted(cards.evaluate_all("els=>els.map(x=>x.dataset.goalState)"))==sorted(['挑戦中','期限後達成','記録待ち','期限内達成'])
 expect(cards.filter(has_text='1500m')).to_contain_text('目標まであと 15.00秒')
 expect(cards.filter(has_text='800m')).to_contain_text('期限内のベスト：2:10.00')
 expect(cards.filter(has_text='3000m')).to_contain_text('期限内達成')
 expect(cards.filter(has_text='走幅跳')).to_contain_text('比較できる公認・承認済み記録はありません')
 assert all('記録値を確認してください' not in x for x in cards.all_text_contents())
 if role=='athlete':
  f=dev.locator('form').filter(has=p.get_by_role('button',name='目標を登録',exact=True))
  f.locator('[name=event]').fill('5000m');f.locator('[name=deadline]').fill('2026-12-31')
  f.locator('[name=target]').fill('4:99');f.get_by_role('button',name='目標を登録').click()
  expect(f.get_by_role('status')).to_contain_text('記録の形式');assert not a.writes
  f.locator('[name=target]').fill('１６分３０秒');f.get_by_role('button',name='目標を登録').click()
  expect(cards).to_have_count(5);assert len(a.writes)==1 and a.writes[0]['target']==990
 else:
  expect(dev.get_by_role('button',name='目標を登録',exact=True)).to_have_count(0)
  if role=='coach':
   form=dev.locator('form').filter(has=p.get_by_role('button',name='標準記録を登録'))
   form.locator('[name=fiscal_year]').fill('2026');form.locator('[name=meet]').fill('架空大会');form.locator('[name=event]').fill('走幅跳')
   form.locator('[name=unit]').select_option('meters');form.locator('[name=target]').fill('6.5')
   form.locator('[name=valid_from]').fill('2026-04-01');form.locator('[name=valid_through]').fill('2027-03-31')
   form.get_by_role('button',name='標準記録を登録').click()
   expect(cards).to_have_count(4);assert len(a.writes)==1 and a.writes[0]['target']==6.5
  else:expect(dev.get_by_role('button',name='標準記録を登録')).to_have_count(0)
  dev.get_by_label('育成記録の選手').select_option('sibling' if role=='parent' else 'c')
  expect(cards).to_have_count(0)
  expect(dev.get_by_text('目標は未登録です。',exact=True)).to_be_visible()
  dev.get_by_label('育成記録の選手').select_option('a');expect(cards).to_have_count(4)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(cards).to_have_count(0);p.close();print('PASS goal cards',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('athlete','parent','coach'):run(b,role)
