"""Actual beta, synthetic Auth/REST only: athlete and guardian single competition entry."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self,role):
  super().__init__(role);self.history=[];self.record_mutations=[]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if u.path=='/rest/v1/competition_records':
   if method!='GET':self.record_mutations.append(method);raise AssertionError('Unexpected competition mutation')
   if q.get('order')==['competition_date.desc,id.desc']:
    assert q['team_id']==['eq.fixture-team']
    athlete=q['athlete_id'][0][3:];self.history.append(athlete)
    assert athlete in (('a','sibling') if self.role=='parent' else ('a',))
    assert (self.role=='athlete')==('notes' in q['select'][0])
    return r.fulfill(json=[dict(id='fixture-'+athlete,event='1500m',result_value=285 if athlete=='a' else 300,result_unit='seconds',competition_date='2026-12-10',competition_name='架空大会 '+athlete,wind=None,official=True,approval_status='approved')] if q['offset']==['0'] else [])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 nav=dev.locator('.nav95');expect(nav.get_by_role('button',name='目標・大会')).to_have_attribute('aria-pressed','true')
 expect(nav.get_by_role('button',name='自己ベスト',exact=True)).to_have_count(0)
 expect(dev.locator('.competitionEntry165')).to_have_count(0)
 expect(dev.locator('.goal-card146')).to_have_count(4)
 if role=='parent':
  dev.get_by_label('育成記録の選手').select_option('sibling')
  jump=dev.locator('[data-active-link166] button');expect(jump).to_be_visible();expect(jump).to_contain_text('架空のとても長いお子さんの名前')
  jump.click()
  expect(p.locator('#member22 select[data-child-team="fixture-team"]')).to_have_value('sibling')
  child='sibling'
 else:
  jump=dev.get_by_role('button',name='架空 Ａの競技記録・自己ベストへ');expect(jump).to_be_visible()
  jump.click();child='a'
 target=p.locator('#member22 [data-member-competition169="'+role+'"]')
 expect(target).to_have_count(1);expect(target).to_have_js_property('open',True)
 expect(target.locator('.pb145-card')).to_contain_text('5:00.00' if child=='sibling' else '4:45.00')
 assert a.history and all(x==child for x in a.history)
 expect(dev).to_have_js_property('open',False)
 expect(target.locator('.competitionEntry165')).to_have_count(1 if role=='athlete' else 0)
 p.locator('#homeTab45').click()
 p.locator('#familyQuickV1').get_by_role('button',name='自己ベストを入力' if role=='athlete' else 'お子さんの自己ベストを確認',exact=True).click()
 # β236+ explicitly chooses the child when multiple linked children exist.
 if role=='parent' and 'choice.dataset.parentChoice201' in (ROOT/'index.html').read_text():
  picker=p.locator('[data-parent-home-picker201]');expect(picker).to_be_visible()
  choices=picker.locator('[data-parent-choice201]');expect(choices).to_have_count(2)
  choices.filter(has_text='架空のとても長いお子さんの名前').click()
  expect(p.locator('#member22 select[data-child-team="fixture-team"]')).to_have_value('sibling')
 expect(p.locator('#manage45')).to_have_attribute('data-entry95','member-best')
 expect(target).to_have_js_property('open',True)
 expect(dev).to_have_js_property('open',False)
 if role=='athlete':expect(target.locator('.competitionEntry165')).to_have_js_property('open',True)
 else:expect(target.locator('.competitionEntry165')).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#recordsTab49').click();expect(dev).to_be_visible()
 expect(p.locator('#manage45')).not_to_have_attribute('data-entry95','member-best')
 p.locator('#logout20').click();expect(p.locator('#member22')).to_be_empty()
 assert not a.record_mutations;p.close();print('PASS unified member PB, goal entry, scoped child switch, home and logout',role,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for role in ('athlete','parent'):run(b,role)
