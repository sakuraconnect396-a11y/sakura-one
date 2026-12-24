"""Fictional coach roster, no real team data or writes."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from beta154_roster_link_browser import API
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class LocationAPI(API):
 def __init__(self,role):
  super().__init__(role);self.location_reads=[];self.location_fail=False;self.wrong=False;self.delay=False;self.pending_loc=None;self.assign=[('a','s1'),('a','s2'),('b','s2')]
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path in ('/rest/v1/athlete_locations','/rest/v1/team_locations') and q.get('select') in (['team_id,athlete_id,location_id'],['team_id,id,name,is_active']):
   assert self.role=='coach' and r.request.method=='GET';team=q['team_id'][0][3:];offset=int(q['offset'][0]);assert q['limit']==['200'];self.location_reads.append((u.path,team,offset))
   if self.location_fail:return r.fulfill(status=503,json={})
   if u.path.endswith('/team_locations'):
    rows=[dict(team_id=team,id='s1',name='架空東',is_active=True),dict(team_id=team,id='s2',name='架空西',is_active=False)]+[dict(team_id=team,id='z'+str(i),name='架空'+str(i),is_active=True) for i in range(199)] if team=='fixture-team' else [dict(team_id=team,id='s3',name='別拠点',is_active=True)]
    return r.fulfill(json=rows[offset:offset+200])
   if self.delay and team=='fixture-team':self.pending_loc=r;return
   rows=[dict(team_id='foreign' if self.wrong else team,athlete_id=a,location_id=l) for a,l in self.assign] if team=='fixture-team' else [dict(team_id=team,athlete_id='d',location_id='s3')]
   return r.fulfill(json=rows[offset:offset+200])
  if u.path=='/rest/v1/athlete_locations' and q.get('select')==['location_id']:
   assert self.role=='coach'
   return r.fulfill(json=[dict(location_id=l) for a,l in self.assign if a==q['athlete_id'][0][3:]])
  if u.path=='/rest/v1/athlete_locations' and r.request.method=='DELETE':
   assert self.role=='coach' and q['team_id']==['eq.fixture-team']
   self.assign.remove((q['athlete_id'][0][3:],q['location_id'][0][3:]));return r.fulfill(status=204,body='')
  if u.path=='/rest/v1/team_locations' and q.get('select')==['id,name'] and q.get('is_active')==['eq.true']:
   return r.fulfill(json=[dict(id='s1',name='架空東')])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=LocationAPI(role);fixture(p,a,ROOT,True)
 if role!='coach':expect(p.locator('#adminTab51')).to_be_hidden();assert not a.location_reads;p.close();return
 p.locator('#adminTab51').click()
 root=p.locator('#list21');card=lambda name:root.locator('.item').filter(has=p.locator('.roster-location155')).filter(has_text=name).first
 A=card('架空 Ａ');B=card('架空B');C=card('架空C');labels=lambda c:c.locator('.roster-location155')
 expect(labels(A)).to_contain_text('架空東');expect(labels(A)).to_contain_text('架空西（停止中）');expect(labels(B)).to_contain_text('架空西（停止中）');expect(labels(C)).to_contain_text('未設定')
 assert ('/rest/v1/team_locations','fixture-team',200) in a.location_reads
 p.locator('#athleteFilterDetails30 summary').click()
 p.locator('#athleteOptions30 input[name="locations155"][value="site:s2"]').check();expect(A).to_be_visible();expect(B).to_be_visible();expect(C).to_be_hidden()
 p.locator('#athleteOptions30 input[name="status"][value="active"]').check();expect(A).to_be_visible();expect(B).to_be_hidden()
 p.locator('#athleteFilterReset30').click()
 if A.locator('.rosterTools158').count():A.locator('.rosterTools158 > summary').click()
 A.get_by_text('所属拠点の設定',exact=True).click();A.get_by_label('架空東',exact=True).uncheck();A.get_by_role('button',name='所属拠点を更新').click()
 expect(A).to_contain_text('所属拠点を更新しました。');expect(labels(A)).not_to_contain_text('架空東');expect(labels(A)).to_contain_text('架空西（停止中）')
 assert ('a','s1') not in a.assign
 a.location_fail=True;p.locator('#refresh21').click();expect(labels(A)).to_contain_text('確認できない');expect(labels(C)).not_to_contain_text('未設定')
 a.location_fail=False;a.wrong=True;p.locator('#refresh21').click();expect(labels(A)).to_contain_text('確認できない')
 a.wrong=False;a.delay=True;p.locator('#refresh21').click();expect(labels(A)).to_contain_text('確認中')
 for _ in range(40):
  if a.pending_loc:break
  p.wait_for_timeout(50)
 assert a.pending_loc
 a.delay=False;p.locator('#team21').select_option('fixture-other-team');D=card('別チーム選手');expect(labels(D)).to_contain_text('別拠点');expect(A).to_have_count(0)
 a.pending_loc.fulfill(json=[dict(team_id='fixture-team',athlete_id='a',location_id='s2')]);expect(labels(D)).to_contain_text('別拠点');assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(root).to_be_empty();p.close();print('PASS locations, stopped, multi, pagination, combined filters, save refresh, failures, switch/logout',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
