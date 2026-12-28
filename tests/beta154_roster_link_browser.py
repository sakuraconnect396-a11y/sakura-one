"""Coach-only link state uses fictional REST; no login status inference or writes."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import os,sys
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.links=[];self.fail_link=False;self.foreign=False;self.guardians=True;self.hold=False;self.held=None
  self.athletes['fixture-team'][0]['user_id']='11111111-1111-4111-8111-111111111111'
  self.athletes['fixture-team'][2]['user_id']=None
  self.athletes['fixture-other-team'][0]['user_id']='22222222-2222-4222-8222-222222222222'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_team_settings' and not self.guardians:return r.fulfill(json=[dict(show_guardians=False,show_fees=True,team_kind='school',morning_fields=[])])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':
   assert r.request.method=='POST' and r.request.post_data_json.get('p_kind')=='profiles';return r.fulfill(json=[])
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event,status,competition_category,user_id,team_id']:
   assert self.role=='coach' and r.request.method=='GET'
  if u.path=='/rest/v1/parent_links' and q.get('select')==['team_id,athlete_id']:
   assert r.request.method=='GET' and self.role=='coach';t=q['team_id'][0][3:];self.links.append(t)
   assert q['order']==['athlete_id.asc,parent_user_id.asc'] and q['limit']==['200']
   if self.hold and t=='fixture-team':self.held=r;return
   if self.fail_link:return r.fulfill(status=503,json={})
   if self.foreign:return r.fulfill(json=[dict(team_id='foreign',athlete_id='a')])
   return r.fulfill(json=[dict(team_id=t,athlete_id='a'),dict(team_id=t,athlete_id='a')] if t=='fixture-team' else [])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 a=API(role);fixture(p,a,ROOT,True);admin=p.locator('#adminTab51')
 if role!='coach':expect(admin).to_be_hidden();assert not a.links;p.close();return
 admin.click();root=p.locator('#list21');summary=p.locator('#athleteLinkSummary154')
 expect(summary).to_contain_text('在籍 2名。選手：連携済み 1名 ／ 未連携 1名')
 expect(summary).to_contain_text('保護者と紐付いた選手：連携済み 1名 ／ 未連携 1名')
 expect(summary).to_contain_text('ログイン状況とは異なります')
 card=root.locator('.item').filter(has=p.locator('.roster-link154')).filter(has_text='架空 Ａ').first
 expect(card.locator('.roster-link154')).to_contain_text('選手：連携済み');expect(card.locator('.roster-link154')).to_contain_text('保護者：連携済み')
 c=root.locator('.item').filter(has=p.locator('.roster-link154')).filter(has_text='架空C').first
 expect(c.locator('.roster-link154')).to_contain_text('選手：未連携');expect(c.locator('.roster-link154')).to_contain_text('保護者：未連携')
 p.locator('#athleteFilterDetails30 summary').click();p.locator('#athleteOptions30 input[name="athleteLink154"][value="unlinked"]').check();expect(card).to_be_hidden();expect(c).to_be_visible()
 p.locator('#athleteFilterReset30').click();a.fail_link=True;p.locator('#refresh21').click();expect(summary).to_contain_text('保護者と紐付いた選手：連携済み 0名 ／ 未連携 0名 ／ 確認中・未確認 2名')
 expect(c.locator('.roster-link154')).to_contain_text('保護者：確認できない')
 a.fail_link=False;a.foreign=True;p.locator('#refresh21').click();expect(c.locator('.roster-link154')).to_contain_text('保護者：確認できない')
 a.foreign=False;a.hold=True;p.locator('#refresh21').click();expect(summary).to_contain_text('確認中・未確認 2名');assert a.held
 a.hold=False;p.locator('#team21').select_option('fixture-other-team');expect(summary).to_contain_text('在籍 1名。選手：連携済み 1名');expect(root.get_by_text('架空C',exact=False)).to_have_count(0);expect(summary).to_contain_text('保護者と紐付いた選手：連携済み 0名 ／ 未連携 1名');a.held.fulfill(json=[dict(team_id='fixture-team',athlete_id='a')]);expect(summary).to_contain_text('在籍 1名。選手：連携済み 1名')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(root).to_be_empty();p.close();print('PASS coach link state, filters, errors, foreign scope, team switch, logout',flush=True)
def no_guardians(b):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block');a=API('coach');a.guardians=False;fixture(p,a,ROOT,True);p.locator('#adminTab51').click();expect(p.locator('#athleteLinkSummary154')).to_contain_text('選手：連携済み 1名');assert not a.links;assert '保護者と紐付いた選手' not in p.locator('#athleteLinkSummary154').inner_text();p.close();print('PASS guardian-disabled no read',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
   no_guardians(b)
