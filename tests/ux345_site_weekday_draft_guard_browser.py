"""Coach site weekday drafts cannot be discarded by another site's create/toggle."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from diary_calendar_browser import fixture
from beta156_unified_menus_browser import API as Base
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def __init__(self,role):
  super().__init__(role)
  self.site_rows={'fixture-team':[dict(team_id='fixture-team',id='east',name='架空東',is_active=True,practice_days=4),dict(team_id='fixture-team',id='west',name='架空西',is_active=False,practice_days=None)],'fixture-other-team':[dict(team_id='fixture-other-team',id='other',name='別チーム拠点',is_active=True,practice_days=8)]}
  self.calls=[];self.writes=[];self.hold=False;self.held=None;self.fail=False
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query);m=r.request.method
  if u.path=='/rest/v1/team_locations':
   if q.get('select')==['team_id,id,name,is_active,practice_days'] and m=='GET':
    assert self.role=='coach';team=q['team_id'][0][3:];self.calls.append(team);return r.fulfill(json=self.site_rows[team])
   if m in ('PATCH','POST'):
    assert self.role=='coach'
    data=r.request.post_data_json;team=q['team_id'][0][3:] if m=='PATCH' else data['team_id']
    rid=q['id'][0][3:] if m=='PATCH' else 'added'+str(len(self.writes))
    self.writes.append((m,team,rid,data.copy()))
    if self.fail:return r.fulfill(status=503,json={'message':'fixture failure'})
    if m=='PATCH':
     row=next(x for x in self.site_rows[team] if x['id']==rid)
     for field in data:
      old=row[field];assert q[field]==(['is.null'] if old is None else ['eq.'+str(old).lower()])
     # Commit only once when the fixture responds.
     def done():
      row.update(data);r.fulfill(json=[dict(id=rid,**data)])
    else:
     def done():
      self.site_rows[team].append(dict(id=rid,team_id=team,name=data['name'],is_active=True,practice_days=None));r.fulfill(json=[])
    if self.hold:self.held=done;return
    return done()
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);panel=p.locator('#locationAdmin58')
 if role!='coach':
  expect(panel).to_be_hidden();assert not a.calls and not a.writes;p.close();print('PASS hidden',role,w,s,flush=True);return
 p.locator('#adminTab51').click();panel.locator(':scope>summary').click();expect(panel.locator('.locationCard164')).to_have_count(2)
 east=panel.locator('.locationCard164').filter(has_text='架空東');west=panel.locator('.locationCard164').filter(has_text='架空西')
 wed=east.get_by_label('水曜',exact=True);tue=east.get_by_label('火曜',exact=True)
 expect(tue).to_be_checked();expect(wed).not_to_be_checked();wed.check();expect(east.locator('form')).to_have_attribute('data-unsaved164','true')
 name=panel.locator('#locationName58');create=panel.get_by_role('button',name='拠点を追加');reload=panel.locator('#locationReload164');status=panel.locator('#locationStatus58')
 if BASE:
  if w==320:
   west.get_by_role('button',name='再開').click();expect(west.locator('.locationBadge164')).to_have_text('利用中')
   expect(wed).not_to_be_checked();assert len(a.writes)==1
  else:
   name.fill('架空新拠点');create.click();expect(panel.locator('.locationCard164')).to_have_count(3)
   expect(wed).not_to_be_checked();assert len(a.writes)==1
  print('BASE unsaved weekday silently discarded',w,s,a.writes[0][0],flush=True);p.close();return
 before=len(a.calls)
 west.get_by_role('button',name='再開').click();expect(status).to_contain_text('未保存の練習曜日')
 expect(wed).to_be_checked();expect(west.locator('.locationBadge164')).to_have_text('停止中')
 assert status.evaluate("e=>parseFloat(getComputedStyle(e).fontSize)>=parseFloat(getComputedStyle(document.documentElement).fontSize)&&e.scrollWidth<=e.clientWidth+1")
 if os.getenv('SAKURA_UX345_SHOT'):
  status.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(150);status.screenshot(path=os.environ['SAKURA_UX345_SHOT'])
 name.fill('架空新拠点');create.click();expect(status).to_contain_text('未保存の練習曜日')
 expect(name).to_have_value('架空新拠点');assert not a.writes and len(a.calls)==before
 # Revert the sole edit: no false dirty state, no redundant save requirement.
 wed.uncheck();expect(east.locator('form')).not_to_have_attribute('data-unsaved164','true')
 a.hold=True;west.get_by_role('button',name='再開').click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held and len(a.writes)==1
 expect(panel.locator('#locationRows58')).to_have_attribute('inert','');expect(create).to_be_disabled();expect(reload).to_be_disabled();expect(name).to_be_disabled()
 # Even a stale programmatic handler cannot start another write while the root is locked.
 create.evaluate('b=>b.form.dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}))');assert len(a.writes)==1
 a.hold=False;a.held();a.held=None
 expect(west.locator('.locationBadge164')).to_have_text('利用中');expect(create).to_be_enabled();expect(reload).to_be_enabled();expect(name).to_be_enabled()
 expect(wed).not_to_be_checked();expect(name).to_have_value('架空新拠点')
 # In-flight weekday save is also protected from destructive reload/create.
 wed.check();a.hold=True;east.get_by_role('button',name='練習曜日を保存').click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held and len(a.writes)==2
 create.click();expect(status).to_contain_text('保存中')
 reload.click();expect(status).to_contain_text('保存中');assert len(a.calls)==before+1
 a.hold=False;a.held();a.held=None;expect(east.get_by_text('保存しました。',exact=False)).to_be_visible()
 create.click();expect(panel.locator('.locationCard164')).to_have_count(3);expect(wed).to_be_checked();assert len(a.writes)==3
 # Network error releases lock without false success.
 a.fail=True;west.get_by_role('button',name='利用停止').click();expect(status).to_contain_text('変更できません')
 expect(create).to_be_enabled();expect(reload).to_be_enabled();expect(west.locator('.locationBadge164')).to_have_text('利用中')
 a.fail=False;wed.uncheck()
 p.once('dialog',lambda d:d.dismiss());reload.click();expect(wed).not_to_be_checked();expect(east.locator('form')).to_have_attribute('data-unsaved164','true')
 p.once('dialog',lambda d:d.accept());reload.click();expect(wed).to_be_checked()
 assert len(a.writes)==4
 # A late response from the old team must not redraw or lock the new team.
 a.hold=True;west.get_by_role('button',name='利用停止').click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held and len(a.writes)==5
 p.locator('#team21').select_option('fixture-other-team');expect(panel.locator('#locationCount164')).to_have_text('1拠点')
 panel.locator(':scope>summary').click();expect(panel.get_by_text('別チーム拠点',exact=True)).to_be_visible();expect(east).to_have_count(0);expect(create).to_be_enabled();expect(name).to_be_enabled()
 a.hold=False;a.held();a.held=None;p.wait_for_timeout(200)
 expect(panel.get_by_text('別チーム拠点',exact=True)).to_be_visible();expect(east).to_have_count(0);expect(create).to_be_enabled()
 p.locator('#logout20').click();expect(panel.locator('#locationRows58')).to_be_empty()
 assert len(a.writes)==5 and p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 p.close();print('PASS draft guard, no added writes/read while blocked, undo, pending lock, failure, explicit discard, scope',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
