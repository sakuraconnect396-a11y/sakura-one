"""Actual beta admin location disclosure, stale team guard, weekdays preserved."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta156_unified_menus_browser import API
ROOT=Path(sys.argv[1])
class Locations(API):
 def __init__(self,role):
  super().__init__(role);self.locrows={'fixture-team':[dict(team_id='fixture-team',id='east',name='架空東',is_active=True,practice_days=4),dict(team_id='fixture-team',id='west',name='架空西',is_active=False,practice_days=None)],'fixture-other-team':[dict(team_id='fixture-other-team',id='other',name='別チーム拠点',is_active=True,practice_days=8)]};self.calls=[];self.writes=[];self.hold=False;self.pending=None
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/team_locations' and q.get('select')==['team_id,id,name,is_active,practice_days'] and r.request.method=='GET':
   assert self.role=='coach';team=q['team_id'][0][3:];self.calls.append(team)
   if self.hold and team=='fixture-team':self.pending=r;return
   return r.fulfill(json=self.locrows[team])
  if u.path=='/rest/v1/team_locations' and r.request.method=='PATCH':
   assert self.role=='coach'
   team=q['team_id'][0][3:];row=next(x for x in self.locrows[team] if x['id']==q['id'][0][3:]);data=r.request.post_data_json;self.writes.append((team,row['id'],data.copy()))
   if 'practice_days' in data:
    assert q['practice_days']==['eq.'+str(row['practice_days'])] if row['practice_days'] else q['practice_days']==['is.null']
   else:assert q['is_active']==['eq.'+str(row['is_active']).lower()]
   row.update(data);return r.fulfill(json=[dict(id=row['id'],**data)])
  return super().respond(r)
def run(b,role):
 p=b.new_page(viewport={'width':320,'height':780},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='125%')")
 p.set_default_timeout(10000);a=Locations(role);fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#locationAdmin58')).to_be_hidden();assert not a.calls;p.close();print('PASS role hidden',role);return
 p.locator('#adminTab51').click();panel=p.locator('#locationAdmin58');expect(panel).to_be_visible();expect(panel).not_to_have_attribute('open','')
 expect(panel.locator('#locationCount164')).to_have_text('2拠点')
 assert a.calls==['fixture-team']
 panel.locator(':scope > summary').click();east=panel.locator('.locationCard164').filter(has_text='架空東')
 west=panel.locator('.locationCard164').filter(has_text='架空西')
 expect(east.locator('.locationBadge164')).to_have_text('利用中');expect(west.locator('.locationBadge164')).to_have_text('停止中')
 tue=east.get_by_label('火曜',exact=True);wed=east.get_by_label('水曜',exact=True);expect(tue).to_be_checked();expect(wed).not_to_be_checked()
 assert tue.evaluate("el=>getComputedStyle(el.parentElement).backgroundColor")!=wed.evaluate("el=>getComputedStyle(el.parentElement).backgroundColor")
 wed.check();panel.locator(':scope > summary').click();panel.locator(':scope > summary').click()
 expect(wed).to_be_checked();assert a.calls==['fixture-team']
 east.get_by_role('button',name='練習曜日を保存').click();expect(east.get_by_text('保存しました。',exact=False)).to_be_visible()
 assert a.writes==[('fixture-team','east',{'practice_days':12})]
 old=west.get_by_role('button',name='再開').element_handle()
 # Switch current team with old panel in DOM and verify any stale handler is inert.
 p.locator('#team21').select_option('fixture-other-team');expect(panel).not_to_have_attribute('open','')
 expect(panel.locator('#locationCount164')).to_have_text('1拠点')
 panel.locator(':scope > summary').click();expect(panel.locator('.locationCard164')).to_have_count(1)
 expect(panel.get_by_text('別チーム拠点',exact=True)).to_be_visible()
 old.evaluate('el=>el.click()');assert len(a.writes)==1
 panel.locator('.locationCard164').get_by_role('button',name='利用停止').click()
 expect(panel.locator('.locationBadge164')).to_have_text('停止中')
 assert a.writes[-1]==('fixture-other-team','other',{'is_active':False})
 # Late response from the former team must not replace current rows.
 a.hold=True;p.locator('#team21').select_option('fixture-team')
 for _ in range(80):
  if a.pending:break
  p.wait_for_timeout(50)
 assert a.pending
 p.locator('#team21').select_option('fixture-other-team');expect(panel.locator('#locationCount164')).to_have_text('1拠点')
 panel.locator(':scope > summary').click()
 a.hold=False;a.pending.fulfill(json=a.locrows['fixture-team'])
 expect(panel.get_by_text('別チーム拠点',exact=True)).to_be_visible();expect(panel.get_by_text('架空東',exact=True)).to_have_count(0)
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.locator('#manageTab45').click();p.locator('#logout20').click();expect(panel.locator('#locationRows58')).to_be_empty();p.close()
 print('PASS compact scope-safe location admin, selected weekday tint, unsaved collapse, exact conditional writes, stale switch/response/logout',role,flush=True)
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as b:
  for role in ('coach','athlete','parent'):run(b,role)
