"""Synthetic browser check of coach PB entry unification and role/team-specific navigation."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta146_goal_readability_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(Base):
 def __init__(self,role='coach',mixed=False):
  super().__init__(role);self.mixed=mixed;self.history=[];self.fail_picker=False;self.mutations=[]
  if mixed:self.athletes['fixture-other-team'][0]['user_id']='fixture-user'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);method=r.request.method
  if self.mixed and u.path=='/rest/v1/team_members':
   return r.fulfill(json=[{'role':'coach','teams':{'id':'fixture-team','name':'架空コーチチーム'}},{'role':'athlete','teams':{'id':'fixture-other-team','name':'架空選手チーム'}}])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active'] and q.get('order')==['name.asc,id.asc']:
   assert self.role=='coach';team=q['team_id'][0][3:]
   if self.mixed:assert team=='fixture-team'
   if self.fail_picker:self.fail_picker=False;return r.fulfill(status=503,json={})
   return r.fulfill(json=[a for a in self.athletes[team] if a['status']=='active'] if q['offset']==['0'] else [])
  if u.path=='/rest/v1/competition_records':
   if method!='GET':self.mutations.append(method);raise AssertionError('Unexpected competition mutation')
   team=q.get('team_id',[''])[0][3:];athlete=q.get('athlete_id',[''])[0][3:]
   if q.get('order')==['competition_date.desc,id.desc']:
    self.history.append((team,athlete))
    assert athlete in [a['id'] for a in self.athletes[team] if a['status']=='active']
    return r.fulfill(json=[dict(id='fixture-'+athlete,event='800m',result_value=122,result_unit='seconds',competition_date='2026-12-10',competition_name='架空大会 '+athlete,wind=None,official=True,approval_status='approved')] if q['offset']==['0'] else [])
   if q.get('order')==['competition_date,id'] and athlete=='b':
    return r.fulfill(json=[dict(id='formerly',event='1500m',result_value=290,result_unit='seconds',competition_date='2026-12-01',competition_name='在籍外の架空大会',wind=None,official=True,approval_status='approved')])
  return super().respond(r)
def run(browser,mixed=False):
 p=browser.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(mixed=mixed);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 dev=p.locator('#development038');dev.locator(':scope>summary').click()
 nav=dev.locator('.nav95');expect(nav.get_by_role('button',name='育成・大会')).to_have_attribute('aria-pressed','true')
 expect(nav.get_by_role('button',name='自己ベスト',exact=True)).to_have_count(0)
 expect(dev.locator('.competitionEntry165')).to_have_count(0)
 select=dev.get_by_label('育成記録の選手');expect(select).to_have_value('a')
 expect(dev.locator('.goal-card146')).to_have_count(4)
 select.select_option('b');expect(dev.get_by_text('在籍外の選手の過去の記録',exact=True)).to_be_visible()
 expect(dev.locator('[data-former166]')).to_contain_text('4:50.00')
 expect(dev.locator('.competitionEntry165')).to_have_count(0)
 select.select_option('c');expect(dev.get_by_role('button',name='架空Cの競技記録・自己ベストへ')).to_be_visible()
 nav.get_by_role('button',name='怪我・体調').click();expect(dev.get_by_role('button',name='架空Cの競技記録・自己ベストへ')).to_be_visible()
 if mixed:
  dev.get_by_label('育成記録のチーム').select_option('fixture-other-team')
  if p.locator('#memberCompetitionUnify169').count():
   expect(nav.get_by_role('button',name='自己ベスト',exact=True)).to_have_count(0)
   expect(dev.locator('.competitionEntry165')).to_have_count(0)
   expect(dev.get_by_role('button',name='別チーム選手の競技記録・自己ベストへ')).to_be_visible()
  else:
   expect(nav.get_by_role('button',name='自己ベスト',exact=True)).to_be_visible()
   nav.get_by_role('button',name='自己ベスト',exact=True).click()
   expect(dev.locator('.competitionEntry165')).to_be_visible()
   expect(dev.get_by_role('button',name='別チーム選手の競技記録・自己ベストへ')).to_have_count(0)
  dev.get_by_label('育成記録のチーム').select_option('fixture-team')
  expect(nav.get_by_role('button',name='自己ベスト',exact=True)).to_have_count(0)
  expect(dev.locator('.competitionEntry165')).to_have_count(0)
  expect(dev.get_by_role('button',name='架空 Ａの競技記録・自己ベストへ')).to_be_visible()
  dev.get_by_role('button',name='架空 Ａの競技記録・自己ベストへ').click()
  expectedTeam='fixture-team';expectedAthlete='a'
 else:
  dev.get_by_label('育成記録のチーム').select_option('fixture-other-team')
  expect(dev.get_by_role('button',name='別チーム選手の競技記録・自己ベストへ')).to_be_visible()
  a.fail_picker=True
  dev.get_by_role('button',name='別チーム選手の競技記録・自己ベストへ').click()
  expectedTeam='fixture-other-team';expectedAthlete='d'
  comp=p.locator('#competition56')
  expect(comp.get_by_role('button',name='選手一覧を再取得')).to_be_visible()
  assert not a.history
  comp.get_by_role('button',name='選手一覧を再取得').click()
 comp=p.locator('#competition56');expect(comp).to_have_js_property('open',True)
 expect(p.locator('#team21')).to_have_value(expectedTeam);expect(comp.locator('#competitionAthlete56')).to_have_value(expectedAthlete)
 expect(comp.get_by_text('架空大会 '+expectedAthlete,exact=True)).to_be_visible()
 assert a.history and all(x==(expectedTeam,expectedAthlete) for x in a.history)
 expect(dev).to_have_js_property('open',False);expect(comp.locator('.competitionEntry165')).to_have_count(1)
 assert not a.mutations
 p.locator('#homeTab45').click();p.locator('#familyQuickV1').get_by_role('button',name='自己ベストを入力',exact=True).click()
 expect(comp).to_have_js_property('open',True);expect(comp.locator('#competitionAthlete56')).to_have_value('')
 expect(dev).to_have_js_property('open',False)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#logout20').click();expect(comp.locator('[data-competition-record]')).to_have_count(0)
 assert not a.mutations;p.close();print('PASS single coach record entry, former PB, scoped jump, home and logout', 'mixed' if mixed else 'coach',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   run(b);run(b,True)
