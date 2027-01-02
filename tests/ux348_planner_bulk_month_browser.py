"""Synthetic coach bulk-menu form: month switch must not save old month's drafts."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta289_planner_partial_browser import API as PartialAPI
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve()
class API(PartialAPI):
 def __init__(self,role):
  super().__init__(role);self.fail_practice=False
  self.rows=[dict(id='dec',training_date='2026-12-11',detail='架空12月の練習',notes=None,draft=True),
             dict(id='jan',training_date='2027-01-11',detail='架空1月の練習',notes=None,draft=True)]
  self.writes=[];self.checks=[];self.list_reads=[];self.hold_check=False;self.held=None
 def respond(self,route):
  r=route.request;u=urlsplit(r.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/training_menus':
   if r.method=='GET' and q.get('limit')==['63']:
    self.list_reads.append(q.get('training_date'))
    if self.deny_menus:return route.fulfill(status=403,json={'code':'42501'})
    start,end=[v[4:] if v.startswith('gte.') else v[3:] for v in q['training_date']]
    return route.fulfill(json=[dict(row) for row in self.rows if start<=row['training_date']<end])
   if q.get('id') in (['eq.dec'],['eq.jan']):
    row=next(row for row in self.rows if 'eq.'+row['id']==q['id'][0])
    assert q.get('team_id')==['eq.fixture-team'] and q.get('draft')==['eq.true'] and q.get('training_date')==['eq.'+row['training_date']]
    if r.method=='GET':
     self.checks.append(row['id']);result=[{k:row[k] for k in ('id','detail','notes')}]
     if self.hold_check:self.held=(route,result);return
     return route.fulfill(json=result)
    if r.method=='PATCH':
     self.writes.append((row['id'],r.post_data_json));row.update(r.post_data_json);return route.fulfill(json=[{'id':row['id']}])
  return super().respond(route)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='"+str(s)+"%')")
 a=API(role);cal=fixture(p,a,ROOT,True)
 if role!='coach':
  expect(p.locator('#planner26')).to_be_hidden();assert not a.writes;p.close();return
 cal.locator('[data-log-date="2026-12-11"]').click()
 cal.get_by_role('button',name='練習メニュー管理',exact=True).click()
 p.locator('#plannerListToggle99').click()
 edit=p.locator('#plannerEditLoad27');expect(edit).to_be_enabled()
 p.locator('#plannerEdit27 > summary').click();edit.click()
 form=p.locator('#plannerEditForm27');save=form.locator('button[type=submit]')
 entry=form.get_by_label('練習内容');expect(entry).to_have_value('架空12月の練習')
 entry.fill('架空編集中の内容')
 p.locator('#plannerNext26').click()
 expect(p.locator('#plannerPeriod26')).to_have_text('2027年1月')
 expect(p.locator('#menuList23')).to_contain_text('架空1月の練習')
 expect(entry).to_have_value('架空編集中の内容')
 if '--baseline' in sys.argv:
  expect(save).to_be_enabled();save.click()
  expect(p.locator('#plannerEditStatus27')).to_contain_text('1件の下書きを保存')
  assert a.checks==['dec'] and a.writes==[('dec',{'detail':'架空編集中の内容'})]
  assert a.rows[1]['detail']=='架空1月の練習'
  print('BASE Jan displayed but December PATCH proceeded=1',w,s,flush=True);p.close();return
 warn=p.locator('#plannerEditScopeWarning348');expect(warn).to_be_visible()
 expect(warn).to_contain_text('2026年12月の下書きを編集中')
 expect(save).to_be_disabled()
 form.dispatch_event('submit');p.wait_for_timeout(100);assert not a.checks and not a.writes
 assert warn.evaluate('x=>x.scrollWidth<=x.clientWidth+1')
 if w==390 and role=='coach' and os.getenv('SAKURA_TEST_ENGINE','chromium')=='chromium':
  warn.evaluate("x=>x.scrollIntoView({block:'center'})");p.wait_for_timeout(150);warn.screenshot(path='/tmp/ux348-warning.png')
 warn.get_by_role('button',name='編集中の月に戻る').click()
 expect(p.locator('#plannerPeriod26')).to_have_text('2026年12月')
 expect(warn).to_be_hidden();expect(save).to_be_enabled();expect(entry).to_have_value('架空編集中の内容')
 p.locator('#planner26 [data-view="week"]').click()
 expect(warn).to_be_visible();expect(save).to_be_disabled()
 warn.get_by_role('button',name='編集中の月に戻る').click()
 expect(p.locator('#planner26 [data-view="month"]')).to_have_attribute('aria-pressed','true')
 expect(save).to_be_enabled();expect(entry).to_have_value('架空編集中の内容')
 expect(edit).to_be_enabled()
 save.click();expect(p.locator('#plannerEditStatus27')).to_contain_text('1件の下書きを保存')
 assert a.checks==['dec'] and a.writes==[('dec',{'detail':'架空編集中の内容'})]
 # Reopening a different month's form explicitly must still confirm draft discard.
 expect(edit).to_be_enabled();entry.fill('未保存の入力')
 p.locator('#plannerNext26').click();expect(p.locator('#menuList23')).to_contain_text('架空1月の練習')
 p.once('dialog',lambda d:d.dismiss());edit.click();expect(entry).to_have_value('未保存の入力')
 p.once('dialog',lambda d:d.accept());edit.click();expect(entry).to_have_value('架空1月の練習')
 expect(warn).to_be_hidden();expect(save).to_be_enabled()
 # Access denied: hide old private edit values; logout clears both scope and form.
 entry.fill('権限喪失試験の入力');a.hold_check=True;save.click()
 for _ in range(60):
  if a.held:break
  p.wait_for_timeout(50)
 assert a.held and a.checks==['dec','jan']
 a.deny_menus=True;p.locator('#plannerToday58').click()
 expect(p.locator('#menuStatus23')).to_contain_text('アクセス権限がありません')
 expect(form).to_be_hidden();expect(form.locator('textarea')).to_have_count(0)
 old,response=a.held;old.fulfill(json=response);p.wait_for_timeout(150);assert len(a.writes)==1
 p.locator('#logout20').click();expect(form).to_be_hidden();assert len(a.writes)==1
 p.close();print('PASS month/week mismatch, blocked writes0; return preserves; correct PATCH1; discard/revoke+late check/logout',w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
