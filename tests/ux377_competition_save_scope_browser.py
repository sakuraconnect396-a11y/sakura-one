"""Fictional record form: verify the registration destination at the save point."""
import os,sys
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright,expect
from beta191_competition_event_input_browser import API as Base
from diary_calendar_browser import fixture
ROOT=Path(sys.argv[1]).resolve();BASE='--baseline' in sys.argv
class API(Base):
 def respond(self,r):
  u=urlsplit(r.request.url);q=parse_qs(u.query)
  if u.path=='/rest/v1/athletes' and q.get('select')==['id,name,grade,event'] and q.get('status')==['eq.active']:
   assert self.role=='coach'
   return r.fulfill(json=[dict(id='a',name='架空同名',grade='中学1年',event='1500m'),dict(id='c',name='架空同名',grade='高校2年',event='100m')] if q['offset']==['0'] else [])
  return super().respond(r)
def run(b,role,w,s):
 p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
 p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
 a=API(role);fixture(p,a,ROOT,True);p.locator('#recordsTab49').click()
 if role=='coach':
  panel=p.locator('#competition56');panel.locator(':scope>summary').click();picker=panel.locator('#competitionAthlete56');picker.select_option('a')
 else:
  if role=='parent':p.locator('#member22 select[data-child-team="fixture-team"]').select_option('a')
  panel=p.locator('#member22 details').filter(has=p.get_by_text('架空 Ａの競技記録',exact=True));panel.locator(':scope>summary').click()
 expect(panel.locator('[data-competition-record=r1]')).to_be_visible()
 entry=panel.locator('.competitionEntry165')
 if role=='parent':
  expect(entry).to_have_count(0);expect(panel.locator('[data-competition-save-scope-ux377]')).to_have_count(0)
  assert not a.writes;p.close();print('PASS parent read only',w,s,flush=True);return
 def form():
  if not entry.evaluate('e=>e.open'):entry.locator('summary').click()
  f=entry.locator('form');expect(f).to_be_visible();return f
 def measure(f,d):
  save=f.locator('button[type=submit]')
  save.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
  p.wait_for_timeout(100)
  return d.evaluate("e=>{let r=e.getBoundingClientRect(),b=e.closest('form')?.querySelector('button[type=submit]')?.getBoundingClientRect();return {top:r.top,bottom:r.bottom,height:r.height,saveTop:b?.top,viewport:innerHeight,visible:r.top>=0&&r.bottom<=innerHeight}}")
 f=form();save=f.locator('button[type=submit]')
 if BASE:
  if role=='coach':
   save.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})");p.wait_for_timeout(100)
   expect(f.locator('[data-competition-dest203]')).to_have_count(0)
   current=panel.locator('#competitionAthleteCurrent56');expect(current).to_contain_text('中学1年')
   assert current.evaluate('e=>e.getBoundingClientRect().bottom<0')
   print('BASE coach selection off-screen and no destination inside form',w,s,flush=True)
  else:
   dest=f.locator('[data-competition-dest203]');m=measure(f,dest);assert not m['visible'],m
   print('BASE athlete destination offscreen',w,s,m,flush=True)
  assert not a.writes;p.close();return
 def check(f,name):
  d=f.locator('[data-competition-save-scope-ux377]');expect(d).to_have_count(1);expect(d).to_contain_text(name)
  assert f.locator('[data-competition-dest203]').count()==1
  m=measure(f,d);assert m['visible'] and 0<=m['saveTop']-m['bottom']<60,m
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  print('PASS visible save destination',role,w,s,m,flush=True)
 check(f,'架空同名（中学1年・1500m）［同姓同名 1/2］' if role=='coach' else '架空 Ａ')
 if role=='coach':
  picker.select_option('c');expect(panel.locator('[data-competition-record=c1]')).to_be_visible()
  f=form();check(f,'架空同名（高校2年・100m）［同姓同名 2/2］')
  picker.select_option('a');expect(panel.locator('[data-competition-record=r1]')).to_be_visible()
  f=form();check(f,'架空同名（中学1年・1500m）［同姓同名 1/2］')
 assert not a.writes
 f.locator('[name=name]').fill('架空登録先確認大会');f.get_by_label('種目を選ぶ').select_option('1500m');f.locator('[name=result]').fill('4:29.30')
 a.lost=True;f.locator('button[type=submit]').click()
 verify=f.get_by_role('button',name='登録状況を確認する');expect(verify).to_be_visible();assert len(a.writes)==1 and a.writes[0]['athlete_id']=='a' and a.writes[0]['result_value']==269.3
 expect(f.locator('[data-competition-save-scope-ux377]')).to_be_visible()
 verify.click();expect(panel.get_by_text('架空登録先確認大会',exact=True)).to_be_visible();assert len(a.writes)==1
 p.locator('#logout20').click();expect(panel.locator('[data-competition-save-scope-ux377]')).to_have_count(0)
 p.close();print('PASS exact intended synthetic registration/readback, no resend or scope leak',role,w,s,flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  engine=os.environ.get('SAKURA_TEST_ENGINE','chromium')
  with (pw.webkit.launch() if engine=='webkit' else pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM'])) as b:
   for w,s in ((320,125),(390,200)):
    for role in ('coach','athlete','parent'):run(b,role,w,s)
