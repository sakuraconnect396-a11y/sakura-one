"""Multi-event profile editor and roster filters, fictional Auth/REST only."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import DiaryCalendarAPI,fixture
ROOT=Path(sys.argv[1]).resolve()
class API(DiaryCalendarAPI):
 def __init__(self,role):
  super().__init__(role);self.writes=[]
  self.athletes['fixture-team'][0]['event']='1500.3000';self.athletes['fixture-team'][0]['grade']='中学2年'
  self.athletes['fixture-team'][1]['event']='800m.1500m';self.athletes['fixture-team'][1]['grade']='中2'
  self.athletes['fixture-team'][2]['event']='障害物走（架空種目）';self.athletes['fixture-team'][2]['grade']='独自学年'
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and r.request.method in ('POST','PATCH'):
   assert self.role=='coach';d=r.request.post_data_json;self.writes.append(d.copy())
   if r.request.method=='POST':
    self.athletes[d['team_id']].append(dict(d,user_id=None));return r.fulfill(json=[{'id':d['id']}])
   team=q['team_id'][0][3:];mid=q['id'][0][3:];row=next(x for x in self.athletes[team] if x['id']==mid);row.update(d);return r.fulfill(json=[{'id':mid}])
  if u.path=='/rest/v1/rpc/former_athlete_archive_v1':return r.fulfill(json=[])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.on('pageerror',lambda e:print('page error',e,flush=True));p.set_default_timeout(10000)
 a=API(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#athleteEventPicker157')).to_be_hidden();expect(p.locator('#adminTab51')).to_be_hidden();p.close();print('PASS no coach registration',role,flush=True);return
 p.locator('#adminTab51').click()
 root=p.locator('#list21');expect(root.get_by_text('1500m・3000m',exact=False)).to_be_visible()
 form=p.locator('#form21');picker=p.locator('#athleteEventPicker157')
 def card(name):return root.locator('.item').filter(has_text=name).filter(has=p.get_by_role('button',name='編集',exact=True)).first
 A=card(a.athletes['fixture-team'][0]['name'])
 # Single selected 1500m filter matches both combinations, not a whole compound string.
 p.locator('#athleteFilterDetails30 summary').click()
 p.locator('#athleteOptions30 input[name="event"][value="1500m"]').check()
 expect(A).to_be_visible();expect(card(a.athletes['fixture-team'][1]['name'])).to_be_visible()
 expect(card(a.athletes['fixture-team'][2]['name'])).to_be_hidden()
 p.locator('#athleteFilterReset30').click()
 p.locator('#athleteOptions30 input[name="grade"][value="中学2年生"]').check()
 expect(A).to_be_visible();expect(card(a.athletes['fixture-team'][1]['name'])).to_be_visible()
 p.locator('#athleteFilterReset30').click()
 B=card(a.athletes['fixture-team'][1]['name']);B.get_by_role('button',name='編集',exact=True).click();expect(p.locator('#grade21')).to_have_value('中学2年生');p.locator('#save21').click();expect(p.locator('#writeStatus21')).to_contain_text('変更を保存しました');assert a.writes[-1]['grade']=='中2'
 A.get_by_role('button',name='編集',exact=True).click()
 expect(picker.locator('#athleteEventChosen157')).to_have_text('1500m ・ 3000m')
 expect(p.locator('#event21')).to_have_value('1500.3000')
 p.locator('#athleteEventChoices157 > summary').click()
 expect(picker.get_by_role('checkbox',name='1500m',exact=True)).to_be_checked()
 expect(picker.get_by_role('checkbox',name='3000m',exact=True)).to_be_checked()
 expect(p.locator('#grade21')).to_have_value('中学2年生')
 p.locator('#grade21').select_option('中学3年生')
 p.locator('#save21').click();expect(p.locator('#writeStatus21')).to_contain_text('変更を保存しました')
 assert a.writes[-1]['event']=='1500.3000','unchanged legacy must remain byte-for-byte'
 assert a.writes[-1]['grade']=='中学3年生'
 # Edit, select an unrelated discipline, remove 3000m, preserve chosen 1500m.
 A.get_by_role('button',name='編集',exact=True).click()
 p.locator('#athleteEventChoices157 > summary').click()
 picker.get_by_role('checkbox',name='3000m',exact=True).uncheck()
 picker.get_by_text('跳躍',exact=True).click();picker.get_by_role('checkbox',name='走幅跳',exact=True).check()
 p.locator('#save21').click();expect(p.locator('#writeStatus21')).to_contain_text('変更を保存しました')
 assert a.writes[-1]['event']=='1500m、走幅跳'
 # Unknown old event remains selected and can be retained or removed deliberately.
 C=card(a.athletes['fixture-team'][2]['name']);C.get_by_role('button',name='編集',exact=True).click()
 expect(picker.locator('#athleteEventChosen157')).to_contain_text('障害物走(架空種目)')
 expect(p.locator('#grade21')).to_have_value('独自学年')
 p.locator('#cancel21').click();expect(p.locator('#event21')).to_have_value('')
 # New coach registration with two selected events and a custom event.
 if form.is_hidden():p.locator('#eventOpenAthleteRegistrationV1').click()
 p.locator('#name21').fill('架空の新選手');p.locator('#grade21').select_option('大学2年生');p.locator('#athleteEventChoices157 > summary').click()
 picker.get_by_role('checkbox',name='1500m',exact=True).check();picker.get_by_role('checkbox',name='3000m',exact=True).check()
 picker.locator('#athleteEventCustom157').fill('トレイルラン');picker.locator('#athleteEventAdd157').click()
 expect(picker.locator('#athleteEventChosen157')).to_have_text('1500m ・ 3000m ・ トレイルラン')
 p.locator('#save21').click();expect(p.locator('#writeStatus21')).to_contain_text('選手を登録しました')
 assert a.writes[-1]['event']=='1500m、3000m、トレイルラン'
 assert a.writes[-1]['grade']=='大学2年生'
 expect(p.locator('#event21')).to_have_value('')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#team21').select_option('fixture-other-team');expect(p.locator('#event21')).to_have_value('')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(p.locator('#event21')).to_have_value('')
 p.close();print('PASS role-safe multi-events, legacy intact, add/remove, other events, individual roster filters, team/logout and mobile',flush=True)
if __name__=='__main__':
 with sync_playwright() as w:
  with w.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
   for role in ('coach','athlete','parent'):run(b,role)
