"""Fictional pagination overlap: never present duplicate history as complete."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta285_competition_history_compact_browser import API as Base
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.overlap=True
  self.records=[dict(self.records[0],id=f'r{i:03}',competition_name=f'架空大会{i}',result_value=120+i) for i in range(200,-1,-1)]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/competition_records' and q.get('order')==['competition_date.desc,id.desc']:
   assert r.request.method=='GET' and q['team_id']==['eq.fixture-team']
   child=q['athlete_id'][0][3:];off=int(q['offset'][0]);self.reads.append(child)
   if self.role=='parent':assert child in ('a','sibling') and 'notes' not in q['select'][0]
   elif self.role=='athlete':assert child=='a'
   else:assert child in ('a','c')
   if child!='a':return r.fulfill(json=[dict(self.records[0],id='other',competition_name='別選手の記録',event='400m',result_value=50)] if off==0 else [])
   # After insertion ahead of the cursor, second offset page overlaps and includes the last row.
   return r.fulfill(json=self.records[:200] if off==0 else (self.records[199:] if self.overlap else self.records[200:]) if off==200 else [])
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(s)+"%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();panel.locator('#competitionAthlete56').select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 vis=panel.locator('[data-competition-record]:visible')
 if BASE:
  expect(panel.get_by_text('全202件のうち10件を表示',exact=True)).to_be_visible()
  print('REPRODUCED duplicate 202 total for 201 unique records',role,flush=True);p.close();return
 expect(panel.get_by_text('競技記録をすべて取得できませんでした。',exact=True)).to_be_visible()
 expect(panel.locator('.pb145-card')).to_have_count(0);expect(vis).to_have_count(0)
 a.overlap=False
 panel.get_by_role('button',name='競技記録を読み直す',exact=True).click()
 expect(panel.get_by_text('全201件のうち10件を表示',exact=True)).to_be_visible()
 expect(panel.locator('.pb145-card')).to_have_count(1)
 expect(panel.locator('.pb145-card')).to_contain_text('2:00.00')
 for _ in range(4):
  panel.get_by_role('button',name='さらに50件を表示').click()
 expect(vis).to_have_count(201)
 ids=vis.evaluate_all('(cards)=>cards.map(c=>c.dataset.competitionRecord)')
 assert len(ids)==len(set(ids))==201 and not a.writes
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(p.locator('.pb145-card')).to_have_count(0);p.close()
 print('PASS',role,w,s,'overlap rejected, retry complete, exact unique history & PB, logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in (((320,125),) if BASE else ((320,125),(390,200))):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
